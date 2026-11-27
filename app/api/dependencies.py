from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.schemas import FeatureFlags
from app.clients.embedding_client_manager import embedding_client_manager
from app.clients.es_client_manager import es_client_manager
from app.clients.mysql_client_manager import dw_mysql_client_manager, meta_mysql_client_manager
from app.clients.qdrant_client_manager import qdrant_client_manager
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository
from app.repositories.qdrant.verified_query_repository import VerifiedQueryRepository
from app.services.query_service import QueryService


def get_dw_session_factory() -> async_sessionmaker[AsyncSession]:
    """提供 DW 库异步会话工厂，交由流式生成器自行管理连接生命周期。"""
    if dw_mysql_client_manager.session_factory is None:
        raise RuntimeError("dw_mysql_client_manager.session_factory 尚未初始化")
    return dw_mysql_client_manager.session_factory


def get_meta_session_factory() -> async_sessionmaker[AsyncSession]:
    """提供 Meta 库异步会话工厂，交由流式生成器自行管理连接生命周期。"""
    if meta_mysql_client_manager.session_factory is None:
        raise RuntimeError("meta_mysql_client_manager.session_factory 尚未初始化")
    return meta_mysql_client_manager.session_factory


# 产生依赖的搜索业务对象的函数
def get_query_service(
    dw_session_factory: async_sessionmaker[AsyncSession] = Depends(get_dw_session_factory),
    meta_session_factory: async_sessionmaker[AsyncSession] = Depends(get_meta_session_factory),
) -> QueryService:
    return QueryService(
        dw_session_factory=dw_session_factory,
        meta_session_factory=meta_session_factory,
        value_es_repo=ValueESRepository(es_client_manager.client),
        column_qdrant_repo=ColumnQdrantRepository(qdrant_client_manager.client),
        metric_qdrant_repo=MetricQdrantRepository(qdrant_client_manager.client),
        embedding_client=embedding_client_manager.client,
        verified_query_repo=VerifiedQueryRepository(qdrant_client_manager.client),
        feature_flags=FeatureFlags(),
    )
