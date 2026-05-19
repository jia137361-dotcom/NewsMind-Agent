"""LLM — DeepSeek via OpenAI-compatible SDK."""
from langchain_openai import ChatOpenAI
from ai_core.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_CHAT_MODEL

_llm: ChatOpenAI | None = None


def get_llm(temperature: float = 0.5) -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=DEEPSEEK_CHAT_MODEL,
            temperature=temperature,
            openai_api_key=DEEPSEEK_API_KEY,
            openai_api_base=DEEPSEEK_BASE_URL,
        )
    return _llm


def get_openai_client():
    """返回原始 OpenAI client，用于非 LangChain 的调用（如 RAG answer generation）。"""
    from openai import OpenAI
    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
