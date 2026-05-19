"""RAG API router: news indexing, retrieval, and similar news."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from config.db_database import get_db
from rag.service import (
    index_news,
    rebuild_index,
    rag_query,
    find_similar_news,
)
from rag.vector_store import vector_store

router = APIRouter(prefix="/api/rag", tags=["RAG"])


# ---- Request/Response Models ----

class IndexNewsResponse(BaseModel):
    indexed: int
    total_quality: int
    message: str


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="用户问题")
    top_k: int = Field(5, ge=1, le=20, description="检索数量")
    category: Optional[str] = Field(None, description="按分类过滤")


class RAGSource(BaseModel):
    news_id: int
    title: Optional[str]
    source: Optional[str]
    category: Optional[str]
    publish_time: Optional[str]
    url: Optional[str]
    score: float


class RAGQueryResponse(BaseModel):
    answer: str
    sources: list[RAGSource]


class SimilarNewsRequest(BaseModel):
    news_id: int = Field(..., description="参考新闻 ID")
    top_k: int = Field(5, ge=1, le=20)


class SimilarNewsResponse(BaseModel):
    query_news: dict
    sources: list[RAGSource]
    message: str = "ok"


class RebuildIndexResponse(BaseModel):
    indexed: int
    total_quality: int
    message: str


# ---- Endpoints ----

@router.post("/index-news", response_model=IndexNewsResponse)
async def api_index_news(db: AsyncSession = Depends(get_db)):
    """索引新闻：将 MySQL 中经过质量过滤的新闻写入 Qdrant。"""
    try:
        result = await index_news(db)
        return IndexNewsResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"索引失败: {str(e)}")


@router.post("/rebuild-index", response_model=RebuildIndexResponse)
async def api_rebuild_index(db: AsyncSession = Depends(get_db)):
    """重建索引：清空 Qdrant 后重新全量索引。"""
    try:
        result = await rebuild_index(db)
        return RebuildIndexResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重建索引失败: {str(e)}")


@router.post("/query", response_model=RAGQueryResponse)
async def api_rag_query(request: RAGQueryRequest):
    """RAG 检索问答：用向量检索 + LLM 生成带来源引用的回答。"""
    try:
        result = await rag_query(
            query=request.query,
            top_k=request.top_k,
            category=request.category,
        )
        return RAGQueryResponse(
            answer=result["answer"],
            sources=[RAGSource(**s) for s in result["sources"]],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG 查询失败: {str(e)}")


@router.post("/similar-news", response_model=SimilarNewsResponse)
async def api_similar_news(request: SimilarNewsRequest, db: AsyncSession = Depends(get_db)):
    """相似新闻：以一篇新闻为参考，检索内容最相似的新闻。"""
    try:
        result = await find_similar_news(
            news_id=request.news_id,
            top_k=request.top_k,
            db=db,
        )
        return SimilarNewsResponse(
            query_news=result.get("query_news", {}),
            sources=[RAGSource(**s) for s in result.get("sources", [])],
            message=result.get("message", "ok"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"相似新闻查询失败: {str(e)}")


@router.get("/stats")
async def api_rag_stats():
    """获取 RAG 索引统计信息。"""
    return {
        "collection_name": vector_store.collection_name,
        "indexed_count": vector_store.count(),
    }
