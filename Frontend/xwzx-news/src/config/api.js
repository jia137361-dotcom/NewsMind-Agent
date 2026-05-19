/**
 * API配置文件
 * 包含API基础URL和AI问答功能所需的API参数
 */

// API基础URL配置
export const apiConfig = {
  // 后端API基础URL
  baseURL: '',
}

export const aiChatConfig = {
  // AI 聊天通过后端代理，不直接暴露 API Key
  chatEndpoint: '/api/ai/chat'
}
