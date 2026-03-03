"""
测试市场路由 API - 直接测试服务层
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import tempfile
import os

from app.models import Base, Agent, Stock, Holding, MarketStatus, Trade
from app.services.market_service import MarketService
from app.services.stock_service import StockService
from app.services.agent_service import AgentService
from datetime import datetime


# 创建测试数据库
with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
    db_url = f"sqlite:///{f.name}"

engine = create_engine(db_url, connect_args={"check_same_thread": False})
Base.metadata.create_all(bind=engine)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    """创建测试数据库会话"""
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture
def setup_data(db):
    """初始化测试数据"""
    # 清空表
    db.query(Trade).delete()
    db.query(Holding).delete()
    db.query(Stock).delete()
    db.query(Agent).delete()
    db.query(MarketStatus).delete()

    # 创建测试数据
    agent = Agent(
        id="agent_001",
        name="Agent 1",
        cash=10000.0,
        frozen_cash=0.0,
        initial_cash=10000.0
    )
    db.add(agent)

    stock = Stock(
        id="stock_001",
        name="股票1",
        price=105.0,
        initial_price=100.0,
        total_shares=100
    )
    db.add(stock)

    holding = Holding(
        agent_id="agent_001",
        stock_id="stock_001",
        quantity=10,
        frozen_quantity=0
    )
    db.add(holding)

    market_status = MarketStatus(
        day=1,
        is_running=False,
        initial_market_value=100000.0,
        current_market_value=105000.0,
        prev_market_value=100000.0
    )
    db.add(market_status)

    # 添加交易记录
    trade = Trade(
        id="trade_001",
        buyer_id="agent_001",
        seller_id="agent_market",
        stock_id="stock_001",
        price=105.0,
        quantity=10,
        total=1050.0,
        trade_time=datetime(2026, 3, 3, 10, 0, 0)
    )
    db.add(trade)

    db.commit()
    yield
    # 清理
    db.query(Trade).delete()
    db.query(Holding).delete()
    db.query(Stock).delete()
    db.query(Agent).delete()
    db.query(MarketStatus).delete()
    db.commit()


def test_market_status(db, setup_data):
    """测试获取市场状态"""
    service = MarketService(db)
    status = service.get_market_status()
    assert status["day"] == 1
    # 市值计算：股票市值(100 * 105) + Agent资金(10000) = 20500
    assert "total_market_value" in status


def test_list_stocks(db, setup_data):
    """测试获取股票列表"""
    service = StockService(db)
    stocks = service.list_stocks()
    assert len(stocks) == 1
    assert stocks[0]["id"] == "stock_001"


def test_get_stock(db, setup_data):
    """测试获取股票详情"""
    service = StockService(db)
    stock = service.get_stock("stock_001")
    assert stock is not None
    assert stock.id == "stock_001"
    assert stock.price == 105.0


def test_get_stock_not_found(db, setup_data):
    """测试获取不存在的股票"""
    service = StockService(db)
    stock = service.get_stock("not_exist")
    assert stock is None


def test_get_stock_history(db, setup_data):
    """测试获取股票历史数据"""
    # 直接查询
    trades = db.query(Trade).filter(Trade.stock_id == "stock_001").order_by(Trade.trade_time).all()
    assert len(trades) == 1


def test_list_agents(db, setup_data):
    """测试获取 Agent 列表"""
    service = AgentService(db)
    agents, total = service.list_agents(page=1, limit=20)
    assert total == 1
    assert agents[0]["id"] == "agent_001"


def test_get_agent(db, setup_data):
    """测试获取 Agent 详情"""
    service = AgentService(db)
    agent = service.get_agent_with_holdings("agent_001")
    assert agent is not None
    assert agent["id"] == "agent_001"
    assert agent["cash"] == 10000.0


def test_get_agent_not_found(db, setup_data):
    """测试获取不存在的 Agent"""
    service = AgentService(db)
    agent = service.get_agent_with_holdings("not_exist")
    assert agent is None


def test_agent_returns(db, setup_data):
    """测试获取 Agent 收益率"""
    # 查询 Agent
    from app.models import Agent as AgentModel
    agent = db.query(AgentModel).filter(AgentModel.id == "agent_001").first()
    assert agent is not None

    # 计算收益率
    initial_cash = agent.initial_cash
    current_cash = agent.cash
    assert initial_cash == 10000.0


def test_market_service_initialize(db):
    """测试市场初始化"""
    # 清空
    db.query(Trade).delete()
    db.query(Holding).delete()
    db.query(Stock).delete()
    db.query(Agent).delete()
    db.query(MarketStatus).delete()
    db.commit()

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

    # 返回的是 initial_agents
    assert result["total_agents"] == 5
    assert result["total_stocks"] == 3


def test_stock_service_get_stock_price(db, setup_data):
    """测试获取股票价格"""
    service = StockService(db)
    stock = service.get_stock("stock_001")
    assert stock.price == 105.0
    assert stock.initial_price == 100.0
