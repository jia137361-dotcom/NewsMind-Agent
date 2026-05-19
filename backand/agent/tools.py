"""Agent tools — search, retrieve, analyze, recommend."""
import os
import asyncio
import concurrent.futures
from langchain_core.tools import tool

from ai_core.config import DEEPSEEK_CHAT_MODEL
from ai_core.llm import get_openai_client
from rag.service import rag_query, find_similar_news


def _run_async(coro):
    """安全运行异步协程，兼容同步和异步上下文。"""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result(timeout=120)


@tool
def search_news(keyword: str, category: str | None = None, limit: int = 5) -> str:
    """搜索新闻。根据关键词、分类和数量限制搜索新闻标题和摘要。

    Args:
        keyword: 搜索关键词
        category: 新闻分类（可选），如 科技、财经、体育 等
        limit: 返回条数，默认5
    """
    try:
        result = _run_async(rag_query(query=keyword, top_k=limit, category=category))
        sources = result.get("sources", [])
        if not sources:
            return f"未找到与 '{keyword}' 相关的新闻。"
        lines = [f"搜索 '{keyword}' 找到 {len(sources)} 条新闻："]
        for i, s in enumerate(sources):
            lines.append(
                f"{i+1}. [{s.get('category', '')}] {s.get('title', '')} "
                f"(news_id={s.get('news_id', '')}, time={s.get('publish_time', '')})"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"搜索失败: {str(e)}"


@tool
def get_news_detail(news_id: int) -> str:
    """获取新闻详情。根据新闻ID从MySQL获取完整新闻内容。

    Args:
        news_id: 新闻ID
    """
    from config.db_database import AsyncSessionLocal
    from sqlalchemy import select
    from models.news import News, Category

    async def _get():
        async with AsyncSessionLocal() as db:
            stmt = (
                select(News.id, News.title, News.content, News.author,
                       News.publish_time, News.views, Category.name)
                .join(Category, Category.id == News.category_id)
                .where(News.id == news_id)
            )
            result = await db.execute(stmt)
            row = result.one_or_none()
            if not row:
                return f"未找到 news_id={news_id} 的新闻。"
            nid, title, content, author, pub_time, views, cat_name = row
            return (
                f"新闻详情 (ID={nid}):\n标题: {title}\n分类: {cat_name}\n"
                f"作者: {author}\n发布时间: {pub_time}\n浏览量: {views}\n内容:\n{content}"
            )

    try:
        return _run_async(_get())
    except Exception as e:
        return f"获取新闻详情失败: {str(e)}"


@tool
def rag_retrieve(query: str, top_k: int = 5, category: str | None = None) -> str:
    """RAG 检索。从向量数据库检索与查询最相关的新闻内容块。

    Args:
        query: 检索查询
        top_k: 返回条数，默认5
        category: 新闻分类过滤（可选）
    """
    try:
        result = _run_async(rag_query(query=query, top_k=top_k, category=category))
        answer = result.get("answer", "")
        sources = result.get("sources", [])
        lines = [f"RAG 检索结果:\n{answer}\n\n参考来源:"]
        for i, s in enumerate(sources):
            lines.append(
                f"{i+1}. [{s.get('category', '')}] {s.get('title', '')} "
                f"(source={s.get('source', '')}, time={s.get('publish_time', '')})"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"RAG 检索失败: {str(e)}"


@tool
def analyze_sentiment(content: str) -> str:
    """情感分析。分析新闻内容的情感倾向（正面、负面、中性）。

    Args:
        content: 要分析的新闻内容
    """
    try:
        client = get_openai_client()
        response = client.chat.completions.create(
            model=DEEPSEEK_CHAT_MODEL,
            messages=[
                {"role": "system", "content": "你是一个情感分析专家。分析文本情感倾向，用JSON格式返回：{\"sentiment\": \"正面/负面/中性\", \"confidence\": 0.0-1.0, \"keywords\": [], \"summary\": \"\"}"},
                {"role": "user", "content": f"请分析以下内容的情感倾向：\n\n{content[:2000]}"},
            ],
            temperature=0.1,
        )
        return response.choices[0].message.content or "情感分析未返回有效结果"
    except Exception as e:
        return f"情感分析失败: {str(e)}"


@tool
def extract_entities(content: str) -> str:
    """实体提取。从新闻内容中提取人物、组织、地点、事件等关键实体。

    Args:
        content: 要分析的新闻内容
    """
    try:
        client = get_openai_client()
        response = client.chat.completions.create(
            model=DEEPSEEK_CHAT_MODEL,
            messages=[
                {"role": "system", "content": "你是一个信息提取专家。从文本中提取实体，用JSON格式返回：{\"persons\": [], \"organizations\": [], \"locations\": [], \"events\": [], \"keywords\": []}"},
                {"role": "user", "content": f"请从以下内容提取关键实体：\n\n{content[:2000]}"},
            ],
            temperature=0.1,
        )
        return response.choices[0].message.content or "实体提取未返回有效结果"
    except Exception as e:
        return f"实体提取失败: {str(e)}"


@tool
def recommend_related_news(news_id: int, top_k: int = 5) -> str:
    """推荐相关新闻。根据一篇新闻的内容，从向量库中找到语义最相似的新闻。

    Args:
        news_id: 参考新闻ID
        top_k: 推荐条数，默认5
    """
    from config.db_database import AsyncSessionLocal

    try:
        async def _get():
            async with AsyncSessionLocal() as db:
                return await find_similar_news(news_id=news_id, top_k=top_k, db=db)
        result = _run_async(_get())
        sources = result.get("sources", [])
        if not sources:
            return f"未找到与 news_id={news_id} 相似的新闻。"
        qn = result.get('query_news', {})
        lines = [f"与 '{qn.get('title', '')}' 相似的新闻:"]
        for i, s in enumerate(sources):
            lines.append(
                f"{i+1}. [{s.get('category', '')}] {s.get('title', '')} "
                f"(news_id={s.get('news_id', '')}, score={s.get('score', 0):.3f})"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"推荐失败: {str(e)}"


AGENT_TOOLS = [
    search_news,
    get_news_detail,
    rag_retrieve,
    analyze_sentiment,
    extract_entities,
    recommend_related_news,
]
