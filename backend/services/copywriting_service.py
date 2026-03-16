"""
Marketing 文案生成服务（P0 阶段 3）。
组装输入规格 + 检索营销案例 + 取提示词模板 + 调 LLM → 解析为 1～3 条文案。
"""

import json
import re
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.logging import get_logger
from backend.db.product_feature_repository import ProductFeatureRepository
from backend.db.marketing_case_repository import MarketingCaseRepository
from backend.db.prompt_library_repository import PromptLibraryRepository

logger = get_logger(__name__)

# 提示词库中营销文案生成的 name
PROMPT_NAME_MARKETING = "marketing_copywriting"

# 默认模板（当提示词库无记录时使用），要求输出 JSON
DEFAULT_PROMPT_TEMPLATE = """你是一名营销文案专家。请根据以下产品与版本信息，以及参考案例，生成 1～3 条营销文案。

## 产品与版本
- 产品名称：{{product_name}}
- 版本名称：{{version_name}}
- 功能列表：
{{features}}

## 参考案例
{{cases}}

## 要求
- 输出严格为 JSON，格式：{"copywriting": [{"title": "标题", "body": "正文内容"}, ...]}
- 1～3 条，每条包含 title 与 body
- 仅输出该 JSON，不要其他说明或 markdown 包裹
"""


def _format_features(features: list[dict]) -> str:
    if not features:
        return "（无）"
    return "\n".join(
        f"- {f.get('name', '')}: {f.get('description', '') or ''}"
        for f in features
    )


def _format_cases(cases: list[Any]) -> str:
    if not cases:
        return "（无参考案例）"
    parts = []
    for i, c in enumerate(cases[:8], 1):
        title = getattr(c, "title", None) or (c.get("title") if isinstance(c, dict) else "")
        content = getattr(c, "content", None) or (c.get("content") if isinstance(c, dict) else "")
        parts.append(f"【{i}】{title}\n{content or ''}")
    return "\n\n".join(parts)


def _fill_template(content: str, product_name: str, version_name: str, features_text: str, cases_text: str) -> str:
    return (
        content.replace("{{product_name}}", product_name or "")
        .replace("{{version_name}}", version_name or "")
        .replace("{{features}}", features_text)
        .replace("{{cases}}", cases_text)
    )


def _parse_copywriting_response(text: str) -> list[dict]:
    """从 LLM 返回文本中解析出 copywriting 列表，每条 {title, body}。"""
    text = (text or "").strip()
    # 尝试提取 JSON 块（可能被 markdown 包裹）
    json_match = re.search(r"\{[\s\S]*\"copywriting\"[\s\S]*\}", text)
    if json_match:
        text = json_match.group(0)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        logger.warning("LLM response is not valid JSON: %s", text[:500])
        return []
    copywriting = data.get("copywriting")
    if not isinstance(copywriting, list):
        return []
    result = []
    for item in copywriting[:3]:
        if not isinstance(item, dict):
            continue
        title = item.get("title") or item.get("标题") or ""
        body = item.get("body") or item.get("正文") or item.get("content") or ""
        result.append({"title": str(title).strip(), "body": str(body).strip()})
    return result


async def generate_copywriting(
    session: AsyncSession,
    product_id: str,
) -> tuple[list[dict], str | None]:
    """
    生成营销文案。
    返回 (copywriting 列表, 错误信息)。成功时错误为 None；失败时列表可为空并返回错误说明。
    """
    # 1) 输入规格（产品名、当前版本号、功能列表）
    feature_repo = ProductFeatureRepository(session)
    input_spec = await feature_repo.get_input_spec(product_id)
    if not input_spec:
        return [], "产品不存在"

    product_name = input_spec.get("product_name") or ""
    version_name = input_spec.get("version_name") or ""
    features = input_spec.get("features") or []
    features_text = _format_features(features)

    # 2) 案例检索：用产品名 + 功能名做关键词
    case_repo = MarketingCaseRepository(session)
    query_parts = [product_name]
    for f in features:
        name = (f.get("name") or "").strip()
        if name:
            query_parts.append(name)
    search_query = " ".join(query_parts).strip() or None
    cases = await case_repo.search(query=search_query, limit=8)
    cases_text = _format_cases(cases)

    # 3) 提示词模板
    prompt_repo = PromptLibraryRepository(session)
    prompt_row = await prompt_repo.get_by_name(PROMPT_NAME_MARKETING)
    if prompt_row and (prompt_row.content or "").strip():
        template = prompt_row.content.strip()
    else:
        template = DEFAULT_PROMPT_TEMPLATE
    prompt_text = _fill_template(template, product_name, version_name, features_text, cases_text)

    # 4) 调 LLM
    try:
        from langchain_core.messages import HumanMessage
        from backend.integrations.llm.base import create_llm
    except Exception as e:
        logger.exception("LLM import failed: %s", e)
        return [], "LLM 未配置或不可用，请检查 API 密钥与依赖"

    llm = create_llm(temperature=0.7, max_tokens=2000)
    try:
        if hasattr(llm, "ainvoke"):
            response = await llm.ainvoke([HumanMessage(content=prompt_text)])
        else:
            import asyncio
            response = await asyncio.to_thread(llm.invoke, [HumanMessage(content=prompt_text)])
    except Exception as e:
        logger.exception("LLM invoke failed: %s", e)
        return [], f"生成失败：{str(e)}"

    content = getattr(response, "content", None) if response else None
    if not content:
        return [], "LLM 未返回内容"

    # 5) 解析输出
    copywriting = _parse_copywriting_response(content)
    if not copywriting:
        return [], "未能解析出有效文案，请检查提示词或重试"
    return copywriting, None
