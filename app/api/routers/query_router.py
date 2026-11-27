from typing import Optional
from urllib.parse import unquote

from fastapi import APIRouter, Depends, Header
from starlette.responses import StreamingResponse

from app.api.dependencies import get_query_service
from app.api.schemas.query_schema import QuerySchema
from app.services.query_service import QueryService

# 创建路由器
query_router = APIRouter()


def _resolve_allowed_regions(
    header_regions: Optional[str],
    body_regions: list[str],
) -> list[str]:
    """解析并合并请求头与请求体中的允许大区列表（请求头优先，兼容 URL 编码）。"""
    if header_regions is not None and header_regions.strip():
        decoded = unquote(header_regions)
        return [region.strip() for region in decoded.split(",") if region.strip()]
    return list(body_regions)


# 注册路由
@query_router.post("/api/query")
def search(
    body_params: QuerySchema,
    query_service: QueryService = Depends(get_query_service),
    x_user_role: Optional[str] = Header(default=None, alias="X-User-Role"),
    x_allowed_regions: Optional[str] = Header(default=None, alias="X-Allowed-Regions"),
):
    user_role = (
        x_user_role.strip()
        if x_user_role is not None and x_user_role.strip()
        else body_params.user_role
    )
    allowed_regions = _resolve_allowed_regions(x_allowed_regions, body_params.allowed_regions)
    return StreamingResponse(
        query_service.search(
            body_params.query,
            thread_id=body_params.thread_id,
            user_role=user_role,
            allowed_regions=allowed_regions,
        ),
        media_type="text/event-stream",
    )