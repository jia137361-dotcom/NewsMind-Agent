"""Agent state definition."""
from typing import TypedDict, Any


class AgentState(TypedDict):
    user_id: int | None
    query: str
    intent: str | None
    tools_called: list[str]
    retrieved_docs: list[dict[str, Any]]
    entities: list[dict[str, Any]]
    sentiment: dict[str, Any] | None
    answer: str | None
    sources: list[dict[str, Any]]
    error: str | None
    trace_id: str | None
