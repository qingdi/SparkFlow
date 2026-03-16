"""P0 数据表迁移：产品版本/功能、营销案例、提示词库。

创建以下表（若不存在）：
- product_versions: 产品版本
- product_version_features: 产品版本功能
- marketing_cases: 营销案例
- prompt_library: 提示词库（Agent 用）

执行方式（项目根目录）：
  python -m scripts.migrate_p0_tables
  或通过统一入口：python scripts/run_migrations.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from backend.db.connection import init_database
from backend.core.logging import get_logger

# 确保新 ORM 被注册到 Base.metadata
from backend.db import (  # noqa: F401
    ProductVersionDB,
    ProductVersionFeatureDB,
    MarketingCaseDB,
    PromptLibraryDB,
)

logger = get_logger(__name__)


async def migrate():
    """执行迁移：create_all 仅创建尚未存在的表。"""
    logger.info("Starting P0 table migration...")

    await init_database()

    logger.info("P0 migration completed.")
    logger.info("Created/verified tables: product_versions, product_version_features, marketing_cases, prompt_library")


if __name__ == "__main__":
    asyncio.run(migrate())
