"""LangGraph Tool-Calling Agent for intelligent news analysis."""
import os
import asyncio
import time
import uuid
import logging
import concurrent.futures
from typing import TypedDict, Annotated, Any
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()


def _run_async(coro):
    """安全运行异步协程，兼容同步和异步上下文。"""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        # 无运行中的事件循环，直接用 asyncio.run
        return asyncio.run(coro)
    # 已有事件循环（如 FastAPI 请求中），用线程池隔离
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(asyncio.run, coro)
        return future.result(timeout=120)

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage, BaseMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from services.rag_service import rag_query, find_similar_news
from services.qdrant_service import qdrant_service

logger = logging.getLogger(__name__)

# ---- Config ----
LLM_MODEL = "qwen-max"
DASHSCOPE_BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"

_llm: ChatOpenAI | None = None


def _get_llm() -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=LLM_MODEL,
            temperature=0.5,
            openai_api_key=os.getenv("DASHSCOPE_API_KEY", ""),
            openai_api_base=DASHSCOPE_BASE,
        )
    return _llm


# ---- Agent State ----

class AgentState(TypedDict):
    user_id: int | None
    query: str
    intent: str | None
    tools_called: list[str]
    retrieved_docs: list[dict[str, Any]]
    entities: list[dict[str, Any]]
    sentiment: dict[str, Any] | None
    answer: str | None
    sources: list[dict[str, Any]]
    error: str | None
    trace_id: str | None


# ---- Tools ----

@tool
def search_news(keyword: str, category: str | None = None, limit: int = 5) -> str:
    """搜索新闻。根据关键词、分类和数量限制搜索新闻标题和摘要。

    Args:
        keyword: 搜索关键词
        category: 新闻分类（可选），如 科技、财经、体育 等
        limit: 返回条数，默认5
    """
    # 通过 RAG 向量检索实现关键词搜索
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
                f"新闻详情 (ID={nid}):\n"
                f"标题: {title}\n"
                f"分类: {cat_name}\n"
                f"作者: {author}\n"
                f"发布时间: {pub_time}\n"
                f"浏览量: {views}\n"
                f"内容:\n{content}"
            )

    try:
        return _run_async(_get())
    except Exception as e:
        return f"获取新闻详情失败: {str(e)}"


@tool
def rag_retrieve(query: str, top_k: int = 5, category: str | None = None) -> str:
    """RAG 检索。从向量数据库检索与查询最相关的新闻内容块，返回带来源的检索结果。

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
    from dashscope import Generation
    try:
        response = Generation.call(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "你是一个情感分析专家。分析文本情感倾向，用JSON格式返回：{\"sentiment\": \"正面/负面/中性\", \"confidence\": 0.0-1.0, \"keywords\": [], \"summary\": \"\"}"},
                {"role": "user", "content": f"请分析以下内容的情感倾向：\n\n{content[:2000]}"},
            ],
            temperature=0.1,
        )
        if response.output:
            text = getattr(response.output, "text", "") or ""
            if not text and response.output.choices:
                text = response.output.choices[0].message.content or ""
            return text or "情感分析未返回有效结果"
        return "情感分析失败"
    except Exception as e:
        return f"情感分析失败: {str(e)}"


@tool
def extract_entities(content: str) -> str:
    """实体提取。从新闻内容中提取人物、组织、地点、事件等关键实体。

    Args:
        content: 要分析的新闻内容
    """
    from dashscope import Generation
    try:
        response = Generation.call(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "你是一个信息提取专家。从文本中提取实体，用JSON格式返回：{\"persons\": [], \"organizations\": [], \"locations\": [], \"events\": [], \"keywords\": []}"},
                {"role": "user", "content": f"请从以下内容提取关键实体：\n\n{content[:2000]}"},
            ],
            temperature=0.1,
        )
        if response.output:
            text = getattr(response.output, "text", "") or ""
            if not text and response.output.choices:
                text = response.output.choices[0].message.content or ""
            return text or "实体提取未返回有效结果"
        return "实体提取失败"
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
            from config.db_database import AsyncSessionLocal
            async with AsyncSessionLocal() as db:
                return await find_similar_news(news_id=news_id, top_k=top_k, db=db)

        result = _run_async(_get())
        sources = result.get("sources", [])
        if not sources:
            return f"未找到与 news_id={news_id} 相似的新闻。"
        lines = [f"与 '{result.get('query_news', {}).get('title', '')}' 相似的新闻:"]
        for i, s in enumerate(sources):
            lines.append(
                f"{i+1}. [{s.get('category', '')}] {s.get('title', '')} "
                f"(news_id={s.get('news_id', '')}, score={s.get('score', 0):.3f})"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"推荐失败: {str(e)}"


# ---- Trace Store (内存，Phase 5 迁移到 MySQL) ----

_trace_store: dict[str, dict] = {}


def save_agent_trace(trace_data: dict) -> str:
    """保存 Agent 执行 trace（当前存内存，Phase 5 迁移到 MySQL）。"""
    trace_id = trace_data.get("trace_id") or str(uuid.uuid4())[:8]
    trace_data["trace_id"] = trace_id
    trace_data["created_at"] = datetime.now().isoformat()
    _trace_store[trace_id] = trace_data
    logger.info("Agent trace saved: %s", trace_id)
    return trace_id


def get_agent_trace(trace_id: str) -> dict | None:
    """获取 trace 记录。"""
    return _trace_store.get(trace_id)


# ---- Agent Tools List ----

AGENT_TOOLS = [
    search_news,
    get_news_detail,
    rag_retrieve,
    analyze_sentiment,
    extract_entities,
    recommend_related_news,
]


# ---- LangGraph Graph ----

# System prompt for the agent
AGENT_SYSTEM_PROMPT = """你是 NewsMind 智能新闻分析助手。你可以使用以下工具来完成用户的请求：

1. search_news - 搜索新闻
2. get_news_detail - 获取新闻详情
3. rag_retrieve - 从知识库检索相关新闻内容
4. analyze_sentiment - 分析情感倾向
5. extract_entities - 提取关键实体（人物、组织、地点等）
6. recommend_related_news - 推荐相关新闻

使用规则：
- 优先使用工具获取真实数据，不要编造新闻内容。
- 当用户问"最新"、"最近"、"趋势"等问题时，使用 search_news 或 rag_retrieve。
- 当用户要求分析情感时，使用 analyze_sentiment。
- 当用户要求提取人物/组织/地点时，使用 extract_entities。
- 回答时要引用工具返回的真实数据，并注明来源。
- 用中文回复。
"""


def _build_graph():
    """构建 LangGraph StateGraph。"""
    llm = _get_llm()
    llm_with_tools = llm.bind_tools(AGENT_TOOLS)

    # Node 1: Agent 决策
    def call_agent(state: AgentState) -> dict:
        messages = [
            SystemMessage(content=AGENT_SYSTEM_PROMPT),
            HumanMessage(content=state["query"]),
        ]
        response = llm_with_tools.invoke(messages)
        return {"answer": None, "error": None, "tools_called": [], "sources": []}

    # We need a proper messages-based state for ToolNode
    # Let me redesign with messages-based state

    raise NotImplementedError("Use _run_agent instead")


# ---- Simplified Agent Executor (no LangGraph graph for now, use direct tool calling) ----

class AgentExecutor:
    """NewsMind Agent 执行器。使用 LLM + Tool Calling 实现智能新闻分析。"""

    def __init__(self):
        self.llm = _get_llm()
        self.llm_with_tools = self.llm.bind_tools(AGENT_TOOLS)

    def run(self, user_id: int | None, query: str) -> dict:
        """执行 Agent 并返回结果。"""
        start_time = time.time()
        tools_called: list[str] = []
        sources: list[dict] = []
        error = None
        answer = ""
        intent = None

        trace_id = str(uuid.uuid4())[:8]

        try:
            # Step 1: Classify intent
            intent = self._classify_intent(query)

            # Step 2: First LLM call with tools
            messages = [
                SystemMessage(content=AGENT_SYSTEM_PROMPT),
                HumanMessage(content=query),
            ]
            response = self.llm_with_tools.invoke(messages)

            # Step 3: Execute tool calls if any
            tool_results = []
            if hasattr(response, "tool_calls") and response.tool_calls:
                for tc in response.tool_calls:
                    tool_name = tc.get("name", "")
                    tool_args = tc.get("args", {})
                    tools_called.append(tool_name)

                    # Execute the tool
                    result = self._execute_tool(tool_name, tool_args)
                    tool_results.append((tool_name, result, tool_args))

                    # Collect sources from RAG/search tools
                    if tool_name in ("rag_retrieve", "search_news", "recommend_related_news"):
                        self._extract_sources_from_result(tool_name, result, sources)

            # Step 4: Generate final answer
            if tool_results:
                answer = self._generate_final_answer(query, tool_results, intent)
            else:
                # No tools called, use direct LLM response
                answer = response.content if hasattr(response, "content") else str(response)

        except Exception as e:
            error = str(e)
            answer = f"抱歉，处理您的请求时出现了错误：{str(e)}。请稍后重试。"
            logger.exception("Agent execution failed")

        latency_ms = int((time.time() - start_time) * 1000)

        result = {
            "answer": answer,
            "intent": intent,
            "tools_called": tools_called,
            "sources": sources,
            "error": error,
            "trace_id": trace_id,
        }

        # Save trace
        save_agent_trace({
            "trace_id": trace_id,
            "user_id": user_id,
            "query": query,
            "intent": intent,
            "tools_called": tools_called,
            "retrieved_docs": sources,
            "sources": sources,
            "answer": answer,
            "latency_ms": latency_ms,
            "error": error,
        })

        return result

    def _classify_intent(self, query: str) -> str:
        """分类用户意图。"""
        intents = ["搜索新闻", "获取详情", "趋势分析", "情感分析", "实体提取", "推荐新闻", "通用问答"]
        prompt = f"""分析以下用户问题的意图，只返回以下类别之一：{", ".join(intents)}。

用户问题: {query}

意图:"""

        response = self.llm.invoke([HumanMessage(content=prompt)])
        intent = (response.content or "").strip()
        for i in intents:
            if i in intent:
                return i
        return "通用问答"

    def _execute_tool(self, tool_name: str, args: dict) -> str:
        """执行单个工具。"""
        tool_map = {
            "search_news": search_news,
            "get_news_detail": get_news_detail,
            "rag_retrieve": rag_retrieve,
            "analyze_sentiment": analyze_sentiment,
            "extract_entities": extract_entities,
            "recommend_related_news": recommend_related_news,
        }
        tool_fn = tool_map.get(tool_name)
        if tool_fn:
            try:
                return tool_fn.invoke(args)
            except Exception as e:
                return f"工具 {tool_name} 执行失败: {str(e)}"
        return f"未知工具: {tool_name}"

    def _extract_sources_from_result(self, tool_name: str, result: str, sources: list):
        """从工具结果中提取来源信息。"""
        # 尝试解析来源信息
        import re
        # 匹配 news_id 模式
        ids = re.findall(r'news_id=(\d+)', result)
        titles = re.findall(r'\] (.+?) \(', result)
        for i, nid in enumerate(ids[:5]):
            sources.append({
                "news_id": int(nid),
                "title": titles[i] if i < len(titles) else "",
                "tool": tool_name,
            })

    def _generate_final_answer(self, query: str, tool_results: list[tuple], intent: str) -> str:
        """根据工具结果生成最终回答。"""
        context_parts = []
        for tool_name, result, args in tool_results:
            context_parts.append(f"## {tool_name} 结果\n{result}")

        context = "\n\n".join(context_parts)

        prompt = f"""你是一个新闻分析助手。请根据以下工具执行结果回答用户问题。

要求：
- 基于工具返回的真实数据回答，不要编造
- 引用数据时注明来源
- 回答要结构清晰、简洁
- 如果数据不足以回答问题，请诚实说明
- 用中文回答

## 用户问题
{query}

## 工具执行结果
{context}

请回答："""

        response = self.llm.invoke([HumanMessage(content=prompt)])
        return response.content or "无法生成回答"


    def stream_run(self, user_id: int | None, query: str):
        """流式执行 Agent，yield SSE 事件。"""
        import json
        from dashscope import Generation

        start_time = time.time()
        tools_called: list[str] = []
        sources: list[dict] = []
        error = None
        intent = None
        trace_id = str(uuid.uuid4())[:8]

        # Step 1: Classify intent (send as progress)
        try:
            intent = self._classify_intent(query)
            yield f"data: {json.dumps({'type': 'intent', 'intent': intent}, ensure_ascii=False)}\n\n"
        except Exception:
            intent = "通用问答"

        # Step 2: LLM with tools
        try:
            messages = [
                SystemMessage(content=AGENT_SYSTEM_PROMPT),
                HumanMessage(content=query),
            ]
            response = self.llm_with_tools.invoke(messages)

            # Step 3: Execute tools
            tool_results = []
            if hasattr(response, "tool_calls") and response.tool_calls:
                for tc in response.tool_calls:
                    tool_name = tc.get("name", "")
                    tool_args = tc.get("args", {})
                    tools_called.append(tool_name)
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': tool_name}, ensure_ascii=False)}\n\n"

                    result = self._execute_tool(tool_name, tool_args)
                    tool_results.append((tool_name, result, tool_args))

                    if tool_name in ("rag_retrieve", "search_news", "recommend_related_news"):
                        self._extract_sources_from_result(tool_name, result, sources)

                    yield f"data: {json.dumps({'type': 'tool_done', 'tool': tool_name}, ensure_ascii=False)}\n\n"
            else:
                tool_results = []

            # Step 4: Stream final answer
            if tool_results:
                context_parts = []
                for tn, tr, _ in tool_results:
                    context_parts.append(f"## {tn} 结果\n{tr}")
                context = "\n\n".join(context_parts)
                gen_prompt = f"""你是一个新闻分析助手。请根据以下工具执行结果回答用户问题。

要求：
- 基于工具返回的真实数据回答，不要编造
- 引用数据时注明来源
- 回答要结构清晰、简洁
- 如果数据不足以回答问题，请诚实说明
- 用中文回答

## 用户问题
{query}

## 工具执行结果
{context}

请回答："""
                gen_messages = [
                    {"role": "system", "content": "你是一个专业的新闻分析助手。"},
                    {"role": "user", "content": gen_prompt},
                ]
            else:
                gen_messages = [
                    {"role": "system", "content": AGENT_SYSTEM_PROMPT},
                    {"role": "user", "content": query},
                ]

            # Stream LLM tokens via DashScope
            responses = Generation.call(
                model=LLM_MODEL,
                messages=gen_messages,
                stream=True,
                temperature=0.5,
            )
            prev_text = ""
            full_text = ""
            for chunk in responses:
                if chunk.output:
                    # DashScope streaming uses output.text (cumulative)
                    current = getattr(chunk.output, "text", "") or ""
                    if current and len(current) > len(prev_text):
                        delta = current[len(prev_text):]
                        prev_text = current
                        full_text += delta
                        yield f"data: {json.dumps({'type': 'token', 'content': delta}, ensure_ascii=False)}\n\n"

        except Exception as e:
            error = str(e)
            logger.exception("Agent stream failed")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

        latency_ms = int((time.time() - start_time) * 1000)

        # Step 5: Send final metadata
        answer_text = full_text
        meta = {
            "type": "done",
            "intent": intent,
            "tools_called": tools_called,
            "sources": sources,
            "trace_id": trace_id,
            "latency_ms": latency_ms,
            "error": error,
        }
        yield f"data: {json.dumps(meta, ensure_ascii=False)}\n\n"

        # Save trace
        save_agent_trace({
            "trace_id": trace_id,
            "user_id": user_id,
            "query": query,
            "intent": intent,
            "tools_called": tools_called,
            "retrieved_docs": sources,
            "sources": sources,
            "answer": answer_text,
            "latency_ms": latency_ms,
            "error": error,
        })


# 全局单例
agent_executor = AgentExecutor()
