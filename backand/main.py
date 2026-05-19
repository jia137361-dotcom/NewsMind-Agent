from dotenv import load_dotenv
load_dotenv()

import os
from fastapi import FastAPI
from routers import news, users, favorite, history, session, ai, advanced_ai, rag, agent
from fastapi.middleware.cors import CORSMiddleware

from utils.exception_handlers import register_exception_handlers


app = FastAPI(title="NewsMind API", version="1.0.0")
register_exception_handlers(app)

# CORS 配置 — 从环境变量读取允许的来源
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:80")
allow_origins = [origin.strip() for origin in cors_origins.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}
app.include_router(news.router)
app.include_router(users.router)
app.include_router(favorite.router)
app.include_router(history.router)
app.include_router(session.router)
app.include_router(ai.router)
app.include_router(advanced_ai.router)
app.include_router(rag.router)
app.include_router(agent.router)