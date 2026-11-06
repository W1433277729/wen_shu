import uuid

from aiohttp import payload
from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.conf.meta_config import meta_config, TableConfig, MetricConfig
from app.core.log import logger
from app.models.es.value_info_es import ValueInfoES
from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.mysql.column_metric_mysql import ColumnMetricMySQL
from app.models.mysql.metric_info_mysql import MetricInfoMySQL
from app.models.mysql.table_info_mysql import TableInfoMySQL
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant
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
        # 遍历column_infos收集ids/payloads/texts(name/description/alia)
        temp_list:list[dict] = []  # id/payload/text
        for column_info in column_infos:
            payload = ColumnInfoQdrant(
                id=column_info.id,
                name=column_info.name,
                type=column_info.type,
                role=column_info.role,
                examples=column_info.examples,
                description=column_info.description,
                alias=column_info.alias,
                table_id=column_info.table_id
            )

            # name
            temp_list.append({
                "id": uuid.uuid4(),
                "text": column_info.name,
                "payload": payload
            })
            # description
            temp_list.append({
                "id": uuid.uuid4(),
                "text": column_info.description,
                "payload": payload
            })

            # alias
            for alia in column_info.alias:
                temp_list.append({
                    "id": uuid.uuid4(),
                    "text": alia,
                    "payload": payload
                })
        ids: list[str] = [item["id"] for item in temp_list]
        texts: list[str] = [item["text"] for item in temp_list]
        payloads: list[ColumnInfoQdrant] = [item["payload"] for item in temp_list]

        # 批量将texts生成向量
        batch_size = 16
        vectors: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i+batch_size]
            batch_vectors: list[list[float]] = await self.embedding_client.aembed_documents(batch_texts)
            vectors.extend(batch_vectors)

        # 保存到qdrant库
        await self.column_qdrant_repo.insert_column_vectors(ids, payloads, vectors)

    # 将字段值信息列表保存es库建立全文索引
    async def _save_value_infos_to_es(self, column_infos:list[ColumnInfoMySQL], tables:list[TableConfig]):

        # 收集tables中所有字段的sync值   dict[字段id, sync]
        column_syncs_dict: dict[str,bool] = {}
        for table in tables:
            for column in table.columns:
                column_syncs_dict[f"{table.name}.{column.name}"] = column.sync

        # 遍历column_infos来收集字段值信息列表
        value_infos: list[ValueInfoES] = []
        for column_info in column_infos:
            if column_syncs_dict[column_info.id]:
                # 查询得到当前字段的所有值
                values:list = await self.dw_mysql_repo.get_column_values(column_info.table_id, column_info.name, 0)
                for value in values:
                    value_infos.append(ValueInfoES(
                        id=f"{column_info.id}.{value}",
                        value=value,
                        type=column_info.type,
                        column_id=column_info.id,
                        column_name=column_info.name,
                        table_id=column_info.table_id,
                        table_name=column_info.table_id
                    ))

        # 保存到es库
        await self.value_es_repo.insert_value_infos(value_infos)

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
        # 遍历metric_infos收集ids/payloads/texts(name/description/alia)
        temp_list: list[dict] = []  # id/payload/text
        for metric_info in metric_infos:
            payload = MetricInfoQdrant(
                id=metric_info.id,
                name=metric_info.name,
                description=metric_info.description,
                alias=metric_info.alias,
                relevant_columns=metric_info.relevant_columns
            )

            # name
            temp_list.append({
                "id": uuid.uuid4(),
                "text": metric_info.name,
                "payload": payload
            })
            # description
            temp_list.append({
                "id": uuid.uuid4(),
                "text": metric_info.description,
                "payload": payload
            })

            # alias
            for alia in metric_info.alias:
                temp_list.append({
                    "id": uuid.uuid4(),
                    "text": alia,
                    "payload": payload
                })
        ids: list[str] = [item["id"] for item in temp_list]
        texts: list[str] = [item["text"] for item in temp_list]
        payloads: list[MetricInfoQdrant] = [item["payload"] for item in temp_list]

        # 批量将texts生成向量
        batch_size = 16
        vectors: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            batch_vectors: list[list[float]] = await self.embedding_client.aembed_documents(batch_texts)
            vectors.extend(batch_vectors)

        # 保存到qdrant库
        await self.metric_qdrant_repo.insert_metric_vectors(ids, payloads, vectors)