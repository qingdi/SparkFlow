"""清理数据库：删除情报/内容/提示词演化等表，仅保留 products、P0 新建表及后台管理员相关。

删除的表（按外键顺序）：
- intelligence_items, intelligence_reports, intelligence_topics
- contents
- prompt_execution_logs, prompt_templates
- user_feedbacks, prompt_stats

保留：products, product_versions, product_version_features, marketing_cases, prompt_library，
以及数据库中可能存在的其他表（如后台管理员表等）。

执行（项目根目录）：
  python -m scripts.drop_p0_cleanup_tables
"""

import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from backend.core.config import settings

# 按外键依赖顺序删除
TABLES_TO_DROP = [
    "intelligence_items",
    "intelligence_reports",
    "intelligence_topics",
    "contents",
    "prompt_execution_logs",
    "prompt_templates",
    "user_feedbacks",
    "prompt_stats",
]


async def run_drops():
    url = settings.DATABASE_URL
    # 打印连接的库（隐藏密码）
    safe_url = url.split("@")[-1] if "@" in url else url
    print(f"连接数据库: ...@{safe_url}")

    engine = create_async_engine(url, echo=False)
    async with engine.begin() as conn:
        # 先列出当前表
        r = await conn.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
        ))
        existing = [row[0] for row in r.fetchall()]
        print("当前 public 下表:", existing)

        for table in TABLES_TO_DROP:
            try:
                # 表名小写，不用引号
                await conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
                print(f"已执行 DROP: {table}")
            except Exception as e:
                print(f"DROP {table} 失败: {e}")
                raise
    await engine.dispose()
    print("清理完成。保留: products, product_versions, product_version_features, marketing_cases, prompt_library")


if __name__ == "__main__":
    asyncio.run(run_drops())
