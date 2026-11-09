from fastapi.params import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.embedding_client_manager import embedding_client_manager
from app.clients.es_client_manager import es_client_manager
from app.clients.mysql_client_manager import dw_mysql_client_manager, meta_mysql_client_manager
from app.clients.qdrant_client_manager import qdrant_client_manager
from app.services.query_service import QueryService
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository

async def get_dw_session():

    # return dw_mysql_client_manager.session_factory()
    async with dw_mysql_client_manager.session_factory() as session:
        yield  session # 返回session，但不会立即结束，而是等待外面使用结束了再回来结束
        # return session  # 立即返回并结束，会立即自动关闭session

async def get_meta_session():

    async with meta_mysql_client_manager.session_factory() as session:
        yield  session # 返回session，但不会立即结束，而是等待外面使用结束了再回来结束

# 产生依赖的搜索业务对象的函数
def get_query_service(
    dw_session:AsyncSession=Depends(get_dw_session),
    meta_session:AsyncSession=Depends(get_meta_session)
):
    return QueryService(
        dw_mysql_repo=DWMysqlRepository(dw_session),
        meta_mysql_repo=MetaMysqlRepository(meta_session),
        value_es_repo=ValueESRepository(es_client_manager.client),
        column_qdrant_repo=ColumnQdrantRepository(qdrant_client_manager.client),
        metric_qdrant_repo=MetricQdrantRepository(qdrant_client_manager.client),
        embedding_client=embedding_client_manager.client
    )