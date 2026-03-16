"""营销文案生成 API（P0 阶段 3：调用 copywriting_service 真实生成）。"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.v1.deps import get_current_user
from backend.db.connection import get_db
from backend.models.response import ApiResponse, success
from backend.services.copywriting_service import generate_copywriting as do_generate

router = APIRouter(dependencies=[Depends(get_current_user)])


class GenerateRequest(BaseModel):
    product_id: str = Field(..., description="产品 ID")


@router.post("/generate", response_model=ApiResponse)
async def generate_copywriting(
    body: GenerateRequest,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """
    生成营销文案。根据产品+版本组装输入，检索营销案例，取提示词模板后调 LLM，返回 1～3 条文案。
    """
    copywriting, err = await do_generate(session, body.product_id)
    if err is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    return success(data={"copywriting": copywriting})
