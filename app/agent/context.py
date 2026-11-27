from typing import TypedDict

from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.agent.schemas import FeatureFlags
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository
from app.repositories.qdrant.verified_query_repository import VerifiedQueryRepository


# 用来保存一些依赖的模块对象的类型
class DataAgentContext(TypedDict, total=False):
    dw_mysql_repo: DWMysqlRepository
    meta_mysql_repo: MetaMysqlRepository
    value_es_repo: ValueESRepository
    column_qdrant_repo: ColumnQdrantRepository
    metric_qdrant_repo: MetricQdrantRepository
    verified_query_repo: VerifiedQueryRepository
    embedding_client: HuggingFaceEndpointEmbeddings
    feature_flags: FeatureFlags
