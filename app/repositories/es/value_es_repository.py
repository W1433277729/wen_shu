from elasticsearch import AsyncElasticsearch

"""
用来操作ES库中的字段值信息的持久层模块
"""


class ValueESRepository:
    def __init__(self, client: AsyncElasticsearch):
        self.client = client

