"""
Pydantic 模型
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class MarketInitializeRequest(BaseModel):
    """市场初始化请求"""
    initial_agents: int = 100
    initial_cash: float = 10000.0
    initial_stocks: int = 100
    initial_shares: int = 100
    initial_price: float = 100.0


class MarketStatusResponse(BaseModel):
    """市场状态响应"""
    day: int
    total_agents: int
    total_stocks: int
    total_market_value: float
    initial_market_value: float
    change_rate: float
    change_rate_cumulative: float
    is_running: bool


class AgentResponse(BaseModel):
    """Agent响应"""
    id: str
    name: str
    cash: float
    frozen_cash: float
    holdings: dict
    total_assets: float


class AgentListResponse(BaseModel):
    """Agent列表响应"""
    data: List[AgentResponse]
    total: int
    page: int
    limit: int


class StockListResponse(BaseModel):
    """股票列表响应"""
    data: List[dict]


class OrderCreateRequest(BaseModel):
    """创建订单请求"""
    agent_id: str
    stock_id: str
    order_type: str  # "buy" or "sell"
    price: float
    quantity: int


class OrderResponse(BaseModel):
    """订单响应"""
    id: str
    agent_id: str
    stock_id: str
    order_type: str
    price: float
    quantity: int
    status: str


class OrderListResponse(BaseModel):
    """订单列表响应"""
    data: List[OrderResponse]
    total: int


class TradeResponse(BaseModel):
    """成交响应"""
    id: str
    buyer_id: str
    seller_id: str
    stock_id: str
    price: float
    quantity: int
    total: float
    trade_time: datetime


class TradeListResponse(BaseModel):
    """交易列表响应"""
    data: List[TradeResponse]
    total: int
    page: int
    limit: int


class ChatMessageCreate(BaseModel):
    """创建聊天消息请求"""
    sender_id: str
    content: str


class ChatMessageListResponse(BaseModel):
    """聊天消息列表响应"""
    messages: List[dict]


class PrivateChatCreate(BaseModel):
    """创建私聊请求"""
    sender_id: str
    receiver_id: str
    content: str


class GroupChatCreate(BaseModel):
    """创建群聊请求"""
    creator_id: str
    name: str
    members: List[str]


class GroupChatJoin(BaseModel):
    """加入群聊请求"""
    agent_id: str


class ChatMessageRequest(BaseModel):
    """聊天消息请求"""
    sender_id: str
    content: str
    receiver_id: Optional[str] = None
    room_id: Optional[str] = None


class ChatMessageResponse(BaseModel):
    """聊天消息响应"""
    id: str
    sender_id: str
    content: str
    receiver_id: Optional[str]
    room_id: Optional[str]
    created_at: datetime
