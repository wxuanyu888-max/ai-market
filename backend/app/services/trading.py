"""
交易撮合服务 - A股标准撮合
"""
import uuid
from datetime import datetime
from typing import List, Optional, Tuple, Dict
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.models import Agent, Stock, Holding, Order, Trade, MarketStatus


class TradingService:
    """交易撮合服务"""

    def __init__(self, db: Session):
        self.db = db
        self.price_tick = 0.01  # 最小价格单位
        self.max_price_change = 0.1  # 涨跌幅10%

    def create_order(self, agent_id: str, stock_id: str, order_type: str,
                     price: float, quantity: int) -> dict:
        """创建订单"""
        # 验证Agent
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()
        if not agent:
            return {"success": False, "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}}

        # 验证股票
        stock = self.db.query(Stock).filter(Stock.id == stock_id).first()
        if not stock:
            return {"success": False, "error": {"code": "STOCK_NOT_FOUND", "message": "股票不存在"}}

        # 验证价格
        if price < self.price_tick:
            return {"success": False, "error": {"code": "INVALID_ORDER", "message": "价格不能小于最小价格单位"}}

        # 涨跌停检查
        market_status = self.db.query(MarketStatus).first()
        if market_status and market_status.day > 1:
            low_limit, high_limit = self.get_price_limit(stock)
            if price < low_limit or price > high_limit:
                return {"success": False, "error": {"code": "PRICE_LIMIT_EXCEEDED", "message": "超出涨跌停限制"}}

        # 验证资金/持仓
        if order_type == "buy":
            total_cost = price * quantity
            available_cash = agent.cash - agent.frozen_cash
            if available_cash < total_cost:
                return {"success": False, "error": {"code": "INSUFFICIENT_FUNDS", "message": "资金不足"}}

            # 冻结资金
            agent.frozen_cash += total_cost

        elif order_type == "sell":
            holding = self.db.query(Holding).filter(
                Holding.agent_id == agent_id,
                Holding.stock_id == stock_id
            ).first()

            if not holding:
                return {"success": False, "error": {"code": "INSUFFICIENT_HOLDINGS", "message": "无持仓"}}

            # 可卖出数量 = 总持仓 - 冻结数量（T+1）
            available_quantity = holding.quantity - holding.frozen_quantity
            if available_quantity < quantity:
                return {"success": False, "error": {"code": "INSUFFICIENT_HOLDINGS", "message": "持仓不足"}}

            # 冻结持仓
            holding.frozen_quantity += quantity

        else:
            return {"success": False, "error": {"code": "INVALID_ORDER", "message": "无效订单类型"}}

        # 创建订单
        order_id = f"order_{uuid.uuid4().hex[:8]}"
        order = Order(
            id=order_id,
            agent_id=agent_id,
            stock_id=stock_id,
            order_type=order_type,
            price=price,
            quantity=quantity,
            filled_quantity=0,
            status="pending"
        )
        self.db.add(order)
        self.db.commit()

        return {
            "success": True,
            "order": {
                "id": order.id,
                "status": order.status
            }
        }

    def cancel_order(self, order_id: str, agent_id: str) -> dict:
        """撤单"""
        order = self.db.query(Order).filter(
            Order.id == order_id,
            Order.agent_id == agent_id
        ).first()

        if not order:
            return {"success": False, "error": {"code": "ORDER_NOT_FOUND", "message": "订单不存在"}}

        if order.status != "pending":
            return {"success": False, "error": {"code": "INVALID_ORDER", "message": "订单状态不可撤销"}}

        # 解冻资金或持仓
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()

        if order.order_type == "buy":
            agent.frozen_cash -= order.price * order.quantity
        elif order.order_type == "sell":
            holding = self.db.query(Holding).filter(
                Holding.agent_id == agent_id,
                Holding.stock_id == order.stock_id
            ).first()
            if holding:
                holding.frozen_quantity -= order.quantity

        order.status = "cancelled"
        self.db.commit()

        return {"success": True, "order": {"id": order.id, "status": "cancelled"}}

    def get_pending_orders(self, stock_id: Optional[str] = None,
                          agent_id: Optional[str] = None) -> List[Order]:
        """获取待成交订单"""
        query = self.db.query(Order).filter(Order.status == "pending")
        if stock_id:
            query = query.filter(Order.stock_id == stock_id)
        if agent_id:
            query = query.filter(Order.agent_id == agent_id)
        return query.all()

    def match_orders(self, stock_id: str) -> List[dict]:
        """撮合订单 - 价格优先、时间优先"""
        # 获取该股票的pending订单
        buy_orders = self.db.query(Order).filter(
            Order.stock_id == stock_id,
            Order.order_type == "buy",
            Order.status == "pending"
        ).order_by(desc(Order.price), Order.created_at).all()

        sell_orders = self.db.query(Order).filter(
            Order.stock_id == stock_id,
            Order.order_type == "sell",
            Order.status == "pending"
        ).order_by(Order.price, Order.created_at).all()

        # ====== 做市商机制：当没有卖单时，从agent_market创建卖单 ======
        if not sell_orders and buy_orders:
            # 获取股票信息和agent_market的持仓
            stock = self.db.query(Stock).filter(Stock.id == stock_id).first()
            if stock:
                market_holding = self.db.query(Holding).filter(
                    Holding.agent_id == "agent_market",
                    Holding.stock_id == stock_id
                ).first()

                if market_holding and market_holding.quantity > 0:
                    # 为agent_market创建卖单
                    # 卖单价格 = 当前股价，确保与买单匹配
                    market_sell_order = Order(
                        id=f"order_market_{stock_id}_{uuid.uuid4().hex[:8]}",
                        agent_id="agent_market",
                        stock_id=stock_id,
                        order_type="sell",
                        price=stock.price,  # 使用当前市场价格
                        quantity=market_holding.quantity,  # 挂出全部持仓
                        filled_quantity=0,
                        status="pending"
                    )
                    self.db.add(market_sell_order)
                    self.db.flush()  # 刷新以获取ID
                    sell_orders = [market_sell_order]

        if not buy_orders or not sell_orders:
            return []

        # 预加载所有需要的关联数据到缓存
        cache = self._preload_trading_cache(buy_orders, sell_orders, stock_id)

        trades = []
        buy_idx = 0
        sell_idx = 0

        while buy_idx < len(buy_orders) and sell_idx < len(sell_orders):
            buy_order = buy_orders[buy_idx]
            sell_order = sell_orders[sell_idx]

            # 价格匹配：买价 >= 卖价
            if buy_order.price >= sell_order.price:
                # 成交数量
                trade_qty = min(
                    buy_order.quantity - buy_order.filled_quantity,
                    sell_order.quantity - sell_order.filled_quantity
                )

                if trade_qty > 0:
                    # 成交价格 = 卖方报价（被动方价格）
                    trade_price = sell_order.price

                    # 执行交易（传递缓存）
                    trade = self._execute_trade(
                        buy_order, sell_order, stock_id, trade_price, trade_qty, cache
                    )
                    trades.append(trade)

                    # 更新订单状态
                    buy_order.filled_quantity += trade_qty
                    sell_order.filled_quantity += trade_qty

                    if buy_order.filled_quantity >= buy_order.quantity:
                        buy_order.status = "filled"
                        buy_order.filled_at = datetime.now()
                        buy_idx += 1

                    if sell_order.filled_quantity >= sell_order.quantity:
                        sell_order.status = "filled"
                        sell_order.filled_at = datetime.now()
                        sell_idx += 1
                else:
                    break
            else:
                break

        self.db.commit()
        return trades

    def _preload_trading_cache(self, buy_orders: List[Order], sell_orders: List[Order], stock_id: str) -> Dict:
        """预加载交易缓存 - 批量查询减少数据库往返"""
        cache = {}

        # 收集所有需要的 agent_id
        agent_ids = set()
        for order in buy_orders:
            agent_ids.add(order.agent_id)
        for order in sell_orders:
            agent_ids.add(order.agent_id)

        # 批量查询所有 Agent
        agents = self.db.query(Agent).filter(Agent.id.in_(agent_ids)).all()
        for agent in agents:
            cache[f"agent_{agent.id}"] = agent

        # 批量查询所有持仓
        holding_keys = [(order.agent_id, stock_id) for order in buy_orders]
        holding_keys.extend([(order.agent_id, stock_id) for order in sell_orders])
        unique_holding_keys = list(set(holding_keys))

        if unique_holding_keys:
            holdings = self.db.query(Holding).filter(
                Holding.agent_id.in_([hk[0] for hk in unique_holding_keys]),
                Holding.stock_id == stock_id
            ).all()
            for holding in holdings:
                cache[f"holding_{holding.agent_id}_{stock_id}"] = holding

        # 预加载股票
        cache[f"stock_{stock_id}"] = self.db.query(Stock).filter(Stock.id == stock_id).first()

        return cache

    def _execute_trade(self, buy_order: Order, sell_order: Order,
                       stock_id: str, price: float, quantity: int,
                       cache: Optional[Dict] = None) -> dict:
        """执行一笔交易（带缓存优化）"""
        trade_id = f"trade_{uuid.uuid4().hex[:8]}"
        total = price * quantity
        trade_time = datetime.now()

        # 使用缓存避免重复查询
        if cache is None:
            cache = {}

        # 批量获取买方
        buyer_key = f"agent_{buy_order.agent_id}"
        if buyer_key not in cache:
            cache[buyer_key] = self.db.query(Agent).filter(Agent.id == buy_order.agent_id).first()
        buyer = cache[buyer_key]

        buyer.cash -= total
        buyer.frozen_cash -= price * quantity

        # 买方持仓 - 使用唯一索引查询
        holding_key = f"holding_{buy_order.agent_id}_{stock_id}"
        if holding_key not in cache:
            cache[holding_key] = self.db.query(Holding).filter(
                Holding.agent_id == buy_order.agent_id,
                Holding.stock_id == stock_id
            ).first()

        buyer_holding = cache[holding_key]

        if not buyer_holding:
            buyer_holding = Holding(
                agent_id=buy_order.agent_id,
                stock_id=stock_id,
                quantity=0,
                frozen_quantity=0
            )
            self.db.add(buyer_holding)
            cache[holding_key] = buyer_holding

        buyer_holding.quantity += quantity
        buyer_holding.frozen_quantity += quantity  # T+1冻结

        # 卖方
        seller_key = f"agent_{sell_order.agent_id}"
        if seller_key not in cache:
            cache[seller_key] = self.db.query(Agent).filter(Agent.id == sell_order.agent_id).first()
        seller = cache[seller_key]

        seller.cash += total

        # 卖方持仓
        seller_holding_key = f"holding_{sell_order.agent_id}_{stock_id}"
        if seller_holding_key not in cache:
            cache[seller_holding_key] = self.db.query(Holding).filter(
                Holding.agent_id == sell_order.agent_id,
                Holding.stock_id == stock_id
            ).first()

        seller_holding = cache[seller_holding_key]

        if seller_holding:
            seller_holding.quantity -= quantity
            seller_holding.frozen_quantity -= quantity

        # 更新股票价格 - 批量更新
        stock_key = f"stock_{stock_id}"
        if stock_key not in cache:
            cache[stock_key] = self.db.query(Stock).filter(Stock.id == stock_id).first()
        stock = cache[stock_key]
        stock.price = price

        # 记录交易
        trade = Trade(
            id=trade_id,
            buyer_id=buy_order.agent_id,
            seller_id=sell_order.agent_id,
            stock_id=stock_id,
            price=price,
            quantity=quantity,
            total=total,
            trade_time=trade_time
        )
        self.db.add(trade)

        return {
            "id": trade_id,
            "buyer_id": buy_order.agent_id,
            "seller_id": sell_order.agent_id,
            "stock_id": stock_id,
            "price": price,
            "quantity": quantity,
            "total": total,
            "trade_time": trade_time.isoformat()
        }

    def get_price_limit(self, stock: Stock) -> Tuple[float, float]:
        """获取涨跌停价格"""
        if stock.price <= 0:
            return 0.01, float('inf')

        low = round(stock.price * (1 - self.max_price_change), 2)
        high = round(stock.price * (1 + self.max_price_change), 2)

        # 确保低价不低于0.01
        if low < 0.01:
            low = 0.01

        return low, high

    def end_of_day(self):
        """日终处理：解冻T+1持仓，撤销未成交订单"""
        # 批量解冻T+1持仓
        holdings = self.db.query(Holding).filter(Holding.frozen_quantity > 0).all()
        for h in holdings:
            h.frozen_quantity = 0

        # 批量撤销未成交订单 - 预加载所有需要的关联数据
        pending_orders = self.db.query(Order).filter(Order.status == "pending").all()

        # 收集所有需要的 agent_id
        agent_ids = set(order.agent_id for order in pending_orders)
        # 批量查询所有 Agent
        agents = self.db.query(Agent).filter(Agent.id.in_(agent_ids)).all()
        agent_map = {a.id: a for a in agents}

        # 收集所有需要的持仓
        holding_keys = [(order.agent_id, order.stock_id) for order in pending_orders if order.order_type == "sell"]
        if holding_keys:
            holdings = self.db.query(Holding).filter(
                Holding.agent_id.in_([hk[0] for hk in holding_keys]),
                Holding.stock_id.in_([hk[1] for hk in holding_keys])
            ).all()
            holding_map = {(h.agent_id, h.stock_id): h for h in holdings}
        else:
            holding_map = {}

        # 批量处理订单
        for order in pending_orders:
            agent = agent_map.get(order.agent_id)
            if agent:
                if order.order_type == "buy":
                    agent.frozen_cash -= order.price * order.quantity
                elif order.order_type == "sell":
                    holding = holding_map.get((order.agent_id, order.stock_id))
                    if holding:
                        holding.frozen_quantity -= order.quantity

            order.status = "cancelled"

        self.db.commit()

    def get_trades(self, stock_id: Optional[str] = None,
                   page: int = 1, limit: int = 50) -> Tuple[List[dict], int]:
        """获取交易记录"""
        query = self.db.query(Trade)
        if stock_id:
            query = query.filter(Trade.stock_id == stock_id)

        total = query.count()
        trades = query.order_by(Trade.trade_time.desc()).offset((page-1)*limit).limit(limit).all()

        result = []
        for t in trades:
            result.append({
                "id": t.id,
                "buyer_id": t.buyer_id,
                "seller_id": t.seller_id,
                "stock_id": t.stock_id,
                "price": t.price,
                "quantity": t.quantity,
                "total": t.total,
                "trade_time": t.trade_time
            })

        return result, total

    def get_orders(self, agent_id: Optional[str] = None,
                   stock_id: Optional[str] = None,
                   status: Optional[str] = None) -> List[dict]:
        """获取订单列表"""
        query = self.db.query(Order)
        if agent_id:
            query = query.filter(Order.agent_id == agent_id)
        if stock_id:
            query = query.filter(Order.stock_id == stock_id)
        if status:
            query = query.filter(Order.status == status)

        orders = query.order_by(Order.created_at.desc()).all()

        result = []
        for o in orders:
            result.append({
                "id": o.id,
                "agent_id": o.agent_id,
                "stock_id": o.stock_id,
                "order_type": o.order_type,
                "price": o.price,
                "quantity": o.quantity,
                "filled_quantity": o.filled_quantity,
                "status": o.status,
                "created_at": o.created_at
            })

        return result
