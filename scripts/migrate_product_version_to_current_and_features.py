#!/usr/bin/env python3
"""
迁移：去掉 product_versions / product_version_features，改为 products.current_version + product_features。
- products 增加 current_version（若不存在），删除 version_history（若存在）。
- 新建 product_features 表。
- 删除 product_version_features、product_versions 表（若存在）。
幂等执行。
"""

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
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        # 1) products 增加 current_version
        await conn.execute(text("""
            ALTER TABLE products ADD COLUMN IF NOT EXISTS current_version VARCHAR(50) NULL;
        """))
        logger.info("products.current_version: added or already exists.")

        # 2) 新建 product_features（若不存在）
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS product_features (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                name VARCHAR(200) NOT NULL,
                description TEXT,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT (now() AT TIME ZONE 'utc'),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT (now() AT TIME ZONE 'utc')
            );
        """))
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_product_features_product_id ON product_features(product_id);
        """))
        logger.info("product_features: created or already exists.")

        # 3) 删除旧表（先删子表再删父表）
        await conn.execute(text("DROP TABLE IF EXISTS product_version_features CASCADE;"))
        logger.info("product_version_features: dropped if existed.")
        await conn.execute(text("DROP TABLE IF EXISTS product_versions CASCADE;"))
        logger.info("product_versions: dropped if existed.")

        # 4) 删除 products.version_history
        try:
            await conn.execute(text("ALTER TABLE products DROP COLUMN IF EXISTS version_history;"))
            logger.info("products.version_history: dropped if existed.")
        except Exception as e:
            logger.warning("Drop version_history skipped: %s", e)

    await engine.dispose()
    logger.info("Migration done: current_version + product_features, version tables removed.")


if __name__ == "__main__":
    asyncio.run(migrate())
