import asyncio
from typing import Optional

from elasticsearch import AsyncElasticsearch

from app.conf.app_config import ESConfig, app_config

"""
用于操作ES库的客户端管理器模块
"""
class ESClientManager:
    def __init__(self, config: ESConfig):
        self.config = config
        self.client:Optional[AsyncElasticsearch] = None

    def init_client(self):
        self.client = AsyncElasticsearch(
            hosts=[f"http://{self.config.host}:{self.config.port}"]
        )

    async def close(self):
        await self.client.close()

es_client_manager = ESClientManager(app_config.es)

if __name__ == '__main__':
    async def test():
        es_client_manager.init_client()

        client = es_client_manager.client
        inde_name = "books_index"

        # 创建索引库  如果存在先删除 =》 测试运行
        if await client.indices.exists(index=inde_name):
            await client.indices.delete(index=inde_name)
        await client.indices.create(
            index=inde_name,
            mappings={ # 静态映射
                "dynamic": False,
                "properties": {
                    "name": {
                        "type": "text"
                    },
                    "author": {
                        "type": "text"
                    },
                    "release_date": {
                        "type": "date",
                        "format": "yyyy-MM-dd"
                    },
                    "page_count": {
                        "type": "integer"
                    }
                }
            },
        )

        # 批量插入多个文档
        await client.bulk(
            operations=[
                {
                    "index": {
                        "_index": inde_name
                    }
                },
                {
                    "name": "Revelation Space",
                    "author": "Alastair Reynolds",
                    "release_date": "2000-03-15",
                    "page_count": 585
                },
                {
                    "index": {
                        "_index": inde_name
                    }
                },
                {
                    "name": "1984",
                    "author": "George Orwell",
                    "release_date": "1985-06-01",
                    "page_count": 328
                },
                {
                    "index": {
                        "_index": inde_name
                    }
                },
                {
                    "name": "Fahrenheit 451",
                    "author": "Ray Bradbury",
                    "release_date": "1953-10-15",
                    "page_count": 227
                },
                {
                    "index": {
                        "_index": inde_name
                    }
                },
                {
                    "name": "Brave New World",
                    "author": "Aldous Huxley",
                    "release_date": "1932-06-01",
                    "page_count": 268
                },
                {
                    "index": {
                        "_index": inde_name
                    }
                },
                {
                    "name": "The Handmaids Tale",
                    "author": "Margaret Atwood",
                    "release_date": "1985-06-01",
                    "page_count": 311
                }
            ],
        )

        # ES在执行插入操作后，默认并不会立即保存到库中，而是过1秒才保存
        # 问题：如果立即查询，看不到
        # 解决办法：让其立即保存 => 刷新 一下
        await client.indices.refresh(index=inde_name)


        # 查询
        result = await client.search(
            index=inde_name,
            query={
                "match": {  # 分词匹配
                    "name": "brave"
                }
            },
        )
        print(result)
        print(result["hits"]["hits"][0]["_source"])


        await es_client_manager.close()


    asyncio.run(test())