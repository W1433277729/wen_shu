from qdrant_client import AsyncQdrantClient, models

from app.conf.app_config import app_config
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant

"""
用来操作Qdrant库中的字段信息的持久层模块
"""


class ColumnQdrantRepository:
    collection_name = "data-agent_column_collection2"
    def __init__(self, client: AsyncQdrantClient):
        self.client = client

    async def _create_collection(self):
        client = self.client
        collection_name = self.collection_name
        # 创建集合  如果存在先删除 => 适合多次测试运行
        if await client.collection_exists(collection_name=collection_name):
            await client.delete_collection(collection_name=collection_name)
        await client.create_collection(
            collection_name=collection_name,  # 集合名称
            # 向量配置
            vectors_config=models.VectorParams(
                size=app_config.qdrant.embedding_size,  # 向量的维度
                distance=models.Distance.COSINE  # 余弦相似算法
            ),
        )

    # 批量插入字段信息向量
    async def insert_column_vectors(self, ids: list[str], payloads: list[ColumnInfoQdrant], vectors: list[list[float]]):
        # 创建集合
        await self._create_collection()

        # 分批处理
        batch_size = 50
        for i in range(0, len(ids), batch_size):
            batch_ids = ids[i:i+batch_size]
            batch_payloads = payloads[i:i+batch_size]
            batch_vectors = vectors[i:i+batch_size]

            # 批量插入多个向量
            await self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    models.PointStruct(
                        id=batch_ids[i],
                        payload=batch_payloads[i],
                        vector=batch_vectors[i],
                    )
                    for i in range(len(batch_ids))
                ],
            )

    # 搜索
    async def search(self, keyword_vector:list[float])->list[ColumnInfoQdrant]:
        # 查询
        response = await self.client.query_points(
            collection_name=self.collection_name,
            query=keyword_vector,
            score_threshold=0.6,  # 得分的最小值
        )
        # print(response.points)
        # for point in response.points:
        #     print(point.payload)

        return [ColumnInfoQdrant(**point.payload) for point in response.points]