import asyncio
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.constants import END, START
from langgraph.graph import StateGraph
from langgraph.runtime import get_runtime
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.context import DataAgentContext
from app.agent.nodes.add_extra_context import add_extra_context
from app.agent.nodes.clarify_intent import clarify_intent
from app.agent.nodes.correct_sql import correct_sql
from app.agent.nodes.execute_sql import execute_sql
from app.agent.nodes.extract_intent import extract_intent
from app.agent.nodes.filter_schema import filter_schema
from app.agent.nodes.generate_dsl import generate_dsl
from app.agent.nodes.generate_sql import generate_sql
from app.agent.nodes.merge_retrieved_info import merge_retrieved_info
from app.agent.nodes.recall_column import recall_column
from app.agent.nodes.recall_metric import recall_metric
from app.agent.nodes.recall_value import recall_value
from app.agent.nodes.route_verified_query import route_verified_query
from app.agent.nodes.summarize_result import summarize_result
from app.agent.nodes.validate_sql import validate_sql
from app.agent.schemas import FeatureFlags
from app.agent.state import DataAgentState

from app.clients.embedding_client_manager import embedding_client_manager
from app.clients.es_client_manager import es_client_manager
from app.clients.mysql_client_manager import dw_mysql_client_manager, meta_mysql_client_manager
from app.clients.qdrant_client_manager import qdrant_client_manager
from app.core.log import logger
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository
from app.repositories.qdrant.verified_query_repository import VerifiedQueryRepository


def _route_after_verified(state: DataAgentState) -> str:
    if state.get("route") == "verified" and state.get("sql"):
        return "validate_sql"
    return "extract_intent"


def _route_after_filter_schema(state: DataAgentState) -> str:
    try:
        runtime = get_runtime(DataAgentContext)
        ctx = runtime.context or {}
    except Exception:
        ctx = {}
    raw_flags = ctx.get("feature_flags")
    feature_flags = (
        raw_flags
        if isinstance(raw_flags, FeatureFlags)
        else FeatureFlags(**(raw_flags or {}))
    )
    if (
        feature_flags.enable_clarification
        and state.get("is_ambiguous")
        and not state.get("clarification_answer")
    ):
        return "clarify_intent"
    return "add_extra_context"


def _route_after_generate_dsl(state: DataAgentState) -> str:
    if state.get("route") == "nl2dsl" and state.get("sql"):
        return "validate_sql"
    return "generate_sql"


def _route_after_validate_sql(state: DataAgentState) -> str:
    if state.get("error") is None:
        return "execute_sql"
    if state.get("error_type") in ("security", "permission"):
        return END
    if state.get("route") == "verified" and not state.get("table_infos"):
        return "extract_intent"
    if state.get("fail_count", 0) < 3:
        return "correct_sql"
    return END


def build_graph(checkpointer: Any = None):
    """构建并编译三级语义路由 Text-to-SQL StateGraph。"""
    state_graph = StateGraph(
        state_schema=DataAgentState,
        context_schema=DataAgentContext,
    )

    # 注册全部节点
    state_graph.add_node("route_verified_query", route_verified_query)
    state_graph.add_node("extract_intent", extract_intent)
    state_graph.add_node("recall_column", recall_column)
    state_graph.add_node("recall_metric", recall_metric)
    state_graph.add_node("recall_value", recall_value)
    state_graph.add_node("merge_retrieved_info", merge_retrieved_info)
    state_graph.add_node("filter_schema", filter_schema)
    state_graph.add_node("clarify_intent", clarify_intent)
    state_graph.add_node("add_extra_context", add_extra_context)
    state_graph.add_node("generate_dsl", generate_dsl)
    state_graph.add_node("generate_sql", generate_sql)
    state_graph.add_node("validate_sql", validate_sql)
    state_graph.add_node("correct_sql", correct_sql)
    state_graph.add_node("execute_sql", execute_sql)
    state_graph.add_node("summarize_result", summarize_result)

    # 主路径与条件边
    state_graph.add_edge(START, "route_verified_query")
    state_graph.add_conditional_edges(
        "route_verified_query",
        _route_after_verified,
        {"validate_sql": "validate_sql", "extract_intent": "extract_intent"},
    )

    state_graph.add_edge("extract_intent", "recall_column")
    state_graph.add_edge("extract_intent", "recall_metric")
    state_graph.add_edge("extract_intent", "recall_value")
    state_graph.add_edge("recall_column", "merge_retrieved_info")
    state_graph.add_edge("recall_metric", "merge_retrieved_info")
    state_graph.add_edge("recall_value", "merge_retrieved_info")
    state_graph.add_edge("merge_retrieved_info", "filter_schema")

    state_graph.add_conditional_edges(
        "filter_schema",
        _route_after_filter_schema,
        {"clarify_intent": "clarify_intent", "add_extra_context": "add_extra_context"},
    )
    state_graph.add_edge("clarify_intent", "add_extra_context")
    state_graph.add_edge("add_extra_context", "generate_dsl")

    state_graph.add_conditional_edges(
        "generate_dsl",
        _route_after_generate_dsl,
        {"validate_sql": "validate_sql", "generate_sql": "generate_sql"},
    )
    state_graph.add_edge("generate_sql", "validate_sql")

    state_graph.add_conditional_edges(
        "validate_sql",
        _route_after_validate_sql,
        {
            "execute_sql": "execute_sql",
            "extract_intent": "extract_intent",
            "correct_sql": "correct_sql",
            END: END,
        },
    )
    state_graph.add_edge("correct_sql", "validate_sql")
    state_graph.add_edge("execute_sql", "summarize_result")
    state_graph.add_edge("summarize_result", END)

    return state_graph.compile(checkpointer=checkpointer)


# 默认使用 MemorySaver（单进程开发与评测；生产多 Worker 可替换为 AsyncSqliteSaver/AsyncPostgresSaver）
compiled_graph = build_graph(checkpointer=MemorySaver())


async def test():
    embedding_client_manager.init_client()
    dw_mysql_client_manager.init_client()
    meta_mysql_client_manager.init_client()
    es_client_manager.init_client()
    qdrant_client_manager.init_client()

    assert dw_mysql_client_manager.session_factory
    async with (
        dw_mysql_client_manager.session_factory() as dw_session,
        meta_mysql_client_manager.session_factory() as meta_session,
    ):
        meta_session: AsyncSession
        try:
            state = DataAgentState(
                query="华北地区销售总额",
                fail_count=0,
                llm_call_count=0,
                table_infos=[],
                metric_infos=[],
                verified_examples=[],
            )
            context = DataAgentContext(
                dw_mysql_repo=DWMysqlRepository(dw_session),
                meta_mysql_repo=MetaMysqlRepository(meta_session),
                value_es_repo=ValueESRepository(es_client_manager.client),
                column_qdrant_repo=ColumnQdrantRepository(qdrant_client_manager.client),
                metric_qdrant_repo=MetricQdrantRepository(qdrant_client_manager.client),
                verified_query_repo=VerifiedQueryRepository(qdrant_client_manager.client),
                embedding_client=embedding_client_manager.client,
                feature_flags=FeatureFlags(),
            )
            async for chunk in compiled_graph.astream(
                state,
                config={"configurable": {"thread_id": "cli-smoke"}},
                context=context,
                stream_mode=["custom", "updates"],
            ):
                print("---", chunk)
        except Exception as e:
            logger.error(f"搜索失败：{str(e)}")
            raise
        finally:
            await dw_mysql_client_manager.close()
            await meta_mysql_client_manager.close()
            await es_client_manager.close()
            await qdrant_client_manager.close()


if __name__ == "__main__":
    asyncio.run(test())

