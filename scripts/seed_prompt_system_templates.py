"""
初始化「AI 生成 / AI 优化」用的系统提示词（name=prompt_generate_system、prompt_optimize_system）。
若库中已存在则跳过；不存在则插入默认正文，后续可在提示词库页面修改。

执行（项目根目录）：
  python -m scripts.seed_prompt_system_templates
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from backend.core.config import settings
from backend.db.prompt_library_repository import PromptLibraryRepository
from backend.services.prompt_generate_service import (
    PROMPT_NAME_GENERATE_SYSTEM,
    PROMPT_NAME_OPTIMIZE_SYSTEM,
)

# 默认正文（仅在此种子脚本中保留，应用代码不包含提示词正文）
# 生成：按用户要求生成提示词，占位符也按用户需求设定，不预定义
DEFAULT_GENERATE_SYSTEM = """你是一名提示词工程师。根据用户提供的文案或需求描述，提炼关键信息与意图，并生成一条完全符合用户需求的提示词模板。

要求：
1. 模板内容、结构、输出格式均按用户需求来写，不预设固定规则。
2. 若用户场景需要可替换变量，用 {{变量名}} 形式在模板中标注占位符，占位符名称与数量按用户需求设定（不要使用系统预定义的固定占位符列表）。
3. 只输出最终的提示词模板正文，不要解释、不要 markdown 包裹。"""

# 优化：按用户修改描述优化，保留原模板中的占位符，不强制固定哪几个
DEFAULT_OPTIMIZE_SYSTEM = """你是一名提示词工程师。根据用户的修改描述，对给定的提示词模板进行优化修改。

要求：
1. 保留原模板中已有的占位符（如 {{xxx}} 形式）不变，不增删、不改名，除非用户明确要求修改占位符。
2. 仅按用户描述调整语气、结构、约束或说明，输出完整的修改后提示词正文。
3. 若原模板中有输出格式要求（如 JSON、条数等），保持该要求。
4. 只输出修改后的完整模板正文，不要解释、不要 markdown 包裹。"""

# prompt_name_generator 不在此脚本中写入，请在提示词库页面创建/编辑 name=prompt_name_generator，占位符 {{Prompt_Content}}


async def main():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        repo = PromptLibraryRepository(session)

        for name, content, desc in [
            (
                PROMPT_NAME_GENERATE_SYSTEM,
                DEFAULT_GENERATE_SYSTEM,
                "AI 生成提示词时使用的系统提示（可在提示词库中编辑）",
            ),
            (
                PROMPT_NAME_OPTIMIZE_SYSTEM,
                DEFAULT_OPTIMIZE_SYSTEM,
                "AI 优化提示词时使用的系统提示（可在提示词库中编辑）",
            ),
        ]:
            existing = await repo.get_by_name(name=name)
            if existing:
                print(f"已存在 name={name}，跳过。")
                continue
            await repo.create(
                name=name,
                content=content,
                version="1.0",
                is_latest=True,
                description=desc,
            )
            print(f"已创建 name={name}，version=1.0，is_latest=True。")

    await engine.dispose()
    print("完成。可在提示词库页面修改上述系统提示词内容。")


if __name__ == "__main__":
    asyncio.run(main())
