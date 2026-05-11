
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from models import history
from models.history import History
from models.news import News


async def is_news_history(
        db:AsyncSession,
        user_id: int,
        news_id: int
):
    stmt=select(History).where(History.user_id==user_id,History.news_id==news_id)
    result=await db.execute(stmt)
    return result.scalar_one_or_none() is not None


async def add_news_history(
        db:AsyncSession,
        user_id:int,
        news_id:int,
):
    history=History(user_id=user_id,news_id=news_id)
    db.add(history)
    await db.commit()
    await db.refresh(history)
    return history
# async def get_history_list(
#         db:AsyncSession,
#         user_id:int,
#         page:int=1,
#         page_size:int=10,
#
# ):
#     count_query=select(func.count()).where(History.user_id==user_id)
#     count_result=await db.execute(count_query)
#     total=count_result.scalar_one()
#     offset=(page-1)*page_size
#     query=(select(News,History.view_time.label("view_time"),History.id.label("history_id"))
#            .join(History,History.news_id==News.id)
#            .where(History.user_id==user_id)
#            .order_by(History.view_time.desc())
#            .offset(offset).limit(page_size)
#            )
#     result=await db.execute(query)
#     rows=result.all()
#     return rows,total
async def get_history_list(db: AsyncSession, user_id: int, page: int = 1, page_size: int = 10):
    offset = (page - 1) * page_size
    count_query = select(func.count(History.id)).where(History.user_id == user_id)
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    query = (select(News, History.view_time.label("view_time"), History.id.label("history_id"))
             .join(History, History.news_id == News.id)
             .where(History.user_id == user_id)
             .order_by(History.view_time.desc())
             .offset(offset).limit(page_size))

    result = await db.execute(query)
    rows = result.all()
    return rows, total
async def delete_history(
        db:AsyncSession,
        user_id:int,
        news_id:int

):
    stmt=delete(History).where(History.user_id==user_id,History.news_id==news_id)
    result=await db.execute(stmt)
    await db.commit()
    return result.rowcount>0
async def remove_all_history(
        db:AsyncSession,

        user_id:int
):
    stmt=delete(History).where(History.user_id==user_id)
    result=await db.execute(stmt)
    await db.commit()
    return result.rowcount or 0