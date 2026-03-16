"""
录入超级管理员账号（仅一条，按 username 唯一；已存在则跳过）。

环境变量（可选）：
  ADMIN_USERNAME  默认 admin
  ADMIN_PASSWORD  默认 admin123（仅开发环境建议使用，生产务必改）

执行（项目根目录）：
  python -m scripts.insert_super_admin
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from backend.core.config import settings
from backend.core.security import hash_password
from backend.db import AdminDB


async def main():
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "admin123")

    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        result = await session.execute(select(AdminDB).where(AdminDB.username == username))
        existing = result.scalar_one_or_none()
        if existing:
            print(f"超级管理员已存在: {username}，跳过。")
            await engine.dispose()
            return

        password_hash = hash_password(password)
        admin = AdminDB(
            username=username,
            password_hash=password_hash,
            role="super_admin",
        )
        session.add(admin)
        await session.commit()
        print(f"已创建超级管理员: username={username}, role=super_admin。请使用该账号登录。")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
