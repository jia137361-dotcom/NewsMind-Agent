"""Test Agent APIs — chat, stream, trace."""
import json
import pytest


@pytest.mark.asyncio
async def test_agent_chat(client):
    # Ensure RAG index exists
    await client.post("/api/rag/index-news")

    resp = await client.post("/api/agent/chat", json={
        "user_id": 1,
        "query": "帮我分析最近科技行业的新闻趋势"
    })
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["answer"]) > 0
    assert "intent" in data
    assert "tools_called" in data
    assert "sources" in data
    assert "trace_id" in data
    assert data["error"] is None


@pytest.mark.asyncio
async def test_agent_chat_returns_tools_and_sources(client):
    await client.post("/api/rag/index-news")

    resp = await client.post("/api/agent/chat", json={
        "query": "帮我搜索新能源相关的新闻，再推荐几条相关的"
    })
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["tools_called"]) > 0, "Agent should call at least one tool"
    assert len(data["sources"]) > 0, "Agent should return sources"


@pytest.mark.asyncio
async def test_agent_analyze_news(client):
    resp = await client.post("/api/agent/analyze-news", json={
        "news_id": 1,
        "task": "sentiment"
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["news_id"] == 1
    assert len(data["result"]) > 0


@pytest.mark.asyncio
async def test_agent_related_news(client):
    await client.post("/api/rag/index-news")

    resp = await client.post("/api/agent/related-news", json={
        "news_id": 1,
        "top_k": 3
    })
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["sources"]) > 0


@pytest.mark.asyncio
async def test_agent_stream(client):
    await client.post("/api/rag/index-news")

    async with client.stream("POST", "/api/agent/chat/stream", json={
        "query": "简单介绍一下科技行业最近的新闻"
    }) as resp:
        assert resp.status_code == 200
        events = []
        tokens = []
        async for line in resp.aiter_lines():
            if line.startswith("data: "):
                evt = json.loads(line[6:])
                events.append(evt)
                if evt["type"] == "token":
                    tokens.append(evt["content"])

        assert len(tokens) > 0, "Should stream at least one token"
        # Last event should be 'done'
        assert events[-1]["type"] == "done"
        assert "trace_id" in events[-1]


@pytest.mark.asyncio
async def test_agent_trace(client):
    await client.post("/api/rag/index-news")

    # First create a trace by calling agent
    resp = await client.post("/api/agent/chat", json={
        "query": "科技趋势"
    })
    trace_id = resp.json()["trace_id"]

    # Then retrieve it
    resp = await client.get(f"/api/agent/trace/{trace_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["trace_id"] == trace_id
    assert data["query"] == "科技趋势"
    assert "latency_ms" in data
