#!/usr/bin/env python3
"""迁移 001：为 products 表添加 version_history 列（App Store 抓取的版本历史）。幂等。"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from backend.core.config import settings
from backend.core.logging import get_logger

logger = get_logger(__name__)


async def migrate():
    """为已存在的 products 表添加 version_history 列（若不存在）。表不存在则跳过（由应用 create_all 建表时自带）。"""
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.connect() as conn:
        r = await conn.execute(
            text(
                "SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'products'"
            )
        )
        if r.scalar() is None:
            await engine.dispose()
            logger.info("products table not found, skip (app create_all will create it with version_history).")
            return
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "ALTER TABLE products ADD COLUMN IF NOT EXISTS version_history JSONB DEFAULT '[]'::jsonb NOT NULL;"
            )
        )
    await engine.dispose()
    logger.info("products.version_history: added or already exists.")


if __name__ == "__main__":
    asyncio.run(migrate())
