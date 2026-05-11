<template>
  <div class="login-page">
    <van-nav-bar
      title="用户登录"
      left-arrow
      @click-left="onClickLeft"
      fixed
    />

    <div class="login-container">
      <div class="login-logo">
        <van-image
          width="80"
          height="80"
          src="https://fastly.jsdelivr.net/npm/@vant/assets/cat.jpeg"
          round
        />
        <h2>新闻资讯</h2>
      </div>

      <van-form @submit="onSubmit" class="login-form">
        <van-cell-group inset>
          <van-field
            v-model="username"
            name="username"
            label="用户名"
            placeholder="请输入用户名"
            :rules="[{ required: true, message: '请填写用户名' }]"
          />
          <van-field
            v-model="password"
            type="password"
            name="password"
            label="密码"
            placeholder="请输入密码"
            :rules="[{ required: true, message: '请填写密码' }]"
          />
        </van-cell-group>

        <div class="submit-btn">
          <van-button round block type="primary" native-type="submit" size="large">
            登录
          </van-button>
        </div>

        <!-- 新增：微信一键登录按钮 -->
        <div class="submit-btn">
          <van-button round block type="success" size="large" @click="handleWechatLogin">
            <van-icon name="wechat" size="18" /> 微信一键登录
          </van-button>
        </div>

        <!-- 新增：模拟微信登录按钮（测试用） -->
        <div class="submit-btn">
          <van-button round block type="info" size="large" @click="handleWechatTestLogin">
            <van-icon name="star" size="18" /> 模拟微信登录
          </van-button>
        </div>

        <div class="login-tips">
          <p>测试账号：admin</p>
          <p>测试密码：123456</p>
        </div>
      </van-form>
    </div>

    <!-- 微信二维码弹窗 -->
    <van-popup v-model:show="showQRCode" round closeable style="padding: 20px;">
      <div class="qr-code-container">
        <h3 style="text-align: center; margin-bottom: 15px;">微信扫码登录</h3>
        <p style="text-align: center; color: #666; font-size: 14px; margin-bottom: 20px;">
          请使用<span style="color: #07C160; font-weight: bold;">微信</span>扫描二维码
        </p>
        <div style="text-align: center;">
          <img v-if="qrCodeDataUrl" :src="qrCodeDataUrl" style="width: 200px; height: 200px;" />
        </div>
        <p style="text-align: center; color: #999; font-size: 12px; margin-top: 15px;">
          二维码有效期5分钟
        </p>
        <p style="text-align: center; color: #ff6b6b; font-size: 12px; margin-top: 10px;">
          提示：请使用微信APP扫码，不要用浏览器扫码
        </p>
      </div>
    </van-popup>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { showToast } from 'vant';
import { useUserStore } from '../store/user';
import axios from 'axios';
import { apiConfig } from '../config/api';
import QRCode from 'qrcode';

const router = useRouter();
const userStore = useUserStore();

const username = ref('');
const password = ref('');
const showQRCode = ref(false);
const qrCodeDataUrl = ref('');

// 页面加载时检查是否带有微信返回的 code
onMounted(async () => {
  const code = new URLSearchParams(window.location.search).get('code');
  const session_id = new URLSearchParams(window.location.search).get('session_id');
  if (code) {
    showToast({
      type: 'loading',
      message: '微信登录中...',
      forbidClick: true,
      duration: 0
    });
    try {
      const params = { code };
      if (session_id) {
        params.session_id = session_id;
      }
      const res = await axios.get(`${apiConfig.baseURL}/api/user/login/wechat`, {
        params: params
      });
      console.log('微信登录接口调用参数:', params);
      if (res.data.code === 200) {
        // 登录成功，保存 token 并跳转
        await userStore.loginWithToken(res.data.data.token, res.data.data.userInfo);
        showToast({ type: 'success', message: '登录成功' });
        router.push('/home');
      }
    } catch (err) {
      console.error('微信登录失败', err);
      showToast({ type: 'fail', message: '微信登录失败，请重试' });
    }
  }
});

// 轮询检查登录状态
const startPolling = (sessionId) => {
  let pollingInterval;
  let attempts = 0;
  const maxAttempts = 60; // 60秒后超时

  const checkLoginStatus = async () => {
    attempts++;
    console.log('轮询检查第', attempts, '次，会话ID:', sessionId);
    if (attempts > maxAttempts) {
      clearInterval(pollingInterval);
      showToast({ type: 'fail', message: '登录超时，请重试' });
      showQRCode.value = false;
      return;
    }

    try {
      // 向服务器检查会话状态
      console.log('请求会话状态:', `${apiConfig.baseURL}/api/session/check/${sessionId}`);
      const response = await axios.get(`${apiConfig.baseURL}/api/session/check/${sessionId}`);
      console.log('会话状态响应:', response.data);
      if (response.data.code === 200 && response.data.data) {
        // 登录成功，保存token并跳转
        const { token, user_info } = response.data.data;
        await userStore.loginWithToken(token, user_info);
        
        clearInterval(pollingInterval);
        showToast({ type: 'success', message: '登录成功' });
        showQRCode.value = false;
        router.push('/home');
      }
    } catch (error) {
      console.error('检查登录状态失败:', error);
    }
  };

  // 每1秒检查一次
  pollingInterval = setInterval(checkLoginStatus, 1000);
};

// 微信登录 - 生成二维码
const handleWechatLogin = async () => {
  // 生成一个唯一的会话ID
  const sessionId = Date.now().toString(36) + Math.random().toString(36).substr(2);
  
  // 替换为你的微信测试号 AppID
  const appid = 'wx137c5d80520307f1';
  // 授权后回调的地址（使用固定地址，与微信测试号配置一致，不带端口）
  const redirectUri = encodeURIComponent(`http://192.168.21.48/login?session_id=${sessionId}`);
  console.log('回调地址:', redirectUri);

  // 生成微信授权链接
  const wechatAuthUrl = `https://open.weixin.qq.com/connect/oauth2/authorize?appid=${appid}&redirect_uri=${redirectUri}&response_type=code&scope=snsapi_userinfo#wechat_redirect`;

  console.log('微信授权链接:', wechatAuthUrl);
  console.log('回调地址:', decodeURIComponent(redirectUri));

  try {
    // 使用qrcode库生成二维码
    qrCodeDataUrl.value = await QRCode.toDataURL(wechatAuthUrl, {
      width: 200,
      height: 200,
      margin: 2,
      color: {
        dark: '#000000',
        light: '#ffffff'
      }
    });

    // 显示二维码弹窗
    showQRCode.value = true;

    // 开始轮询检查登录状态
    console.log('开始轮询会话状态，会话ID:', sessionId);
    startPolling(sessionId);
    console.log('轮询已启动');

  } catch (error) {
    console.error('生成二维码失败:', error);
    showToast({ type: 'fail', message: '生成二维码失败' });
  }
};

// 模拟微信登录（测试用）
const handleWechatTestLogin = async () => {
  showToast({
    type: 'loading',
    message: '模拟微信登录中...',
    forbidClick: true,
    duration: 0
  });
  try {
    const res = await axios.get(`${apiConfig.baseURL}/api/user/login/wechat/test`);
    if (res.data.code === 200) {
      // 登录成功，保存 token 并跳转
      await userStore.loginWithToken(res.data.data.token, res.data.data.userInfo);
      showToast({ type: 'success', message: '登录成功' });
      router.push('/home');
    }
  } catch (err) {
    console.error('模拟微信登录失败', err);
    showToast({ type: 'fail', message: '登录失败，请重试' });
  }
};

// 账号密码登录
const onSubmit = async (values) => {
  showToast({
    type: 'loading',
    message: '登录中...',
    forbidClick: true,
    duration: 0
  });

  try {
    const result = await userStore.login({
      username: username.value,
      password: password.value
    });

    if (result.success) {
      showToast({
        type: 'success',
        message: result.message
      });
      router.push('/home');
    } else {
      showToast({
        type: 'fail',
        message: result.message
      });
    }
  } catch (error) {
    showToast({
      type: 'fail',
      message: '登录失败，请稍后再试'
    });
  }
};

const onClickLeft = () => {
  router.back();
};
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  background-color: #f7f8fa;
}

.login-container {
  padding-top: 56px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.login-logo {
  margin: 40px 0;
  text-align: center;
}

.login-logo h2 {
  margin-top: 16px;
  color: #323233;
  font-size: 22px;
}

.login-form {
  width: 100%;
  padding: 0 16px;
}

.submit-btn {
  margin: 24px 16px;
}

.login-tips {
  text-align: center;
  color: #969799;
  font-size: 14px;
  margin-top: 16px;
}

.login-tips p {
  margin: 8px 0;
}

.qr-code-container {
  width: 260px;
}
</style>
