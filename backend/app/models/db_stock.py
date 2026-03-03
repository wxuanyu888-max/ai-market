"""
SQLAlchemy Stock 模型
"""
from sqlalchemy import Column, String, Float, Integer, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class Stock(Base):
    """股票 数据库模型"""
    __tablename__ = "stocks"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    price = Column(Float, default=100.0)
    initial_price = Column(Float, default=100.0)
    total_shares = Column(Integer, default=100)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    holdings = relationship("Holding", back_populates="stock")
    orders = relationship("Order", back_populates="stock")
    trades = relationship("Trade", back_populates="stock")
