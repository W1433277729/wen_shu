from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.conf.meta_config import meta_config, TableConfig, MetricConfig
from app.core.log import logger
from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.mysql.column_metric_mysql import ColumnMetricMySQL
from app.models.mysql.metric_info_mysql import MetricInfoMySQL
from app.models.mysql.table_info_mysql import TableInfoMySQL
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository

"""
构建元数据知识库的业务层模块
"""
class MetaKnowledgeService:
    def __init__(
        self,
        dw_mysql_repo: DWMysqlRepository,
        meta_mysql_repo: MetaMysqlRepository,
        value_es_repo: ValueESRepository,
        column_qdrant_repo: ColumnQdrantRepository,
        metric_qdrant_repo: MetricQdrantRepository,
        embedding_client: HuggingFaceEndpointEmbeddings
    ):
        self.dw_mysql_repo = dw_mysql_repo
        self.meta_mysql_repo = meta_mysql_repo
        self.value_es_repo = value_es_repo
        self.column_qdrant_repo = column_qdrant_repo
        self.metric_qdrant_repo = metric_qdrant_repo
        self.embedding_client = embedding_client


    """
    1.处理表和字段信息数据
    1.1. 将所有表和字段的信息列表保存到meta库
    1.2. 将字段信息列表保存到qdrant库建立向量索引
    1.3. 将字段值信息列表保存es库建立全文索引
    2.处理指标信息数据
    2.1,将指标信息列表保存到meta库
    2.2.将指标信息列表保存到qdrant库建立向量索引
    """
    # 构建的业务方法
    async def build(self):
        # 1.处理表和字段信息数据
        #     1.1. 将所有表和字段的信息列表保存到meta库
        column_infos: list[ColumnInfoMySQL] = await self._save_table_infos_to_meta(meta_config.tables)
        logger.info("将所有表和字段的信息列表保存到meta库完成")

        #     1.2. 将字段信息列表保存到qdrant库建立向量索引
        await self._save_column_infos_to_qdrant(column_infos)
        logger.info("将字段信息列表保存到qdrant库建立向量索引完成")

        #     1.3. 将字段值信息列表保存es库建立全文索引
        await self._save_value_infos_to_es(column_infos, meta_config.tables)
        logger.info("将字段值信息列表保存es库建立全文索引完成")

        #     2.处理指标信息数据
        #     2.1,将指标信息列表保存到meta库
        metric_infos:list[MetricInfoMySQL] = await self.save_metric_infos_to_meta(meta_config.metrics)
        logger.info("将指标信息列表保存到meta库完成")

        #     2.2.将指标信息列表保存到qdrant库建立向量索引
        await self._save_metric_infos_to_qdrant(metric_infos)
        logger.info("将指标信息列表保存到qdrant库建立向量索引完成")

    # 将所有表和字段的信息列表保存到meta库
    async def _save_table_infos_to_meta(self, tables:list[TableConfig])->list[ColumnInfoMySQL]:
        # 遍历tables收集表信息列表和字段信息列表
        table_infos:list[TableInfoMySQL] = []
        column_infos:list[ColumnInfoMySQL] = []
        for table in tables:
            table_infos.append(TableInfoMySQL(
                id=table.name,
                name=table.name,
                role=table.role,
                description=table.description
            ))
            for column in table.columns:
                # 查询dw库得到当前字段的前10个字段值
                examples = await self.dw_mysql_repo.get_column_values(table.name, column.name)
                column_infos.append(ColumnInfoMySQL(
                    id=f"{table.name}.{column.name}",
                    name=column.name,
                    type=column.column_type,
                    role=column.role,
                    examples=examples, # 需要查询dw
                    description=column.description,
                    alias=column.alias,
                    table_id=table.name
                ))

        # 保存到meta库
        self.meta_mysql_repo.save_table_infos(table_infos)
        self.meta_mysql_repo.save_column_infos(column_infos)

        return column_infos

    # 将字段信息列表保存到qdrant库建立向量索引
    async def _save_column_infos_to_qdrant(self, column_infos:list[ColumnInfoMySQL]):
        pass

    # 将字段值信息列表保存es库建立全文索引
    async def _save_value_infos_to_es(self, column_infos:list[ColumnInfoMySQL], tables:list[TableConfig]):
        pass

    # 将指标信息列表保存到meta库 -》向metric_info和column_metric表中插入数据
    async def save_metric_infos_to_meta(self, metrics:list[MetricConfig])->list[MetricInfoMySQL]:
        # 遍历metrics收集指标信息列表与字段指标列表
        metric_infos: list[MetricInfoMySQL] = []
        column_metrics: list[ColumnMetricMySQL] = []
        for metric in metrics:
            metric_infos.append(MetricInfoMySQL(
                id=metric.name,
                name=metric.name,
                description=metric.description,
                relevant_columns=metric.relevant_columns,
                alias=metric.alias
            ))
            for column_id in metric.relevant_columns:
                column_metrics.append(ColumnMetricMySQL(
                    column_id=column_id,
                    metric_id=metric.name
                ))



        # 保存到meta库
        self.meta_mysql_repo.save_metric_infos(metric_infos)
        self.meta_mysql_repo.save_column_metrics(column_metrics)

        return metric_infos

    # 将指标信息列表保存到qdrant库建立向量索引
    async def _save_metric_infos_to_qdrant(self, metric_infos: list[MetricInfoMySQL]):
        pass