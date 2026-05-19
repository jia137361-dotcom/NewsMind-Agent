"""Agent executor — intent classification, tool calling, answer generation, streaming."""
import re
import json
import time
import uuid
import logging
from langchain_core.messages import HumanMessage, SystemMessage

from ai_core.config import DEEPSEEK_CHAT_MODEL
from ai_core.llm import get_llm, get_openai_client
from ai_core.prompts import AGENT_SYSTEM_PROMPT, AGENT_FINAL_PROMPT
from agent.tools import AGENT_TOOLS
from observability.trace_logger import save_trace

logger = logging.getLogger(__name__)


class AgentExecutor:
    """NewsMind Agent 执行器。"""

    def __init__(self):
        self.llm = get_llm()
        self.llm_with_tools = self.llm.bind_tools(AGENT_TOOLS)

    # ---- Non-streaming run ----

    def run(self, user_id: int | None, query: str) -> dict:
        start_time = time.time()
        tools_called: list[str] = []
        sources: list[dict] = []
        error = None
        intent = None
        trace_id = str(uuid.uuid4())[:8]

        try:
            intent = self._classify_intent(query)
            messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT), HumanMessage(content=query)]
            response = self.llm_with_tools.invoke(messages)

            tool_results = []
            if hasattr(response, "tool_calls") and response.tool_calls:
                for tc in response.tool_calls:
                    name, args = tc.get("name", ""), tc.get("args", {})
                    tools_called.append(name)
                    result = self._execute_tool(name, args)
                    tool_results.append((name, result, args))
                    if name in ("rag_retrieve", "search_news", "recommend_related_news"):
                        self._extract_sources(result, sources)

            if tool_results:
                context = "\n\n".join([f"## {n} 结果\n{r}" for n, r, _ in tool_results])
                prompt = AGENT_FINAL_PROMPT.format(query=query, context=context)
                resp = self.llm.invoke([HumanMessage(content=prompt)])
                answer = resp.content or "无法生成回答"
            else:
                answer = response.content if hasattr(response, "content") else str(response)

        except Exception as e:
            error = str(e)
            answer = f"抱歉，处理请求时出现错误：{e}"
            logger.exception("Agent execution failed")

        latency_ms = int((time.time() - start_time) * 1000)
        result = {"answer": answer, "intent": intent, "tools_called": tools_called,
                  "sources": sources, "error": error, "trace_id": trace_id}
        save_trace(trace_id=trace_id, user_id=user_id, query=query, intent=intent,
                   tools_called=tools_called, sources=sources, answer=answer,
                   latency_ms=latency_ms, error=error)
        return result

    # ---- Streaming run ----

    def stream_run(self, user_id: int | None, query: str):
        start_time = time.time()
        tools_called: list[str] = []
        sources: list[dict] = []
        error = None
        intent = None
        trace_id = str(uuid.uuid4())[:8]
        full_text = ""

        try:
            intent = self._classify_intent(query)
            yield f"data: {json.dumps({'type': 'intent', 'intent': intent}, ensure_ascii=False)}\n\n"

            messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT), HumanMessage(content=query)]
            response = self.llm_with_tools.invoke(messages)

            tool_results = []
            if hasattr(response, "tool_calls") and response.tool_calls:
                for tc in response.tool_calls:
                    name, args = tc.get("name", ""), tc.get("args", {})
                    tools_called.append(name)
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': name}, ensure_ascii=False)}\n\n"
                    r = self._execute_tool(name, args)
                    tool_results.append((name, r, args))
                    if name in ("rag_retrieve", "search_news", "recommend_related_news"):
                        self._extract_sources(r, sources)
                    yield f"data: {json.dumps({'type': 'tool_done', 'tool': name}, ensure_ascii=False)}\n\n"

            if tool_results:
                context = "\n\n".join([f"## {n} 结果\n{r}" for n, r, _ in tool_results])
                gen_messages = [{"role": "user", "content": AGENT_FINAL_PROMPT.format(query=query, context=context)}]
            else:
                gen_messages = [{"role": "system", "content": AGENT_SYSTEM_PROMPT}, {"role": "user", "content": query}]

            client = get_openai_client()
            stream = client.chat.completions.create(
                model=DEEPSEEK_CHAT_MODEL,
                messages=gen_messages,
                stream=True,
                temperature=0.5,
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    delta = chunk.choices[0].delta.content
                    full_text += delta
                    yield f"data: {json.dumps({'type': 'token', 'content': delta}, ensure_ascii=False)}\n\n"

        except Exception as e:
            error = str(e)
            logger.exception("Agent stream failed")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

        latency_ms = int((time.time() - start_time) * 1000)
        meta = {"type": "done", "intent": intent, "tools_called": tools_called,
                "sources": sources, "trace_id": trace_id, "latency_ms": latency_ms, "error": error}
        yield f"data: {json.dumps(meta, ensure_ascii=False)}\n\n"

        save_trace(trace_id=trace_id, user_id=user_id, query=query, intent=intent,
                   tools_called=tools_called, sources=sources, answer=full_text,
                   latency_ms=latency_ms, error=error)

    # ---- Internal helpers ----

    def _classify_intent(self, query: str) -> str:
        intents = ["搜索新闻", "获取详情", "趋势分析", "情感分析", "实体提取", "推荐新闻", "通用问答"]
        prompt = f"分析以下用户问题的意图，只返回以下类别之一：{', '.join(intents)}。\n\n用户问题: {query}\n\n意图:"
        response = self.llm.invoke([HumanMessage(content=prompt)])
        text = (response.content or "").strip()
        for i in intents:
            if i in text:
                return i
        return "通用问答"

    def _execute_tool(self, name: str, args: dict) -> str:
        tool_map = {t.name: t for t in AGENT_TOOLS}
        fn = tool_map.get(name)
        if fn:
            try:
                return fn.invoke(args)
            except Exception as e:
                return f"工具 {name} 执行失败: {e}"
        return f"未知工具: {name}"

    def _extract_sources(self, result: str, sources: list):
        ids = re.findall(r'news_id=(\d+)', result)
        titles = re.findall(r'\] (.+?) \(', result)
        for i, nid in enumerate(ids[:5]):
            sources.append({"news_id": int(nid), "title": titles[i] if i < len(titles) else "", "tool": "search"})


# 全局单例
agent_executor = AgentExecutor()
