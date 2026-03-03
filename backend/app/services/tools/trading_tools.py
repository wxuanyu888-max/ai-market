"""
交易工具 - Agent 信息和订单提交
"""
from typing import Dict, Any
from app.services.agent_llm import AgentTool
from app.services import AgentService
from app.services.trading import TradingService


class GetAgentInfoTool(AgentTool):
    """获取 Agent 持仓信息"""

    def __init__(self, db_session):
        super().__init__(
            name="get_agent_info",
            description="获取当前 Agent 的资金和持仓信息",
            parameters={
                "type": "object",
                "properties": {
                    "agent_id": {
                        "type": "string",
                        "description": "Agent ID"
                    }
                },
                "required": ["agent_id"]
            }
        )
        self.db = db_session

    def execute(self, agent_id: str) -> Dict[str, Any]:
        """获取 Agent 信息"""
        agent_service = AgentService(self.db)
        agent_info = agent_service.get_agent_with_holdings(agent_id)

        if not agent_info:
            return {"success": False, "error": f"Agent {agent_id} 不存在"}

        return {
            "success": True,
            "data": agent_info
        }


class SubmitOrderTool(AgentTool):
    """提交报单"""

    def __init__(self, db_session):
        super().__init__(
            name="submit_order",
            description="提交买入或卖出订单",
            parameters={
                "type": "object",
                "properties": {
                    "agent_id": {
                        "type": "string",
                        "description": "Agent ID"
                    },
                    "stock_id": {
                        "type": "string",
                        "description": "股票代码"
                    },
                    "order_type": {
                        "type": "string",
                        "description": "订单类型：buy 或 sell",
                        "enum": ["buy", "sell"]
                    },
                    "price": {
                        "type": "number",
                        "description": "报价"
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "数量"
                    }
                },
                "required": ["agent_id", "stock_id", "order_type", "price", "quantity"]
            }
        )
        self.db = db_session

    def execute(self, agent_id: str, stock_id: str, order_type: str, price: float, quantity: int) -> Dict[str, Any]:
        """提交订单"""
        trading_service = TradingService(self.db)

        result = trading_service.create_order(
            agent_id=agent_id,
            stock_id=stock_id,
            order_type=order_type,
            price=price,
            quantity=quantity
        )

        return result
