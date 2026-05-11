from dashscope import Generation
from dashscope.api_entities.dashscope_response import GenerationResponse
import json
import asyncio
from typing import List, Dict, Optional
from datetime import datetime


class AIAgentService:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "sk-30a6b4e3a30c43c59c560868acc1a61f"
        Generation.api_key = self.api_key
        self.model = "qwen-max"

    async def call_ai(self, messages: List[Dict[str, str]], stream: bool = False) -> str:
        try:
            if stream:
                responses = Generation.call(
                    model=self.model,
                    messages=messages,
                    stream=True,
                    temperature=0.7
                )
                full_response = ""
                for response in responses:
                    if response.output and response.output.choices:
                        for choice in response.output.choices:
                            if choice.message and choice.message.content:
                                full_response += choice.message.content
                return full_response
            else:
                response = Generation.call(
                    model=self.model,
                    messages=messages,
                    stream=False,
                    temperature=0.7
                )
                if response.output and response.output.choices:
                    return response.output.choices[0].message.content
                return "未获取到有效响应"
        except Exception as e:
            return f"AI调用失败: {str(e)}"

    async def summarize_news(self, news_content: str) -> str:
        messages = [
            {
                "role": "system",
                "content": "你是一个专业的新闻摘要助手，请用简洁明了的语言概括新闻内容，突出重点信息。"
            },
            {
                "role": "user",
                "content": f"请帮我概括以下新闻内容：\n\n{news_content}"
            }
        ]
        return await self.call_ai(messages)

    async def analyze_news_sentiment(self, news_content: str) -> str:
        messages = [
            {
                "role": "system",
                "content": "你是一个情感分析专家，请分析新闻内容的情感倾向（正面、负面、中性），并给出理由。"
            },
            {
                "role": "user",
                "content": f"请分析以下新闻的情感倾向：\n\n{news_content}"
            }
        ]
        return await self.call_ai(messages)

    async def generate_news_title(self, news_content: str) -> str:
        messages = [
            {
                "role": "system",
                "content": "你是一个资深新闻编辑，请根据新闻内容生成吸引人的标题，要求简洁有力，突出核心内容。"
            },
            {
                "role": "user",
                "content": f"请为以下新闻生成标题：\n\n{news_content}"
            }
        ]
        return await self.call_ai(messages)

    async def recommend_related_news(self, current_news: str, news_list: List[str]) -> str:
        news_text = "\n\n".join([f"{i+1}. {news}" for i, news in enumerate(news_list)])
        messages = [
            {
                "role": "system",
                "content": "你是一个智能新闻推荐助手，请根据当前新闻内容，从提供的新闻列表中推荐最相关的3篇新闻。"
            },
            {
                "role": "user",
                "content": f"当前新闻：{current_news}\n\n新闻列表：\n{news_text}\n\n请推荐最相关的3篇新闻。"
            }
        ]
        return await self.call_ai(messages)

    async def answer_news_question(self, news_content: str, question: str) -> str:
        messages = [
            {
                "role": "system",
                "content": "你是一个新闻问答助手，请根据提供的新闻内容回答用户的问题。"
            },
            {
                "role": "user",
                "content": f"新闻内容：\n{news_content}\n\n问题：{question}"
            }
        ]
        return await self.call_ai(messages)

    async def generate_report(self, news_list: List[Dict]) -> str:
        news_summary = "\n\n".join([f"{news['title']}: {news.get('summary', news.get('content', '')[:100])}" 
                                   for news in news_list])
        messages = [
            {
                "role": "system",
                "content": "你是一个专业的新闻分析师，请根据提供的新闻列表生成一份详细的新闻摘要报告。"
            },
            {
                "role": "user",
                "content": f"请根据以下新闻生成一份新闻摘要报告：\n\n{news_summary}"
            }
        ]
        return await self.call_ai(messages)

    async def chat_completion(self, messages: List[Dict[str, str]]) -> str:
        return await self.call_ai(messages)


ai_agent = AIAgentService()