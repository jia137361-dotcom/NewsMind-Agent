"""Agent trace logging — store and retrieve execution traces (in-memory, Phase 5→MySQL)."""
import uuid
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

_trace_store: dict[str, dict] = {}


def save_trace(trace_id: str | None = None, **kwargs) -> str:
    """保存 Agent 执行 trace。"""
    tid = trace_id or str(uuid.uuid4())[:8]
    kwargs["trace_id"] = tid
    kwargs["created_at"] = datetime.now().isoformat()
    _trace_store[tid] = kwargs
    logger.info("Trace saved: %s", tid)
    return tid


def get_trace(trace_id: str) -> dict | None:
    """获取 trace 记录。"""
    return _trace_store.get(trace_id)
