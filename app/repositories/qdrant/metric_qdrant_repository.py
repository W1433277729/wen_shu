from qdrant_client import AsyncQdrantClient

"""
用来操作Qdrant库中的指标信息的持久层模块
"""


class MetricQdrantRepository:
    def __init__(self, client: AsyncQdrantClient):
        self.client = client

