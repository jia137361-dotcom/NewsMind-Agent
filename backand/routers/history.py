

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_database import get_db
from crud import history
from models.users import User
from schemas.history import HistoryCheckResponse, HistoryAddRequest, HistoryListResponse,  \
    HistoryNewsItemResponse
from utils.auth import get_current_user
from utils.response import success_response

router=APIRouter(prefix="/api/history",tags=["history"])
@router.get("/check")
async def check_history(news_id:int=Query(...,alias="newsId"),
                        user:User=Depends(get_current_user),db:AsyncSession=Depends(get_db)):
    is_history=await history.is_news_history(db,user.id,news_id)
    return success_response(message="检查历史记录成功",data=HistoryCheckResponse(isHistory=is_history))
@router.post("/add")
async def add_history(
        data:HistoryAddRequest,
        user:User=Depends(get_current_user),
        db:AsyncSession=Depends(get_db)
):
    result=await history.add_news_history(db, user.id,data.news_id )
    return success_response(message="添加历史记录成功",data=result)
# @router.get("/list")
# async def get_history_list(
#         page:int=Query(1,ge=1),
#         page_size:int=Query(10,ge=1,le=100,alias="pageSize"),
#         user:User=Depends(get_current_user),
#         db:AsyncSession=Depends(get_db)
# ):
#     rows,total=await history.get_history_list(db,user.id,page,page_size)
#     history_list=[HistoryNewsItemResponse.model_validate({
#         **news.__dict__,
#         "view_time": view_time,
#         "history_id": history_id
#
#         })for news,view_time,history_id in rows ]
#     has_more=total>page*page_size
#     data=HistoryListResponse(list=history_list,total=total,hasMore=has_more)
#     return success_response(data=data)

@router.get("/list")
async def get_history_list(page: int = Query(1, ge=1),
                           page_size: int = Query(10, ge=1, le=100, alias="pageSize"),
                           user: User = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    """
    获取历史记录列表
    """
    rows, total = await history.get_history_list(db, user.id, page, page_size)

    has_more = total > page * page_size

    history_list = [HistoryNewsItemResponse.model_validate({
        **news.__dict__,
        "view_time": view_time,
        "history_id": history_id
    }) for news, view_time, history_id in rows]

    data = HistoryListResponse(list=history_list, total=total, hasMore=has_more)

    return success_response(data=data)
@router.delete("/delete/{news_id}")
async def delete_history(
        news_id:int,
        user:User=Depends(get_current_user),
        db:AsyncSession=Depends(get_db)

):
    result=await history.delete_history(db,user.id,news_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="历史记录不存在")
    return success_response(message="删除历史记录成功")
@router.delete("/clear")
async def clear_history(
        user:User=Depends(get_current_user),
        db:AsyncSession=Depends(get_db)
):
    result=await history.remove_all_history(db,user.id)
    return success_response(message="清空历史记录成功")