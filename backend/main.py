"""FastAPI application entry point."""

import json
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.core.config import settings
from backend.core.logging import get_logger
from backend.api.v1.router import api_router

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan manager."""
    # 生产环境安全校验：禁止默认 JWT 密钥与 DEBUG（见 secure/安全自查清单.md）
    from backend.core.config import require_production_security
    require_production_security()

    # Startup
    logger.info("Starting SparkFlow API...")
    logger.info(f"Environment: {settings.APP_ENV}")
    logger.info(f"Debug mode: {settings.APP_DEBUG}")

    # Ensure data directory exists（位置由 backend/.env 的 DATA_DIR 控制，默认相对 cwd 的 data/）
    from backend.core.config import get_data_dir
    get_data_dir().mkdir(parents=True, exist_ok=True)

    # Initialize all databases (PostgreSQL, Redis)
    from backend.db.connection import init_all_databases
    try:
        await init_all_databases()
        logger.info("All databases initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization failed (continuing): {e}")

    # Product service now uses database, no need to initialize global singleton

    yield

    # Shutdown
    logger.info("Shutting down SparkFlow API...")

    # Close all database connections
    from backend.db.connection import close_all_databases
    try:
        await close_all_databases()
    except Exception as e:
        logger.warning(f"Error closing databases: {e}")


# Create FastAPI application
app = FastAPI(
    title="SparkFlow API",
    description="AI-powered marketing automation platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


# CORS：生产通过 CORS_ORIGINS 配置（逗号分隔）；不设则用默认 localhost
_default_origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]
_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()] if settings.CORS_ORIGINS else _default_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API router
app.include_router(api_router, prefix="/api/v1")


# Root endpoint
@app.get("/")
async def root() -> dict:
    """Root endpoint."""
    return {
        "message": "SparkFlow API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "healthy"
    }


# Health check
@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy"}


# 统一 API 错误响应格式：{ code, data: null, message }
def _error_response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"code": status_code, "data": None, "message": message},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """HTTP 异常：返回统一格式 { code, data: null, message }。"""
    detail = exc.detail
    if isinstance(detail, (list, dict)):
        message = json.dumps(detail, ensure_ascii=False)
    else:
        message = str(detail)
    return _error_response(exc.status_code, message)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """请求体验证失败：返回 422，格式统一。"""
    message = exc.errors()[0].get("msg", "Validation error") if exc.errors() else "Validation error"
    return _error_response(422, message)


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle ValueError exceptions."""
    return _error_response(400, str(exc))


@app.exception_handler(KeyError)
async def key_error_handler(request: Request, exc: KeyError):
    """Handle KeyError exceptions."""
    return _error_response(404, f"Resource not found: {str(exc)}")


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """未捕获异常：生产环境不向客户端返回堆栈（安全自查 4.4）。"""
    logger.exception("Unhandled exception: %s", exc)
    if settings.APP_DEBUG:
        return _error_response(500, str(exc))
    return _error_response(500, "服务器内部错误，请稍后重试")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=settings.APP_PORT,
        reload=settings.APP_DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
