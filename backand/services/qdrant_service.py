"""Qdrant vector database service for news chunk storage and retrieval."""
import os
import logging
from typing import Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

logger = logging.getLogger(__name__)

COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "news_chunks")
VECTOR_SIZE = 1536  # text-embedding-v1 dimension


class QdrantService:
    def __init__(self, url: str | None = None, collection_name: str | None = None):
        self.collection_name = collection_name or COLLECTION_NAME
        qdrant_url = url or os.getenv("QDRANT_URL", None)

        if qdrant_url:
            self.client = QdrantClient(url=qdrant_url)
        else:
            # 开发模式：内存存储
            self.client = QdrantClient(location=":memory:")
            logger.info("Qdrant using in-memory mode")

        self._ensure_collection()

    def _ensure_collection(self):
        """确保 collection 存在，不存在则创建。"""
        existing = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in existing:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=VECTOR_SIZE,
                    distance=Distance.COSINE,
                ),
            )
            logger.info("Created Qdrant collection '%s'", self.collection_name)

    def upsert_points(self, points: list[dict]) -> bool:
        """批量插入或更新向量点。

        Args:
            points: [{"id": int, "vector": list[float], "payload": dict}, ...]
        """
        if not points:
            return False
        qdrant_points = [
            PointStruct(
                id=p["id"],
                vector=p["vector"],
                payload=p["payload"],
            )
            for p in points
        ]
        self.client.upsert(
            collection_name=self.collection_name,
            points=qdrant_points,
        )
        return True

    def search(
        self,
        query_vector: list[float],
        top_k: int = 5,
        category: str | None = None,
    ) -> list[dict]:
        """向量检索，返回 top-k 结果。

        Returns:
            [{"id": int, "score": float, "payload": dict}, ...]
        """
        query_filter = None
        if category:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="category",
                        match=MatchValue(value=category),
                    )
                ]
            )

        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=top_k,
            query_filter=query_filter,
        )

        return [
            {
                "id": r.id,
                "score": r.score,
                "payload": r.payload,
            }
            for r in results.points
        ]

    def delete_collection(self):
        """删除 collection（重建索引用）。"""
        existing = [c.name for c in self.client.get_collections().collections]
        if self.collection_name in existing:
            self.client.delete_collection(collection_name=self.collection_name)

    def count(self) -> int:
        """返回已索引的向量数量。"""
        info = self.client.get_collection(collection_name=self.collection_name)
        return info.points_count


# 全局单例
qdrant_service = QdrantService()
