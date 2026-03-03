"""
Agent 服务 - Agent 信息管理
"""
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload
from app.models import Agent, Holding, Stock


class AgentService:
    """Agent服务 - 管理Agent信息查询"""

    def __init__(self, db: Session):
        self.db = db

    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """获取Agent信息"""
        return self.db.query(Agent).filter(Agent.id == agent_id).first()

    def get_agent_with_holdings(self, agent_id: str) -> dict:
        """获取Agent详细信息（含持仓）- 优化版本，使用 JOIN 避免 N+1 查询"""
        # 使用 joinedload 预加载持仓
        agent = self.db.query(Agent).options(
            joinedload(Agent.holdings)
        ).filter(Agent.id == agent_id).first()

        if not agent:
            return None

        # 预加载股票价格（一次性查询）
        stock_prices = {
            s.id: s.price for s in self.db.query(Stock.id, Stock.price).all()
        }

        holdings_dict = {}
        holdings_value = 0.0

        for h in agent.holdings:
            holdings_dict[h.stock_id] = h.quantity
            if h.stock_id in stock_prices:
                holdings_value += stock_prices[h.stock_id] * h.quantity

        return {
            "id": agent.id,
            "name": agent.name,
            "cash": agent.cash,
            "initial_cash": agent.initial_cash,
            "holdings": holdings_dict,
            "total_assets": agent.cash + holdings_value
        }

    def list_agents(self, page: int = 1, limit: int = 20) -> Tuple[List[dict], int]:
        """获取Agent列表 - 优化版本，使用 JOIN 避免 N+1 查询"""
        query = self.db.query(Agent).filter(Agent.id != "agent_market")
        total = query.count()

        # 使用 joinedload 预加载持仓
        agents = query.options(
            joinedload(Agent.holdings)
        ).offset((page - 1) * limit).limit(limit).all()

        # 预加载股票价格（一次性查询）
        stock_prices = {
            s.id: s.price for s in self.db.query(Stock.id, Stock.price).all()
        }

        result = []
        for agent in agents:
            holdings_dict = {}
            holdings_value = 0.0

            for h in agent.holdings:
                holdings_dict[h.stock_id] = h.quantity
                if h.stock_id in stock_prices:
                    holdings_value += stock_prices[h.stock_id] * h.quantity

            result.append({
                "id": agent.id,
                "name": agent.name,
                "cash": agent.cash,
                "initial_cash": agent.initial_cash,
                "holdings": holdings_dict,
                "total_assets": agent.cash + holdings_value
            })

        return result, total
