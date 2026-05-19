# NewsMind — 基于 RAG 与 Tool-Calling Agent 的智能新闻分析系统

> FastAPI + Vue 3 + DeepSeek + LangChain + LangGraph + Qdrant + MySQL

将传统新闻资讯系统升级为具备 **RAG 检索增强**、**Agent 工具调用**、**流式输出** 和 **执行链路追踪** 的 AI 原生应用。

---

## 目录

- [核心亮点](#核心亮点)
- [技术栈](#技术栈)
- [功能总览](#功能总览)
- [系统架构](#系统架构)
- [Agent 工作流](#agent-工作流)
- [RAG 检索流程](#rag-检索流程)
- [项目结构](#项目结构)
- [API 文档](#api-文档)
- [环境变量](#环境变量)
- [本地启动](#本地启动)
- [Docker 部署](#docker-部署)
- [功能演示](#功能演示)
- [测试](#测试)
- [简历定位](#简历定位)

---

## 核心亮点

1. **LangGraph 驱动的新闻分析 Agent** — 意图识别 → 工具调用 → 检索 → 生成回答，全链路可追踪
2. **Qdrant 向量检索 (RAG)** — 新闻 embedding、metadata 过滤、来源引用，回答可解释
3. **6 个 Agent 工具** — 新闻搜索、详情获取、RAG 检索、情感分析、实体提取、相似推荐
4. **SSE 流式输出** — Token 级别流式响应，前端逐字渲染，提升交互体验
5. **执行链路追踪** — 记录每次 Agent 调用的意图、工具、来源、耗时，便于调试
6. **来源引用** — AI 回答附带新闻标题、来源、发布时间，杜绝幻觉

---

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 后端框架 | FastAPI 0.125 | 异步 Web 框架，自动生成 OpenAPI 文档 |
| 前端 | Vue 3 + Vite 7 + Vant UI 4 + Pinia | 移动端新闻 App 风格 |
| 大模型 (LLM) | DeepSeek (deepseek-chat) | OpenAI 兼容 API，高性价比 |
| Embedding | DashScope text-embedding-v1 | 1536 维中文向量 |
| Agent 框架 | LangGraph + LangChain | Tool Calling + StateGraph |
| RAG 框架 | LangChain + Qdrant | 向量检索 + prompt 构造 |
| 向量数据库 | Qdrant (内存/服务双模式) | 高性能向量检索，支持 metadata 过滤 |
| 关系数据库 | MySQL 8.0 + SQLAlchemy 2.0 async | 新闻、用户、收藏、历史、Trace |
| 认证 | JWT (python-jose) + bcrypt | Token 认证，密码加密 |
| 流式输出 | FastAPI StreamingResponse + SSE | text/event-stream |
| 部署 | Docker Compose | 一键启动 4 服务 |

---

## 功能总览

### 前端功能

| 页面 | 功能 |
|------|------|
| 首页 | 新闻分类切换、下拉刷新、无限加载 |
| 新闻详情 | 全文阅读、相关推荐、浏览量统计 |
| AI 助手 | 自由对话、新闻摘要、情感分析、智能推荐、新闻问答、趋势分析 |
| 数据统计 | 浏览量趋势图、热门新闻排行、分类浏览量 |
| 收藏 | 收藏/取消收藏、收藏列表 |
| 浏览历史 | 历史记录、清空历史 |
| 用户中心 | 注册/登录、微信登录、修改资料、修改密码 |
| 国际化 | 中/英双语切换 |
| 深色模式 | 主题切换 |

### 后端功能

| 模块 | 功能 |
|------|------|
| 新闻 CRUD | 分类列表、新闻列表(分页)、新闻详情、浏览量统计、热门新闻、分类统计 |
| 用户系统 | 注册、登录、JWT 认证、微信登录、用户信息修改、密码修改 |
| 收藏 | 收藏检查、添加收藏、取消收藏、收藏列表(分页)、清空收藏 |
| 浏览历史 | 历史检查、添加历史、历史列表(分页)、删除历史、清空历史 |
| 基础 AI | AI 对话、新闻摘要、情感分析、标题生成、新闻问答、智能推荐、新闻报告 |
| RAG 检索 | 索引新闻、重建索引、RAG 问答(带来源)、相似新闻检索 |
| Agent | 智能对话(Tool Calling)、流式对话(SSE)、分析新闻、相关新闻推荐、执行 Trace |

---

## 系统架构

```
┌──────────────────────────────────────────────┐
│               Vue 3 前端 (Vant UI)            │
│   首页 │ AI助手 │ 数据统计 │ 收藏 │ 我的     │
└──────────────────┬───────────────────────────┘
                   │  /api/*  (Vite Proxy)
                   ▼
┌──────────────────────────────────────────────┐
│              FastAPI 网关层                    │
│  CORS 中间件 │ JWT 认证 │ 异常处理            │
├──────────────────────────────────────────────┤
│  /api/news/*     新闻 CRUD                    │
│  /api/user/*     用户系统                     │
│  /api/favorite/* 收藏管理                     │
│  /api/history/*  浏览历史                     │
│  /api/ai/*       基础 AI (对话/摘要/情感)      │
│  /api/rag/*      RAG 检索 (索引/查询/相似)    │
│  /api/agent/*    Agent (对话/流式/追踪)       │
└──────────────────┬───────────────────────────┘
                   │
    ┌──────────────┼──────────────┐
    ▼              ▼              ▼
┌────────┐  ┌──────────┐  ┌──────────┐
│ ai_core │  │   rag    │  │  agent   │
│ LLM    │  │ 向量库    │  │ 工具调用  │
│ Embed  │  │ 检索服务  │  │ 意图分类  │
│ Prompt │  │ 过滤/索引 │  │ 流式输出  │
└────────┘  └──────────┘  └──────────┘
    │              │              │
    ▼              ▼              ▼
┌──────────────────────────────────────────────┐
│                  数据层                       │
│  ┌──────────┐  ┌──────────┐  ┌────────────┐ │
│  │  MySQL   │  │  Qdrant  │  │  DeepSeek  │ │
│  │ 新闻/用户│  │ 向量索引  │  │  大模型    │ │
│  │ 收藏/Trace│ │ metadata │  │  DashScope │ │
│  └──────────┘  └──────────┘  │ (Embedding)│ │
│                              └────────────┘ │
└──────────────────────────────────────────────┘
```

---

## Agent 工作流

```
用户: "帮我分析AI芯片行业趋势，推荐几篇相关新闻"
    │
    ▼
classify_intent → "趋势分析"
    │
    ▼
LLM with tools 决策
    │
    ├── search_news("AI芯片", limit=5)
    ├── recommend_related_news(news_id=336)
    └── rag_retrieve("AI芯片趋势")
    │
    ▼
generate_answer (综合工具结果 + 引用来源)
    │
    ▼
save_trace (意图 / 工具 / 来源 / 耗时)
    │
    ▼
返回: { answer, intent, tools_called, sources, trace_id }
```

### 6 个 Agent 工具

| 工具 | 功能 | 数据源 |
|------|------|--------|
| `search_news` | 关键词搜索新闻 | Qdrant 向量检索 |
| `get_news_detail` | 获取新闻全文 | MySQL |
| `rag_retrieve` | RAG 检索相关新闻 | Qdrant + LLM |
| `analyze_sentiment` | 情感分析 (正面/负面/中性) | DeepSeek LLM |
| `extract_entities` | 提取人物/组织/地点/事件 | DeepSeek LLM |
| `recommend_related_news` | 语义相似新闻推荐 | Qdrant |

---

## RAG 检索流程

```
MySQL 新闻数据
    ↓ 质量过滤 (content >= 100 字 + title 去重)
    ↓
Embedding (DashScope text-embedding-v1, 1536d)
    ↓
Qdrant 入库 (point_id = news_id)
    ↓
用户提问 → embedding → Qdrant 搜索 (top_k=5)
    ↓
metadata filter (category 可选)
    ↓
构造 RAG prompt (检索结果 + 用户问题)
    ↓
DeepSeek LLM 生成回答 + 引用来源
```

---

## 项目结构

```
toutiao_backend/
├── backand/                    # 后端服务
│   ├── ai_core/                # AI 核心模块
│   │   ├── config.py           # LLM/Embedding 配置
│   │   ├── llm.py              # DeepSeek LLM 初始化
│   │   ├── embeddings.py       # DashScope Embedding
│   │   └── prompts.py          # Prompt 模板
│   ├── rag/                    # RAG 检索模块
│   │   ├── vector_store.py     # Qdrant 客户端封装
│   │   └── service.py          # 过滤/索引/查询/相似新闻
│   ├── agent/                  # Agent 模块
│   │   ├── state.py            # AgentState 定义
│   │   ├── tools.py            # 6 个 Tool 定义
│   │   ├── executor.py         # Agent 执行器 (run + stream)
│   │   └── prompts.py          # Agent Prompt
│   ├── observability/          # 可观测性
│   │   └── trace_logger.py     # Trace 存储与查询
│   ├── models/                 # SQLAlchemy 模型
│   │   ├── base.py             # 统一 Base 类
│   │   ├── users.py            # User / UserToken
│   │   ├── news.py             # Category / News
│   │   ├── history.py          # History
│   │   ├── favorite.py         # Favorite
│   │   └── agent_trace.py      # AgentTrace
│   ├── routers/                # API 路由
│   │   ├── news.py             # 新闻 CRUD
│   │   ├── users.py            # 用户系统
│   │   ├── favorite.py         # 收藏
│   │   ├── history.py          # 历史
│   │   ├── session.py          # 会话管理
│   │   ├── ai.py               # 基础 AI
│   │   ├── advanced_ai.py      # 高级 AI (兼容)
│   │   ├── rag.py              # RAG 检索
│   │   └── agent.py            # Agent 对话
│   ├── crud/                   # 数据库操作
│   │   ├── news.py             # 新闻 CRUD + 统计
│   │   ├── users.py            # 用户 CRUD
│   │   ├── favorite.py         # 收藏 CRUD
│   │   └── history.py          # 历史 CRUD
│   ├── schemas/                # Pydantic 模型
│   ├── services/               # 旧版服务 (向后兼容)
│   │   ├── ai_agent.py         # 基础 AI 服务
│   │   └── advanced_ai_agent.py
│   ├── utils/                  # 工具
│   │   ├── auth.py             # JWT 认证
│   │   ├── security.py         # 密码加密
│   │   ├── response.py         # 统一响应格式
│   │   ├── exception.py        # 异常定义
│   │   └── exception_handlers.py
│   ├── config/
│   │   └── db_database.py      # 数据库连接配置
│   ├── tests/                  # 测试
│   │   ├── test_news_api.py    # 新闻 API 测试
│   │   ├── test_ai_api.py      # AI API 测试
│   │   ├── test_rag_api.py     # RAG API 测试
│   │   └── test_agent_api.py   # Agent API 测试
│   ├── main.py                 # 应用入口
│   ├── requirements.txt        # Python 依赖
│   ├── Dockerfile              # 后端容器
│   ├── .env                    # 环境变量 (开发)
│   └── .env.example            # 环境变量模板
│
├── Frontend/xwzx-news/         # Vue 3 前端
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   │   ├── Home.vue        # 首页
│   │   │   ├── AIChat.vue      # AI 助手 (流式对话)
│   │   │   ├── Statistics.vue  # 数据统计
│   │   │   ├── NewsDetail.vue  # 新闻详情
│   │   │   └── ...
│   │   ├── components/         # 公共组件
│   │   ├── store/              # Pinia 状态管理
│   │   ├── router/             # Vue Router
│   │   ├── i18n/               # 国际化
│   │   └── config/
│   │       └── api.js          # API 配置
│   ├── vite.config.js          # Vite 配置 (含代理)
│   ├── Dockerfile              # 前端容器
│   └── nginx.conf              # Nginx 配置
│
├── 02-数据库sql文件/            # SQL 脚本
│   ├── database.sql            # 原始建表脚本
│   └── agent_trace.sql         # Agent Trace 表
│
├── docker-compose.yml          # Docker 编排
└── README.md
```

---

## API 文档

### 基础

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 根路径 |
| `/hello/{name}` | GET | 测试 |

### 新闻 (`/api/news/`)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/news/categories` | GET | 获取新闻分类列表 |
| `/api/news/list` | GET | 新闻列表 (参数: categoryId, page, pageSize) |
| `/api/news/detail` | GET | 新闻详情 (参数: id) |
| `/api/news/statistics/views` | GET | 浏览量统计 (参数: days, 默认14) |
| `/api/news/statistics/hot-news` | GET | 热门新闻排行 (参数: limit, 默认10) |
| `/api/news/statistics/category-views` | GET | 分类浏览量统计 (参数: days, 默认14) |

### 用户 (`/api/user/`)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/user/register` | POST | 用户注册 |
| `/api/user/login` | POST | 用户登录 |
| `/api/user/login/wechat` | GET | 微信登录 (参数: code) |
| `/api/user/info` | GET | 获取用户信息 (需 Token) |
| `/api/user/update` | PUT | 修改用户信息 (需 Token) |
| `/api/user/password` | PUT | 修改密码 (需 Token) |

### 收藏 (`/api/favorite/`)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/favorite/check` | GET | 检查是否收藏 (参数: newsId) |
| `/api/favorite/add` | POST | 添加收藏 |
| `/api/favorite/remove` | DELETE | 取消收藏 (参数: newsId) |
| `/api/favorite/list` | GET | 收藏列表 (参数: page, pageSize) |
| `/api/favorite/clear` | DELETE | 清空收藏 |

### 浏览历史 (`/api/history/`)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/history/check` | GET | 检查历史 (参数: newsId) |
| `/api/history/add` | POST | 添加历史记录 |
| `/api/history/list` | GET | 历史列表 (参数: page, pageSize) |
| `/api/history/delete/{news_id}` | DELETE | 删除历史 |
| `/api/history/clear` | DELETE | 清空历史 |

### 基础 AI (`/api/ai/`)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/ai/health` | GET | 健康检查 |
| `/api/ai/chat` | POST | AI 对话 (messages) |
| `/api/ai/summarize` | POST | 新闻摘要 (content) |
| `/api/ai/sentiment` | POST | 情感分析 (content) |
| `/api/ai/generate-title` | POST | 标题生成 (content) |
| `/api/ai/qa` | POST | 新闻问答 (content + question) |
| `/api/ai/recommend` | POST | 智能推荐 (current_news + limit) |
| `/api/ai/report` | POST | 新闻报告 (news_list) |

### RAG 检索 (`/api/rag/`)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/rag/stats` | GET | 查看索引统计 |
| `/api/rag/index-news` | POST | 索引新闻 (MySQL → Qdrant) |
| `/api/rag/rebuild-index` | POST | 重建全部索引 |
| `/api/rag/query` | POST | RAG 问答，返回 answer + sources |
| `/api/rag/similar-news` | POST | 相似新闻检索 (news_id + top_k) |

### Agent (`/api/agent/`)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/agent/chat` | POST | Agent 对话 (tools_called + sources + trace_id) |
| `/api/agent/chat/stream` | POST | Agent 流式对话 (SSE) |
| `/api/agent/analyze-news` | POST | 分析单篇新闻 (news_id + task) |
| `/api/agent/related-news` | POST | 相关新闻推荐 (news_id + top_k) |
| `/api/agent/trace/{trace_id}` | GET | 获取执行 Trace |

---

## 环境变量

```env
# DeepSeek LLM
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_CHAT_MODEL=deepseek-chat

# DashScope Embedding
DASHSCOPE_API_KEY=your_dashscope_api_key

# MySQL 数据库
DATABASE_URL=mysql+aiomysql://root:password@localhost:3306/news_app?charset=utf8mb4

# JWT
JWT_SECRET_KEY=your_secret_key

# 微信登录 (可选)
WECHAT_APP_ID=your_app_id
WECHAT_APP_SECRET=your_app_secret

# Qdrant (留空 = 内存模式)
QDRANT_URL=
QDRANT_COLLECTION=news_chunks

# 调试模式
DEBUG_MODE=true

# CORS
CORS_ORIGINS=http://localhost:80,http://localhost:5173
```

---

## 本地启动

### 环境要求

- Python 3.11+
- Node.js 18+
- MySQL 8.0
- (可选) Qdrant — 不安装则自动使用内存模式

### 1. 准备数据库

```bash
# 导入 SQL 脚本
mysql -u root -p < 02-数据库sql文件/database.sql
```

### 2. 启动后端

```bash
cd backand
cp .env.example .env
# 编辑 .env，填入 DeepSeek API Key 和 DashScope API Key
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

启动后访问 `http://localhost:8000/docs` 查看 Swagger API 文档。

### 3. 初始化 RAG 索引

```bash
curl -X POST http://localhost:8000/api/rag/index-news
```

### 4. 启动前端

```bash
cd Frontend/xwzx-news
npm install
npm run dev -- --port 80
```

启动后访问 `http://localhost:80`。

---

## Docker 部署

```bash
# 配置环境变量
cp backand/.env.example backand/.env
# 编辑 backand/.env 填入 API Key

# 一键启动
docker-compose up -d

# 访问 http://localhost
```

Docker Compose 服务：

| 服务 | 端口 | 说明 |
|------|------|------|
| backend | 8000 | FastAPI 后端 |
| frontend | 80 | Vue 3 前端 (Nginx) |
| mysql | 3306 | MySQL 8.0 (自动初始化建表) |
| qdrant | 6333 | Qdrant 向量数据库 |

---

## 功能演示

### Demo 1: RAG 新闻问答

```bash
curl -X POST http://localhost:8000/api/rag/query \
  -H "Content-Type: application/json" \
  -d '{"query": "最近人工智能行业有什么趋势？", "top_k": 5}'
```

返回：
```json
{
  "answer": "最近人工智能行业呈现以下趋势：\n1. ...",
  "sources": [
    {
      "news_id": 100,
      "title": "某 AI 公司发布新模型",
      "source": "新华社",
      "category": "科技",
      "publish_time": "2026-05-01",
      "score": 0.95
    }
  ]
}
```

### Demo 2: Agent 工具调用

```bash
curl -X POST http://localhost:8000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "query": "帮我分析新能源车行业的新闻趋势，并推荐相关新闻"}'
```

返回：
```json
{
  "answer": "新能源车行业近期有以下趋势...",
  "intent": "趋势分析",
  "tools_called": ["search_news", "recommend_related_news"],
  "sources": [
    {"news_id": 200, "title": "新能源车出口增长", "source": "经济日报"}
  ],
  "trace_id": "abc12345",
  "error": null
}
```

### Demo 3: 流式对话 (SSE)

```bash
curl -X POST http://localhost:8000/api/agent/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"query": "最近科技行业有什么重要新闻？"}'
```

SSE 事件流：
```
data: {"type":"intent","intent":"搜索新闻"}
data: {"type":"tool_start","tool":"search_news"}
data: {"type":"tool_done","tool":"search_news"}
data: {"type":"token","content":"最近"}
data: {"type":"token","content":"科技行业"}
data: {"type":"token","content":"有以下重要新闻..."}
data: {"type":"done","intent":"搜索新闻","tools_called":["search_news"],"sources":[...],"trace_id":"abc123"}
```

### Demo 4: 查看执行 Trace

```bash
curl http://localhost:8000/api/agent/trace/abc12345
```

返回：
```json
{
  "trace_id": "abc12345",
  "query": "帮我分析新能源车行业的新闻趋势...",
  "intent": "趋势分析",
  "tools_called": ["search_news", "recommend_related_news"],
  "sources": [...],
  "answer": "...",
  "latency_ms": 15200,
  "created_at": "2026-05-20T12:00:00"
}
```

---

## 测试

```bash
cd backand
pytest tests/ -v
```

测试覆盖：

| 测试文件 | 内容 |
|---------|------|
| `test_ai_api.py` | AI 健康检查、根路径 |
| `test_news_api.py` | 新闻分类、列表、详情、热门 |
| `test_rag_api.py` | RAG 统计、索引、查询、分类过滤、相似新闻 |
| `test_agent_api.py` | Agent 对话、工具调用、流式输出、Trace |

---

## 简历定位

**NewsMind: 基于 RAG 与 Tool-Calling Agent 的智能新闻分析系统**

- 基于 **FastAPI + Vue 3 + DeepSeek** 构建全栈智能新闻资讯系统，支持新闻浏览、收藏、AI 对话、摘要生成、情感分析和趋势分析
- 基于 **LangChain + Qdrant** 构建新闻 RAG 检索管线，实现新闻向量化存储、metadata 过滤和来源引用，提升新闻问答的准确性与可解释性
- 基于 **LangGraph** 实现新闻分析 Agent，将新闻搜索、RAG 检索、情感分析、实体提取和相关推荐封装为 6 个 Tool，支持复杂新闻问题的多步骤分析与回答生成
- 基于 **FastAPI SSE** 实现大模型流式响应，Token 级逐步输出，并记录 Agent 执行链路（意图/工具/来源/耗时）用于调试与效果优化

---

## License

MIT
