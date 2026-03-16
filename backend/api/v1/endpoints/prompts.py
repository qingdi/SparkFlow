"""提示词库 API（P0）。"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.v1.deps import get_current_user
from backend.db.connection import get_db
from backend.db.prompt_library_repository import PromptLibraryRepository
from backend.models.response import ApiResponse, success
from backend.services.prompt_generate_service import (
    PROMPT_NAME_GENERATE_SYSTEM,
    PROMPT_NAME_NAME_GENERATOR,
    PROMPT_NAME_OPTIMIZE_SYSTEM,
    generate_prompt_content,
    generate_prompt_name_from_content,
    optimize_prompt_content,
)

router = APIRouter(dependencies=[Depends(get_current_user)])


class PromptCreate(BaseModel):
    name: str = Field(..., description="名称，如 marketing_copywriting")
    content: str = Field(..., description="模板内容")
    version: str = Field("1.0", description="版本号")
    is_latest: bool = Field(False, description="是否设为最新版")
    description: Optional[str] = Field(None, description="说明")


class PromptUpdate(BaseModel):
    name: Optional[str] = Field(None, description="名称")
    version: Optional[str] = Field(None, description="版本号")
    content: Optional[str] = Field(None, description="模板内容")
    is_latest: Optional[bool] = Field(None, description="是否最新")
    description: Optional[str] = Field(None, description="说明")


def _prompt_to_item(p):
    return {
        "id": str(p.id),
        "name": p.name,
        "version": p.version,
        "is_latest": p.is_latest,
        "content": p.content,
        "description": p.description,
        "created_at": p.created_at.isoformat() if p.created_at else "",
        "updated_at": p.updated_at.isoformat() if p.updated_at else "",
    }


@router.get("", response_model=ApiResponse)
async def list_prompts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """提示词列表（分页）。"""
    repo = PromptLibraryRepository(session)
    items, total = await repo.list_(limit=limit, offset=offset)
    return success(data={"items": [_prompt_to_item(p) for p in items], "total": total})


@router.post("", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt(
    data: PromptCreate,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """创建提示词。"""
    repo = PromptLibraryRepository(session)
    row = await repo.create(
        name=data.name,
        content=data.content,
        version=data.version,
        is_latest=data.is_latest,
        description=data.description,
    )
    return success(data=_prompt_to_item(row))


class AiGenerateRequest(BaseModel):
    """AI 生成提示词：用户描述/文案。"""
    description: str = Field(..., description="需求描述或参考文案")


@router.post("/ai-generate", response_model=ApiResponse)
async def ai_generate_prompt(
    body: AiGenerateRequest,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """根据用户描述或文案，用 AI 生成提示词；系统提示词从库中 name=prompt_generate_system 读取。返回 name（第一行）与 content（第二行起）。"""
    repo = PromptLibraryRepository(session)
    row = await repo.get_by_name(name=PROMPT_NAME_GENERATE_SYSTEM)
    if not row or not (row.content or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请在提示词库中配置 name=prompt_generate_system 的提示词（用于 AI 生成）",
        )
    result, err = await generate_prompt_content(body.description, system_prompt=row.content)
    if err is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    name, content = result
    return success(data={"name": name or "", "content": content or ""})


class AiGenerateNameRequest(BaseModel):
    """基于提示词模板内容，AI 生成英文名称。"""
    content: str = Field(..., description="提示词模板内容，用于生成名称")


@router.post("/ai-generate-name", response_model=ApiResponse)
async def ai_generate_prompt_name(
    body: AiGenerateNameRequest,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """基于模板内容生成提示词英文名称；使用库中 name=prompt_name_generator 的提示词（含 {{Prompt_Content}}）。"""
    repo = PromptLibraryRepository(session)
    row = await repo.get_by_name(name=PROMPT_NAME_NAME_GENERATOR)
    if not row or not (row.content or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请在提示词库中配置 name=prompt_name_generator 的提示词",
        )
    name, err = await generate_prompt_name_from_content(
        body.content, name_generator_template=row.content
    )
    if err is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    return success(data={"name": name or ""})


class AiOptimizeRequest(BaseModel):
    """AI 优化提示词：当前内容 + 用户修改描述。"""
    content: str = Field(..., description="当前提示词模板内容")
    description: str = Field(..., description="用户修改描述，如：把语气改得更正式、增加短视频场景说明")


@router.post("/ai-optimize", response_model=ApiResponse)
async def ai_optimize_prompt(
    body: AiOptimizeRequest,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """基于当前提示词与用户修改描述，用 AI 优化；系统提示词从库中 name=prompt_optimize_system 读取。"""
    repo = PromptLibraryRepository(session)
    row = await repo.get_by_name(name=PROMPT_NAME_OPTIMIZE_SYSTEM)
    if not row or not (row.content or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请在提示词库中配置 name=prompt_optimize_system 的提示词（用于 AI 优化）",
        )
    content, err = await optimize_prompt_content(
        body.content, body.description, system_prompt=row.content
    )
    if err is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    return success(data={"content": content})


@router.get("/by-name", response_model=ApiResponse)
async def get_prompt_by_name(
    name: str = Query(..., description="提示词 name，如 marketing_copywriting"),
    version: Optional[str] = Query(None, description="指定版本，不传则取最新"),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """按 name 取最新或指定版本（供 Agent）。"""
    repo = PromptLibraryRepository(session)
    row = await repo.get_by_name(name=name, version=version)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    return success(data=_prompt_to_item(row))


@router.get("/{prompt_id}", response_model=ApiResponse)
async def get_prompt(
    prompt_id: str,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """获取单条提示词。"""
    repo = PromptLibraryRepository(session)
    row = await repo.get(prompt_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    return success(data=_prompt_to_item(row))


@router.put("/{prompt_id}", response_model=ApiResponse)
async def update_prompt(
    prompt_id: str,
    data: PromptUpdate,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """更新提示词。"""
    repo = PromptLibraryRepository(session)
    row = await repo.update(
        prompt_id,
        name=data.name,
        version=data.version,
        content=data.content,
        is_latest=data.is_latest,
        description=data.description,
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
    return success(data=_prompt_to_item(row))


@router.delete("/{prompt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_prompt(
    prompt_id: str,
    session: AsyncSession = Depends(get_db),
) -> None:
    """删除提示词。"""
    repo = PromptLibraryRepository(session)
    ok = await repo.delete(prompt_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt not found")
