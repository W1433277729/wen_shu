from elasticsearch import AsyncElasticsearch

from app.conf.app_config import app_config
from app.models.es.value_info_es import ValueInfoES

"""
用来操作ES库中的字段值信息的持久层模块
"""


class ValueESRepository:
    index_name = app_config.es.index_name
    mappings = {
        "dynamic": False,
        "properties": {
            "id": {"type": "keyword", "index": False},
            "value": {"type": "text", "analyzer": "ik_max_word"},
            "type": {"type": "keyword", "index": False},
            "column_id": {"type": "keyword", "index": False},
            "column_name": {"type": "keyword", "index": False},
            "table_id": {"type": "keyword", "index": False},
            "table_name": {"type": "keyword", "index": False},
        }
    }
    def __init__(self, client: AsyncElasticsearch):
        self.client = client

    # 创建索引库
    async def _create_index(self):
        client = self.client
        index_name = self.index_name
        # 创建索引库  如果存在先删除 =》 测试运行
        if await client.indices.exists(index=index_name):
            await client.indices.delete(index=index_name)
        await client.indices.create(
            index=index_name,
            mappings=self.mappings,
        )

    # 向ES批量插入多个字段值信息列表
    async def insert_value_infos(self, value_infos: list[ValueInfoES]):
        # 创建索引
        await self._create_index()

        # 分批次处理
        batch_size = 50
        for i in range(0, len(value_infos), batch_size):
            batch_value_infos = value_infos[i:i+batch_size]

            # 根据value_infos收集operations
            operations = []
            for value_info in batch_value_infos:
                operations.append({
                        "index": {
                            "_index": self.index_name
                        }
                    })
                operations.append(value_info)

            # 批量插入多个文档
            await self.client.bulk(
                operations=operations,
            )

    # 搜索
    async def search(self, keyword:str)->list[ValueInfoES]:
        # 查询
        result = await self.client.search(
            index=self.index_name,
            query={
                "match": {  # 分词匹配
                    "value": keyword
                }
            },
        )
        # print(result)
        # print(result["hits"]["hits"][0]["_source"])

        return [ValueInfoES(**item["_source"]) for item in result["hits"]["hits"]]
