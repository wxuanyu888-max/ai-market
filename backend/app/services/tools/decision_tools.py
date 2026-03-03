"""
决策工具 - Agent 最终决策输出
"""
from typing import Dict, Any
from app.services.agent_llm import AgentTool


class FinalDecisionTool(AgentTool):
    """输出最终决策"""

    def __init__(self):
        super().__init__(
            name="final_decision",
            description="当你已经收集到足够信息并做出最终决策时，调用此工具输出决策结果",
            parameters={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "description": "决策动作：buy(买入)、sell(卖出)、hold(观望)",
                        "enum": ["buy", "sell", "hold"]
                    },
                    "reason": {
                        "type": "string",
                        "description": "决策原因"
                    },
                    "stock_id": {
                        "type": "string",
                        "description": "股票代码（买入或卖出时必填）"
                    },
                    "price": {
                        "type": "number",
                        "description": "报价（买入或卖出时必填）"
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "数量（买入或卖出时必填）"
                    },
                    "chat": {
                        "type": "object",
                        "description": "可选的聊天操作",
                        "properties": {
                            "type": {"type": "string", "enum": ["public", "private"]},
                            "message": {"type": "string"},
                            "to_agent_id": {"type": "string"}
                        }
                    }
                },
                "required": ["action", "reason"]
            }
        )

    def execute(self, action: str, reason: str, stock_id: str = None,
                price: float = None, quantity: int = None, chat: dict = None) -> Dict[str, Any]:
        """输出最终决策"""
        result = {
            "action": action,
            "reason": reason
        }
        if stock_id:
            result["stock_id"] = stock_id
        if price:
            result["price"] = price
        if quantity:
            result["quantity"] = quantity
        if chat:
            result["chat"] = chat
        return result
