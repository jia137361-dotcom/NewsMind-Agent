import asyncio
from sqlalchemy.ext.asyncio import create_async_engine

async def test_connection():
    try:
        # 测试数据库连接
        engine = create_async_engine('mysql+aiomysql://root:123456@localhost:3306/news_app?charset=utf8mb4')
        async with engine.begin() as conn:
            print('数据库连接成功')
        await engine.dispose()
    except Exception as e:
        print(f'数据库连接失败: {e}')

if __name__ == '__main__':
    asyncio.run(test_connection())