"""
SQLAlchemy Trade 模型
"""
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class Trade(Base):
    """成交记录 数据库模型"""
    __tablename__ = "trades"
    __table_args__ = (
        Index('ix_trade_stock_time', 'stock_id', 'trade_time'),
        Index('ix_trade_buyer', 'buyer_id'),
        Index('ix_trade_seller', 'seller_id'),
    )

    id = Column(String, primary_key=True)
    buyer_id = Column(String, ForeignKey("agents.id"), nullable=False)
    seller_id = Column(String, ForeignKey("agents.id"), nullable=False)
    stock_id = Column(String, ForeignKey("stocks.id"), nullable=False)
    price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    total = Column(Float, nullable=False)
    trade_time = Column(DateTime, default=datetime.now)

    # 关系
    buyer = relationship("Agent", foreign_keys=[buyer_id], back_populates="trades_as_buyer")
    seller = relationship("Agent", foreign_keys=[seller_id], back_populates="trades_as_seller")
    stock = relationship("Stock", back_populates="trades")
