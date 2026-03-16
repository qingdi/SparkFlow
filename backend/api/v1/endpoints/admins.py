"""管理员列表等接口（需登录）。"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.v1.deps import get_current_user
from backend.db.connection import get_db
from backend.db.admin_repository import list_admins
from backend.models.response import ApiResponse, success

router = APIRouter(dependencies=[Depends(get_current_user)])


class AdminItem(BaseModel):
    """列表项（不含密码等敏感字段）"""
    id: str = Field(..., description="管理员 ID")
    username: str = Field(..., description="用户名")
    role: str = Field(..., description="角色")
    created_at: str = Field(..., description="创建时间 ISO 格式")


@router.get("", response_model=ApiResponse)
async def get_admin_list(session: AsyncSession = Depends(get_db)) -> ApiResponse:
    """获取管理员列表。"""
    admins = await list_admins(session)
    items = [
        AdminItem(
            id=str(a.id),
            username=a.username,
            role=a.role,
            created_at=a.created_at.isoformat() if a.created_at else "",
        )
        for a in admins
    ]
    return success(data=items)
