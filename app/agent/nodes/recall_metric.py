import asyncio

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant


async def recall_metric(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """消费 keywords_bundle 并发检索指标元数据（零 LLM 调用）。"""
    runtime.stream_writer({"type": "stage", "stage": "召回指标"})

    try:
        query = state["query"]
        bundle = state.get("keywords_bundle") or {}
        keywords = list(
            dict.fromkeys(
                bundle.get("metric_keywords")
                or state.get("keywords")
                or [query]
            )
        )
        embedding_client = runtime.context["embedding_client"]
        metric_qdrant_repo = runtime.context["metric_qdrant_repo"]

        keyword_vectors: list[list[float]] = await embedding_client.aembed_documents(
            keywords
        )
        results = await asyncio.gather(
            *(metric_qdrant_repo.search(vec) for vec in keyword_vectors)
        )

        metric_infos_dict: dict[str, MetricInfoQdrant] = {}
        for metric_infos in results:
            for metric_info in metric_infos:
                metric_infos_dict[metric_info["id"]] = metric_info

        recall_metrics: list[MetricInfoQdrant] = list(metric_infos_dict.values())
        logger.info(f"召回指标完成: {len(recall_metrics)} 个")
        return {"recall_metrics": recall_metrics}
    except Exception as e:
        logger.error(f"召回指标失败：{str(e)}")
        raise
