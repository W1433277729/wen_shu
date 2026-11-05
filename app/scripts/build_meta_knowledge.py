import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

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
from app.services.meta_knowledge_service import MetaKnowledgeService


"""
1.初始化客户端，创建会话，创建持久层对象
2.创建构建的业务对象，
3.调用业务对象构建方法
4.如果成功了，提交事务; 如果失败了，回滚事务
5.无论成功失败，都关闭客户端
"""

# 启动元知识库的构建
async def start_build():
    logger.info("启动元知识库的构建")
    # 初始化客户端
    embedding_client_manager.init_client()
    dw_mysql_client_manager.init_client()
    meta_mysql_client_manager.init_client()
    es_client_manager.init_client()
    qdrant_client_manager.init_client()

    # 创建session
    assert dw_mysql_client_manager.session_factory
    async with (
        dw_mysql_client_manager.session_factory() as dw_session,
        meta_mysql_client_manager.session_factory() as meta_session
    ):
        meta_session: AsyncSession
        try:
            # 创建业务层对象
            service = MetaKnowledgeService(
                dw_mysql_repo=DWMysqlRepository(dw_session),
                meta_mysql_repo=MetaMysqlRepository(meta_session),
                value_es_repo=ValueESRepository(es_client_manager.client),
                column_qdrant_repo=ColumnQdrantRepository(qdrant_client_manager.client),
                metric_qdrant_repo=MetricQdrantRepository(qdrant_client_manager.client),
                embedding_client=embedding_client_manager.client
            )

            # 调用业务方法
            await service.build()
            # 成功了，提交事务
            # await dw_session.commit()  # 可以不用， why?  只有查询，不需要事务
            await meta_session.commit()
            logger.info("构建元知识库完成")
        except Exception as e:
            logger.error(f"构建元知识库失败：{str(e)}")
            # 失败了，回滚事务
            await meta_session.rollback()
            raise # 抛出错误 => 在控制台看到完整的错误信息
        finally:
            # 关闭客户端
            await dw_mysql_client_manager.close()
            await meta_mysql_client_manager.close()
            await es_client_manager.close()
            await qdrant_client_manager.close()

if __name__ == '__main__':
    asyncio.run(start_build())