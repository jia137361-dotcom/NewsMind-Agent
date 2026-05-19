"""Test news CRUD APIs."""
import pytest


@pytest.mark.asyncio
async def test_news_categories(client):
    resp = await client.get("/api/news/categories")
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 200
    assert len(data["data"]) > 0
    assert "name" in data["data"][0]


@pytest.mark.asyncio
async def test_news_list(client):
    resp = await client.get("/api/news/list", params={"categoryId": 1, "page": 1, "pageSize": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 200
    assert "list" in data["data"]
    assert len(data["data"]["list"]) > 0


@pytest.mark.asyncio
async def test_news_detail(client):
    resp = await client.get("/api/news/detail", params={"id": 1})
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 200
    assert data["data"]["id"] == 1
    assert "title" in data["data"]


@pytest.mark.asyncio
async def test_news_hot(client):
    resp = await client.get("/api/news/statistics/hot-news", params={"limit": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 200
