"""Test RAG APIs — indexing, query, similar news."""
import pytest


@pytest.mark.asyncio
async def test_rag_stats(client):
    resp = await client.get("/api/rag/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "collection_name" in data
    assert "indexed_count" in data


@pytest.mark.asyncio
async def test_rag_index(client):
    resp = await client.post("/api/rag/index-news")
    assert resp.status_code == 200
    data = resp.json()
    assert data["indexed"] > 0
    assert data["total_quality"] > 0


@pytest.mark.asyncio
async def test_rag_query(client):
    # Ensure index exists first
    await client.post("/api/rag/index-news")

    resp = await client.post("/api/rag/query", json={
        "query": "人工智能发展趋势",
        "top_k": 3
    })
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["answer"]) > 0
    assert len(data["sources"]) > 0
    # Verify source fields
    s = data["sources"][0]
    for field in ["news_id", "title", "category", "score"]:
        assert field in s, f"Missing field '{field}' in source"


@pytest.mark.asyncio
async def test_rag_query_category_filter(client):
    await client.post("/api/rag/index-news")

    resp = await client.post("/api/rag/query", json={
        "query": "科技动态",
        "top_k": 3,
        "category": "科技"
    })
    assert resp.status_code == 200
    data = resp.json()
    # All sources should be tech category
    for s in data["sources"]:
        assert s.get("category") == "科技", f"Expected 科技, got {s.get('category')}"


@pytest.mark.asyncio
async def test_rag_similar_news(client):
    resp = await client.post("/api/rag/similar-news", json={
        "news_id": 1,
        "top_k": 3
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "query_news" in data
    assert len(data["sources"]) > 0
