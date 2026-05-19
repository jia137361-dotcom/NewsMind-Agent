"""Qdrant vector store — collection management, upsert, search."""
import os
import logging
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from ai_core.config import EMBEDDING_DIM

logger = logging.getLogger(__name__)

COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "news_chunks")


class VectorStore:
    def __init__(self, url: str | None = None, collection_name: str | None = None):
        self.collection_name = collection_name or COLLECTION_NAME
        qdrant_url = url or os.getenv("QDRANT_URL", None)
        self.client = QdrantClient(
            url=qdrant_url) if qdrant_url else QdrantClient(location=":memory:")
        if not qdrant_url:
            logger.info("Qdrant using in-memory mode")
        self._ensure_collection()

    def _ensure_collection(self):
        existing = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in existing:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
            )

    def upsert(self, points: list[dict]) -> bool:
        if not points:
            return False
        self.client.upsert(
            collection_name=self.collection_name,
            points=[PointStruct(id=p["id"], vector=p["vector"], payload=p["payload"]) for p in points],
        )
        return True

    def search(self, query_vector: list[float], top_k: int = 5, category: str | None = None) -> list[dict]:
        query_filter = None
        if category:
            query_filter = Filter(must=[FieldCondition(key="category", match=MatchValue(value=category))])
        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=top_k,
            query_filter=query_filter,
        )
        return [{"id": r.id, "score": r.score, "payload": r.payload} for r in results.points]

    def delete_collection(self):
        existing = [c.name for c in self.client.get_collections().collections]
        if self.collection_name in existing:
            self.client.delete_collection(collection_name=self.collection_name)

    def count(self) -> int:
        return self.client.get_collection(collection_name=self.collection_name).points_count


# 全局单例
vector_store = VectorStore()
