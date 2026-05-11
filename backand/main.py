from fastapi import FastAPI
from routers import news, users, favorite, history, session, ai, advanced_ai
from fastapi.middleware.cors import CORSMiddleware

from utils.exception_handlers import register_exception_handlers


app = FastAPI()
register_exception_handlers( app )
app.add_middleware(
    CORSMiddleware,

    allow_origins=["*"],#允许所有源访问
    allow_credentials=True,#允许携带cookie
    allow_methods=["*"],#允许所有方法
    allow_headers=["*"],#允许所有头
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