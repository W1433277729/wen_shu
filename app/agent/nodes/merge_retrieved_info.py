from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import ColumnInfoState, DataAgentState, MetricInfoState, TableInfoState
from app.core.log import logger
from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant


async def merge_retrieved_info(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """聚合召回字段、指标关联字段、字段样例值及表主外键，使用批量查询消除 N+1。"""
    runtime.stream_writer({"type": "stage", "stage": "合并召回"})

    try:
        recall_columns = state.get("recall_columns") or []
        recall_metrics = state.get("recall_metrics") or []
        recall_values = state.get("recall_values") or []
        meta_mysql_repo = runtime.context["meta_mysql_repo"]

        # 1.1 收集召回的字段信息（浅拷贝 examples，避免修改共享引用）
        column_infos_dict: dict[str, ColumnInfoQdrant] = {}
        for item in recall_columns:
            copied = dict(item)
            copied["examples"] = list(item.get("examples") or [])
            column_infos_dict[item["id"]] = copied  # type: ignore[assignment]

        # 1.2 先按 column_id 聚合所有 recall_values，防止多值相互覆盖
        values_by_col: dict[str, list] = {}
        for recall_value in recall_values:
            col_id = recall_value["column_id"]
            val = recall_value["value"]
            bucket = values_by_col.setdefault(col_id, [])
            if val not in bucket:
                bucket.append(val)

        # 1.3 批量补齐指标关联字段与命中值对应的字段元数据
        needed_column_ids: list[str] = []
        for recall_metric in recall_metrics:
            for col_id in recall_metric.get("relevant_columns") or []:
                if col_id not in column_infos_dict:
                    needed_column_ids.append(col_id)
        for col_id in values_by_col:
            if col_id not in column_infos_dict:
                needed_column_ids.append(col_id)

        if needed_column_ids:
            fetched_columns = await meta_mysql_repo.get_column_infos_by_ids(
                list(dict.fromkeys(needed_column_ids))
            )
            for col_mysql in fetched_columns:
                column_infos_dict[col_mysql.id] = _convert_column_info_mysql_to_qdrant(
                    col_mysql
                )

        # 1.4 无覆盖合并命中值到 examples
        for col_id, hit_values in values_by_col.items():
            if col_id not in column_infos_dict:
                continue
            examples = list(column_infos_dict[col_id].get("examples") or [])
            for val in hit_values:
                if val not in examples:
                    examples.append(val)
            column_infos_dict[col_id]["examples"] = examples

        # 2. 按 table_id 分组并批量获取主键/外键和表元数据（同一 AsyncSession 顺序执行）
        table_column_infos_dict: dict[str, list[ColumnInfoQdrant]] = {}
        for item in column_infos_dict.values():
            table_id = item["table_id"]
            table_column_infos_dict.setdefault(table_id, []).append(item)

        table_ids = list(table_column_infos_dict.keys())
        key_columns = (
            await meta_mysql_repo.get_key_column_infos_by_table_ids(table_ids)
            if table_ids
            else []
        )
        table_mysql_list = (
            await meta_mysql_repo.get_table_infos_by_ids(table_ids)
            if table_ids
            else []
        )

        key_cols_by_table: dict[str, list[ColumnInfoMySQL]] = {}
        for key_col in key_columns:
            key_cols_by_table.setdefault(key_col.table_id, []).append(key_col)
        table_map = {tbl.id: tbl for tbl in table_mysql_list}

        table_infos: list[TableInfoState] = []
        for table_id, column_infos in table_column_infos_dict.items():
            existing_ids = {c["id"] for c in column_infos}
            for key_col in key_cols_by_table.get(table_id, []):
                if key_col.id not in existing_ids:
                    column_infos.append(_convert_column_info_mysql_to_qdrant(key_col))
                    existing_ids.add(key_col.id)

            table_info_mysql = table_map.get(table_id)
            if table_info_mysql is None:
                continue
            columns: list[ColumnInfoState] = [
                _convert_column_info_qdrant_to_state(item) for item in column_infos
            ]
            table_infos.append(
                TableInfoState(
                    name=table_info_mysql.name,
                    role=table_info_mysql.role,
                    description=table_info_mysql.description,
                    columns=columns,
                )
            )

        metric_infos = [
            _convert_metric_info_qdrant_to_state(item) for item in recall_metrics
        ]

        logger.info(f"合并召回成功：tables={len(table_infos)}, metrics={len(metric_infos)}")
        return {"table_infos": table_infos, "metric_infos": metric_infos}
    except Exception as e:
        logger.error(f"合并召回失败：{str(e)}")
        raise


def _convert_column_info_mysql_to_qdrant(
    column_info_mysql: ColumnInfoMySQL,
) -> ColumnInfoQdrant:
    return ColumnInfoQdrant(
        id=column_info_mysql.id,
        name=column_info_mysql.name,
        description=column_info_mysql.description,
        role=column_info_mysql.role,
        type=column_info_mysql.type,
        examples=list(column_info_mysql.examples or []),
        table_id=column_info_mysql.table_id,
        alias=list(column_info_mysql.alias or []),
    )


def _convert_column_info_qdrant_to_state(column: ColumnInfoQdrant) -> ColumnInfoState:
    return ColumnInfoState(
        name=column["name"],
        type=column["type"],
        role=column["role"],
        examples=list(column.get("examples") or []),
        description=column["description"],
        alias=list(column.get("alias") or []),
    )


def _convert_metric_info_qdrant_to_state(
    recall_metric: MetricInfoQdrant,
) -> MetricInfoState:
    return MetricInfoState(
        name=recall_metric["name"],
        description=recall_metric["description"],
        relevant_columns=list(recall_metric.get("relevant_columns") or []),
        alias=list(recall_metric.get("alias") or []),
    )
