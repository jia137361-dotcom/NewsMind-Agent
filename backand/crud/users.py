import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.users import User, UserToken
from schemas.users import UserRequest
from utils import security


async def get_user_by_username(db: AsyncSession,username: str):
    query=select(User).where(User.username==username)
    result=await db.execute(query)
    return result.scalar_one_or_none()
async def create_user(db: AsyncSession,user_data:UserRequest):
    hashed_password=security.get_hash_password(user_data.password)
    user=User(username=user_data.username,password=hashed_password)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user
async def create_token(db: AsyncSession,user_id: int):
    token=str(uuid.uuid4())
    expires_at=datetime.now()+timedelta(days=7)
    query=select(UserToken).where(UserToken.user_id==user_id)
    result=await db.execute(query)
    user_token=result.scalar_one_or_none()
    if user_token:
        user_token.token=token
        user_token.expires_at=expires_at
        await db.commit()
    else:
        user_token=UserToken(user_id=user_id,token=token,expires_at=expires_at)
        db.add(user_token)
        await db.commit()
    return token

async def authenticate_user(db: AsyncSession,username: str,password: str):
    user=await get_user_by_username(db,username)
    if not user:
        return None
    if not user.password or not user.password.strip():
        return None
    try:
        if not security.verify_password(password,user.password):
            return None
    except Exception:
        return None
    return user

#根据token来查询用户：验证token>查询用户
async def get_user_by_token(db: AsyncSession,token: str):
    query=select(UserToken).where(UserToken.token==token)
    result=await db.execute(query)
    db_token=result.scalar_one_or_none()#数据库token
    if not db_token or db_token.expires_at<datetime.now():
        return None
    query=select(User).where(User.id==db_token.user_id)
    result=await db.execute(query)
    return result.scalar_one_or_none()
#更新用户信息
async def update_user(db: AsyncSession,username: str,user_data: UserRequest):
    query=update( User).where(User.username==username).values(**user_data.model_dump(
        exclude_unset= True,#只导出用户提供的字段
        exclude_none= True#忽略空字段
    ))
    result=await db.execute(query)
    await db.commit()
    #检查更新
    if result.rowcount==0:
        raise HTTPException(status_code=404,detail="用户不存在")
    #获取一下更新后的用户
    update_user=await get_user_by_username(db,username)
    return update_user
#修改密码：验证密码>新密码加密>更新密码
async def change_password(db: AsyncSession,user:User,old_password: str,new_password: str):
    if not security.verify_password(old_password,user.password):
        return False
    hashed_new_pwd=security.get_hash_password(new_password)
    user.password=hashed_new_pwd
    #更新:由SQLAlchemy真正接管这个User对象，确保可以commmit
    #规避 session 过期或关闭导致的不能提交的问题
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return True
async def get_user_by_openid(db: AsyncSession, openid: str):
    """通过微信 OpenID 查找用户"""
    query = select(User).where(User.openid == openid)
    result = await db.execute(query)
    return result.scalar_one_or_none()

async def create_user_with_openid(db: AsyncSession, openid: str, username: str):
    """创建微信登录用户"""
    user = User(username=username, openid=openid, password="") # 微信登录用户无密码
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user