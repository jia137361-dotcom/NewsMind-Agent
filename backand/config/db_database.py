import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession, create_async_engine

load_dotenv()

# 数据库连接
ASYNC_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+aiomysql://root:123456@localhost:3306/news_app?charset=utf8mb4"
)
#创建引擎
async_engine=create_async_engine(
    ASYNC_DATABASE_URL,#数据库连接地址
    echo=True,#打印日志
    pool_size=20,#连接池大小20
    max_overflow=20) #20个连接池溢出后，再创建的连接数)
#创建异步会话工厂
AsyncSessionLocal=async_sessionmaker(
    bind=async_engine,#绑定引擎
    class_=AsyncSession,#异步会话类
    expire_on_commit=False)#提交后，session不关闭
#创建数据库连接
async def get_db():
    async with AsyncSessionLocal() as session:#使用with语句创建数据库连接
        try:
            yield session#返回session
            await session.commit()#提交
        except Exception :
            await session.rollback()#回滚
            raise
        finally:
            await session.close()#关闭连接

