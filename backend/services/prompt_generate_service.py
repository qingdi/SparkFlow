"""
根据用户描述/文案，用 LLM 自动生成或优化提示词模板内容（供提示词库「AI 生成」「AI 优化」使用）。
系统提示词（生成/优化用）从数据库按 name 读取，本模块不包含任何提示词正文，不写库。
"""

from backend.core.logging import get_logger

logger = get_logger(__name__)

# 仅名称常量，供 API 与种子脚本查询；正文存库
PROMPT_NAME_GENERATE_SYSTEM = "prompt_generate_system"
PROMPT_NAME_OPTIMIZE_SYSTEM = "prompt_optimize_system"
PROMPT_NAME_NAME_GENERATOR = "prompt_name_generator"


async def generate_prompt_content(
    description: str,
    system_prompt: str,
) -> tuple[tuple[str, str] | None, str | None]:
    """
    根据用户描述生成提示词模板。system_prompt 由调用方从数据库按 name 读取后传入。
    约定 LLM 输出：第一行为英文名称，第二行起为模板正文。
    返回 ((name, content), error)。成功时 error 为 None；失败时第一项为 None。
    """
    description = (description or "").strip()
    if not description:
        return None, "请输入描述或参考文案"
    if not (system_prompt or "").strip():
        return None, "未配置生成用系统提示词，请在提示词库中维护 name=prompt_generate_system"

    user_message = f"用户需求或文案描述：\n\n{description}\n\n请按约定输出：第一行为提示词英文名称，第二行起为完整模板正文。"

    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from backend.integrations.llm.base import create_llm
    except Exception as e:
        logger.exception("LLM import failed: %s", e)
        return None, "LLM 未配置或不可用，请检查 API 密钥与依赖"

    llm = create_llm(temperature=0.5, max_tokens=2000)
    try:
        messages = [
            SystemMessage(content=system_prompt.strip()),
            HumanMessage(content=user_message),
        ]
        if hasattr(llm, "ainvoke"):
            response = await llm.ainvoke(messages)
        else:
            import asyncio
            response = await asyncio.to_thread(llm.invoke, messages)
    except Exception as e:
        logger.exception("LLM invoke failed: %s", e)
        return None, f"生成失败：{str(e)}"

    raw = getattr(response, "content", None) if response else None
    if not raw or not raw.strip():
        return None, "LLM 未返回内容"
    name, content = parse_generate_response(raw)
    return (name, content), None


def parse_generate_response(raw: str) -> tuple[str, str]:
    """解析 AI 生成结果：第一行为英文名称，第二行起为模板正文。返回 (name, content)。"""
    raw = (raw or "").strip()
    if not raw:
        return "", ""
    lines = raw.split("\n")
    name = (lines[0].strip() or "").strip()
    content = "\n".join(lines[1:]).strip() if len(lines) > 1 else ""
    if not content and name:
        content = name
        name = ""
    return name, content


async def generate_prompt_name_from_content(
    prompt_template_content: str,
    name_generator_template: str,
) -> tuple[str | None, str | None]:
    """
    基于提示词模板内容，用 prompt_name_generator 生成英文名称。
    name_generator_template 中含占位符 {{Prompt_Content}}，由调用方替换后传入或在此替换。
    返回 (name, error)。成功时 error 为 None。
    """
    prompt_template_content = (prompt_template_content or "").strip()
    if not prompt_template_content:
        return None, "请先填写模板内容"
    name_generator_template = (name_generator_template or "").strip()
    if not name_generator_template:
        return None, "未配置 name=prompt_name_generator 的提示词"

    filled_prompt = name_generator_template.replace("{{Prompt_Content}}", prompt_template_content)

    try:
        from langchain_core.messages import HumanMessage
        from backend.integrations.llm.base import create_llm
    except Exception as e:
        logger.exception("LLM import failed: %s", e)
        return None, "LLM 未配置或不可用，请检查 API 密钥与依赖"

    llm = create_llm(temperature=0.3, max_tokens=150)
    try:
        messages = [HumanMessage(content=filled_prompt)]
        if hasattr(llm, "ainvoke"):
            response = await llm.ainvoke(messages)
        else:
            import asyncio
            response = await asyncio.to_thread(llm.invoke, messages)
    except Exception as e:
        logger.exception("LLM invoke failed: %s", e)
        return None, f"生成失败：{str(e)}"

    raw = getattr(response, "content", None) if response else None
    if not raw or not raw.strip():
        return None, "LLM 未返回内容"
    name = raw.strip().split("\n")[0].strip()
    return name or None, None


async def optimize_prompt_content(
    content: str,
    description: str,
    system_prompt: str,
) -> tuple[str | None, str | None]:
    """
    基于当前提示词内容与用户修改描述，用 AI 优化并返回修改后的内容。
    system_prompt 由调用方从数据库按 name 读取后传入。
    返回 (content, error)。成功时 error 为 None；失败时 content 为 None 并返回错误说明。
    """
    content = (content or "").strip()
    description = (description or "").strip()
    if not content:
        return None, "当前提示词内容为空，无法优化"
    if not description:
        return None, "请输入修改描述（如：把语气改得更正式、增加短视频场景说明）"
    if not (system_prompt or "").strip():
        return None, "未配置优化用系统提示词，请在提示词库中维护 name=prompt_optimize_system"

    user_message = f"""当前提示词内容：

---
{content}
---

用户修改描述：{description}

请根据上述描述对提示词进行优化修改，输出完整的修改后提示词正文："""

    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from backend.integrations.llm.base import create_llm
    except Exception as e:
        logger.exception("LLM import failed: %s", e)
        return None, "LLM 未配置或不可用，请检查 API 密钥与依赖"

    llm = create_llm(temperature=0.4, max_tokens=2000)
    try:
        messages = [
            SystemMessage(content=system_prompt.strip()),
            HumanMessage(content=user_message),
        ]
        if hasattr(llm, "ainvoke"):
            response = await llm.ainvoke(messages)
        else:
            import asyncio
            response = await asyncio.to_thread(llm.invoke, messages)
    except Exception as e:
        logger.exception("LLM invoke failed: %s", e)
        return None, f"优化失败：{str(e)}"

    result = getattr(response, "content", None) if response else None
    if not result or not result.strip():
        return None, "LLM 未返回内容"
    return result.strip(), None
