import asyncio

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant


async def recall_column(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """消费 keywords_bundle 并发检索字段元数据（零 LLM 调用）。"""
    runtime.stream_writer({"type": "stage", "stage": "召回字段"})

    try:
        query = state["query"]
        bundle = state.get("keywords_bundle") or {}
        keywords = list(
            dict.fromkeys(
                bundle.get("column_keywords")
                or state.get("keywords")
                or [query]
            )
        )
        embedding_client = runtime.context["embedding_client"]
        column_qdrant_repo = runtime.context["column_qdrant_repo"]

        keyword_vectors: list[list[float]] = await embedding_client.aembed_documents(
            keywords
        )
        results = await asyncio.gather(
            *(column_qdrant_repo.search(vec) for vec in keyword_vectors)
        )

        column_infos_dict: dict[str, ColumnInfoQdrant] = {}
        for column_infos in results:
            for column_info in column_infos:
                column_infos_dict[column_info["id"]] = column_info

        recall_columns: list[ColumnInfoQdrant] = list(column_infos_dict.values())
        logger.info(f"召回字段完成: {len(recall_columns)} 个")
        return {"recall_columns": recall_columns}
    except Exception as e:
        logger.error(f"召回字段失败：{str(e)}")
        raise
