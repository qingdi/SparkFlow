"""API 依赖：鉴权等。"""

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.security import decode_access_token
from backend.db import AdminDB
from backend.db.connection import get_db
from backend.db.admin_repository import get_admin_by_id


async def get_current_user(
    authorization: str | None = Header(None),
    session: AsyncSession = Depends(get_db),
) -> AdminDB:
    """
    从 Authorization: Bearer <token> 解析 JWT，查出管理员并返回；否则 401。
    所有需要登录的接口依赖此方法。
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供或无效的认证信息",
        )
    token = authorization[7:].strip()
    admin_id = decode_access_token(token)
    if not admin_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已过期或无效，请重新登录",
        )
    admin = await get_admin_by_id(session, admin_id)
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已失效",
        )
    return admin
