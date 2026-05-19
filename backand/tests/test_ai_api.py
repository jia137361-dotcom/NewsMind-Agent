"""Test existing AI APIs — chat, health."""
import pytest


@pytest.mark.asyncio
async def test_ai_health(client):
    resp = await client.get("/api/ai/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_root(client):
    resp = await client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert "message" in data
