"""
SQLAlchemy MarketStatus 模型
"""
from sqlalchemy import Column, Integer, Float, Boolean, DateTime
from datetime import datetime
from app.models import Base


class MarketStatus(Base):
    """市场状态 数据库模型"""
    __tablename__ = "market_status"

    id = Column(Integer, primary_key=True, autoincrement=True)
    day = Column(Integer, default=1)
    is_running = Column(Boolean, default=False)
    initial_market_value = Column(Float, default=0.0)  # 初始市值
    current_market_value = Column(Float, default=0.0)  # 当前市值（当日收盘）
    prev_market_value = Column(Float, default=0.0)  # 上日市值（当日开盘）
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
