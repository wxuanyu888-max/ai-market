"""
服务层单元测试
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, Agent, Stock, Holding
from app.services import AgentService, StockService


@pytest.fixture
def service_db():
    """创建测试数据库"""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture
def service_data(service_db):
    """创建示例数据"""
    # 创建 Agent
    agent1 = Agent(id="agent_001", name="Agent 1", cash=10000.0)
    agent2 = Agent(id="agent_002", name="Agent 2", cash=15000.0)
    agent_market = Agent(id="agent_market", name="Market", cash=0, is_market_maker=True)
    service_db.add(agent1)
    service_db.add(agent2)
    service_db.add(agent_market)

    # 创建股票
    stock1 = Stock(id="stock_001", name="股票1", price=100.0, initial_price=100.0, total_shares=1000)
    stock2 = Stock(id="stock_002", name="股票2", price=50.0, initial_price=50.0, total_shares=2000)
    service_db.add(stock1)
    service_db.add(stock2)

    # 创建持仓
    holding1 = Holding(agent_id="agent_001", stock_id="stock_001", quantity=100, frozen_quantity=0)
    holding2 = Holding(agent_id="agent_002", stock_id="stock_002", quantity=200, frozen_quantity=0)
    service_db.add(holding1)
    service_db.add(holding2)

    service_db.commit()
    return service_db


class TestAgentService:
    """AgentService 测试类"""

    def test_get_agent(self, service_data):
        """测试获取 Agent"""
        service = AgentService(service_data)
        agent = service.get_agent("agent_001")
        assert agent is not None
        assert agent.id == "agent_001"
        assert agent.cash == 10000.0

    def test_get_agent_not_found(self, service_data):
        """测试获取不存在的 Agent"""
        service = AgentService(service_data)
        agent = service.get_agent("nonexistent")
        assert agent is None

    def test_get_agent_with_holdings(self, service_data):
        """测试获取 Agent 详情（含持仓）"""
        service = AgentService(service_data)
        result = service.get_agent_with_holdings("agent_001")
        assert result is not None
        assert result["id"] == "agent_001"
        assert result["cash"] == 10000.0
        assert "stock_001" in result["holdings"]
        assert result["total_assets"] == 10000.0 + (100 * 100)  # cash + holdings value

    def test_get_agent_with_holdings_not_found(self, service_data):
        """测试获取不存在的 Agent 详情"""
        service = AgentService(service_data)
        result = service.get_agent_with_holdings("nonexistent")
        assert result is None

    def test_list_agents(self, service_data):
        """测试获取 Agent 列表"""
        service = AgentService(service_data)
        result, total = service.list_agents()
        # 应该排除 agent_maker
        assert total == 2
        assert len(result) == 2

    def test_list_agents_with_pagination(self, service_data):
        """测试分页"""
        service = AgentService(service_data)
        result, total = service.list_agents(page=1, limit=1)
        assert len(result) == 1
        assert total == 2


class TestStockService:
    """StockService 测试类"""

    def test_get_stock(self, service_data):
        """测试获取股票"""
        service = StockService(service_data)
        stock = service.get_stock("stock_001")
        assert stock is not None
        assert stock.id == "stock_001"
        assert stock.price == 100.0

    def test_get_stock_not_found(self, service_data):
        """测试获取不存在的股票"""
        service = StockService(service_data)
        stock = service.get_stock("nonexistent")
        assert stock is None

    def test_list_stocks(self, service_data):
        """测试获取股票列表"""
        service = StockService(service_data)
        stocks = service.list_stocks()
        assert len(stocks) == 2
        assert stocks[0]["id"] == "stock_001"
        assert "change_rate" in stocks[0]

    def test_get_price_limit_day1(self, service_data):
        """测试第一天无涨跌幅限制"""
        service = StockService(service_data)
        low, high = service.get_price_limit("stock_001", day=1)
        assert low == 0.01
        assert high == float('inf')

    def test_get_price_limit_normal_day(self, service_data):
        """测试日常涨跌幅限制"""
        service = StockService(service_data)
        low, high = service.get_price_limit("stock_001", day=2)
        assert low == pytest.approx(90.0)  # 100 * 0.9
        assert high == pytest.approx(110.0)  # 100 * 1.1

    def test_get_price_limit_not_found(self, service_data):
        """测试不存在股票的涨跌停"""
        service = StockService(service_data)
        low, high = service.get_price_limit("nonexistent", day=2)
        assert low == 0.0
        assert high == float('inf')
