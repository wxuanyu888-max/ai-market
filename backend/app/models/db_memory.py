"""
SQLAlchemy 记忆模型 - Agent 记忆系统
"""
from sqlalchemy import Column, String, Text, Float, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class Memory(Base):
    """Agent 记忆 - 存储每条记忆"""
    __tablename__ = "agent_memories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String, index=True, nullable=False)  # Agent ID
    memory_type = Column(String, nullable=False)  # 类型: perception/decision/action/result/experience
    content = Column(Text, nullable=False)  # 记忆内容 (JSON 格式)
    importance = Column(Float, default=0.5)  # 重要性评分 0-1
    keywords = Column(Text, default="")  # 关键词 (逗号分隔)
    is_archived = Column(Integer, default=0)  # 是否已归档
    created_at = Column(DateTime, default=datetime.now)
    accessed_at = Column(DateTime, default=datetime.now)
    access_count = Column(Integer, default=0)

    __table_args__ = (
        Index('idx_memory_agent_type', 'agent_id', 'memory_type'),
        Index('idx_memory_agent_created', 'agent_id', 'created_at'),
    )


class MemorySummary(Base):
    """Agent 记忆摘要 - 压缩后的经验"""
    __tablename__ = "agent_memory_summaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String, index=True, nullable=False)
    period_start = Column(DateTime, nullable=False)  # 周期开始
    period_end = Column(DateTime, nullable=False)  # 周期结束
    summary = Column(Text, nullable=False)  # 摘要内容
    key_decisions = Column(Text, default="")  # 关键决策
    lessons_learned = Column(Text, default="")  # 学到的教训
    total_trades = Column(Integer, default=0)  # 总交易次数
    total_profit = Column(Float, default=0.0)  # 总盈亏
    created_at = Column(DateTime, default=datetime.now)


class MemoryIndex(Base):
    """Agent 记忆索引 - 用于快速检索"""
    __tablename__ = "agent_memory_index"

    id = Column(Integer, primary_key=True, autoincrement=True)
    memory_id = Column(Integer, ForeignKey("agent_memories.id"), nullable=False)
    agent_id = Column(String, index=True, nullable=False)
    keyword = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index('idx_index_agent_keyword', 'agent_id', 'keyword'),
    )
