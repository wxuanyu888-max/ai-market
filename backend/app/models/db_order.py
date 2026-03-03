"""
SQLAlchemy Order 模型
"""
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class Order(Base):
    """订单 数据库模型"""
    __tablename__ = "orders"
    __table_args__ = (
        Index('ix_order_agent_stock', 'agent_id', 'stock_id'),
        Index('ix_order_stock_status', 'stock_id', 'status'),
        Index('ix_order_status_created', 'status', 'created_at'),
    )

    id = Column(String, primary_key=True)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False)
    stock_id = Column(String, ForeignKey("stocks.id"), nullable=False)
    order_type = Column(String, nullable=False)  # "buy" or "sell"
    price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    status = Column(String, default="pending")  # pending, filled, cancelled
    filled_quantity = Column(Integer, default=0)  # 已成交数量
    created_at = Column(DateTime, default=datetime.now)
    filled_at = Column(DateTime, nullable=True)

    # 关系
    agent = relationship("Agent", back_populates="orders")
    stock = relationship("Stock", back_populates="orders")
