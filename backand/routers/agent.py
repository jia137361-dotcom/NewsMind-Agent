"""Agent API router: intelligent news analysis with tool calling."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional

from agent.executor import agent_executor
from observability.trace_logger import get_trace

router = APIRouter(prefix="/api/agent", tags=["Agent"])


# ---- Request/Response Models ----

class AgentChatRequest(BaseModel):
    user_id: Optional[int] = Field(None, description="用户 ID")
    query: str = Field(..., min_length=1, description="用户问题")


class AgentSource(BaseModel):
    news_id: int | None = None
    title: str | None = None
    tool: str | None = None


class AgentChatResponse(BaseModel):
    answer: str
    intent: str | None = None
    tools_called: list[str] = []
    sources: list[AgentSource] = []
    trace_id: str | None = None
    error: str | None = None


class AnalyzeNewsRequest(BaseModel):
    news_id: int = Field(..., description="新闻 ID")
    task: str = Field("sentiment", description="分析任务: sentiment / entities / full")


class AnalyzeNewsResponse(BaseModel):
    news_id: int
    result: str
    task: str


class RelatedNewsRequest(BaseModel):
    news_id: int = Field(..., description="参考新闻 ID")
    top_k: int = Field(5, ge=1, le=10)


class RelatedNewsResponse(BaseModel):
    query_news: dict
    sources: list[dict]
    message: str = "ok"


class TraceResponse(BaseModel):
    trace_id: str
    user_id: int | None
    query: str
    intent: str | None
    tools_called: list[str]
    sources: list[dict]
    answer: str
    latency_ms: int | None
    error: str | None
    created_at: str | None


# ---- Endpoints ----

@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(request: AgentChatRequest):
    """Agent 对话：智能识别意图，调用工具，生成带来源的回答。"""
    try:
        result = agent_executor.run(
            user_id=request.user_id,
            query=request.query,
        )
        return AgentChatResponse(
            answer=result["answer"],
            intent=result.get("intent"),
            tools_called=result.get("tools_called", []),
            sources=[AgentSource(**s) for s in result.get("sources", [])],
            trace_id=result.get("trace_id"),
            error=result.get("error"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent 执行失败: {str(e)}")


@router.post("/analyze-news", response_model=AnalyzeNewsResponse)
async def agent_analyze_news(request: AnalyzeNewsRequest):
    """分析单篇新闻：情感分析、实体提取或全量分析。"""
    try:
        task_map = {
            "sentiment": "分析这篇新闻的情感倾向，返回情感分类和关键词",
            "entities": "从这篇新闻中提取关键实体：人物、组织、地点、事件",
            "full": "对这篇新闻进行全面分析，包括情感、实体和内容摘要",
        }
        task_prompt = task_map.get(request.task, task_map["sentiment"])

        query = f"请获取 news_id={request.news_id} 的新闻详情，然后{task_prompt}。"
        result = agent_executor.run(user_id=None, query=query)

        return AnalyzeNewsResponse(
            news_id=request.news_id,
            result=result["answer"],
            task=request.task,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.post("/related-news", response_model=RelatedNewsResponse)
async def agent_related_news(request: RelatedNewsRequest):
    """查找相似新闻：通过 Agent 推荐语义最相关的新闻。"""
    try:
        query = f"请为 news_id={request.news_id} 推荐 {request.top_k} 条相关新闻。"
        result = agent_executor.run(user_id=None, query=query)

        return RelatedNewsResponse(
            query_news={"news_id": request.news_id},
            sources=result.get("sources", []),
            message="ok",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"推荐失败: {str(e)}")


@router.post("/chat/stream")
async def agent_chat_stream(request: AgentChatRequest):
    """Agent 流式对话：SSE 格式逐步返回 token、工具调用状态和最终元数据。"""
    return StreamingResponse(
        agent_executor.stream_run(
            user_id=request.user_id,
            query=request.query,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/trace/{trace_id}", response_model=TraceResponse)
async def agent_trace(trace_id: str):
    """获取 Agent 执行 trace 记录。"""
    trace = get_trace(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail=f"Trace {trace_id} 不存在")
    return TraceResponse(
        trace_id=trace.get("trace_id", trace_id),
        user_id=trace.get("user_id"),
        query=trace.get("query", ""),
        intent=trace.get("intent"),
        tools_called=trace.get("tools_called", []),
        sources=trace.get("sources", []),
        answer=trace.get("answer", ""),
        latency_ms=trace.get("latency_ms"),
        error=trace.get("error"),
        created_at=trace.get("created_at"),
    )
