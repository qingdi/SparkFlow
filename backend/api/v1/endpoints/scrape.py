"""Product scraping API endpoints."""

from typing import Dict, Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from backend.api.v1.deps import get_current_user
from backend.models.response import ApiResponse, success
from backend.services.product_scraper import get_product_scraper

router = APIRouter(dependencies=[Depends(get_current_user)])


# ============== Request/Response Models ==============

class ScrapeRequest(BaseModel):
    """
    抓取请求：当前仅支持 App Store。
    - App Store 链接或应用 ID（纯数字，如 6754356697），按中国区中文抓取。
    """
    url: str  # 填写 URL 或 App Store ID（纯数字）


class ScrapeResponse(BaseModel):
    """Response model for scraped product data."""
    name: Optional[str] = None
    type: Optional[str] = None
    description: Optional[str] = None
    target_audience: Optional[str] = None
    selling_points: list = []
    website_url: Optional[str] = None
    cta_text: Optional[str] = None
    cta_link: Optional[str] = None
    app_store_url: Optional[str] = None
    google_play_url: Optional[str] = None
    price: Optional[str] = None
    pricing_model: Optional[str] = None
    category: Optional[str] = None
    tags: list = []
    metadata: Dict[str, Any] = {}


# ============== Scraping Endpoints ==============

@router.post("/product", response_model=ApiResponse)
async def scrape_product(request: ScrapeRequest) -> ApiResponse:
    """
    抓取产品信息。当前仅支持 App Store，默认中国区中文。

    - **App Store 链接**或 **应用 ID**（纯数字如 6754356697）均可。
    """
    scraper = get_product_scraper()

    result = scraper.fetch_from_url_sync(request.url)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to scrape product. The URL may not be supported."
        )

    return success(data=result)


@router.post("/app-store", response_model=ApiResponse)
async def scrape_app_store(request: ScrapeRequest) -> ApiResponse:
    """
    从 App Store 抓取应用信息（与 /product 传入 App Store 链接等效）。
    """
    scraper = get_product_scraper()
    result = scraper.fetch_from_url_sync(request.url)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to scrape App Store app"
        )
    return success(data=result)
