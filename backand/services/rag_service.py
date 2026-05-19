"""RAG service: news filtering, embedding, indexing, and retrieval."""
import os
import re
import logging
from typing import Optional

from openai import OpenAI
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from dashscope import Generation

from services.qdrant_service import qdrant_service
from models.news import News, Category
from models.base import Base

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "text-embedding-v1"
LLM_MODEL = "qwen-max"
_openai_client: OpenAI | None = None


def _get_openai_client() -> OpenAI:
    """懒加载 DashScope OpenAI-compatible client。"""
    global _openai_client
    if _openai_client is None:
        api_key = os.getenv("DASHSCOPE_API_KEY", "")
        _openai_client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    return _openai_client

# ---- Filtering ----

def _normalize_title(title: str) -> str:
    """去掉空格和标点符号，用于去重比较。"""
    if not title:
        return ""
    return re.sub(r"\s+", "", title).strip().lower()


async def _get_quality_news(db: AsyncSession) -> list[dict]:
    """从 MySQL 获取经过质量过滤的新闻列表。

    过滤规则:
    1. content 不为空且长度 >= 100
    2. 按 normalize 后的 title 去重，重复时保留 content 最长的那条
    """
    # 只查需要的字段
    stmt = (
        select(
            News.id, News.title, News.content, News.author,
            News.category_id, News.publish_time, News.image, Category.name
        )
        .join(Category, Category.id == News.category_id)
        .where(func.length(News.content) >= 100)
        .order_by(News.id)
    )
    result = await db.execute(stmt)
    rows = result.all()

    # 按 normalize title 去重，保留 content 最长的那条
    seen: dict[str, dict] = {}
    for row in rows:
        nid, title, content, author, cat_id, pub_time, image, cat_name = row
        norm = _normalize_title(title or "")
        if norm in seen:
            # 保留 content 更长的
            if len(content or "") > len(seen[norm].get("content", "")):
                seen[norm]["id"] = nid
                seen[norm]["title"] = title
                seen[norm]["content"] = content
                seen[norm]["author"] = author
                seen[norm]["category"] = cat_name
                seen[norm]["publish_time"] = pub_time.isoformat() if pub_time else None
                seen[norm]["image"] = image
        else:
            seen[norm] = {
                "id": nid,
                "title": title,
                "content": content,
                "author": author,
                "category": cat_name,
                "publish_time": pub_time.isoformat() if pub_time else None,
                "image": image,
            }

    return list(seen.values())


# ---- Embedding ----

def _embed_texts(texts: list[str]) -> list[list[float]]:
    """用 DashScope embedding API 生成向量。"""
    if not texts:
        return []
    response = _get_openai_client().embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
    )
    return [d.embedding for d in response.data]


# ---- Indexing ----

async def index_news(db: AsyncSession) -> dict:
    """增量索引：将 MySQL 中未入 Qdrant 的新闻入库。"""
    news_list = await _get_quality_news(db)
    if not news_list:
        return {"indexed": 0, "total": 0, "message": "没有符合条件的新闻"}

    # 检查哪些已入 Qdrant（通过 point_id 存在性）
    # 当前在内存模式下无持久化，全部重新 upsert
    batch_size = 20
    total_indexed = 0

    for i in range(0, len(news_list), batch_size):
        batch = news_list[i:i + batch_size]
        texts = [f"{n['title']}\n{n['content']}" for n in batch]
        vectors = _embed_texts(texts)

        points = []
        for news, vector in zip(batch, vectors):
            points.append({
                "id": news["id"],
                "vector": vector,
                "payload": {
                    "news_id": news["id"],
                    "title": news["title"],
                    "content": news["content"],
                    "category": news.get("category"),
                    "source": news.get("author"),
                    "publish_time": news.get("publish_time"),
                    "url": news.get("image"),
                },
            })

        qdrant_service.upsert_points(points)
        total_indexed += len(points)

    return {
        "indexed": total_indexed,
        "total_quality": len(news_list),
        "message": f"成功索引 {total_indexed} 条新闻",
    }


async def rebuild_index(db: AsyncSession) -> dict:
    """重建索引：清空 Qdrant collection 后全量重新入库。"""
    qdrant_service.delete_collection()
    qdrant_service._ensure_collection()
    return await index_news(db)


# ---- RAG Query ----

def _build_rag_prompt(query: str, contexts: list[dict]) -> str:
    """构造 RAG prompt。"""
    context_text = "\n\n---\n\n".join([
        f"[来源 {i+1}]\n标题: {c['payload'].get('title', '')}\n"
        f"来源: {c['payload'].get('source', '')}\n"
        f"时间: {c['payload'].get('publish_time', '')}\n"
        f"分类: {c['payload'].get('category', '')}\n"
        f"内容: {c['payload'].get('content', '')}"
        for i, c in enumerate(contexts)
    ])

    return f"""你是一个专业的新闻分析助手。请根据以下检索到的新闻内容回答用户的问题。

要求：
- 基于提供的新闻内容回答，不要编造信息。
- 如果检索结果不足以回答问题，请明确说明。
- 回答要简洁有条理。
- 在回答末尾列出引用的新闻来源。

## 检索到的新闻

{context_text}

## 用户问题

{query}

请回答："""


async def rag_query(
    query: str,
    top_k: int = 5,
    category: str | None = None,
) -> dict:
    """RAG 检索问答。

    Returns:
        {"answer": str, "sources": list[dict]}
    """
    # 1. Embed query
    query_vector = _embed_texts([query])[0]

    # 2. Search Qdrant
    results = qdrant_service.search(
        query_vector=query_vector,
        top_k=top_k,
        category=category,
    )

    if not results:
        return {
            "answer": "未找到相关新闻，请尝试更换关键词或扩大搜索范围。",
            "sources": [],
        }

    # 3. Build prompt & call LLM
    prompt = _build_rag_prompt(query, results)
    messages = [
        {"role": "system", "content": "你是一个专业的新闻分析助手，基于检索结果回答问题。"},
        {"role": "user", "content": prompt},
    ]

    response = Generation.call(
        model=LLM_MODEL,
        messages=messages,
        temperature=0.5,
    )

    if response.output:
        if response.output.choices and response.output.choices[0].message.content:
            answer = response.output.choices[0].message.content
        elif hasattr(response.output, "text") and response.output.text:
            answer = response.output.text
        else:
            answer = "AI 调用失败：未获取到有效响应"
    else:
        answer = f"AI 调用失败: {response.code}"

    # 4. Build sources
    sources = [
        {
            "news_id": r["payload"].get("news_id"),
            "title": r["payload"].get("title"),
            "source": r["payload"].get("source"),
            "category": r["payload"].get("category"),
            "publish_time": r["payload"].get("publish_time"),
            "url": r["payload"].get("url"),
            "score": round(r["score"], 4),
        }
        for r in results
    ]

    return {"answer": answer, "sources": sources}


async def find_similar_news(
    news_id: int,
    top_k: int = 5,
    db: AsyncSession | None = None,
) -> dict:
    """找到与指定新闻相似的新闻。

    先从 MySQL 获取该新闻，再用其内容向量检索相似新闻。
    """
    # 获取原新闻
    stmt = (
        select(News.id, News.title, News.content, News.author, News.publish_time, Category.name)
        .join(Category, Category.id == News.category_id)
        .where(News.id == news_id)
    )
    if db is None:
        return {"answer": "", "sources": [], "message": "数据库不可用"}
    result = await db.execute(stmt)
    row = result.one_or_none()

    if not row:
        return {"answer": "", "sources": [], "message": f"未找到 news_id={news_id} 的新闻"}

    nid, title, content, author, pub_time, cat_name = row
    query_text = f"{title}\n{content}"
    query_vector = _embed_texts([query_text])[0]
    results = qdrant_service.search(
        query_vector=query_vector,
        top_k=top_k + 1,  # +1 因为会匹配到自己
    )

    # 过滤掉自己
    sources = [
        {
            "news_id": r["payload"].get("news_id"),
            "title": r["payload"].get("title"),
            "source": r["payload"].get("source"),
            "category": r["payload"].get("category"),
            "publish_time": r["payload"].get("publish_time"),
            "url": r["payload"].get("url"),
            "score": round(r["score"], 4),
        }
        for r in results
        if r["id"] != news_id
    ][:top_k]

    return {
        "query_news": {
            "news_id": nid,
            "title": title,
            "category": cat_name,
        },
        "sources": sources,
    }
