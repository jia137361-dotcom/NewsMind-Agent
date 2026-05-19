"""Agent execution trace log model."""
from datetime import datetime
from sqlalchemy import BigInteger, Integer, String, Text, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from models.base import Base


class AgentTrace(Base):
    __tablename__ = "agent_trace_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, comment="用户ID")
    query: Mapped[str | None] = mapped_column(Text, nullable=True, comment="用户查询")
    intent: Mapped[str | None] = mapped_column(String(100), nullable=True, comment="识别意图")
    tools_called: Mapped[str | None] = mapped_column(JSON, nullable=True, comment="调用的工具列表")
    retrieved_docs: Mapped[str | None] = mapped_column(JSON, nullable=True, comment="检索到的文档")
    sources: Mapped[str | None] = mapped_column(JSON, nullable=True, comment="引用来源")
    answer: Mapped[str | None] = mapped_column(Text, nullable=True, comment="最终回答")
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="响应耗时(ms)")
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Token 消耗")
    error: Mapped[str | None] = mapped_column(Text, nullable=True, comment="错误信息")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")

    def __repr__(self):
        return f"<AgentTrace(id={self.id}, intent='{self.intent}', latency={self.latency_ms}ms)>"
