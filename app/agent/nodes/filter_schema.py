import yaml
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import fast_llm
from app.agent.schemas import PrunedSchema
from app.agent.state import DataAgentState, MetricInfoState, TableInfoState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt

_KEY_ROLES = frozenset({"primary_key", "foreign_key"})


async def filter_schema(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
) -> dict:
    """单次调用 fast_llm 同时裁剪表/字段/指标并判定是否需歧义澄清（不触发 interrupt）。"""
    runtime.stream_writer({"type": "stage", "stage": "精排Schema与歧义检测"})

    try:
        query = state["query"]
        table_infos = state.get("table_infos") or []
        metric_infos = state.get("metric_infos") or []

        prompt_template = PromptTemplate(
            template=load_prompt("filter_schema"),
            input_variables=["query", "table_infos", "metric_infos"],
        )
        structured_llm = fast_llm.with_structured_output(PrunedSchema)
        chain = prompt_template | structured_llm
        pruned: PrunedSchema = await chain.ainvoke(
            {
                "query": query,
                "table_infos": yaml.dump(
                    table_infos, allow_unicode=True, sort_keys=False
                ),
                "metric_infos": yaml.dump(
                    metric_infos, allow_unicode=True, sort_keys=False
                ),
            }
        )

        # 按 selected_tables 裁剪，并代码层强制保留所有主外键字段
        selected_map = pruned.selected_tables or {}
        filtered_tables: list[TableInfoState] = []
        for table in table_infos:
            t_name = table["name"]
            if t_name not in selected_map:
                continue
            wanted_cols = set(selected_map.get(t_name) or [])
            kept_cols = [
                col
                for col in table.get("columns") or []
                if col.get("role") in _KEY_ROLES or col.get("name") in wanted_cols
            ]
            filtered_tables.append(
                TableInfoState(
                    name=table["name"],
                    role=table["role"],
                    description=table["description"],
                    columns=kept_cols or list(table.get("columns") or []),
                )
            )
        if not filtered_tables and table_infos:
            filtered_tables = list(table_infos)

        # 按 selected_metrics 裁剪指标
        wanted_metrics = set(pruned.selected_metrics or [])
        filtered_metrics: list[MetricInfoState] = [
            m for m in metric_infos if m["name"] in wanted_metrics
        ]

        logger.info(
            f"Schema精排完成: tables={[t['name'] for t in filtered_tables]}, "
            f"metrics={[m['name'] for m in filtered_metrics]}, is_ambiguous={pruned.is_ambiguous}"
        )
        return {
            "table_infos": filtered_tables,
            "metric_infos": filtered_metrics,
            "is_ambiguous": bool(pruned.is_ambiguous),
            "clarification_question": pruned.clarification_question,
            "clarification_options": list(pruned.clarification_options or []),
            "llm_call_count": 1,
        }
    except Exception as exc:
        logger.error(f"Schema精排与歧义检测失败：{exc}")
        raise
