# CLAUDE.md

## 1. Project Identity

This project is a full-stack intelligent news information system.

Original project stack:

- Backend: FastAPI, SQLAlchemy 2.0 async, MySQL
- Frontend: Vue 3, Vite, Vant UI, Pinia
- AI Model Provider: Alibaba Cloud DashScope / Qwen
- Existing AI Components: AI chat, summarization, sentiment analysis, basic RAG, trend analysis
- Target Upgrade: RAG + Tool-Calling Agent news analysis system

The upgraded project name is:

**NewsMind: RAG + Tool-Calling Agent Based Intelligent News Analysis System**

The main goal is to upgrade the current news system from:

**News website + basic AI API calls**

to:

**A practical AI application with RAG retrieval, LangGraph Agent workflow, tool calling, streaming output, source citation, and trace logging.**

This project should be optimized for AI application development, RAG development, and AI Agent internship applications.

---

## 2. Important Execution Strategy

This upgrade is large. Expected new code may reach 3000-5000 lines.

Do not start with large directory refactoring.

Use this practical execution order:

```text
Step 1: Phase 0 - Make the project runnable.
Step 2: Phase 2 - Build the RAG minimum viable loop.
Step 3: Phase 3 - Implement the LangGraph Tool-Calling Agent.
Step 4: Phase 4 - Add streaming output.
Step 5: Phase 1 - Refactor AI module structure after new features work.
Step 6: Phase 5 - Add trace logs, tests, Docker, README, and portfolio packaging.
```

Why this order:

1. If the project cannot run, RAG and Agent work cannot be validated.
2. RAG should be implemented before Agent because Agent depends on retrieval tools.
3. Streaming should be added after Agent chat works.
4. Directory refactoring should happen after the main new features are functional.
5. Portfolio packaging should happen only after core flows can be demonstrated.

Core principle:

```text
Make it run first.
Make RAG work second.
Make Agent work third.
Improve UX fourth.
Clean architecture fifth.
Package for interviews last.
```

---

## 3. Core Development Principles

When modifying this project, always follow these principles:

1. Stability before advanced AI features.
2. Fix runnable issues before adding new architecture.
3. Do not start with large folder restructuring.
4. Prefer simple, demonstrable, interview-friendly implementations.
5. Avoid over-engineering.
6. Do not add personalized user-profile recommendation loops.
7. Keep the project focused on RAG, Agent, Streaming, and Trace.
8. Do not hardcode API keys, database passwords, JWT secrets, or third-party credentials.
9. Every new backend feature should have a clear API endpoint.
10. Every AI response should support source grounding when retrieval is involved.
11. Every Agent execution should be traceable.
12. Keep existing frontend pages working during backend changes.

---

## 4. Current Known Problems To Fix First

The current project has several high-priority issues that must be fixed before advanced AI work.

### 4.1 Frontend and Backend Route Prefix Mismatch

Current mismatch:

- Frontend calls: `/api/ai/chat`
- Backend exposes: `/ai/chat`

Standardize all backend APIs under `/api`.

Recommended API structure:

```text
/api/ai/chat
/api/ai/summarize
/api/ai/sentiment
/api/rag/query
/api/rag/index-news
/api/agent/chat
/api/agent/chat/stream
/api/agent/trace
```

### 4.2 Missing Dependencies

Ensure `requirements.txt` includes all dependencies actually used by the backend.

Recommended dependencies:

```txt
fastapi
uvicorn
sqlalchemy
aiomysql
pydantic
python-dotenv
dashscope
openai
langchain
langchain-community
langgraph
qdrant-client
fastembed
faiss-cpu
pytest
pytest-asyncio
httpx
```

Use FAISS only as local fallback. Prefer Qdrant for the upgraded RAG system.

### 4.3 SQLAlchemy Base Conflict

All models must share one single SQLAlchemy Base.

Create:

```text
backand/models/base.py
```

Use:

```python
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

All model files must import this shared Base:

```python
from models.base import Base
```

Do not define separate Base classes in different model files.

### 4.4 AsyncSession Consistency

This project should use SQLAlchemy async mode consistently.

Use:

```python
from sqlalchemy.ext.asyncio import AsyncSession
```

Avoid using synchronous:

```python
from sqlalchemy.orm import Session
```

in async route handlers or async CRUD functions.

### 4.5 Secret Management

Remove all hardcoded secrets from source code.

Move these values into `.env`:

- DashScope API key
- WeChat AppID
- WeChat AppSecret
- MySQL password
- JWT secret
- Debug mode flag

Create `.env.example`:

```env
DASHSCOPE_API_KEY=your_dashscope_api_key
DATABASE_URL=mysql+aiomysql://user:password@localhost:3306/news_db
JWT_SECRET_KEY=change_me
WECHAT_APP_ID=your_wechat_app_id
WECHAT_APP_SECRET=your_wechat_app_secret
DEBUG_MODE=false
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION=news_chunks
```

Never commit real `.env` files.

### 4.6 CORS and Debug Mode

Do not use unrestricted CORS in production.

Recommended development origins:

```python
allow_origins=[
    "http://localhost:80",
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]
```

Read debug mode from environment variables.

---

## 5. Recommended Temporary Structure Before Refactor

Before Phase 1 refactoring, do not create too many new folders.

Use a simple temporary structure while implementing RAG and Agent:

```text
backand/
├── services/
│   ├── rag_service.py
│   ├── qdrant_service.py
│   ├── agent_service.py
│   └── trace_service.py
├── routers/
│   ├── rag.py
│   └── agent.py
├── models/
│   ├── base.py
│   └── agent_trace.py
```

After RAG, Agent, and Streaming work, refactor into the final structure:

```text
backand/
├── ai_core/
├── rag/
├── agent/
├── observability/
├── routers/
├── models/
├── crud/
├── schemas/
├── config/
└── main.py
```

Do not perform this final structure refactor at the beginning.

---

## 6. Phase 0: Make The Project Runnable

Goal:

Make the existing project run successfully before adding RAG, Agent, or Streaming.

Do not start RAG, LangGraph Agent, Streaming, or large directory refactoring in this phase.

Tasks:

1. Fix frontend-backend route prefix mismatch.
2. Standardize backend APIs under `/api`.
3. Complete missing dependencies in `requirements.txt`.
4. Unify SQLAlchemy Base.
5. Fix AsyncSession and sync Session mixing.
6. Move secrets to `.env`.
7. Add `.env.example`.
8. Fix CORS configuration.
9. Make sure backend starts successfully.
10. Make sure frontend starts successfully.
11. Make sure AI chat endpoint works.
12. Make sure news list endpoint works.
13. Update README startup instructions if needed.

Done criteria:

- Backend can start without import errors.
- Frontend can call backend APIs successfully.
- `/api/ai/chat` returns a valid AI response.
- News list API works.
- No real API key is hardcoded in the repository.
- Database models use one shared Base.
- No RAG or Agent implementation has started yet.

Important instruction:

After each major fix, report which files were changed and what was verified.

---

## 7. Phase 2: Build The RAG Minimum Viable Loop

Goal:

Build a working RAG loop before large refactoring.

The first RAG implementation can live in:

```text
services/rag_service.py
services/qdrant_service.py
routers/rag.py
```

Preferred vector database:

```text
Qdrant
```

FAISS can remain as local fallback, but Qdrant should be the main RAG backend.

### 7.1 Database Size Strategy

Do not delete large amounts of news just because the database is large.

Use this strategy:

```text
MySQL: keep full original news data.
Qdrant: only index high-quality, recent, deduplicated news.
Frontend: use pagination and avoid loading too much at once.
```

Recommended indexing filters:

- title is not empty
- content is not empty
- content length >= 200 characters
- publish_time is not empty if available
- preferably recent news, such as last 180 days
- remove or skip highly duplicated news
- skip test data and crawler-failed data

Optional fields:

```sql
is_valid TINYINT DEFAULT 1
is_indexed TINYINT DEFAULT 0
```

### 7.2 News Chunking

Each news article should be split into chunks.

Each chunk should contain metadata:

```json
{
  "chunk_id": "news_1001_chunk_1",
  "news_id": 1001,
  "title": "Example News Title",
  "content": "News chunk content",
  "category": "Technology",
  "source": "Example Source",
  "publish_time": "2026-05-19",
  "url": "https://example.com/news/1001"
}
```

### 7.3 Qdrant Collection

Use one collection for news chunks.

Recommended collection name:

```text
news_chunks
```

Each point should include:

- Vector embedding
- Chunk content
- News ID
- Title
- Category
- Source
- Publish time
- URL

### 7.4 RAG APIs

Create these APIs:

```text
POST /api/rag/index-news
POST /api/rag/rebuild-index
POST /api/rag/query
POST /api/rag/similar-news
```

### 7.5 RAG Query Behavior

`/api/rag/query` should:

1. Receive user query.
2. Convert query into embedding.
3. Search Qdrant.
4. Apply optional metadata filters.
5. Retrieve top-k chunks.
6. Construct grounded prompt.
7. Call LLM.
8. Return answer with sources.

Example request:

```json
{
  "query": "最近人工智能行业有什么重要趋势？",
  "category": "科技",
  "top_k": 5
}
```

Example response:

```json
{
  "answer": "最近人工智能行业主要趋势包括...",
  "sources": [
    {
      "news_id": 1001,
      "title": "某 AI 公司发布新模型",
      "source": "新华社",
      "publish_time": "2026-05-19",
      "url": "https://example.com/news/1001"
    }
  ]
}
```

Done criteria:

- News can be indexed into Qdrant.
- RAG query returns answer and sources.
- Retrieval supports top-k.
- Retrieval supports at least category or publish-time metadata filtering.
- AI answers mention source references when using RAG.
- The RAG loop works before any major directory refactor.

---

## 8. Phase 3: Implement Tool-Calling Agent With LangGraph

Goal:

Turn the project from simple LLM API calls into a real Agent system.

Use LangGraph to build a single-Agent workflow.

Do not build a multi-Agent system at this stage.

The first Agent implementation can live in:

```text
services/agent_service.py
routers/agent.py
```

Then refactor later during Phase 1.

### 8.1 Agent Tools

Implement these tools:

| Tool Name | Purpose |
|---|---|
| `search_news` | Search news by keyword, category, or time |
| `get_news_detail` | Get full details of one news article |
| `rag_retrieve` | Retrieve relevant news chunks from Qdrant |
| `analyze_sentiment` | Analyze sentiment of a news article or text |
| `extract_entities` | Extract people, organizations, locations, and events |
| `recommend_related_news` | Recommend semantically related news |
| `save_agent_trace` | Save Agent execution trace |

Important:

`recommend_related_news` should only recommend related news based on semantic similarity or query relevance.

Do not build a user-profile-based personalized recommendation system.

### 8.2 Agent State

Recommended state:

```python
from typing import TypedDict, Any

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
```

### 8.3 LangGraph Nodes

Create these LangGraph nodes:

```text
classify_intent
route_task
retrieve_context
call_tools
generate_answer
save_trace
```

Recommended flow:

```text
User Query
  ↓
classify_intent
  ↓
route_task
  ↓
retrieve_context
  ↓
call_tools
  ↓
generate_answer
  ↓
save_trace
  ↓
Final Answer
```

### 8.4 Agent APIs

Create:

```text
POST /api/agent/chat
POST /api/agent/analyze-news
POST /api/agent/related-news
GET  /api/agent/trace/{trace_id}
```

Example request:

```json
{
  "user_id": 1,
  "query": "帮我分析最近新能源车行业的新闻趋势"
}
```

Example response:

```json
{
  "answer": "最近新能源车行业主要趋势包括...",
  "tools_called": [
    "search_news",
    "rag_retrieve",
    "extract_entities"
  ],
  "sources": [
    {
      "title": "新能源车出口增长",
      "publish_time": "2026-05-19",
      "source": "Example Source"
    }
  ]
}
```

Done criteria:

- Agent can classify user intent.
- Agent can call at least three tools.
- Agent can return `tools_called`.
- Agent can return `sources`.
- Agent execution is saved into trace logs.
- Agent depends on the working RAG retriever.
- Agent does not rely on user-profile recommendation loops.

---

## 9. Phase 4: Add Streaming Output

Goal:

Improve AI product experience with streaming responses.

Use FastAPI SSE or `StreamingResponse`.

Create:

```text
POST /api/agent/chat/stream
```

Frontend behavior:

1. User sends message.
2. UI shows loading state.
3. AI answer appears progressively.
4. Sources are shown after response completes.
5. Tools called are shown after response completes.
6. Errors are displayed clearly.

Backend behavior:

1. Stream generated tokens or answer chunks.
2. Do not block event loop unnecessarily.
3. Return final metadata such as sources and tools called.
4. Handle model errors gracefully.

Done criteria:

- Frontend supports streaming AI output.
- Backend exposes streaming endpoint.
- User can see response progressively.
- Sources and tools are displayed clearly.
- Streaming is added after normal Agent chat already works.

---

## 10. Phase 1: Refactor AI Module Structure After Features Work

Goal:

Clean up architecture after RAG, Agent, and Streaming are functional.

Do not do this phase before Phase 2, Phase 3, and Phase 4 have working versions.

Final target structure:

```text
backand/
├── ai_core/
│   ├── config.py
│   ├── llm.py
│   ├── embeddings.py
│   ├── prompts.py
│   └── schemas.py
│
├── rag/
│   ├── chunker.py
│   ├── indexer.py
│   ├── retriever.py
│   ├── service.py
│   └── schemas.py
│
├── agent/
│   ├── state.py
│   ├── tools.py
│   ├── graph.py
│   ├── executor.py
│   ├── prompts.py
│   └── schemas.py
│
├── observability/
│   ├── trace_logger.py
│   └── token_counter.py
│
├── routers/
│   ├── ai.py
│   ├── rag.py
│   ├── agent.py
│   ├── news.py
│   └── users.py
│
├── models/
│   ├── base.py
│   ├── users.py
│   ├── news.py
│   ├── history.py
│   ├── favorite.py
│   └── agent_trace.py
│
├── crud/
├── schemas/
├── config/
└── main.py
```

Responsibilities:

| Module | Responsibility |
|---|---|
| `ai_core` | LLM initialization, embedding model, prompt templates, AI config |
| `rag` | News chunking, Qdrant indexing, retrieval, source citation |
| `agent` | LangGraph workflow, tool calling, Agent state management |
| `observability` | Agent trace logging, latency tracking, token tracking |
| `routers` | FastAPI endpoints |
| `models` | SQLAlchemy ORM models |
| `crud` | Database access logic |

Refactor tasks:

1. Move temporary `services/rag_service.py` into `rag/service.py`.
2. Move Qdrant logic into `rag/indexer.py` or `rag/retriever.py`.
3. Move temporary `services/agent_service.py` into `agent/executor.py`.
4. Move LangGraph graph definition into `agent/graph.py`.
5. Move Agent state into `agent/state.py`.
6. Move tools into `agent/tools.py`.
7. Move model and embedding logic into `ai_core/`.
8. Move trace logging into `observability/`.
9. Keep all APIs backward compatible.
10. Run basic tests after refactor.

Done criteria:

- RAG still works after refactor.
- Agent still works after refactor.
- Streaming still works after refactor.
- Existing frontend behavior is not broken.
- Code structure is easier to explain in interviews.

---

## 11. Phase 5: Add Agent Trace, Testing, Deployment, And Portfolio Packaging

Goal:

Make the project look like a real AI application and a strong internship portfolio project.

### 11.1 Agent Trace Logs

Create SQLAlchemy model:

```text
models/agent_trace.py
```

Recommended table:

```sql
CREATE TABLE agent_trace_logs (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NULL,
    query TEXT,
    intent VARCHAR(100),
    tools_called JSON,
    retrieved_docs JSON,
    sources JSON,
    answer TEXT,
    latency_ms INT,
    token_count INT,
    error TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

Record every Agent execution.

Trace should include:

- User query
- Intent
- Tools called
- Retrieved documents
- Sources
- Final answer
- Latency
- Token count if available
- Error if any

### 11.2 Testing

Add backend tests.

Recommended test files:

```text
tests/test_ai_chat.py
tests/test_rag_query.py
tests/test_agent_chat.py
tests/test_news_crud.py
tests/test_trace_logs.py
```

Minimum tests:

- AI chat returns valid response.
- RAG query returns answer and sources.
- Agent chat returns answer and tools_called.
- Agent trace is saved.
- News list API works.

### 11.3 Docker Compose

Add Docker Compose support.

Services:

```text
backend
frontend
mysql
qdrant
```

Recommended `docker-compose.yml` structure:

```yaml
services:
  backend:
    build: ./backand
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - mysql
      - qdrant

  frontend:
    build: ./Frontend/xwzx-news
    ports:
      - "80:80"
    depends_on:
      - backend

  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: password
      MYSQL_DATABASE: news_db
    ports:
      - "3306:3306"

  qdrant:
    image: qdrant/qdrant
    ports:
      - "6333:6333"
```

### 11.4 README Upgrade

README must include:

- Project introduction
- Tech stack
- Architecture diagram
- RAG workflow
- Agent workflow
- API list
- Local startup guide
- Docker startup guide
- Environment variable guide
- Demo screenshots
- Interview highlights
- Future improvements

Recommended README highlights:

```text
1. LangGraph-based news analysis Agent
2. Qdrant-based RAG retrieval
3. Source-grounded AI answers
4. Tool-calling workflow
5. Streaming AI response
6. Agent trace logging
```

### 11.5 Resume Positioning

Use this project title:

```text
NewsMind: 基于 RAG 与 Tool-Calling Agent 的智能新闻分析系统
```

Recommended resume bullets:

```text
基于 FastAPI + Vue3 + DashScope 构建智能新闻资讯系统，支持新闻浏览、收藏、AI 对话、摘要生成、情感分析和趋势分析。

基于 LangChain + Qdrant 构建新闻 RAG 检索管线，实现新闻分块、向量化存储、metadata 过滤、时间范围筛选和来源引用，提升新闻问答准确性与可解释性。

基于 LangGraph 实现新闻分析 Agent，将新闻搜索、RAG 检索、情感分析、实体提取和相关新闻推荐封装为工具，支持复杂新闻问题的多步骤分析与回答生成。

基于 FastAPI SSE 实现大模型流式响应，并记录 Agent 执行链路、工具调用、检索结果和响应耗时，用于调试与效果优化。
```

Done criteria:

- Agent trace logs are saved.
- Core APIs have tests.
- Docker Compose can start MySQL and Qdrant.
- README clearly explains RAG and Agent architecture.
- Project can be described clearly in interviews.

---

## 12. What Not To Build

Do not build the following unless explicitly requested later:

1. Multi-Agent system.
2. CrewAI or AutoGen integration.
3. User-profile-based personalized recommendation loop.
4. Complex reinforcement learning or RLHF.
5. Fine-tuning pipeline.
6. Overly complex semantic cache.
7. LangFuse or LangSmith integration before local trace logging works.
8. Full production-grade permission system.
9. Large-scale distributed vector database architecture.
10. Large directory refactor before RAG and Agent are working.

The current goal is a focused, runnable, interview-friendly AI Agent project.

---

## 13. Preferred Technical Choices

| Area | Preferred Choice |
|---|---|
| LLM Provider | DashScope / Qwen |
| Backend | FastAPI |
| Frontend | Vue 3 |
| Agent Workflow | LangGraph |
| RAG Framework | LangChain |
| Vector Database | Qdrant |
| Local Fallback Vector Search | FAISS |
| Database | MySQL |
| Streaming | FastAPI SSE or StreamingResponse |
| Trace Storage | MySQL table |
| Deployment | Docker Compose |

---

## 14. Coding Rules

Follow these rules when writing or modifying code:

1. Keep functions small and focused.
2. Use async functions for async database and AI operations.
3. Use Pydantic schemas for request and response models.
4. Do not silently swallow exceptions.
5. Return structured errors from API endpoints.
6. Avoid hardcoded paths and secrets.
7. Keep AI prompts in dedicated prompt files.
8. Keep tool logic separate from route handlers.
9. Keep Agent graph logic separate from tool implementation.
10. Add comments to important logic.
11. Avoid breaking existing frontend pages.
12. Update README when adding new APIs.
13. After each major step, verify that the backend still starts.

---

## 15. API Design Standards

All APIs should use `/api` prefix.

Recommended endpoints:

```text
/api/ai/chat
/api/ai/summarize
/api/ai/sentiment

/api/rag/index-news
/api/rag/rebuild-index
/api/rag/query
/api/rag/similar-news

/api/agent/chat
/api/agent/chat/stream
/api/agent/analyze-news
/api/agent/related-news
/api/agent/trace/{trace_id}

/api/news
/api/news/{news_id}
```

Response format should be consistent:

```json
{
  "success": true,
  "data": {},
  "message": "ok"
}
```

For AI responses:

```json
{
  "success": true,
  "data": {
    "answer": "...",
    "sources": [],
    "tools_called": [],
    "trace_id": 1
  },
  "message": "ok"
}
```

For errors:

```json
{
  "success": false,
  "data": null,
  "message": "error message"
}
```

---

## 16. Agent Behavior Requirements

The Agent should be able to handle these user tasks:

1. Summarize a news article.
2. Analyze sentiment of a news article.
3. Extract entities from news.
4. Search related news.
5. Compare multiple news articles.
6. Analyze trend around a topic.
7. Answer questions using RAG.
8. Recommend semantically related news.

The Agent should not pretend to know facts that are not in retrieved context.

When RAG is used, the Agent must return sources.

When tools are used, the Agent must return `tools_called`.

When an error happens, the Agent should return a graceful error message and save the error in trace logs.

---

## 17. RAG Quality Requirements

RAG answers should follow these requirements:

1. Use retrieved news chunks as grounding context.
2. Return source metadata.
3. Prefer recent news when publish time is available.
4. Support category filtering.
5. Avoid unsupported claims.
6. Keep answer concise and structured.
7. Mention uncertainty when retrieval results are weak.
8. Never invent fake news titles or fake sources.
9. Do not index all news blindly if the database is very large.
10. Prefer high-quality, recent, deduplicated news for Qdrant indexing.

---

## 18. Interview-Oriented Acceptance Criteria

The final project should be able to demonstrate these flows:

### Demo 1: RAG News Question Answering

User asks:

```text
最近人工智能行业有什么重要趋势？
```

System should:

1. Retrieve relevant news from Qdrant.
2. Generate an answer.
3. Show source news titles.
4. Show publish times and sources.

### Demo 2: Agent Tool Calling

User asks:

```text
帮我分析最近新能源车行业的新闻趋势，并找几条相关新闻。
```

System should:

1. Classify intent.
2. Call news search.
3. Call RAG retrieval.
4. Extract entities.
5. Generate final answer.
6. Return tools called.
7. Save trace log.

### Demo 3: Streaming Chat

User asks a complex question.

System should:

1. Stream answer progressively.
2. Show loading state.
3. Display sources after completion.
4. Display tools called after completion.

### Demo 4: Trace Debugging

Developer opens trace record and sees:

1. Query
2. Intent
3. Tools called
4. Retrieved docs
5. Sources
6. Final answer
7. Latency
8. Error if any

---

## 19. Final Goal

The final version should support this resume positioning:

**NewsMind: 基于 RAG 与 Tool-Calling Agent 的智能新闻分析系统**

The strongest technical keywords should be:

- FastAPI
- Vue 3
- DashScope / Qwen
- LangChain
- LangGraph
- Qdrant
- RAG
- Tool Calling
- Streaming Response
- Agent Trace
- Source Citation

The final project should be runnable, explainable, and demo-friendly.

Prioritize completion and clarity over excessive framework stacking.
