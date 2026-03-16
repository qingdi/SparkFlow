"""营销案例库 API（P0）。"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.v1.deps import get_current_user
from backend.db.connection import get_db
from backend.db.marketing_case_repository import MarketingCaseRepository
from backend.models.response import ApiResponse, success

router = APIRouter(dependencies=[Depends(get_current_user)])


class MarketingCaseCreate(BaseModel):
    title: str = Field(..., description="标题")
    content: str = Field(..., description="内容")
    category: Optional[str] = Field(None, description="分类")
    source: Optional[str] = Field(None, description="来源")
    tags: Optional[List[str]] = Field(default_factory=list, description="标签")


class MarketingCaseUpdate(BaseModel):
    title: Optional[str] = Field(None, description="标题")
    content: Optional[str] = Field(None, description="内容")
    category: Optional[str] = Field(None, description="分类")
    source: Optional[str] = Field(None, description="来源")
    tags: Optional[List[str]] = Field(None, description="标签")


def _case_to_item(c):
    return {
        "id": str(c.id),
        "title": c.title,
        "content": c.content,
        "category": c.category,
        "source": c.source,
        "tags": c.tags or [],
        "created_at": c.created_at.isoformat() if c.created_at else "",
        "updated_at": c.updated_at.isoformat() if c.updated_at else "",
    }


@router.get("", response_model=ApiResponse)
async def list_cases(
    category: Optional[str] = Query(None, description="按分类筛选"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """营销案例列表（分页）。"""
    repo = MarketingCaseRepository(session)
    items, total = await repo.list_(category=category, limit=limit, offset=offset)
    return success(data={"items": [_case_to_item(c) for c in items], "total": total})


@router.post("", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
async def create_case(
    data: MarketingCaseCreate,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """创建营销案例。"""
    repo = MarketingCaseRepository(session)
    row = await repo.create(
        title=data.title,
        content=data.content,
        category=data.category,
        source=data.source,
        tags=data.tags,
    )
    return success(data=_case_to_item(row))


@router.get("/search", response_model=ApiResponse)
async def search_cases(
    q: Optional[str] = Query(None, description="关键词"),
    tags: Optional[List[str]] = Query(None, description="标签"),
    limit: int = Query(10, ge=1, le=50),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """检索案例（供 Agent 或前端）。"""
    repo = MarketingCaseRepository(session)
    items = await repo.search(query=q, tags=tags, limit=limit)
    return success(data={"items": [_case_to_item(c) for c in items]})


@router.get("/{case_id}", response_model=ApiResponse)
async def get_case(
    case_id: str,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """获取单条案例。"""
    repo = MarketingCaseRepository(session)
    row = await repo.get(case_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return success(data=_case_to_item(row))


@router.put("/{case_id}", response_model=ApiResponse)
async def update_case(
    case_id: str,
    data: MarketingCaseUpdate,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """更新案例。"""
    repo = MarketingCaseRepository(session)
    row = await repo.update(
        case_id,
        title=data.title,
        content=data.content,
        category=data.category,
        source=data.source,
        tags=data.tags,
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return success(data=_case_to_item(row))


@router.delete("/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_case(
    case_id: str,
    session: AsyncSession = Depends(get_db),
) -> None:
    """删除案例。"""
    repo = MarketingCaseRepository(session)
    ok = await repo.delete(case_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
