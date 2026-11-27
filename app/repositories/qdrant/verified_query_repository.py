import unicodedata
import uuid
from typing import Any

from qdrant_client import AsyncQdrantClient, models

from app.conf.app_config import app_config
from app.models.qdrant.verified_query_qdrant import VerifiedQueryQdrant

"""
用来操作 Qdrant 库中黄金问答对（Verified Queries）的持久层模块
"""


class VerifiedQueryRepository:
    collection_name = "data_agent_verified_queries"

    def __init__(self, client: AsyncQdrantClient) -> None:
        self.client = client

    @staticmethod
    def normalize_query(query: str) -> str:
        """去除空白与中英文标点，并转为小写，用于 L1 精确缓存匹配。"""
        chars: list[str] = []
        for ch in query.strip().lower():
            if ch.isspace() or unicodedata.category(ch).startswith("P"):
                continue
            chars.append(ch)
        return "".join(chars)

    @staticmethod
    def _build_point_id(normalized_query: str, raw_query: str) -> str:
        key = normalized_query or raw_query.strip().lower()
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, key))

    async def ensure_collection(self) -> None:
        """若集合不存在则创建，并确保 normalized_query 字段存在 keyword payload index。"""
        if not await self.client.collection_exists(collection_name=self.collection_name):
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=app_config.qdrant.embedding_size,
                    distance=models.Distance.COSINE,
                ),
            )
        await self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="normalized_query",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )

    async def upsert_verified_query(
        self,
        query: str,
        sql: str,
        description: str,
        vector: list[float],
    ) -> str:
        """幂等写入或更新单条黄金问答对，并返回确定性 Point ID。"""
        norm = self.normalize_query(query)
        point_id = self._build_point_id(norm, query)
        payload: VerifiedQueryQdrant = {
            "id": point_id,
            "query": query,
            "normalized_query": norm,
            "sql": sql,
            "description": description,
        }
        await self.client.upsert(
            collection_name=self.collection_name,
            points=[
                models.PointStruct(
                    id=point_id,
                    payload=dict(payload),
                    vector=vector,
                )
            ],
        )
        return point_id

    async def search(
        self,
        query: str,
        query_vector: list[float],
        top_k: int = 3,
        score_threshold: float = 0.78,
    ) -> dict[str, Any]:
        """两阶段检索：先按归一化文本精确命中，未命中再按向量语义检索 Few-Shot。"""
        norm = self.normalize_query(query)
        records, _ = await self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="normalized_query",
                        match=models.MatchValue(value=norm),
                    )
                ]
            ),
            limit=1,
            with_payload=True,
        )
        if records:
            exact_payload: dict[str, Any] | None = dict(records[0].payload or {})
            return {"exact_hit": exact_payload, "few_shot": []}

        response = await self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            score_threshold=score_threshold,
            limit=top_k,
            with_payload=True,
        )
        few_shot: list[dict[str, Any]] = []
        for point in response.points:
            item = dict(point.payload or {})
            if getattr(point, "score", None) is not None:
                item["score"] = point.score
            few_shot.append(item)

        return {"exact_hit": None, "few_shot": few_shot}
