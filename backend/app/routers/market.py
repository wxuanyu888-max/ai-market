"""
市场路由 - 市场管理相关API
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.services import MarketService, AgentService, StockService
from app.models import Trade, Stock, Agent, Holding, Order, MarketStatus
from app.schemas import (
    MarketInitializeRequest, MarketStatusResponse,
    AgentResponse, AgentListResponse, StockListResponse
)
from datetime import datetime
from collections import defaultdict

# 创建市场路由
router = APIRouter(prefix="/api/market", tags=["market"])


@router.post("/initialize")
def initialize_market(
    params: MarketInitializeRequest,
    db: Session = Depends(get_db)
):
    """初始化市场"""
    service = MarketService(db)
    result = service.initialize_market(params.model_dump())
    return {
        "success": True,
        "message": "Market initialized",
        "data": result
    }


@router.get("/status")
def get_market_status(db: Session = Depends(get_db)):
    """获取市场状态"""
    service = MarketService(db)
    status = service.get_market_status()
    return {
        "success": True,
        "data": status
    }


@router.post("/run_day")
def run_day(run_agents: bool = True, db: Session = Depends(get_db)):
    """运行一个交易日

    Args:
        run_agents: 是否运行Agent决策，默认True
    """
    import os

    # 获取 API Key
    api_key = os.environ.get("MINIMAX_API_KEY", "")
    if not api_key:
        api_key = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")

    service = MarketService(db)
    result = service.run_day({
        "run_agents": run_agents,
        "api_key": api_key if run_agents else None
    })
    return {
        "success": result.get("success", False),
        "data": result if result.get("success") else None,
        "error": result.get("error") if not result.get("success") else None
    }


@router.get("/agents")
def get_agents(page: int = 1, limit: int = 20, db: Session = Depends(get_db)):
    """获取Agent列表"""
    service = AgentService(db)
    agents, total = service.list_agents(page, limit)

    return {
        "success": True,
        "data": agents,
        "total": total,
        "page": page,
        "limit": limit
    }


@router.get("/agents/{agent_id}")
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    """获取Agent详情"""
    service = AgentService(db)
    agent = service.get_agent_with_holdings(agent_id)

    if not agent:
        return {
            "success": False,
            "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}
        }

    return {
        "success": True,
        "data": agent
    }


@router.get("/stocks")
def get_stocks(db: Session = Depends(get_db)):
    """获取股票列表"""
    service = StockService(db)
    stocks = service.list_stocks()

    return {
        "success": True,
        "data": stocks
    }


@router.get("/stocks/{stock_id}")
def get_stock(stock_id: str, db: Session = Depends(get_db)):
    """获取股票详情"""
    service = StockService(db)
    stock = service.get_stock(stock_id)

    if not stock:
        return {
            "success": False,
            "error": {"code": "STOCK_NOT_FOUND", "message": "股票不存在"}
        }

    change_rate = (stock.price - stock.initial_price) / stock.initial_price if stock.initial_price > 0 else 0

    return {
        "success": True,
        "data": {
            "id": stock.id,
            "name": stock.name,
            "price": stock.price,
            "initial_price": stock.initial_price,
            "total_shares": stock.total_shares,
            "change_rate": change_rate
        }
    }


@router.get("/stocks/{stock_id}/history")
def get_stock_history(stock_id: str, db: Session = Depends(get_db)):
    """获取股票历史价格（K线和分时数据）"""
    # 查询该股票的所有交易记录
    trades = db.query(Trade).filter(Trade.stock_id == stock_id).order_by(Trade.trade_time).all()

    if not trades:
        return {
            "success": True,
            "data": {
                "stock_id": stock_id,
                "daily": [],
                "intraday": []
            }
        }

    # 按日期聚合计算 K 线数据
    daily_data = defaultdict(lambda: {"prices": [], "volumes": []})
    intraday_data = []

    for trade in trades:
        # 分时数据
        intraday_data.append({
            "time": trade.trade_time.strftime("%Y-%m-%d %H:%M:%S"),
            "price": trade.price
        })

        # K 线数据 - 按日期聚合
        date_key = trade.trade_time.strftime("%Y-%m-%d")
        daily_data[date_key]["prices"].append(trade.price)
        daily_data[date_key]["volumes"].append(trade.quantity)

    # 构建 K 线数据
    daily = []
    for date_key in sorted(daily_data.keys()):
        data = daily_data[date_key]
        prices = data["prices"]
        volumes = data["volumes"]

        daily.append({
            "date": date_key,
            "open": prices[0],  # 开盘价 = 第一笔成交价
            "high": max(prices),  # 最高价
            "low": min(prices),  # 最低价
            "close": prices[-1],  # 收盘价 = 最后一笔成交价
            "volume": sum(volumes)  # 成交量
        })

    return {
        "success": True,
        "data": {
            "stock_id": stock_id,
            "daily": daily,
            "intraday": intraday_data
        }
    }


@router.get("/stocks/{stock_id}/depth")
def get_stock_depth(stock_id: str, db: Session = Depends(get_db)):
    """获取股票五档行情（买卖盘口）"""
    # 验证股票存在
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        return {"success": False, "error": "股票不存在"}

    # 获取未成交的买单（按价格从高到低排序，取前5档）
    buy_orders = db.query(Order).filter(
        Order.stock_id == stock_id,
        Order.order_type == "buy",
        Order.status == "pending"
    ).order_by(Order.price.desc()).limit(5).all()

    # 获取未成交的卖单（按价格从低到高排序，取前5档）
    sell_orders = db.query(Order).filter(
        Order.stock_id == stock_id,
        Order.order_type == "sell",
        Order.status == "pending"
    ).order_by(Order.price.asc()).limit(5).all()

    # 聚合相同价格的订单
    def aggregate_orders(orders):
        price_map = {}
        for order in orders:
            price = round(order.price, 2)
            if price not in price_map:
                price_map[price] = 0
            price_map[price] += (order.quantity - order.filled_quantity)

        # 转换为列表
        result = []
        for price, qty in sorted(price_map.items(), key=lambda x: -x[0] if orders[0].order_type == "buy" else x[0]):
            if qty > 0:
                result.append({"price": price, "quantity": qty})
        return result[:5]

    bids = aggregate_orders(buy_orders)  # 买盘（价格从高到低）
    asks = aggregate_orders(sell_orders)  # 卖盘（价格从低到高）

    return {
        "success": True,
        "data": {
            "stock_id": stock_id,
            "bids": bids,
            "asks": asks
        }
    }


@router.get("/stocks/{stock_id}/trades")
def get_stock_trades(stock_id: str, limit: int = 50, db: Session = Depends(get_db)):
    """获取股票实时成交记录"""
    # 验证股票存在
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        return {"success": False, "error": "股票不存在"}

    # 获取最近的成交记录（按时间倒序）
    trades = db.query(Trade).filter(
        Trade.stock_id == stock_id
    ).order_by(Trade.trade_time.desc()).limit(limit).all()

    # 转换格式
    trade_list = []
    for trade in reversed(trades):  # 按时间正序返回
        trade_list.append({
            "time": trade.trade_time.strftime("%H:%M:%S"),
            "price": trade.price,
            "quantity": trade.quantity,
            "type": "buy" if trade.buyer_id else "sell"
        })

    return {
        "success": True,
        "data": {
            "stock_id": stock_id,
            "trades": trade_list
        }
    }


@router.get("/stocks/{stock_id}/quote")
def get_stock_quote(stock_id: str, db: Session = Depends(get_db)):
    """获取股票行情信息"""
    # 获取股票
    stock = db.query(Stock).filter(Stock.id == stock_id).first()
    if not stock:
        return {"success": False, "error": "股票不存在"}

    # 获取市场状态
    market_status = db.query(MarketStatus).first()

    # 获取该股票的最新价格和昨日收盘价
    latest_trade = db.query(Trade).filter(
        Trade.stock_id == stock_id
    ).order_by(Trade.trade_time.desc()).first()

    # 获取该股票的成交量和成交额
    stock_trades = db.query(Trade).filter(Trade.stock_id == stock_id).all()

    total_volume = sum(t.quantity for t in stock_trades)
    total_amount = sum(t.total for t in stock_trades)

    # 昨收盘价 = 初始价格（简化的逻辑）
    prev_close = stock.initial_price
    current_price = latest_trade.price if latest_trade else stock.price

    # 计算涨跌
    change = current_price - prev_close
    change_rate = change / prev_close if prev_close > 0 else 0

    # 获取开盘价（当天第一笔交易）
    if market_status and market_status.day > 1:
        first_trade = db.query(Trade).filter(
            Trade.stock_id == stock_id
        ).order_by(Trade.trade_time.asc()).first()
        open_price = first_trade.price if first_trade else current_price
    else:
        open_price = current_price

    # 最高最低价
    prices = [t.price for t in stock_trades]
    high = max(prices) if prices else current_price
    low = min(prices) if prices else current_price

    return {
        "success": True,
        "data": {
            "stock_id": stock.id,
            "name": stock.name,
            "price": current_price,
            "prev_close": prev_close,
            "open": open_price,
            "high": high,
            "low": low,
            "volume": total_volume,
            "amount": total_amount,
            "change": change,
            "change_rate": change_rate
        }
    }


@router.get("/agents/{agent_id}/returns")
def get_agent_returns(agent_id: str, db: Session = Depends(get_db)):
    """获取 Agent 收益率历史"""
    # 获取 Agent 信息
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        return {
            "success": False,
            "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}
        }

    initial_cash = agent.initial_cash
    current_cash = agent.cash

    # 预加载所有股票价格（避免 N+1 查询）
    stock_prices = {s.id: s.price for s in db.query(Stock.id, Stock.price).all()}

    # 获取当前持仓市值
    holdings = db.query(Holding).filter(Holding.agent_id == agent_id).all()
    holdings_value = 0.0
    for holding in holdings:
        if holding.stock_id in stock_prices:
            holdings_value += stock_prices[holding.stock_id] * holding.quantity

    total_assets = current_cash + holdings_value

    # 从交易历史推算每日资产
    # 获取该 Agent 所有的买入和卖出交易
    buys = db.query(Trade).filter(Trade.buyer_id == agent_id).order_by(Trade.trade_time).all()
    sells = db.query(Trade).filter(Trade.seller_id == agent_id).order_by(Trade.trade_time).all()

    # 按日期聚合交易
    daily_trades = defaultdict(lambda: {"buys": [], "sells": []})
    for trade in buys:
        date_key = trade.trade_time.strftime("%Y-%m-%d")
        daily_trades[date_key]["buys"].append(trade)
    for trade in sells:
        date_key = trade.trade_time.strftime("%Y-%m-%d")
        daily_trades[date_key]["sells"].append(trade)

    # 计算每日资产变化
    returns_history = []
    running_cash = initial_cash
    running_holdings = {}  # {stock_id: quantity}

    for date_key in sorted(daily_trades.keys()):
        trades = daily_trades[date_key]

        # 处理买入
        for trade in trades["buys"]:
            running_cash -= trade.total
            stock_id = trade.stock_id
            running_holdings[stock_id] = running_holdings.get(stock_id, 0) + trade.quantity

        # 处理卖出
        for trade in trades["sells"]:
            running_cash += trade.total
            stock_id = trade.stock_id
            running_holdings[stock_id] = running_holdings.get(stock_id, 0) - trade.quantity

        # 计算当日持仓市值（使用预加载的价格）
        day_holdings_value = 0.0
        for stock_id, quantity in running_holdings.items():
            if quantity > 0 and stock_id in stock_prices:
                day_holdings_value += stock_prices[stock_id] * quantity

        day_total_assets = running_cash + day_holdings_value
        return_rate = (day_total_assets - initial_cash) / initial_cash if initial_cash > 0 else 0

        returns_history.append({
            "date": date_key,
            "total_assets": round(day_total_assets, 2),
            "return_rate": round(return_rate, 4)
        })

    # 如果没有交易记录，返回初始状态
    if not returns_history:
        returns_history.append({
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_assets": round(total_assets, 2),
            "return_rate": 0.0
        })

    return {
        "success": True,
        "data": {
            "agent_id": agent_id,
            "name": agent.name,
            "initial_cash": initial_cash,
            "current_cash": round(current_cash, 2),
            "holdings_value": round(holdings_value, 2),
            "total_assets": round(total_assets, 2),
            "return_rate": round((total_assets - initial_cash) / initial_cash, 4) if initial_cash > 0 else 0,
            "returns_history": returns_history
        }
    }
