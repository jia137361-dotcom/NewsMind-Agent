import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_database import get_db
from crud import users
from models.users import User

from schemas.users import UserRequest, UserAuthResponse, UserInfoResponse, UserUpdateRequest, UserChangePasswordRequest
from utils.auth import get_current_user
from utils.response import success_response

router=APIRouter(prefix="/api/user",tags=["user"])



@router.get("/login/wechat")
async def wechat_login(
        request: Request,
        code: str = Query(..., description="前端传来的微信授权 code"),
        db: AsyncSession = Depends(get_db)
):
    """微信登录接口"""

    # 1. 填入你截图中的测试号信息
    APP_ID = "wx137c5d80520307f1"
    APP_SECRET = "ae6e244a160ded711c938279ac985f1d"

    # 2. 用 code 换取 openid
    url = f"https://api.weixin.qq.com/sns/oauth2/access_token?appid={APP_ID}&secret={APP_SECRET}&code={code}&grant_type=authorization_code"

    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        wx_data = response.json()

        # 检查是否有错误
        if "openid" not in wx_data:
            raise HTTPException(status_code=500, detail=f"微信登录失败: {wx_data}")

        openid = wx_data["openid"]

        # 3. 根据 openid 查找用户 (需要在 crud/users.py 中实现 get_user_by_openid)
        # 这里假设你已经实现了该方法，如果没有，需要去 crud 添加
        user = await users.get_user_by_openid(db, openid)

        if not user:
            # 如果用户不存在，自动注册一个新用户
            # 注意：你需要确保 crud/users.py 里的 create_user 支持只传 openid 或 username 自动生成
            fake_username = f"wx_{openid[:8]}"
            # 这里简化处理，实际应根据需求完善 create_user 逻辑
            user = await users.create_user_with_openid(db, openid, fake_username)

        # 4. 生成 Token
        token = await users.create_token(db, user.id)

        # 检查是否有会话ID
        session_id = request.query_params.get('session_id')
        print(f"微信登录接口收到的会话ID: {session_id}")
        if session_id:
            # 创建会话
            from routers.session import login_sessions
            from datetime import datetime
            login_sessions[session_id] = {
                "token": token,
                "user_info": UserInfoResponse.model_validate(user).model_dump(),
                "created_at": datetime.utcnow().isoformat()
            }
            print(f"会话已创建: {session_id}")
            print(f"当前会话数量: {len(login_sessions)}")

        return success_response(
            message="微信登录成功",
            data=UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
        )


@router.get("/login/wechat/test")
async def wechat_login_test(
        db: AsyncSession = Depends(get_db)
):
    """模拟微信登录接口（测试用）"""

    # 模拟微信用户信息
    openid = "test_openid_123456"
    fake_username = "wx_test_user"

    # 根据 openid 查找用户
    user = await users.get_user_by_openid(db, openid)

    if not user:
        # 如果用户不存在，自动注册一个新用户
        user = await users.create_user_with_openid(db, openid, fake_username)

    # 生成 Token
    token = await users.create_token(db, user.id)

    return success_response(
        message="微信登录成功",
        data=UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
    )
@router.post("/register")
async def register(user_data:UserRequest,db:AsyncSession=Depends(get_db)):
    existing_user=await users.get_user_by_username(db,user_data.username)
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="用户已存在")
    user=await users.create_user(db,user_data)
    token=await users.create_token(db,user.id)
    # return{
    #     "code":200,# 状态码
    #     "message":"注册成功",
    #     "data":{
    #         "token":token,
    #         "userInfo":{
    #             "id":user.id,
    #             "username":user.username,
    #             "bio":user.bio,
    #             "avatar":user.avatar
    #         }
    #     }
    # }
    response_data=UserAuthResponse(token=token,user_info=UserInfoResponse.model_validate( user))
    return success_response(message="注册成功",data=response_data)
@router.post("/login")
async def login(user_data:UserRequest,db:AsyncSession=Depends(get_db)):
    user=await users.authenticate_user(db,user_data.username,user_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="用户名或密码错误")
    token=await users.create_token(db,user.id)
    response_data=UserAuthResponse(token=token,user_info=UserInfoResponse.model_validate( user))
    return success_response(message="登录成功了",data=response_data)
@router.get("/info")
async def get_user_info(user:User=Depends(get_current_user)):
    return success_response(message="获取用户信息成功",data=UserInfoResponse.model_validate( user))
#修改用户信息：验证token》更新（用户输入数据put提交》请求体参数》定义pydantic模型类）》响应结果
#参数：用户输入的+验证token的+db（调用更新方法）
@router.put("/update")
async def update_user_info(user_data:UserUpdateRequest,user:User=Depends(get_current_user),db:AsyncSession=Depends(get_db)):
    user=await users.update_user(db,user.username,user_data)
    return success_response(message="更新用户信息成功",data=UserInfoResponse.model_validate( user))

@router.put("/password")
async def update_password(
        password_data:UserChangePasswordRequest,
        user:User=Depends(get_current_user),
        db:AsyncSession=Depends(get_db)):
    res_change_pwd=await users.change_password(db,user,password_data.old_password,password_data.new_password)
    if not res_change_pwd:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,detail="密码修改失败")
    return success_response(message="修改密码成功")