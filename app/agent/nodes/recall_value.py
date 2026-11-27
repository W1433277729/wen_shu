import asyncio

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger
from app.models.es.value_info_es import ValueInfoES


async def recall_value(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """消费 keywords_bundle 并发检索 ES 字段值（零 LLM 调用）。"""
    runtime.stream_writer({"type": "stage", "stage": "召回字段值"})

    try:
        query = state["query"]
        bundle = state.get("keywords_bundle") or {}
        keywords = list(
            dict.fromkeys(
                bundle.get("value_keywords")
                or state.get("keywords")
                or [query]
            )
        )
        value_es_repo = runtime.context["value_es_repo"]

        results = await asyncio.gather(*(value_es_repo.search(kw) for kw in keywords))

        value_infos_dict: dict[str, ValueInfoES] = {}
        for value_infos in results:
            for value_info in value_infos:
                value_infos_dict[value_info["id"]] = value_info

        recall_values: list[ValueInfoES] = list(value_infos_dict.values())
        logger.info(f"召回字段值完成: {len(recall_values)} 个")
        return {"recall_values": recall_values}
    except Exception as e:
        logger.error(f"召回字段值失败：{str(e)}")
        raise
