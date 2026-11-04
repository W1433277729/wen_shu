import asyncio
import uuid
from random import random
from typing import Optional

from qdrant_client import AsyncQdrantClient, models

from app.conf.app_config import QdrantConfig, app_config

"""
用于操作qdrant库的客户端管理器模块
"""
class QdrantClientManager:
    def __init__(self, config: QdrantConfig):
        self.config = config
        self.client:Optional[AsyncQdrantClient] = None

    def init_client(self):
        self.client = AsyncQdrantClient(f"http://{self.config.host}:{self.config.port}")

    async def close(self):
        await self.client.close()

qdrant_client_manager = QdrantClientManager(app_config.qdrant)

if __name__ == '__main__':
    async def test():
        qdrant_client_manager.init_client()

        client = qdrant_client_manager.client
        collection_name = "my_collection"

        # 创建集合  不存在才创建 => 适合正式运行
        # if not await client.collection_exists(collection_name=collection_name):
        #     await client.create_collection(
        #         collection_name=collection_name, # 集合名称
        #         # 向量配置
        #         vectors_config=models.VectorParams(
        #             size=1024, # 向量的维度
        #             distance=models.Distance.COSINE # 余弦相似算法
        #         ),
        #     )
        # 创建集合  如果存在先删除 => 适合多次测试运行
        if await client.collection_exists(collection_name=collection_name):
            await client.delete_collection(collection_name=collection_name)
        await client.create_collection(
            collection_name=collection_name,  # 集合名称
            # 向量配置
            vectors_config=models.VectorParams(
                size=1024,  # 向量的维度
                distance=models.Distance.COSINE  # 余弦相似算法
            ),
        )

        # 批量插入多个向量
        await client.upsert(
            collection_name=collection_name,
            points=[
                models.PointStruct(
                    # id=uuid.uuid4(),
                    id=i,
                    payload={
                        "color": "red" if i%2==0 else "blue",
                    },
                    vector=[random() for _ in range(1024)],
                )
                for i in range(10)
            ],
        )

        # 查询
        response = await client.query_points(
            collection_name=collection_name,
            query=[random() for _ in range(1024)],
            limit=5,  # 取前5位
            score_threshold=0.7,  # 得分的最小值
            query_filter=models.Filter(  # 根据payload中的数据进行过滤
                must=[models.FieldCondition(key="color", match=models.MatchValue(value="blue"))]
            ),
        )
        # print(response.points)
        for point in response.points:
            print(point.payload)

        await qdrant_client_manager.close()


    asyncio.run(test())