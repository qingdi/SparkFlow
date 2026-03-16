"""API v1 router aggregation。除 /auth 外均需登录。"""

from fastapi import APIRouter

from backend.api.v1.endpoints import auth, products, scrape, admins, marketing_cases, prompts, copywriting

# 无需登录
api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])

# 以下需登录
api_router.include_router(products.router, prefix="/products", tags=["products"])
api_router.include_router(scrape.router, prefix="/scraping", tags=["scraping"])
api_router.include_router(admins.router, prefix="/admins", tags=["admins"])
# P0
api_router.include_router(marketing_cases.router, prefix="/marketing-cases", tags=["marketing-cases"])
api_router.include_router(prompts.router, prefix="/prompts", tags=["prompts"])
api_router.include_router(copywriting.router, prefix="/copywriting", tags=["copywriting"])
