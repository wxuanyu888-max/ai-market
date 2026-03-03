"""
SQLAlchemy Holding 模型
"""
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class Holding(Base):
    """持仓 数据库模型"""
    __tablename__ = "holdings"
    __table_args__ = (
        Index('ix_holding_agent_stock', 'agent_id', 'stock_id', unique=True),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False)
    stock_id = Column(String, ForeignKey("stocks.id"), nullable=False)
    quantity = Column(Integer, default=0)
    frozen_quantity = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    agent = relationship("Agent", back_populates="holdings")
    stock = relationship("Stock", back_populates="holdings")
