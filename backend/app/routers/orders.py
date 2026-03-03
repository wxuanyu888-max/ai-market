"""
API路由 - 订单与交易
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.services.trading import TradingService
from app.schemas import (
    OrderCreateRequest, OrderResponse, OrderListResponse,
    TradeListResponse
)

router = APIRouter(tags=["orders"])


@router.post("/api/orders")
def create_order(order: OrderCreateRequest, db: Session = Depends(get_db)):
    """创建订单"""
    service = TradingService(db)
    result = service.create_order(
        agent_id=order.agent_id,
        stock_id=order.stock_id,
        order_type=order.order_type,
        price=order.price,
        quantity=order.quantity
    )
    return result


@router.delete("/api/orders/{order_id}")
def cancel_order(order_id: str, agent_id: str, db: Session = Depends(get_db)):
    """撤单"""
    service = TradingService(db)
    result = service.cancel_order(order_id, agent_id)
    return result


@router.get("/api/orders")
def get_orders(
    agent_id: Optional[str] = None,
    stock_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """获取订单列表"""
    service = TradingService(db)
    orders = service.get_orders(agent_id, stock_id, status)
    return {
        "success": True,
        "data": orders
    }


@router.get("/api/trades")
def get_trades(
    stock_id: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """获取交易记录"""
    service = TradingService(db)
    trades, total = service.get_trades(stock_id, page, limit)
    return {
        "success": True,
        "data": trades,
        "total": total,
        "page": page,
        "limit": limit
    }
