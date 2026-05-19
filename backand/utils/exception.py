

import os
import traceback
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette import status

# 开发模式：返回详细错误信息 / 生产模式：返回简化错误信息
DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"

async def http_exception_handler(request:Request,exc:HTTPException):
    return JSONResponse(
        status_code=exc.status_code,#状态码
        content={
            "code":exc.status_code,
            "message":exc.detail,
            "data":None
        }
    )
async def integrity_error_handler(request:Request,exc:IntegrityError):
    error_msg=str(exc.orig)#获取错误信息
    if "username_UNIQUE" in error_msg or "Duplicate entry" in error_msg:
        detail="用户已存在"
    elif "FOREIGN KEY" in error_msg:
        detail="关联数据不存在"
    else:
        detail="数据库约束冲突，请检查输入"
    #开发模式下返回详细错误信息
    error_data=None
    if DEBUG_MODE:
        error_data={
            "error_type":"IntegrityError",
            "error_detail":error_msg,
            "path":str(request.url)
        }
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "code":400,
            "message":detail,
            "data":error_data
        }
    )
async def sqlalchemy_error_handler(request:Request,exc:SQLAlchemyError):
    error_data=None
    if DEBUG_MODE:
        error_data={
            "error_type":type(exc).__name__,
            "error_detail":str( exc),
            "traceback":traceback.format_exc(),#格式化异常现象成字符串
            "path":str(request.url)
        }
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code":500,
            "message":"数据库错误，请检查输入",
            "data":error_data
        }
    )
async def general_exception_handler(request:Request,exc:Exception):
    error_data=None
    if DEBUG_MODE:
        error_data={
            "error_type":type(exc).__name__,
            "error_detail":str(exc),
            "traceback":traceback.format_exc(),
            "path":str(request.url)
        }
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code":500,
            "message":"服务器错误，请稍后再试",
            "data":error_data
        }
    )
