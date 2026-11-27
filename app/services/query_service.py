
"""
实现搜索、断点澄清恢复与黄金库反馈闭环的业务模块
"""
import inspect
import json
import uuid
from contextlib import AbstractAsyncContextManager
from typing import Any, Callable, Optional

from langchain_huggingface import HuggingFaceEndpointEmbeddings
from langgraph.types import Command
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.context import DataAgentContext
from app.agent.graph import compiled_graph
from app.agent.schemas import FeatureFlags, UserContext
from app.agent.state import DataAgentState
from app.core.log import logger
from app.core.sql_guard import SQLGuard
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository
from app.repositories.qdrant.verified_query_repository import VerifiedQueryRepository

SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


class QueryService:
    def __init__(
        self,
        dw_session_factory: SessionFactory,
        meta_session_factory: SessionFactory,
        value_es_repo: ValueESRepository,
        column_qdrant_repo: ColumnQdrantRepository,
        metric_qdrant_repo: MetricQdrantRepository,
        embedding_client: HuggingFaceEndpointEmbeddings,
        verified_query_repo: Optional[VerifiedQueryRepository] = None,
        feature_flags: Optional[FeatureFlags] = None,
    ):
        self.dw_session_factory = dw_session_factory
        self.meta_session_factory = meta_session_factory
        self.value_es_repo = value_es_repo
        self.column_qdrant_repo = column_qdrant_repo
        self.metric_qdrant_repo = metric_qdrant_repo
        self.embedding_client = embedding_client
        self.verified_query_repo = verified_query_repo
        self.feature_flags = feature_flags or FeatureFlags()

    def _build_context(
        self, dw_session: AsyncSession, meta_session: AsyncSession
    ) -> DataAgentContext:
        ctx = DataAgentContext(
            dw_mysql_repo=DWMysqlRepository(dw_session),
            meta_mysql_repo=MetaMysqlRepository(meta_session),
            value_es_repo=self.value_es_repo,
            column_qdrant_repo=self.column_qdrant_repo,
            metric_qdrant_repo=self.metric_qdrant_repo,
            embedding_client=self.embedding_client,
            feature_flags=self.feature_flags,
        )
        if self.verified_query_repo is not None:
            ctx["verified_query_repo"] = self.verified_query_repo
        return ctx

    @staticmethod
    def _build_initial_state(
        query: str,
        thread_id: str,
        user_role: str,
        allowed_regions: Optional[list[str]],
    ) -> DataAgentState:
        user_ctx = UserContext(
            role=user_role,  # type: ignore[arg-type]
            allowed_regions=list(allowed_regions or []),
        )
        return DataAgentState(
            query=query,
            thread_id=thread_id,
            user_context=user_ctx.model_dump(),
            route="free_sql",
            fail_count=0,
            llm_call_count=0,
            table_infos=[],
            metric_infos=[],
            verified_examples=[],
            is_ambiguous=False,
            clarification_options=[],
            result_rows=[],
        )

    @staticmethod
    def _format_sse(payload: Any) -> str:
        return f"data: {json.dumps(payload, ensure_ascii=False, default=str)} \n\n"

    async def _iter_graph_sse(
        self,
        graph_input: Any,
        thread_id: str,
        context: DataAgentContext,
    ):
        astream_fn = compiled_graph.astream
        params = inspect.signature(astream_fn).parameters
        supports_config = "config" in params or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
        )
        if supports_config:
            stream_iter = astream_fn(
                graph_input,
                config={"configurable": {"thread_id": thread_id}},
                context=context,
                stream_mode=["custom", "updates"],
            )
        else:
            stream_iter = astream_fn(
                graph_input,
                context=context,
                stream_mode=["custom", "updates"],
            )

        async for item in stream_iter:
            if isinstance(item, tuple) and len(item) == 2:
                mode, chunk = item
                if mode == "custom":
                    yield self._format_sse(chunk)
                elif (
                    mode == "updates"
                    and isinstance(chunk, dict)
                    and "__interrupt__" in chunk
                ):
                    for intr in chunk["__interrupt__"]:
                        raw_val = getattr(intr, "value", intr)
                        payload = dict(raw_val) if isinstance(raw_val, dict) else {"question": str(raw_val)}
                        payload["type"] = "clarification"
                        payload["thread_id"] = thread_id
                        yield self._format_sse(payload)
            else:
                yield self._format_sse(item)

    async def search(
        self,
        query: str,
        thread_id: Optional[str] = None,
        user_role: str = "admin",
        allowed_regions: Optional[list[str]] = None,
    ):
        """在 SSE 流式生成器的完整生命周期内托管数据库 Session，并捕获 __interrupt__。"""
        resolved_thread_id = thread_id or str(uuid.uuid4())
        try:
            async with (
                self.dw_session_factory() as dw_session,
                self.meta_session_factory() as meta_session,
            ):
                state = self._build_initial_state(
                    query=query,
                    thread_id=resolved_thread_id,
                    user_role=user_role,
                    allowed_regions=allowed_regions,
                )
                context = self._build_context(dw_session, meta_session)
                async for sse_line in self._iter_graph_sse(
                    state, resolved_thread_id, context
                ):
                    yield sse_line
        except Exception as e:
            logger.error(f"搜索失败：{str(e)}")
            yield self._format_sse(
                {
                    "type": "error",
                    "error_type": "internal",
                    "message": f"搜索失败：{str(e)}",
                    "error": f"搜索失败：{str(e)}",
                }
            )

    async def validate_resume_thread(self, thread_id: str) -> None:
        """在开启 SSE 流前校验 thread_id 存在且处于待澄清中断态。"""
        if not thread_id or not thread_id.strip():
            raise LookupError("thread_id 不能为空")
        snapshot = await compiled_graph.aget_state(
            {"configurable": {"thread_id": thread_id}}
        )
        if snapshot is None or not getattr(snapshot, "interrupts", None):
            raise LookupError(f"无效或无待澄清中断的 thread_id: {thread_id}")

    async def resume(self, thread_id: str, user_choice: str):
        """在独立异步生成器内重建数据库 Session 与 Context 并恢复中断图执行。"""
        try:
            async with (
                self.dw_session_factory() as dw_session,
                self.meta_session_factory() as meta_session,
            ):
                context = self._build_context(dw_session, meta_session)
                async for sse_line in self._iter_graph_sse(
                    Command(resume=user_choice), thread_id, context
                ):
                    yield sse_line
        except Exception as e:
            logger.error(f"恢复执行失败：{str(e)}")
            yield self._format_sse(
                {
                    "type": "error",
                    "error_type": "internal",
                    "message": f"恢复执行失败：{str(e)}",
                    "error": f"恢复执行失败：{str(e)}",
                }
            )

    async def submit_feedback(
        self,
        query: str,
        sql: str,
        is_positive: bool = True,
        corrected_sql: Optional[str] = None,
        description: str = "",
    ) -> dict[str, Any]:
        """校验反馈 SQL 的安全性与可执行性（纯净 SQL，不含 Hint），通过后写入黄金库。"""
        if not is_positive and not (corrected_sql and corrected_sql.strip()):
            return {"status": "ignored", "message": "负向反馈未提供修正 SQL，已跳过入库"}

        if self.verified_query_repo is None:
            raise RuntimeError("verified_query_repo 尚未初始化")

        target_sql = (
            corrected_sql.strip()
            if (corrected_sql and corrected_sql.strip())
            else sql.strip()
        )
        safe_sql, _ = SQLGuard.sanitize_and_validate(
            target_sql,
            UserContext(role="admin"),
            enable_rls=False,
            inject_hint=False,
        )

        async with self.dw_session_factory() as dw_session:
            dw_repo = DWMysqlRepository(dw_session)
            await dw_repo.validate_sql(safe_sql)

        vector = await self.embedding_client.aembed_query(query)
        point_id = await self.verified_query_repo.upsert_verified_query(
            query=query,
            sql=safe_sql,
            description=description or query,
            vector=vector,
        )
        return {"status": "saved", "point_id": point_id, "sql": safe_sql}
