"""
市场服务测试
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, Agent, Stock, Holding, MarketStatus, Order
from app.services.market_service import MarketService


@pytest.fixture
def market_service_db():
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


class TestMarketService:
    """MarketService 测试类"""

    def test_initialize_market(self, market_service_db):
        """测试初始化市场"""
        service = MarketService(market_service_db)
        result = service.initialize_market({
            "initial_agents": 10,
            "initial_cash": 10000.0,
            "initial_stocks": 100,  # 市场固定创建100只股票
            "initial_shares": 100,
            "initial_price": 10.0
        })

        assert result["total_agents"] == 10
        assert result["total_stocks"] == 100

        # 验证 Agent 创建
        agents = market_service_db.query(Agent).filter(Agent.id != "agent_market").all()
        assert len(agents) == 10

        # 验证股票创建
        stocks = market_service_db.query(Stock).all()
        assert len(stocks) == 100

        # 验证国家队
        market_agent = market_service_db.query(Agent).filter(Agent.id == "agent_market").first()
        assert market_agent is not None

        # 验证市场状态
        status = market_service_db.query(MarketStatus).first()
        assert status.day == 1
        assert status.is_running is False

    def test_get_market_status_not_initialized(self, market_service_db):
        """测试未初始化时的市场状态"""
        service = MarketService(market_service_db)
        result = service.get_market_status()

        assert result["day"] == 0
        assert result["total_agents"] == 0

    def test_get_market_status(self, market_service_db):
        """测试获取市场状态"""
        # 创建测试数据
        agent = Agent(id="agent_001", name="Agent 1", cash=10000.0)
        stock = Stock(id="stock_001", name="股票1", price=110.0, initial_price=100.0, total_shares=1000)
        status = MarketStatus(
            day=2,
            is_running=False,
            initial_market_value=100000.0,
            current_market_value=110000.0,
            prev_market_value=105000.0
        )
        market_service_db.add(agent)
        market_service_db.add(stock)
        market_service_db.add(status)
        market_service_db.commit()

        service = MarketService(market_service_db)
        result = service.get_market_status()

        assert result["day"] == 2
        assert result["total_agents"] == 1
        assert result["total_stocks"] == 1

    def test_calculate_market_value(self, market_service_db):
        """测试计算市场市值"""
        # 创建测试数据
        stock1 = Stock(id="stock_001", name="股票1", price=100.0, initial_price=100.0, total_shares=100)
        stock2 = Stock(id="stock_002", name="股票2", price=50.0, initial_price=50.0, total_shares=200)
        market_service_db.add(stock1)
        market_service_db.add(stock2)
        market_service_db.commit()

        service = MarketService(market_service_db)
        value = service.calculate_market_value()

        # 100 * 100 + 50 * 200 = 10000 + 10000 = 20000
        assert value == 20000.0


class TestMarketServiceRunDay:
    """市场运行日期测试"""

    def test_run_day_with_orders(self, market_service_db):
        """测试运行交易日（有订单）"""
        # 初始化市场
        service = MarketService(market_service_db)
        service.initialize_market({
            "initial_agents": 2,
            "initial_cash": 10000.0,
            "initial_stocks": 1,
            "initial_shares": 1000,
            "initial_price": 100.0
        })

        # 创建买单和卖单
        buy_order = Order(
            id="order_buy_001",
            agent_id="agent_0001",
            stock_id="stock_0001",
            order_type="buy",
            price=100.0,
            quantity=10,
            status="pending",
            filled_quantity=0
        )
        sell_order = Order(
            id="order_sell_001",
            agent_id="agent_market",
            stock_id="stock_0001",
            order_type="sell",
            price=100.0,
            quantity=10,
            status="pending",
            filled_quantity=0
        )
        market_service_db.add(buy_order)
        market_service_db.add(sell_order)
        market_service_db.commit()

        # 运行交易日
        result = service.run_day()

        assert result["success"] is True
        assert result["day"] == 1

    def test_run_day_no_orders(self, market_service_db):
        """测试运行交易日（无订单）"""
        # 初始化市场
        service = MarketService(market_service_db)
        service.initialize_market({
            "initial_agents": 2,
            "initial_cash": 10000.0,
            "initial_stocks": 1,
            "initial_shares": 1000,
            "initial_price": 100.0
        })

        result = service.run_day()

        assert result["success"] is True
        assert result["trades_count"] == 0
