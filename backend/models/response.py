"""API 统一返回格式。所有 /api/v1 接口成功时使用本格式包装业务数据。"""

from typing import Any, Optional

from pydantic import BaseModel, Field


class ApiResponse(BaseModel):
    """
    统一成功响应体：{ code, data, message }。
    - code: 0 表示成功，非 0 表示业务或系统错误（与 HTTP 状态码可一致）。
    - data: 业务数据，可为单条、列表或任意可序列化结构。
    - message: 提示信息，成功时多为 "ok" 或省略。
    """

    code: int = Field(0, description="0=成功，非0=错误码")
    data: Optional[Any] = Field(None, description="业务数据")
    message: str = Field("ok", description="提示信息")


def success(data: Any = None, message: str = "ok") -> ApiResponse:
    """构造成功响应。"""
    return ApiResponse(code=0, data=data, message=message)
