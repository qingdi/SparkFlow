"""管理员数据访问。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db import AdminDB


async def list_admins(session: AsyncSession) -> list[AdminDB]:
    """查询所有管理员（按创建时间升序）。"""
    result = await session.execute(select(AdminDB).order_by(AdminDB.created_at.asc()))
    return list(result.scalars().all())


async def get_admin_by_username(session: AsyncSession, username: str) -> AdminDB | None:
    """按用户名查询管理员。"""
    result = await session.execute(select(AdminDB).where(AdminDB.username == username))
    return result.scalar_one_or_none()


async def get_admin_by_id(session: AsyncSession, admin_id: str) -> AdminDB | None:
    """按 id 查询管理员。"""
    result = await session.execute(select(AdminDB).where(AdminDB.id == admin_id))
    return result.scalar_one_or_none()
