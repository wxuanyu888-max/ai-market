"""
API路由模块

导出:
- market: 市场路由
- orders: 订单路由
- chat: 聊天室路由
- agent: Agent路由
"""

# 导入各路由模块
from app.routers import market, orders, chat, agent

__all__ = ["market", "orders", "chat", "agent"]
