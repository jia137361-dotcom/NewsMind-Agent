# 这段代码导入了必要的模块和类，用于在异步环境下操作数据库
# AsyncSession: SQLAlchemy 的异步会话对象，用于执行数据库操作
# select: SQLAlchemy 的核心查询构造器，用于构建 SELECT 查询语句
# Category: 从 models.news 模块导入的新闻分类模型类，代表数据库中的分类表
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update, desc

from models.news import Category,News

async def get_categories(db: AsyncSession, skip: int = 0, limit: int = 100):
    # 获取新闻分类列表
    stmt=select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()
async def get_news_list(db: AsyncSession, category_id: int | None = None, skip: int = 0, limit: int = 100):
    stmt = select(News)
    if category_id is not None:
        stmt = stmt.where(News.category_id == category_id)
    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()
async def get_news_count(db: AsyncSession,category_id:int):
    stmt=select(func.count(News.id)).where(News.category_id==category_id)
    result = await db.execute(stmt)
    return result.scalar_one()
async def get_news_detail(db: AsyncSession,news_id:int):
    stmt=select(News).where(News.id==news_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
async def increase_views(db: AsyncSession,news_id:int):
    stmt=update(News).where(News.id==news_id).values(views=News.views+1)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount>0
async def get_related_news(db: AsyncSession,news_id:int,category_id:int, limit:int=5):
    stmt=(select(News).where(News.category_id==category_id,News.id!=news_id)
          .order_by(News.publish_time.desc()).limit(limit))
    result=await db.execute(stmt)
    related_news=result.scalars().all()
    return [{
        "id":news_detail.id,
        "title":news_detail.title,
        "image":news_detail.image,
        "author":news_detail.author,
        "publishTime":news_detail.publish_time,
        "categoryId":news_detail.category_id,
        "views":news_detail.views
    }for news_detail in related_news]
async def get_views_statistics(
        db:AsyncSession,days:int=14
):
    """
    参数说明：
    - db: 异步数据库会话对象，用于执行数据库查询
    - days: 统计的天数范围，默认7天

    返回数据结构：
    - daily_views: 每日浏览量数组，每个元素包含日期和浏览量
    - total_views: 总浏览量
    - avg_views: 平均每日浏览量
    - trend: 趋势（上升 / 下降 / 持平）
    """
    # 计算起始日期
    end_date=datetime.now()
    start_date=end_date-timedelta(days=days)
    # 查询指定时间范围内发布的新闻及其浏览量
    stmt=select(News).where(News.publish_time >= start_date).order_by(News.publish_time.asc())
    result=await db.execute(stmt)
    news_list=result.scalars().all()
    #按日期分组统计浏览量
    daily_data = {}
    for news_item in news_list:
        # 提取日期部分（不包含时分秒）
        date_key = news_item.publish_time.strftime('%Y-%m-%d')
        if date_key not in daily_data:
            daily_data[date_key] = 0
        daily_data[date_key] += news_item.views

    # 生成完整的日期序列（包含没有数据的日期）
    daily_views=[]
    current_date=start_date
    while current_date <= end_date:
        date_str=current_date.strftime('%Y-%m-%d')
        daily_views.append({
        "date":date_str,
        "views":daily_data.get(date_str,0)})
        current_date+=timedelta(days=1)
        # 计算总浏览量和平均值
    total_views=sum(item['views']for item in daily_views)
    avg_views=round(total_views/days,2) if days>0 else 0
        # 计算趋势（比较前后半段的平均值
    half_point = len(daily_views) // 2
    first_half_avg = sum(item['views'] for item in daily_views[:half_point]) / half_point if half_point > 0 else 0
    second_half_avg = sum(item['views'] for item in daily_views[half_point:]) / (len(daily_views) - half_point) if (len(daily_views) - half_point) > 0 else 0
    if second_half_avg > first_half_avg * 1.1:
        trend="上升"
    elif second_half_avg < first_half_avg * 0.9:
        trend="下降"
    else:
        trend="持平"
    return {
        "dailyViews": daily_views,
        "totalViews": total_views,
        "avgViews": avg_views,
        "trend": trend,
        "period": f"最近{days}天"
    }
async def get_hot_news(db:AsyncSession,limit:int=10):
    """
       获取热门新闻排行榜

       参数说明：
       - db: 异步数据库会话对象
       - limit: 返回的热门新闻数量，默认10条

       返回：按浏览量降序排列的新闻列表
       """
    stmt=select(News).order_by(News.views.desc()).limit(limit)
    result=await db.execute(stmt)
    hot_news=result.scalars().all()
    return [{
        "id":news_detail.id,
        "title":news_detail.title,
        "image":news_detail.image,
        "author":news_detail.author,
        "publishTime":news_detail.publish_time,
        "categoryId":news_detail.category_id,
        "views":news_detail.views
    }for news_detail in hot_news]


async def get_category_views_statistics(db: AsyncSession, days: int = 14):
    """
    获取各分类的浏览量统计

    参数说明：
    - db: 异步数据库会话对象
    - days: 统计天数范围

    返回：每个分类的浏览量统计信息
    """
    # 关联查询新闻和分类表
    stmt =((select(
        Category.name.label('category_name'),
        func.count(News.id).label('news_count'),
        func.sum(News.views).label('total_views'),
        func.avg(News.views).label('avg_views')
    )
    .join( Category, Category.id == News.category_id))
    .where(News.publish_time >= datetime.now() - timedelta(days=days))
    .group_by(Category.name)
    .order_by(desc(func.sum(News.views)))
    )
    result = await db.execute(stmt)
    rows=result.all()
    category_stats=[]
    for row in rows:
        category_stats.append({
            "categoryName":row.category_name,
            "newsCount":row.news_count,
            "totalViews":row.total_views or 0,
            "avgViews":round(float(row.avg_views or 0),2)

        })
    return {
        "categories": category_stats,
        "period": f"最近{days}天"
    }

