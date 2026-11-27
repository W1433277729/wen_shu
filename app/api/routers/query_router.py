from typing import Optional
from urllib.parse import unquote

from fastapi import APIRouter, Depends, Header, HTTPException
from starlette.responses import StreamingResponse

from app.api.dependencies import get_query_service
from app.api.schemas.query_schema import FeedbackSchema, QuerySchema, ResumeSchema
from app.core.sql_guard import SQLPermissionError, SQLSecurityError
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
    allowed_regions = _resolve_allowed_regions(
        x_allowed_regions, body_params.allowed_regions
    )
    return StreamingResponse(
        query_service.search(
            body_params.query,
            thread_id=body_params.thread_id,
            user_role=user_role,
            allowed_regions=allowed_regions,
        ),
        media_type="text/event-stream",
    )


@query_router.post("/api/query/resume")
async def resume_query(
    body_params: ResumeSchema,
    query_service: QueryService = Depends(get_query_service),
):
    try:
        await query_service.validate_resume_thread(body_params.thread_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return StreamingResponse(
        query_service.resume(body_params.thread_id, body_params.user_choice),
        media_type="text/event-stream",
    )


@query_router.post("/api/feedback")
async def submit_feedback(
    body_params: FeedbackSchema,
    query_service: QueryService = Depends(get_query_service),
    x_user_role: Optional[str] = Header(default=None, alias="X-User-Role"),
):
    role = (x_user_role or "").strip().lower()
    if role != "admin":
        raise HTTPException(status_code=403, detail="仅管理员角色允许提交黄金库反馈")

    try:
        return await query_service.submit_feedback(
            query=body_params.query,
            sql=body_params.sql,
            is_positive=body_params.is_positive,
            corrected_sql=body_params.corrected_sql,
            description=body_params.description,
        )
    except (SQLSecurityError, SQLPermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"反馈入库校验失败：{exc}") from exc
