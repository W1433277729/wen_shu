import re

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.schemas import FeatureFlags
from app.agent.state import DataAgentState
from app.core.log import logger

_RELATIVE_TIME_RE = re.compile(
    r"今天|昨天|本周|上周|本月|上个月|上月|今年|去年|前年|最近|近\d+"
)


async def route_verified_query(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
) -> dict:
    """L1 黄金问答路由：精确命中直出（排除含相对时间词的查询）或提供 Few-Shot 示例。"""
    runtime.stream_writer({"type": "stage", "stage": "黄金库路由"})

    try:
        query = state["query"]
        raw_flags = runtime.context.get("feature_flags")
        feature_flags = (
            raw_flags
            if isinstance(raw_flags, FeatureFlags)
            else FeatureFlags(**(raw_flags or {}))
        )
        verified_repo = runtime.context.get("verified_query_repo")
        embedding_client = runtime.context.get("embedding_client")

        if (
            not feature_flags.enable_verified_cache
            or verified_repo is None
            or embedding_client is None
        ):
            runtime.stream_writer(
                {"type": "stage", "stage": "语义路由", "route": "free_sql"}
            )
            return {"route": "free_sql", "verified_examples": []}

        query_vector = await embedding_client.aembed_query(query)
        search_res = await verified_repo.search(query=query, query_vector=query_vector)
        exact_hit = search_res.get("exact_hit")
        few_shot = list(search_res.get("few_shot") or [])

        if _RELATIVE_TIME_RE.search(query):
            examples = list(few_shot)
            if exact_hit and exact_hit not in examples:
                examples.insert(0, exact_hit)
            logger.info("检测到相对时间词，跳过 L1 精确直出并保留 Few-Shot 示例")
            runtime.stream_writer(
                {"type": "stage", "stage": "语义路由", "route": "free_sql"}
            )
            return {"route": "free_sql", "verified_examples": examples}

        if exact_hit and exact_hit.get("sql"):
            logger.info(f"L1 黄金库精确命中: query={query}")
            runtime.stream_writer(
                {"type": "stage", "stage": "语义路由", "route": "verified"}
            )
            return {
                "route": "verified",
                "sql": exact_hit["sql"],
                "verified_examples": [],
            }

        runtime.stream_writer(
            {"type": "stage", "stage": "语义路由", "route": "free_sql"}
        )
        return {"route": "free_sql", "verified_examples": few_shot}
    except Exception as exc:
        logger.warning(f"黄金库路由异常，平滑降级至完整链路: {exc}")
        runtime.stream_writer(
            {"type": "stage", "stage": "语义路由", "route": "free_sql"}
        )
        return {"route": "free_sql", "verified_examples": []}
