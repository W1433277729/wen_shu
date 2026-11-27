import datetime as dt
import json
from decimal import Decimal
from typing import Any

from langchain_core.tools import BaseTool, tool
from sqlglot import exp

from app.agent.schemas import UserContext
from app.conf.meta_config import meta_config
from app.core.sql_guard import (
    DEFAULT_ALLOWED_TABLES,
    SQLGuard,
    SQLPermissionError,
    SQLSecurityError,
)
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _dumps(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, default=_json_default)


def build_sql_explore_tools(
    dw_mysql_repo: DWMysqlRepository,
    user_context: UserContext,
    enable_rls: bool = True,
    allowed_tables: set[str] | None = None,
) -> list[BaseTool]:
    """构建受 SQLGuard + RLS 严格约束的 L3 只读探查工具集。"""
    table_columns: dict[str, set[str]] = {
        tbl.name.lower(): {col.name.lower() for col in tbl.columns}
        for tbl in meta_config.tables
    }
    effective_allowed = (
        {t.lower() for t in allowed_tables}
        if allowed_tables is not None
        else set(DEFAULT_ALLOWED_TABLES)
    )

    @tool
    async def sample_table_rows(table: str, limit: int = 3) -> str:
        """抽样查看指定白名单数据表的若干行真实数据，以确认日期、编码等格式。"""
        tbl_name = table.strip().lower()
        if tbl_name not in table_columns or tbl_name not in effective_allowed:
            return _dumps({"error": f"表 '{table}' 不在允许探查的白名单中"})
        clamped_limit = max(1, min(int(limit), 5))
        raw_sql = (
            exp.select(exp.Star())
            .from_(exp.table_(tbl_name))
            .limit(clamped_limit)
            .sql(dialect="mysql")
        )
        try:
            safe_sql, _ = SQLGuard.sanitize_and_validate(
                raw_sql,
                user_context,
                enable_rls=enable_rls,
                max_limit=clamped_limit,
                allowed_tables=effective_allowed,
                inject_hint=False,
            )
            rows = await dw_mysql_repo.execute_sql(safe_sql)
            return _dumps({"table": tbl_name, "rows": rows})
        except (SQLSecurityError, SQLPermissionError) as exc:
            return _dumps({"error": str(exc)})
        except Exception as exc:
            return _dumps({"error": f"抽样查询失败: {exc}"})

    @tool
    async def search_column_values(table: str, column: str, keyword: str) -> str:
        """模糊检索指定白名单表字段中的真实枚举值，辅助确认筛选条件拼写。"""
        tbl_name = table.strip().lower()
        col_name = column.strip().lower()
        if tbl_name not in table_columns or tbl_name not in effective_allowed:
            return _dumps({"error": f"表 '{table}' 不在允许探查的白名单中"})
        if col_name not in table_columns[tbl_name]:
            return _dumps({"error": f"字段 '{table}.{column}' 不在元数据白名单中"})

        pattern = f"%{keyword.strip()}%"
        ast_query = (
            exp.select(exp.Distinct(expressions=[exp.column(col_name, table=tbl_name)]))
            .from_(exp.table_(tbl_name))
            .where(
                exp.Like(
                    this=exp.column(col_name, table=tbl_name),
                    expression=exp.Literal.string(pattern),
                )
            )
            .limit(10)
        )
        raw_sql = ast_query.sql(dialect="mysql")
        try:
            safe_sql, _ = SQLGuard.sanitize_and_validate(
                raw_sql,
                user_context,
                enable_rls=enable_rls,
                max_limit=10,
                allowed_tables=effective_allowed,
                inject_hint=False,
            )
            rows = await dw_mysql_repo.execute_sql(safe_sql)
            values = [next(iter(row.values())) for row in rows if row]
            return _dumps({"table": tbl_name, "column": col_name, "values": values})
        except (SQLSecurityError, SQLPermissionError) as exc:
            return _dumps({"error": str(exc)})
        except Exception as exc:
            return _dumps({"error": f"枚举值检索失败: {exc}"})

    @tool
    async def dry_run_explain(sql: str) -> str:
        """在提交最终 SQL 前，通过 SQLGuard 校验并执行 EXPLAIN 预检语法与表字段。"""
        try:
            safe_sql, rls_applied = SQLGuard.sanitize_and_validate(
                sql,
                user_context,
                enable_rls=enable_rls,
                max_limit=200,
                allowed_tables=effective_allowed,
                inject_hint=False,
            )
            await dw_mysql_repo.validate_sql(safe_sql)
            return _dumps(
                {"valid": True, "safe_sql": safe_sql, "rls_applied": rls_applied}
            )
        except (SQLSecurityError, SQLPermissionError) as exc:
            return _dumps({"valid": False, "error": str(exc)})
        except Exception as exc:
            return _dumps({"valid": False, "error": str(exc)})

    return [sample_table_rows, search_column_values, dry_run_explain]
