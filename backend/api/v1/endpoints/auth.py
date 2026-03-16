"""登录接口（仅登录，不支持注册）。"""

from fastapi import APIRouter, Request, HTTPException, status
from pydantic import BaseModel, Field

from backend.core.rate_limit import is_rate_limited
from backend.models.response import ApiResponse, success
from backend.services.auth_service import login

router = APIRouter()


def _client_ip(request: Request) -> str:
    """优先从 X-Forwarded-For 取（反向代理后），否则 request.client.host。"""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host or "unknown"


class LoginRequest(BaseModel):
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class LoginResponse(BaseModel):
    token: str = Field(..., description="JWT")
    user: dict = Field(..., description="当前用户信息：id, username, role")


@router.post("/login", response_model=ApiResponse)
async def login_endpoint(request: Request, body: LoginRequest) -> ApiResponse:
    """登录：校验用户名密码，成功返回 token 与用户信息。按 IP 限流防暴力破解（安全自查 3.1）。"""
    ip = _client_ip(request)
    if is_rate_limited(f"login:{ip}"):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="请求过于频繁，请稍后再试")
    result = await login(body.username, body.password)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    admin, token = result
    return success(
        data=LoginResponse(
            token=token,
            user={
                "id": str(admin.id),
                "username": admin.username,
                "role": admin.role,
            },
        ).model_dump(),
    )
