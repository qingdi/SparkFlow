"""
调用提示词库中 Product_Feature_Extractor，从产品文案解析出功能列表。
返回格式：[{"feature_name": "xxx", "feature_description": "xxx"}, ...]
提示词模板占位符 {{content}} 或 {{文案}} 等由调用方替换为待解析文案。
"""

import json
import re

from backend.core.logging import get_logger

logger = get_logger(__name__)

PROMPT_NAME_PRODUCT_FEATURE_EXTRACTOR = "Product_Feature_Extractor"


async def parse_product_features(
    content: str,
    prompt_template: str,
) -> tuple[list[dict] | None, str | None]:
    """
    使用库中 Product_Feature_Extractor 提示词，从 content 解析功能列表。
    prompt_template 中占位符 {{product_copy}}、{{content}}、{{文案}}、{{文案内容}} 会被替换为 content。
    返回 (features, error)。成功时 error 为 None；
    features 为 [{"feature_name": str, "feature_description": str}, ...]，格式校验通过。
    """
    content = (content or "").strip()
    if not content:
        return None, "请输入待解析的产品文案"
    prompt_template = (prompt_template or "").strip()
    if not prompt_template:
        return None, "未配置 name=Product_Feature_Extractor 的提示词"

    # 提示词中占位符：Product_Feature_Extractor 使用 {{product_copy}}，其余常见写法一并支持
    filled = (
        prompt_template.replace("{{product_copy}}", content)
        .replace("{{文案内容}}", content)
        .replace("{{文案}}", content)
        .replace("{{content}}", content)
    )
    logger.info("产品功能解析-拼接后的提示词长度: %d", len(filled))

    try:
        from langchain_core.messages import HumanMessage
        from backend.integrations.llm.base import create_llm
    except Exception as e:
        logger.exception("LLM import failed: %s", e)
        return None, "LLM 未配置或不可用，请检查 API 密钥与依赖"

    llm = create_llm(temperature=0.3, max_tokens=2000)
    try:
        messages = [HumanMessage(content=filled)]
        if hasattr(llm, "ainvoke"):
            response = await llm.ainvoke(messages)
        else:
            import asyncio
            response = await asyncio.to_thread(llm.invoke, messages)
    except Exception as e:
        logger.exception("LLM invoke failed: %s", e)
        return None, f"解析失败：{str(e)}"

    raw = getattr(response, "content", None) if response else None
    if not raw or not raw.strip():
        return None, "LLM 未返回内容"

    features, err = _parse_features_json(raw.strip())
    if err is not None:
        return None, err
    return features, None


def _parse_features_json(raw: str) -> tuple[list[dict] | None, str | None]:
    """
    解析 LLM 返回为 JSON 数组，每项含 feature_name、feature_description。
    返回 (features, error)。格式正确时 error 为 None。
    """
    # 尝试提取 JSON 数组（可能被 markdown 或说明包裹）
    arr_match = re.search(r"\[[\s\S]*\]", raw)
    if arr_match:
        raw = arr_match.group(0)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.warning("Product feature extract response is not valid JSON: %s", raw[:300])
        return None, f"返回格式不是合法 JSON：{e}"

    if not isinstance(data, list):
        return None, "返回格式应为 JSON 数组，每项含 feature_name、feature_description"

    result: list[dict] = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            return None, f"第 {i + 1} 项应为对象，含 feature_name、feature_description"
        name = item.get("feature_name") or item.get("name") or ""
        desc = item.get("feature_description") or item.get("description") or ""
        if not (name or desc):
            return None, f"第 {i + 1} 项缺少 feature_name 或 feature_description"
        result.append({
            "feature_name": str(name).strip(),
            "feature_description": str(desc).strip(),
        })
    return result, None
