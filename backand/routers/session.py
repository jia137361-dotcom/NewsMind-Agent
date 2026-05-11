from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime

from config.db_database import get_db

router = APIRouter(prefix="/api/session", tags=["session"])

# 会话存储（使用内存存储，实际项目中可以使用Redis）
login_sessions = {}


@router.post("/create/{session_id}")
async def create_session(session_id: str, token: str, user_info: dict):
    """创建登录会话"""
    login_sessions[session_id] = {
        "token": token,
        "user_info": user_info,
        "created_at": datetime.utcnow().isoformat()
    }
    return {"code": 200, "message": "会话创建成功"}


@router.get("/check/{session_id}")
async def check_session(session_id: str):
    """检查会话状态"""
    session = login_sessions.get(session_id)
    if session:
        return {
            "code": 200,
            "message": "会话有效",
            "data": {
                "token": session["token"],
                "user_info": session["user_info"]
            }
        }
    else:
        return {"code": 404, "message": "会话不存在"}


@router.delete("/delete/{session_id}")
async def delete_session(session_id: str):
    """删除会话"""
    if session_id in login_sessions:
        del login_sessions[session_id]
        return {"code": 200, "message": "会话删除成功"}
    else:
        return {"code": 404, "message": "会话不存在"}
