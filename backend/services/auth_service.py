"""登录校验与 token 发放。"""

from backend.core.security import verify_password, create_access_token
from backend.db import AdminDB
from backend.db.admin_repository import get_admin_by_username
from backend.db.connection import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession


async def login(username: str, password: str) -> tuple[AdminDB, str] | None:
    """
    校验用户名密码，成功返回 (admin, token)，失败返回 None。
    """
    async with get_db_session() as session:
        admin = await get_admin_by_username(session, username)
    if not admin or not verify_password(password, admin.password_hash):
        return None
    token = create_access_token(subject=str(admin.id))
    return admin, token
