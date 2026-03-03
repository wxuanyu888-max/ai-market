"""
API路由 - Agent决策
"""
import os
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.services import AgentService, StockService
from app.services.trading import TradingService
from app.services.chat import ChatService
from app.services.agent_runner import AgentRunner

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/decision")
def agent_decision(agent_id: str, db: Session = Depends(get_db)):
    """
    Agent决策接口
    返回Agent的完整输入信息（供外部Agent服务使用）
    """
    # 获取Agent信息
    agent_service = AgentService(db)
    stock_service = StockService(db)
    trading_service = TradingService(db)
    chat_service = ChatService(db)

    agent_info = agent_service.get_agent_with_holdings(agent_id)
    if not agent_info:
        return {
            "success": False,
            "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}
        }

    # 获取市场行情
    stocks = stock_service.list_stocks()
    market = {"stocks": stocks}

    # 获取聊天室消息
    public_messages = chat_service.get_public_messages(limit=20)
    groups = chat_service.get_groups(agent_id)
    group_messages = []
    for group in groups[:3]:  # 最多获取3个群的消息
        group_messages.extend(chat_service.get_group_messages(group["id"], limit=10))

    chat = {
        "public_messages": public_messages,
        "private_messages": [],  # 简化版，暂不返回私聊
        "group_messages": group_messages
    }

    # 构建Agent输入
    agent_input = {
        "agent_id": agent_id,
        "cash": agent_info["cash"],
        "holdings": agent_info["holdings"],
        "market": market,
        "chat": chat
    }

    return {
        "success": True,
        "input": agent_input
    }


@router.post("/action")
def agent_action(
    agent_id: str,
    action: dict,
    db: Session = Depends(get_db)
):
    """
    Agent行动接口
    外部Agent服务返回决策后，系统执行订单和聊天操作
    """
    trading_service = TradingService(db)
    chat_service = ChatService(db)

    # 处理交易操作
    if action.get("trade"):
        trade = action["trade"]
        if trade.get("action") and trade["action"] != "hold":
            result = trading_service.create_order(
                agent_id=agent_id,
                stock_id=trade.get("stock_id", ""),
                order_type=trade["action"],
                price=trade.get("price", 0),
                quantity=trade.get("quantity", 0)
            )
            order_result = result
        else:
            order_result = None
    else:
        order_result = None

    # 处理聊天操作
    if action.get("chat"):
        chat_action = action["chat"]

        # 公共消息
        if chat_action.get("public"):
            chat_service.send_public_message(agent_id, chat_action["public"])

        # 私聊消息
        if chat_action.get("private"):
            private = chat_action["private"]
            chat_service.send_private_message(
                agent_id,
                private.get("agent_id", ""),
                private.get("message", "")
            )

        # 创建群聊
        if chat_action.get("create_group"):
            members = chat_action["create_group"]
            chat_service.create_group(
                creator_id=agent_id,
                name=f"Group_{agent_id}",
                members=members
            )

    return {
        "success": True,
        "order": order_result
    }


@router.post("/run")
def run_agent(agent_id: str, db: Session = Depends(get_db)):
    """
    运行本地 Agent 决策
    使用 MiniMax API 驱动 Agent 自主决策
    """
    api_key = os.environ.get("MINIMAX_API_KEY", "")

    if not api_key:
        # 尝试从环境变量获取
        anthropic_key = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
        if anthropic_key:
            api_key = anthropic_key

    if not api_key:
        return {
            "success": False,
            "error": {"code": "API_KEY_MISSING", "message": "请配置 MINIMAX_API_KEY 环境变量"}
        }

    runner = AgentRunner(db, api_key=api_key)
    result = runner.run_agent(agent_id)

    return result


@router.post("/run-all")
def run_all_agents(db: Session = Depends(get_db)):
    """
    运行所有 Agent 的决策
    """
    api_key = os.environ.get("MINIMAX_API_KEY", "")

    if not api_key:
        anthropic_key = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
        if anthropic_key:
            api_key = anthropic_key

    if not api_key:
        return {
            "success": False,
            "error": {"code": "API_KEY_MISSING", "message": "请配置 MINIMAX_API_KEY 环境变量"}
        }

    runner = AgentRunner(db, api_key=api_key)
    result = runner.run_all_agents()

    return result
