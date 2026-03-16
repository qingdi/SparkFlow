"""
调用提示词库中 Keyword_Extractor_Json_Array，根据输入文本提取关键词，返回 JSON 数组 ["关键词1", "关键词2", ...]。
提示词模板中的占位符 {{content}} 或 {{文案内容}} 会被替换为待提取的文本（商品名称+描述等）。
"""

import json
import re

from backend.core.logging import get_logger

logger = get_logger(__name__)

PROMPT_NAME_KEYWORD_EXTRACTOR = "Keyword_Extractor_Json_Array"


async def extract_keywords(
    content: str,
    prompt_template: str,
) -> tuple[list[str] | None, str | None]:
    """
    使用库中 Keyword_Extractor_Json_Array 提示词，从 content 提取关键词。
    prompt_template 中占位符 {{content}} 或 {{文案内容}} 会被替换为 content。
    返回 (keywords, error)。成功时 error 为 None；返回的 keywords 为字符串列表，格式校验通过。
    """
    content = (content or "").strip()
    if not content:
        return None, "请输入待提取关键词的文本（如产品名称与描述）"
    prompt_template = (prompt_template or "").strip()
    if not prompt_template:
        return None, "未配置 name=Keyword_Extractor_Json_Array 的提示词"

    filled = prompt_template.replace("{{文案内容}}", content).replace("{{content}}", content)
    logger.info("关键词提取-拼接后的提示词:\n%s", filled)
    print("\n" + "=" * 60 + "\n[关键词提取] 拼接后的提示词:\n" + "=" * 60 + "\n" + filled + "\n" + "=" * 60)

    try:
        from langchain_core.messages import HumanMessage
        from backend.integrations.llm.base import create_llm
    except Exception as e:
        logger.exception("LLM import failed: %s", e)
        return None, "LLM 未配置或不可用，请检查 API 密钥与依赖"

    llm = create_llm(temperature=0.3, max_tokens=500)
    try:
        messages = [HumanMessage(content=filled)]
        if hasattr(llm, "ainvoke"):
            response = await llm.ainvoke(messages)
        else:
            import asyncio
            response = await asyncio.to_thread(llm.invoke, messages)
    except Exception as e:
        logger.exception("LLM invoke failed: %s", e)
        return None, f"提取失败：{str(e)}"

    raw = getattr(response, "content", None) if response else None
    logger.info("关键词提取-LLM 返回:\n%s", raw if raw else "(空)")
    print("\n" + "-" * 60 + "\n[关键词提取] LLM 返回:\n" + "-" * 60 + "\n" + (raw if raw else "(空)") + "\n" + "-" * 60)
    if not raw or not raw.strip():
        return None, "LLM 未返回内容"

    keywords, err = _parse_keywords_json(raw.strip())
    if err is not None:
        return None, err
    return keywords, None


def _parse_keywords_json(raw: str) -> tuple[list[str] | None, str | None]:
    """
    解析 LLM 返回为 JSON 数组，校验为字符串列表。
    返回 (keywords, error)。格式正确时 error 为 None。
    """
    # 尝试提取 JSON 数组（可能被 markdown 或说明包裹）
    arr_match = re.search(r"\[[\s\S]*?\]", raw)
    if arr_match:
        raw = arr_match.group(0)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.warning("Keyword extract response is not valid JSON: %s", raw[:200])
        return None, f"返回格式不是合法 JSON：{e}"

    if not isinstance(data, list):
        return None, "返回格式应为 JSON 数组，例如 [\"关键词1\", \"关键词2\"]"

    result: list[str] = []
    for i, item in enumerate(data):
        if isinstance(item, str):
            s = item.strip()
            if s:
                result.append(s)
        else:
            result.append(str(item).strip())
    return result, None
