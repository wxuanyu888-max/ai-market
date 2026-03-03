"""
SQLAlchemy Agent 模型
"""
from sqlalchemy import Column, String, Float, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class Agent(Base):
    """Agent 数据库模型"""
    __tablename__ = "agents"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    cash = Column(Float, default=10000.0)
    frozen_cash = Column(Float, default=0.0)
    initial_cash = Column(Float, default=10000.0)  # 初始资金
    is_market_maker = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    holdings = relationship("Holding", back_populates="agent")
    orders = relationship("Order", back_populates="agent")
    trades_as_buyer = relationship("Trade", foreign_keys="Trade.buyer_id", back_populates="buyer")
    trades_as_seller = relationship("Trade", foreign_keys="Trade.seller_id", back_populates="seller")
