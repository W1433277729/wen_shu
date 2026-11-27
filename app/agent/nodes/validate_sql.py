from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.schemas import FeatureFlags, UserContext
from app.agent.state import DataAgentState
from app.core.log import logger
from app.core.sql_guard import SQLGuard, SQLPermissionError, SQLSecurityError


async def validate_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """唯一安全与语法关口：先经 SQLGuard + RLS 改写，再执行 EXPLAIN 校验并写回 safe_sql。"""
    runtime.stream_writer({"type": "stage", "stage": "校验SQL"})

    raw_sql = state.get("sql") or ""
    raw_flags = runtime.context.get("feature_flags")
    feature_flags = (
        raw_flags
        if isinstance(raw_flags, FeatureFlags)
        else FeatureFlags(**(raw_flags or {}))
    )
    user_ctx = UserContext(**(state.get("user_context") or {}))

    try:
        safe_sql, rls_applied = SQLGuard.sanitize_and_validate(
            raw_sql,
            user_ctx,
            enable_rls=feature_flags.enable_rls,
        )
    except SQLSecurityError as exc:
        logger.warning(f"SQL 安全拦截：{exc}")
        runtime.stream_writer(
            {"type": "error", "error_type": "security", "message": str(exc)}
        )
        return {"error": str(exc), "error_type": "security"}
    except SQLPermissionError as exc:
        logger.warning(f"SQL 权限拦截：{exc}")
        runtime.stream_writer(
            {"type": "error", "error_type": "permission", "message": str(exc)}
        )
        return {"error": str(exc), "error_type": "permission"}

    try:
        dw_mysql_repo = runtime.context["dw_mysql_repo"]
        await dw_mysql_repo.validate_sql(safe_sql)
        route = state.get("route", "free_sql")
        logger.info(f"校验SQL完成: route={route}, rls_applied={rls_applied}")
        runtime.stream_writer(
            {
                "type": "sql",
                "sql": safe_sql,
                "route": route,
                "rls_applied": rls_applied,
            }
        )
        return {"sql": safe_sql, "error": None, "error_type": None}
    except Exception as exc:
        next_fail_count = state.get("fail_count", 0) + 1
        is_verified_degrade = (
            state.get("route") == "verified" and not state.get("table_infos")
        )
        logger.error(f"校验SQL EXPLAIN失败（第 {next_fail_count} 次）：{exc}")
        if next_fail_count >= 3 and not is_verified_degrade:
            runtime.stream_writer(
                {
                    "type": "error",
                    "error_type": "syntax",
                    "message": f"SQL 校验重试超限：{exc}",
                }
            )
        return {
            "error": f"校验SQL失败：{exc}",
            "error_type": "syntax",
            "fail_count": next_fail_count,
        }
