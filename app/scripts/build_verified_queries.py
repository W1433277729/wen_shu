import asyncio
from pathlib import Path
from typing import Any

import yaml

from app.clients.embedding_client_manager import embedding_client_manager
from app.clients.qdrant_client_manager import qdrant_client_manager
from app.core.log import logger
from app.repositories.qdrant.verified_query_repository import VerifiedQueryRepository

_DEFAULT_YAML_PATH = Path(__file__).parents[2] / "conf" / "verified_queries.yaml"


def load_verified_queries(yaml_path: Path = _DEFAULT_YAML_PATH) -> list[dict[str, str]]:
    """从 YAML 文件读取预置黄金问答对列表。"""
    with yaml_path.open("r", encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f) or {}
    items = data.get("verified_queries", [])
    if not isinstance(items, list):
        raise TypeError("verified_queries.yaml 中的 verified_queries 必须为列表")
    return [
        {
            "query": str(item["query"]),
            "sql": str(item["sql"]),
            "description": str(item.get("description", "")),
        }
        for item in items
    ]


async def build_verified_queries(
    repo: VerifiedQueryRepository,
    embedding_client: Any,
    yaml_path: Path = _DEFAULT_YAML_PATH,
    batch_size: int = 32,
) -> int:
    """读取黄金问答对、批量向量化并幂等写入 Qdrant 黄金库。"""
    items = load_verified_queries(yaml_path)
    await repo.ensure_collection()
    if not items:
        return 0

    count = 0
    for start in range(0, len(items), batch_size):
        batch = items[start : start + batch_size]
        queries = [item["query"] for item in batch]
        vectors: list[list[float]] = await embedding_client.aembed_documents(queries)
        for item, vector in zip(batch, vectors):
            await repo.upsert_verified_query(
                query=item["query"],
                sql=item["sql"],
                description=item["description"],
                vector=vector,
            )
            count += 1
    return count


async def start_build(yaml_path: Path = _DEFAULT_YAML_PATH) -> None:
    logger.info("启动黄金问答库构建")
    embedding_client_manager.init_client()
    qdrant_client_manager.init_client()
    try:
        assert qdrant_client_manager.client is not None
        assert embedding_client_manager.client is not None
        repo = VerifiedQueryRepository(qdrant_client_manager.client)
        count = await build_verified_queries(
            repo=repo,
            embedding_client=embedding_client_manager.client,
            yaml_path=yaml_path,
        )
        logger.info(f"黄金问答库构建完成，共写入 {count} 条记录")
    except Exception as exc:
        logger.error(f"黄金问答库构建失败：{exc}")
        raise
    finally:
        await qdrant_client_manager.close()


if __name__ == "__main__":
    asyncio.run(start_build())
