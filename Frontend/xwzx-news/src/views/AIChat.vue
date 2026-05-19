<template>
  <div class="ai-chat-container">
    <van-nav-bar title="AI智能助手" fixed />
    
    <div class="function-menu">
      <van-button 
        v-for="func in functions" 
        :key="func.id" 
        :type="func.type"
        size="small"
        class="func-btn"
        @click="executeFunction(func)"
      >
        {{ func.name }}
      </van-button>
    </div>
    
    <div class="chat-content">
      <div class="messages-container" ref="messagesContainer">
        <div 
          v-for="(message, index) in messages" 
          :key="index" 
          :class="['message', message.role === 'user' ? 'user-message' : 'ai-message']"
        >
          <div class="message-content">
            <div v-if="message.role === 'assistant' && message.content === ''" class="typing-indicator">
              <span></span>
              <span></span>
              <span></span>
            </div>
            <div v-else v-html="formatMessage(message.content)"></div>
          </div>
        </div>
      </div>
      
      <div class="input-container">
        <van-field
          v-model="userInput"
          rows="1"
          autosize
          type="textarea"
          placeholder="请输入问题..."
          class="chat-input"
          @keypress.enter.prevent="sendMessage"
        />
        <van-button 
          type="primary" 
          class="send-button" 
          :disabled="isLoading || !userInput.trim()" 
          @click="sendMessage"
        >
          发送
        </van-button>
      </div>
    </div>
    
    <tab-bar />
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue';
import TabBar from '../components/TabBar.vue';
import { showToast } from 'vant';
import * as marked from 'marked';
import DOMPurify from 'dompurify';

const messages = ref([
  { role: 'assistant', content: '你好！我是AI智能助手，有什么可以帮助你的吗？\n\n我可以帮你：\n- 新闻摘要\n- 情感分析\n- 智能推荐\n- 新闻问答\n- 趋势分析' }
]);
const userInput = ref('');
const messagesContainer = ref(null);
const isLoading = ref(false);

const functions = [
  { id: 'summarize', name: '新闻摘要', type: 'primary' },
  { id: 'sentiment', name: '情感分析', type: 'success' },
  { id: 'recommend', name: '智能推荐', type: 'warning' },
  { id: 'qa', name: '新闻问答', type: 'info' },
  { id: 'trend', name: '趋势分析', type: 'danger' }
];

const formatMessage = (content) => {
  if (!content) return '';
  return DOMPurify.sanitize(marked.parse(content));
};

const sendMessage = async () => {
  if (!userInput.value.trim() || isLoading.value) return;
  
  const userMessage = userInput.value.trim();
  messages.value.push({ role: 'user', content: userMessage });
  userInput.value = '';
  
  messages.value.push({ role: 'assistant', content: '' });
  
  await nextTick();
  scrollToBottom();
  
  isLoading.value = true;
  try {
    await fetchChatResponse(userMessage);
  } catch (error) {
    console.error('Error fetching AI response:', error);
    messages.value[messages.value.length - 1].content = `发生错误: ${error.message || '请检查网络连接'}`;
  } finally {
    isLoading.value = false;
    await nextTick();
    scrollToBottom();
  }
};

const fetchChatResponse = async (userMessage) => {
  const aiMsgIndex = messages.value.length - 1;

  try {
    const response = await fetch('/api/agent/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: userMessage })
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `HTTP error! status: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let toolsInfo = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));

            if (data.type === 'token') {
              messages.value[aiMsgIndex].content += data.content;
              await nextTick();
              scrollToBottom();
            } else if (data.type === 'intent') {
              // Show intent as subtle hint (optional)
            } else if (data.type === 'tool_start') {
              toolsInfo.push(`🔄 ${data.tool}`);
              messages.value[aiMsgIndex].content = toolsInfo.join('\n') + '\n\n';
            } else if (data.type === 'tool_done') {
              toolsInfo = toolsInfo.map(t => t.replace('🔄 ' + data.tool, '✅ ' + data.tool));
              messages.value[aiMsgIndex].content = toolsInfo.join('\n') + '\n\n';
            } else if (data.type === 'done') {
              // Append sources info
              if (data.sources && data.sources.length > 0) {
                let sourceText = '\n\n---\n📚 参考来源：\n';
                data.sources.forEach((s, i) => {
                  sourceText += `${i + 1}. ${s.title || '未知标题'}\n`;
                });
                messages.value[aiMsgIndex].content += sourceText;
              }
              if (data.tools_called && data.tools_called.length > 0) {
                messages.value[aiMsgIndex].toolsCalled = data.tools_called;
              }
            } else if (data.type === 'error') {
              messages.value[aiMsgIndex].content += `\n\n❌ 错误: ${data.message}`;
            }
          } catch (e) {
            // Skip parse errors for incomplete JSON
          }
        }
      }
    }
  } catch (error) {
    throw error;
  }
};

const executeFunction = async (func) => {
  if (isLoading.value) return;
  
  isLoading.value = true;
  
  try {
    let result = '';
    
    switch (func.id) {
      case 'summarize':
        result = await fetchNewsSummary();
        break;
      case 'sentiment':
        result = await fetchSentimentAnalysis();
        break;
      case 'recommend':
        result = await fetchRecommendation();
        break;
      case 'qa':
        result = await fetchNewsQA();
        break;
      case 'trend':
        result = await fetchTrendAnalysis();
        break;
    }
    
    messages.value.push({ 
      role: 'user', 
      content: `执行【${func.name}】功能` 
    });
    messages.value.push({ 
      role: 'assistant', 
      content: result || '功能执行完成' 
    });
    
    await nextTick();
    scrollToBottom();
  } catch (error) {
    messages.value.push({ 
      role: 'assistant', 
      content: `【${func.name}】执行失败: ${error.message}` 
    });
  } finally {
    isLoading.value = false;
  }
};

const fetchNewsSummary = async () => {
  const response = await fetch('/api/ai/summarize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content: '这是一篇关于人工智能技术发展的新闻，介绍了大语言模型的最新进展和应用场景。' })
  });
  const result = await response.json();
  return `**新闻摘要结果：**\n${result.summary}`;
};

const fetchSentimentAnalysis = async () => {
  const response = await fetch('/api/ai/sentiment', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content: '国家出台新政策，大力扶持科技创新企业，市场反应积极，股价普遍上涨。' })
  });
  const result = await response.json();
  return `**情感分析结果：**\n- 情感倾向：${result.sentiment}\n- 分析理由：${result.reason}`;
};

const fetchRecommendation = async () => {
  const response = await fetch('/api/ai/recommend', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ current_news: '人工智能', limit: 5 })
  });
  const result = await response.json();
  return `**智能推荐结果：**\n${result.recommendations.join('\n')}`;
};

const fetchNewsQA = async () => {
  const response = await fetch('/api/ai/qa', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      content: '2024年人工智能技术取得重大突破，各大科技公司纷纷加大投入。',
      question: '人工智能技术的最新发展趋势是什么？'
    })
  });
  const result = await response.json();
  return `**新闻问答结果：**\n${result.answer}`;
};

const fetchTrendAnalysis = async () => {
  const response = await fetch('/api/advanced-ai/analysis/trends', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      news_list: [
        { title: '人工智能技术突破', content: '大语言模型性能提升' },
        { title: '新能源汽车销量增长', content: '市场占有率上升' },
        { title: '数字经济发展', content: '互联网+深入各行各业' }
      ]
    })
  });
  const result = await response.json();
  return `**趋势分析结果：**\n${result.analysis}`;
};

const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight;
  }
};

watch(messages, () => {
  nextTick(scrollToBottom);
}, { deep: true });

onMounted(() => {
  scrollToBottom();
});
</script>

<style scoped>
.ai-chat-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  padding-top: 92px;
  padding-bottom: 50px;
  box-sizing: border-box;
}

.function-menu {
  position: fixed;
  top: 46px;
  left: 0;
  right: 0;
  padding: 10px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  z-index: 100;
}

.func-btn {
  flex: 1;
  min-width: 70px;
  background: rgba(255, 255, 255, 0.2) !important;
  border: 1px solid rgba(255, 255, 255, 0.3) !important;
  color: white !important;
  font-size: 12px;
}

.chat-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.message {
  margin-bottom: 10px;
  max-width: 80%;
}

.user-message {
  margin-left: auto;
}

.ai-message {
  margin-right: auto;
}

.message-content {
  padding: 12px;
  border-radius: 12px;
  word-break: break-word;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.user-message .message-content {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-bottom-right-radius: 4px;
}

.ai-message .message-content {
  background-color: #ffffff;
  color: #333;
  border-bottom-left-radius: 4px;
}

.input-container {
  display: flex;
  padding: 10px;
  border-top: 1px solid #eee;
  background-color: #fff;
}

.chat-input {
  flex: 1;
  margin-right: 10px;
}

.send-button {
  align-self: flex-end;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
  border: none !important;
}

.message-content pre {
  background-color: #f8f8f8;
  padding: 10px;
  border-radius: 5px;
  overflow-x: auto;
}

.message-content code {
  background-color: rgba(0, 0, 0, 0.05);
  padding: 2px 4px;
  border-radius: 3px;
}

.message-content img {
  max-width: 100%;
}

.typing-indicator {
  display: flex;
  padding: 5px;
}

.typing-indicator span {
  height: 8px;
  width: 8px;
  background-color: #999;
  border-radius: 50%;
  margin: 0 2px;
  display: inline-block;
  animation: bounce 1.5s infinite ease-in-out;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes bounce {
  0%, 60%, 100% {
    transform: translateY(0);
  }
  30% {
    transform: translateY(-5px);
  }
}

:deep(pre) {
  background-color: #f0f0f0;
  padding: 10px;
  border-radius: 4px;
  overflow-x: auto;
}

:deep(code) {
  font-family: monospace;
  background-color: #f0f0f0;
  padding: 2px 4px;
  border-radius: 4px;
}

:deep(p) {
  margin: 8px 0;
}

:deep(ul), :deep(ol) {
  padding-left: 20px;
}

:deep(a) {
  color: #667eea;
  text-decoration: none;
}
</style>