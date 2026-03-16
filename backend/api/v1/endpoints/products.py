"""Product API endpoints. 含产品功能（product_features）与 input-spec（P0）。"""

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.v1.deps import get_current_user
from backend.models.product import (
    Product,
    ProductCreate,
    ProductUpdate,
    ProductFilters,
    ProductType,
    ProductStatus,
)
from backend.models.response import ApiResponse, success
from backend.services.product_service import ProductService
from backend.db.connection import get_db
from backend.db.prompt_library_repository import PromptLibraryRepository
from backend.db.product_feature_repository import ProductFeatureRepository
from backend.services.keyword_extract_service import (
    PROMPT_NAME_KEYWORD_EXTRACTOR,
    extract_keywords,
)
from backend.services.product_feature_extract_service import (
    PROMPT_NAME_PRODUCT_FEATURE_EXTRACTOR,
    parse_product_features,
)

router = APIRouter(dependencies=[Depends(get_current_user)])


class ProductListResponse(BaseModel):
    """产品列表响应（含分页总数）"""
    items: List[Product] = Field(..., description="产品列表")
    total: int = Field(..., description="符合筛选条件的总数")


# --------------- P0: 产品功能 Request/Response 模型 ---------------

class FeatureCreate(BaseModel):
    name: str = Field(..., description="功能名称")
    description: Optional[str] = Field(None, description="功能描述")
    sort_order: int = Field(0, description="排序")


class FeatureUpdate(BaseModel):
    name: Optional[str] = Field(None, description="功能名称")
    description: Optional[str] = Field(None, description="功能描述")
    sort_order: Optional[int] = Field(None, description="排序")


class FeatureItem(BaseModel):
    id: str
    product_id: str
    name: str
    description: Optional[str]
    sort_order: int
    created_at: str
    updated_at: str


class InputSpecResponse(BaseModel):
    product_name: str
    version_name: str
    features: List[dict] = Field(..., description="[{ name, description }]")


# ============== Helper Functions ==============

def get_product_service(session: AsyncSession) -> ProductService:
    """获取ProductService实例（依赖注入）"""
    return ProductService(session)


# ============== Product CRUD ==============

@router.get("", response_model=ApiResponse)
async def list_products(
    type: Optional[ProductType] = Query(None, description="Filter by product type"),
    status: Optional[ProductStatus] = Query(None, description="Filter by status"),
    category: Optional[str] = Query(None, description="Filter by category"),
    tags: Optional[List[str]] = Query(None, description="Filter by tags"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    limit: int = Query(20, ge=1, le=1000, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    session: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """
    Get list of products with pagination.

    Returns items and total count for the current filters.
    """
    service = get_product_service(session)
    filters = ProductFilters(
        type=type,
        status=status,
        category=category,
        tags=tags,
        search=search,
        is_active=is_active
    )
    products, total = await service.list_products(filters=filters, limit=limit, offset=offset)
    return success(data=ProductListResponse(items=products, total=total))


@router.post("", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    session: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """
    Create a new product.

    The product will be created with INACTIVE status by default.
    若请求中带 scraped_version，会写入 products.current_version。
    """
    service = get_product_service(session)
    product = await service.create_product(data)
    return success(data=product)


class ExtractKeywordsRequest(BaseModel):
    """生成关键词：传入待提取的文本（如产品名称+描述），提示词 Keyword_Extractor_Json_Array 中占位符 {{content}}。"""
    content: str = Field(..., description="待提取关键词的文本")


@router.post("/extract-keywords", response_model=ApiResponse)
async def extract_keywords_endpoint(
    body: ExtractKeywordsRequest,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """调用提示词 Keyword_Extractor_Json_Array，返回 JSON 数组 [\"关键词1\", \"关键词2\", ...]，并校验格式。"""
    repo = PromptLibraryRepository(session)
    row = await repo.get_by_name(name=PROMPT_NAME_KEYWORD_EXTRACTOR)
    if not row or not (row.content or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请在提示词库中配置 name=Keyword_Extractor_Json_Array 的提示词（占位符 {{content}}）",
        )
    keywords, err = await extract_keywords(body.content, prompt_template=row.content)
    if err is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    return success(data={"keywords": keywords or []})


# ============== P0: 产品版本 / 功能 / input-spec（须在 /{product_id} 之前） ==============

def _version_to_item(v) -> dict:
    return {
        "id": str(v.id),
        "product_id": str(v.product_id),
        "name": v.name,
        "description": v.description,
        "sort_order": v.sort_order,
        "created_at": v.created_at.isoformat() if v.created_at else "",
        "updated_at": v.updated_at.isoformat() if v.updated_at else "",
    }


def _feature_to_item(f) -> dict:
    return {
        "id": str(f.id),
        "product_id": str(f.product_id),
        "name": f.name,
        "description": f.description,
        "sort_order": f.sort_order,
        "created_at": f.created_at.isoformat() if f.created_at else "",
        "updated_at": f.updated_at.isoformat() if f.updated_at else "",
    }


@router.get("/{product_id}/input-spec", response_model=ApiResponse)
async def get_input_spec(
    product_id: str,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """获取产品的输入规格（产品名、当前版本号、功能列表），供生成营销文案等。"""
    repo = ProductFeatureRepository(session)
    spec = await repo.get_input_spec(product_id)
    if not spec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return success(data=spec)


@router.get("/{product_id}/features", response_model=ApiResponse)
async def list_features(
    product_id: str,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """获取产品的功能列表。"""
    if not await get_product_service(session).get_product(product_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    repo = ProductFeatureRepository(session)
    features = await repo.list_features(product_id)
    return success(data={"items": [_feature_to_item(f) for f in features], "total": len(features)})


@router.post("/{product_id}/features", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
async def create_feature(
    product_id: str,
    data: FeatureCreate,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """创建产品功能。"""
    if not await get_product_service(session).get_product(product_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    repo = ProductFeatureRepository(session)
    feature = await repo.create_feature(
        product_id=product_id,
        name=data.name,
        description=data.description,
        sort_order=data.sort_order,
    )
    return success(data=_feature_to_item(feature))


class ParseFeaturesRequest(BaseModel):
    """从文案解析功能：请求体为待解析的产品文案。"""
    content: str = Field(..., description="产品介绍、功能说明等文案")


class ParsedFeatureItem(BaseModel):
    feature_name: str
    feature_description: str


@router.post("/{product_id}/features/parse", response_model=ApiResponse)
async def parse_features(
    product_id: str,
    body: ParseFeaturesRequest,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """从产品文案解析功能列表（调用 Product_Feature_Extractor 提示词），不写入库，返回解析结果供确认后批量添加。"""
    if not await get_product_service(session).get_product(product_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    prompt_repo = PromptLibraryRepository(session)
    row = await prompt_repo.get_by_name(name=PROMPT_NAME_PRODUCT_FEATURE_EXTRACTOR)
    if not row or not (row.content or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请在提示词库中配置 name=Product_Feature_Extractor 的提示词",
        )
    features, err = await parse_product_features(body.content, prompt_template=row.content)
    if err is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    return success(data={"features": features or []})


class BatchFeatureItem(BaseModel):
    name: str = Field(..., description="功能名称")
    description: Optional[str] = Field(None, description="功能描述")


class BatchCreateFeaturesRequest(BaseModel):
    features: List[BatchFeatureItem] = Field(..., description="待批量添加的功能列表")


@router.post("/{product_id}/features/batch", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
async def batch_create_features(
    product_id: str,
    body: BatchCreateFeaturesRequest,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """批量添加产品功能。"""
    if not await get_product_service(session).get_product(product_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    repo = ProductFeatureRepository(session)
    items = []
    for i, f in enumerate(body.features or []):
        feature = await repo.create_feature(
            product_id=product_id,
            name=f.name,
            description=f.description,
            sort_order=i,
        )
        items.append(_feature_to_item(feature))
    return success(data={"items": items, "total": len(items)})


@router.get("/{product_id}/features/{feature_id}", response_model=ApiResponse)
async def get_feature(
    product_id: str,
    feature_id: str,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """获取单个功能。"""
    repo = ProductFeatureRepository(session)
    feature = await repo.get_feature_by_product_and_id(product_id, feature_id)
    if not feature:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feature not found")
    return success(data=_feature_to_item(feature))


@router.put("/{product_id}/features/{feature_id}", response_model=ApiResponse)
async def update_feature(
    product_id: str,
    feature_id: str,
    data: FeatureUpdate,
    session: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """更新功能。"""
    repo = ProductFeatureRepository(session)
    feature = await repo.get_feature_by_product_and_id(product_id, feature_id)
    if not feature:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feature not found")
    updated = await repo.update_feature(
        feature_id,
        name=data.name,
        description=data.description,
        sort_order=data.sort_order,
    )
    return success(data=_feature_to_item(updated)) if updated else success(data=_feature_to_item(feature))


@router.delete("/{product_id}/features/{feature_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_feature(
    product_id: str,
    feature_id: str,
    session: AsyncSession = Depends(get_db),
) -> None:
    """删除功能。"""
    repo = ProductFeatureRepository(session)
    feature = await repo.get_feature_by_product_and_id(product_id, feature_id)
    if not feature:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feature not found")
    await repo.delete_feature(feature_id)


# ============== Product CRUD（/stats/summary 须在 /{product_id} 之前） ==============

@router.get("/stats/summary", response_model=ApiResponse)
async def get_product_stats(
    session: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """
    Get product statistics summary.

    Returns total count and active count.
    """
    service = get_product_service(session)
    total = await service.get_product_count()
    active = await service.get_active_product_count()
    return success(data={"total_products": total, "active_products": active})


@router.get("/{product_id}", response_model=ApiResponse)
async def get_product(
    product_id: str,
    session: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """
    Get product details by ID.

    Raises 404 if product not found.
    """
    service = get_product_service(session)
    product = await service.get_product(product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product not found: {product_id}"
        )
    return success(data=product)


@router.put("/{product_id}", response_model=ApiResponse)
async def update_product(
    product_id: str,
    data: ProductUpdate,
    session: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """
    Update product by ID.

    Raises 404 if product not found.
    Only updates fields that are provided.
    若请求中带 scraped_version，会写入 products.current_version。
    """
    service = get_product_service(session)
    product = await service.update_product(product_id, data)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product not found: {product_id}"
        )
    return success(data=product)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: str,
    session: AsyncSession = Depends(get_db)
) -> None:
    """
    Delete product by ID.

    Raises 404 if product not found.
    """
    service = get_product_service(session)
    deleted = await service.delete_product(product_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product not found: {product_id}"
        )
