from typing import List, Dict, Optional, Any
from langchain.chat_models import ChatOpenAI
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import FAISS
from langchain.chains import RetrievalQA, ConversationalRetrievalChain
from langchain.document_loaders import TextLoader
from langchain.text_splitter import CharacterTextSplitter
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain.agents import initialize_agent, Tool
from langchain.tools import BaseTool
from langchain.schema import Document
import os


class NewsRAGService:
    def __init__(self):
        self.vector_store = None
        self.retrieval_chain = None
        self._initialize_rag()

    def _initialize_rag(self):
        try:
            os.environ["OPENAI_API_KEY"] = "sk-30a6b4e3a30c43c59c560868acc1a61f"
            
            self.embeddings = OpenAIEmbeddings(
                model="text-embedding-3-small",
                openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
            
            self.llm = ChatOpenAI(
                model_name="qwen-max",
                temperature=0.7,
                openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
                openai_api_key=os.environ["OPENAI_API_KEY"]
            )
            
            self.memory = ConversationBufferMemory(
                memory_key="chat_history",
                return_messages=True
            )
            
        except Exception as e:
            pass

    def add_documents(self, documents: List[str]):
        try:
            docs = [Document(page_content=doc) for doc in documents]
            
            text_splitter = CharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50,
                separator="\n"
            )
            
            split_docs = text_splitter.split_documents(docs)
            
            if self.vector_store is None:
                self.vector_store = FAISS.from_documents(split_docs, self.embeddings)
            else:
                self.vector_store.add_documents(split_docs)
                
            self.retrieval_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vector_store.as_retriever(k=3),
                memory=self.memory
            )
            
            return True
        except Exception as e:
            return False

    def query(self, question: str) -> str:
        try:
            if self.retrieval_chain is None:
                return "RAG系统尚未初始化，请先添加文档。"
            
            result = self.retrieval_chain({"query": question})
            return result.get("result", "未找到相关信息")
        except Exception as e:
            return f"查询失败: {str(e)}"

    def clear_memory(self):
        self.memory.clear()


class NewsAnalysisAgent:
    def __init__(self):
        self.llm = None
        self._initialize_llm()

    def _initialize_llm(self):
        try:
            os.environ["OPENAI_API_KEY"] = "sk-30a6b4e3a30c43c59c560868acc1a61f"
            self.llm = ChatOpenAI(
                model_name="qwen-max",
                temperature=0.3,
                openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
        except Exception as e:
            pass

    def analyze_trends(self, news_list: List[Dict]) -> str:
        try:
            news_summary = "\n".join([f"{news['title']}: {news.get('content', '')[:200]}" 
                                     for news in news_list])
            
            prompt = PromptTemplate(
                input_variables=["news"],
                template="""请分析以下新闻列表，识别主要趋势和热点话题：

{news}

请输出：
1. 主要趋势（3-5条）
2. 热点话题（3-5个）
3. 潜在影响分析
"""
            )
            
            chain = prompt | self.llm
            result = chain.invoke({"news": news_summary})
            
            return result.content
        except Exception as e:
            return f"趋势分析失败: {str(e)}"

    def extract_entities(self, news_content: str) -> str:
        try:
            prompt = PromptTemplate(
                input_variables=["content"],
                template="""请从以下新闻内容中提取关键实体：

{content}

请识别并分类：
- 人物：
- 地点：
- 组织：
- 时间：
- 关键词：
"""
            )
            
            chain = prompt | self.llm
            result = chain.invoke({"content": news_content})
            
            return result.content
        except Exception as e:
            return f"实体提取失败: {str(e)}"

    def classify_topic(self, news_content: str) -> str:
        try:
            prompt = PromptTemplate(
                input_variables=["content"],
                template="""请对以下新闻内容进行主题分类：

{content}

请从以下类别中选择最适合的类别：
- 政治
- 经济
- 科技
- 娱乐
- 体育
- 健康
- 教育
- 环境
- 国际
- 其他

并简要说明分类理由。
"""
            )
            
            chain = prompt | self.llm
            result = chain.invoke({"content": news_content})
            
            return result.content
        except Exception as e:
            return f"主题分类失败: {str(e)}"


class NewsRecommendationAgent:
    def __init__(self):
        self.llm = None
        self._initialize_llm()

    def _initialize_llm(self):
        try:
            os.environ["OPENAI_API_KEY"] = "sk-30a6b4e3a30c43c59c560868acc1a61f"
            self.llm = ChatOpenAI(
                model_name="qwen-max",
                temperature=0.5,
                openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
        except Exception as e:
            pass

    def personalized_recommendation(self, user_profile: Dict, news_list: List[Dict]) -> str:
        try:
            user_info = f"用户偏好：{user_profile.get('preferences', '')}\n浏览历史：{user_profile.get('history', '')}"
            news_items = "\n".join([f"{i+1}. {news['title']}" for i, news in enumerate(news_list)])
            
            prompt = PromptTemplate(
                input_variables=["user_info", "news_list"],
                template="""根据用户信息推荐新闻：

用户信息：
{user_info}

可选新闻：
{news_list}

请推荐3-5篇最适合该用户的新闻，并说明推荐理由。
"""
            )
            
            chain = prompt | self.llm
            result = chain.invoke({
                "user_info": user_info,
                "news_list": news_items
            })
            
            return result.content
        except Exception as e:
            return f"个性化推荐失败: {str(e)}"


news_rag_service = NewsRAGService()
news_analysis_agent = NewsAnalysisAgent()
news_recommendation_agent = NewsRecommendationAgent()