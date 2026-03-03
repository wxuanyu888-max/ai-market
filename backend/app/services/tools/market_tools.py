"""
市场工具 - 获取股票信息
"""
from typing import Dict, Any
from app.services.agent_llm import AgentTool
from app.services import StockService


class GetMarketInfoTool(AgentTool):
    """获取市场股票信息"""

    def __init__(self, db_session):
        super().__init__(
            name="get_market_info",
            description="获取市场股票信息，包括所有股票的价格、涨跌幅等",
            parameters={
                "type": "object",
                "properties": {
                    "stock_id": {
                        "type": "string",
                        "description": "股票代码，不传则返回所有股票"
                    }
                },
                "required": []
            }
        )
        self.db = db_session

    def execute(self, stock_id: str = None) -> Dict[str, Any]:
        """获取股票信息"""
        stock_service = StockService(self.db)

        if stock_id:
            stock = stock_service.get_stock(stock_id)
            if not stock:
                return {"success": False, "error": f"股票 {stock_id} 不存在"}

            change_rate = (stock.price - stock.initial_price) / stock.initial_price if stock.initial_price > 0 else 0

            return {
                "success": True,
                "data": {
                    "id": stock.id,
                    "name": stock.name,
                    "price": stock.price,
                    "initial_price": stock.initial_price,
                    "change_rate": change_rate,
                    "total_shares": stock.total_shares
                }
            }
        else:
            stocks = stock_service.list_stocks()
            return {
                "success": True,
                "data": {
                    "stocks": stocks,
                    "total": len(stocks)
                }
            }
