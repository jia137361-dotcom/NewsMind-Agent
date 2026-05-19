"""RAG service — news filtering, indexing, retrieval, and LLM answer generation."""
import os
import re
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from ai_core.config import DEEPSEEK_CHAT_MODEL
from ai_core.llm import get_openai_client
from ai_core.embeddings import embed_texts
from ai_core.prompts import RAG_ANSWER_PROMPT
from rag.vector_store import vector_store
from models.news import News, Category

logger = logging.getLogger(__name__)


# ---- Filtering ----

def _normalize_title(title: str) -> str:
    if not title:
        return ""
    return re.sub(r"\s+", "", title).strip().lower()


async def get_quality_news(db: AsyncSession) -> list[dict]:
    """从 MySQL 获取经过质量过滤的新闻列表。"""
    stmt = (
        select(News.id, News.title, News.content, News.author,
               News.category_id, News.publish_time, News.image, Category.name)
        .join(Category, Category.id == News.category_id)
        .where(func.length(News.content) >= 100)
        .order_by(News.id)
    )
    result = await db.execute(stmt)
    rows = result.all()

    seen: dict[str, dict] = {}
    for row in rows:
        nid, title, content, author, cat_id, pub_time, image, cat_name = row
        norm = _normalize_title(title or "")
        if norm in seen:
            if len(content or "") > len(seen[norm].get("content", "")):
                seen[norm] = {"id": nid, "title": title, "content": content,
                              "author": author, "category": cat_name,
                              "publish_time": pub_time.isoformat() if pub_time else None,
                              "image": image}
        else:
            seen[norm] = {"id": nid, "title": title, "content": content,
                          "author": author, "category": cat_name,
                          "publish_time": pub_time.isoformat() if pub_time else None,
                          "image": image}
    return list(seen.values())


# ---- Indexing ----

async def index_news(db: AsyncSession) -> dict:
    """增量索引：MySQL → embedding → Qdrant。"""
    news_list = await get_quality_news(db)
    if not news_list:
        return {"indexed": 0, "total_quality": 0, "message": "没有符合条件的新闻"}

    batch_size = 20
    total_indexed = 0
    for i in range(0, len(news_list), batch_size):
        batch = news_list[i:i + batch_size]
        texts = [f"{n['title']}\n{n['content']}" for n in batch]
        vectors = embed_texts(texts)
        points = [{"id": n["id"], "vector": v, "payload": {
            "news_id": n["id"], "title": n["title"], "content": n["content"],
            "category": n.get("category"), "source": n.get("author"),
            "publish_time": n.get("publish_time"), "url": n.get("image"),
        }} for n, v in zip(batch, vectors)]
        vector_store.upsert(points)
        total_indexed += len(points)

    return {"indexed": total_indexed, "total_quality": len(news_list),
            "message": f"成功索引 {total_indexed} 条新闻"}


async def rebuild_index(db: AsyncSession) -> dict:
    vector_store.delete_collection()
    vector_store._ensure_collection()
    return await index_news(db)


# ---- RAG Query ----

async def rag_query(query: str, top_k: int = 5, category: str | None = None) -> dict:
    """RAG 检索问答。"""
    query_vector = embed_texts([query])[0]
    results = vector_store.search(query_vector=query_vector, top_k=top_k, category=category)

    if not results:
        return {"answer": "未找到相关新闻，请尝试更换关键词或扩大搜索范围。", "sources": []}

    context = "\n\n---\n\n".join([
        f"[来源 {i+1}]\n标题: {r['payload'].get('title', '')}\n"
        f"来源: {r['payload'].get('source', '')}\n时间: {r['payload'].get('publish_time', '')}\n"
        f"内容: {r['payload'].get('content', '')}"
        for i, r in enumerate(results)
    ])
    prompt = RAG_ANSWER_PROMPT.format(context=context, query=query)

    client = get_openai_client()
    response = client.chat.completions.create(
        model=DEEPSEEK_CHAT_MODEL,
        messages=[
            {"role": "system", "content": "你是一个专业的新闻分析助手。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.5,
    )
    answer = response.choices[0].message.content or ""

    sources = [{
        "news_id": r["payload"].get("news_id"), "title": r["payload"].get("title"),
        "source": r["payload"].get("source"), "category": r["payload"].get("category"),
        "publish_time": r["payload"].get("publish_time"), "url": r["payload"].get("url"),
        "score": round(r["score"], 4),
    } for r in results]

    return {"answer": answer or "AI 调用失败", "sources": sources}


async def find_similar_news(news_id: int, top_k: int = 5, db: AsyncSession | None = None) -> dict:
    """查找相似新闻。"""
    if db is None:
        return {"answer": "", "sources": [], "message": "数据库不可用"}

    stmt = (select(News.id, News.title, News.content, News.author, News.publish_time, Category.name)
            .join(Category, Category.id == News.category_id).where(News.id == news_id))
    result = await db.execute(stmt)
    row = result.one_or_none()
    if not row:
        return {"answer": "", "sources": [], "message": f"未找到 news_id={news_id}"}

    nid, title, content, author, pub_time, cat_name = row
    query_vector = embed_texts([f"{title}\n{content}"])[0]
    results = vector_store.search(query_vector=query_vector, top_k=top_k + 1)

    sources = [{
        "news_id": r["payload"].get("news_id"), "title": r["payload"].get("title"),
        "source": r["payload"].get("source"), "category": r["payload"].get("category"),
        "publish_time": r["payload"].get("publish_time"), "url": r["payload"].get("url"),
        "score": round(r["score"], 4),
    } for r in results if r["id"] != news_id][:top_k]

    return {"query_news": {"news_id": nid, "title": title, "category": cat_name}, "sources": sources}
