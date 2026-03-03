"""
补充测试 - 提高覆盖率
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, Agent, Stock, Holding, Order, MarketStatus
from app.services.market_service import MarketService
from app.services.stock_service import StockService


def create_test_db():
    """创建测试数据库"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def test_stock_service_get_price_limit_day1():
    """测试首日涨跌停价格（无前一日收盘价）"""
    db = create_test_db()

    # 创建股票
    stock = Stock(
        id="stock_001",
        name="测试股票",
        price=100.0,
        initial_price=100.0,
        total_shares=1000
    )
    db.add(stock)

    # 创建市场状态（第一天）
    market = MarketStatus(
        day=1,
        is_running=False,
        initial_market_value=100000.0,
        current_market_value=100000.0,
        prev_market_value=100000.0
    )
    db.add(market)
    db.commit()

    service = StockService(db)
    low, high = service.get_price_limit("stock_001", day=1)

    # 第一天无涨跌幅限制
    assert low == 0.01
    assert high == float('inf')


def test_stock_service_get_price_limit_normal_day():
    """测试正常交易日涨跌停价格"""
    db = create_test_db()

    stock = Stock(
        id="stock_001",
        name="测试股票",
        price=100.0,
        initial_price=100.0,
        total_shares=1000
    )
    db.add(stock)

    market = MarketStatus(
        day=2,
        is_running=False,
        initial_market_value=100000.0,
        current_market_value=100000.0,
        prev_market_value=100000.0
    )
    db.add(market)
    db.commit()

    service = StockService(db)
    low, high = service.get_price_limit("stock_001", day=2)

    # 正常日涨跌幅10%（浮点数精度）
    assert abs(low - 90.0) < 0.01
    assert abs(high - 110.0) < 0.01


def test_stock_service_get_price_limit_not_found():
    """测试获取不存在股票的涨跌停"""
    db = create_test_db()

    stock = Stock(
        id="stock_001",
        name="测试股票",
        price=100.0,
        initial_price=100.0,
        total_shares=1000
    )
    db.add(stock)
    db.commit()

    service = StockService(db)
    low, high = service.get_price_limit("not_exist", day=1)

    assert low == 0.0
    assert high == float('inf')


def test_market_service_get_status_not_initialized():
    """测试未初始化时的市场状态"""
    db = create_test_db()

    service = MarketService(db)
    status = service.get_market_status()

    assert status["total_agents"] == 0
    assert status["total_stocks"] == 0


def test_market_service_initialize_and_get_status():
    """测试初始化后获取状态"""
    db = create_test_db()

    service = MarketService(db)
    result = service.initialize_market({
        "initial_agents": 5,
        "initial_cash": 10000.0,
        "initial_stocks": 3,
        "initial_shares": 100,
        "initial_price": 100.0,
        "trades_per_day": 20,
        "new_agent_threshold": 0.10,
        "new_agent_count": 2,
        "new_agent_cash": 5000.0
    })

    # 验证返回结果
    assert result["total_agents"] == 5
    assert result["total_stocks"] == 3


def test_market_service_calculate_market_value():
    """测试计算市场市值"""
    db = create_test_db()

    # 创建股票
    stock1 = Stock(id="s1", name="股票1", price=100.0, initial_price=100.0, total_shares=100)
    stock2 = Stock(id="s2", name="股票2", price=50.0, initial_price=50.0, total_shares=200)
    db.add(stock1)
    db.add(stock2)
    db.commit()

    service = MarketService(db)
    value = service.calculate_market_value()

    # 100 * 100 + 50 * 200 = 10000 + 10000 = 20000
    assert value == 20000.0


def test_trading_create_order_with_invalid_price():
    """测试无效价格订单"""
    db = create_test_db()

    agent = Agent(id="a1", name="Agent 1", cash=10000.0, frozen_cash=0.0, initial_cash=10000.0)
    stock = Stock(id="s1", name="股票1", price=100.0, initial_price=100.0, total_shares=1000)
    db.add(agent)
    db.add(stock)
    db.commit()

    from app.services.trading import TradingService
    service = TradingService(db)

    result = service.create_order("a1", "s1", "buy", 0, 10)
    assert result["success"] is False
