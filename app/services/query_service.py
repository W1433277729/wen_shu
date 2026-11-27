
"""
实现搜索业务的模块
"""
import json
from contextlib import AbstractAsyncContextManager
from typing import Callable, Optional

from langchain_huggingface import HuggingFaceEndpointEmbeddings
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.context import DataAgentContext
from app.agent.graph import compiled_graph
from app.agent.state import DataAgentState
from app.core.log import logger
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository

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
    ):
        self.dw_session_factory = dw_session_factory
        self.meta_session_factory = meta_session_factory
        self.value_es_repo = value_es_repo
        self.column_qdrant_repo = column_qdrant_repo
        self.metric_qdrant_repo = metric_qdrant_repo
        self.embedding_client = embedding_client

    # 搜索
    async def search(
        self,
        query: str,
        thread_id: Optional[str] = None,
        user_role: str = "admin",
        allowed_regions: Optional[list[str]] = None,
    ):
        """在 SSE 流式生成器的完整生命周期内托管数据库 Session。"""
        _ = (thread_id, user_role, allowed_regions)
        try:
            async with (
                self.dw_session_factory() as dw_session,
                self.meta_session_factory() as meta_session,
            ):
                # 创建state对象
                state = DataAgentState(query=query, fail_count=0)
                # 创建上下文对象（Wave 1 保持兼容当前 DataAgentContext 签名）
                context = DataAgentContext(
                    dw_mysql_repo=DWMysqlRepository(dw_session),
                    meta_mysql_repo=MetaMysqlRepository(meta_session),
                    value_es_repo=self.value_es_repo,
                    column_qdrant_repo=self.column_qdrant_repo,
                    metric_qdrant_repo=self.metric_qdrant_repo,
                    embedding_client=self.embedding_client,
                )
                # 异步流式执行
                async for chunk in compiled_graph.astream(
                    state,
                    context=context,
                    stream_mode="custom",
                ):
                    yield f'data: {json.dumps(chunk, ensure_ascii=False, default=str)} \n\n'
        except Exception as e:
            logger.error(f"搜索失败：{str(e)}")
            yield f'data: {json.dumps({"error": f"搜索失败：{str(e)}"}, ensure_ascii=False, default=str)} \n\n'