from fastapi import APIRouter, Depends, Query, HTTPException

from sqlalchemy.ext.asyncio import AsyncSession

from config.db_database import get_db
from crud import news

router=APIRouter(prefix="/api/news",tags=["news"])
@router.get("/categories")
async def get_categories(skip:int=0,limit:int=100,db:AsyncSession=Depends(get_db)):
    # 获取新闻分类列表
    categories=await news.get_categories(db,skip,limit)
    return{
        "code":200,
        "message":"success",
        "data":categories
    }





@router.get("/list")
async def get_news_list(
        category_id:int=Query(...,alias="categoryId"), # 获取新闻列表
        page:int=1,# 页码
        page_size:int=Query(10,alias="pageSize",le=100),# 每页数量
        db:AsyncSession=Depends(get_db)
):
    offset=(page-1)*page_size
    news_list=await news.get_news_list(db,category_id,offset,page_size)
    total=await news.get_news_count(db,category_id)# 获取新闻总数
    has_more=(offset+len(news_list))< total
    return {
        "code":200,
        "message":"获取新闻列表成功",
        "data":{
            "list":news_list,
            "total":total,
            "hasMore":has_more
        }
    }

@router.get("/detail")
async def get_news_detail(news_id: int = Query(..., alias="id"), db: AsyncSession = Depends(get_db)):
    news_detail=await news.get_news_detail(db,news_id)
    if not news_detail:
        raise HTTPException(status_code=404,detail="新闻不存在")
    views_res=await news.increase_views(db,news_detail.id)
    if not views_res:
        raise HTTPException(status_code=404,detail="新闻不存在")
    related_news=await news.get_related_news(db,news_detail.id,news_detail.category_id)
    return {
        "code": 200,
        "message": "success",
        "data":{
            "id":news_detail.id,
            "title":news_detail.title,
            "content":news_detail.content,
            "image":news_detail.image,
            "author":news_detail.author,
            "publishTime":news_detail.publish_time,
            "categoryId":news_detail.category_id,
            "views":news_detail.views,
            "relatedNews":related_news
        }
    }
@router.get("/statistics/views")
async def get_news_views_statistics(
        days: int=Query(14,alias="days",ge=1,le=90,description="统计天数"),
        db:AsyncSession=Depends(get_db)):
    """
       获取浏览量统计数据
       :param days: 统计最近多少天的数据
       :param db: 数据库会话
       :return: 浏览量统计信息
       """
    statistics=await news.get_views_statistics(db,days)
    return {
        "code":200,
        "message":"获取浏览量统计成功",
        "data":statistics
    }
@router.get("/statistics/hot-news")
async def get_hot_news(
        limit:int=Query(10,alias="limit",ge=1,le=50,description="返回热门新闻数量"),
        db:AsyncSession=Depends(get_db)):
    hot_news=await news.get_hot_news(db,limit)
    return {
        "code":200,
        "message":"获取热门新闻成功",
        "data":hot_news
    }

@router.get("/statistics/category-views")
async def get_category_views_statistics(
        days:int=Query(14,alias="days",ge=1,le=90,description="统计天数"),
        db:AsyncSession=Depends(get_db)
):
    category_stats = await news.get_category_views_statistics(db, days)
    return {
        "code": 200,
        "message": "获取分类浏览量统计成功",
        "data": category_stats
    }

