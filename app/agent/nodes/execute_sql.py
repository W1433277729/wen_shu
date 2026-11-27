import datetime as dt
from decimal import Decimal
from typing import Any

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger


def _serialize_cell(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


async def execute_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """执行已通过护栏校验的 SQL，按契约 D 推送 result 事件并将结果写入 State。"""
    runtime.stream_writer({"type": "stage", "stage": "执行SQL"})

    try:
        sql = state["sql"]
        dw_mysql_repo = runtime.context["dw_mysql_repo"]
        raw_rows: list[dict] = await dw_mysql_repo.execute_sql(sql)

        serialized_rows: list[dict] = [
            {k: _serialize_cell(v) for k, v in row.items()} for row in raw_rows
        ]
        columns = list(serialized_rows[0].keys()) if serialized_rows else []

        runtime.stream_writer(
            {
                "type": "result",
                "columns": columns,
                "rows": serialized_rows,
                "row_count": len(serialized_rows),
            }
        )
        logger.info(f"执行SQL完成: row_count={len(serialized_rows)}")
        return {"result_rows": serialized_rows}
    except Exception as e:
        logger.error(f"执行SQL失败：{str(e)}")
        raise
