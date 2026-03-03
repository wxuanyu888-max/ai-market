"""
TradingService 单元测试
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Agent, Stock, Order, Trade, Holding, MarketStatus
from app.services.trading import TradingService


@pytest.fixture
def test_db():
    """创建测试数据库"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture
def sample_data(test_db):
    """创建示例数据"""
    # 创建 Agent
    agent1 = Agent(id="agent_001", name="Agent 1", cash=10000.0)
    agent2 = Agent(id="agent_002", name="Agent 2", cash=10000.0)
    test_db.add(agent1)
    test_db.add(agent2)

    # 创建股票
    stock = Stock(id="stock_001", name="股票1", price=100.0, initial_price=100.0, total_shares=1000)
    test_db.add(stock)

    # 创建持仓
    holding = Holding(agent_id="agent_002", stock_id="stock_001", quantity=100, frozen_quantity=0)
    test_db.add(holding)

    # 创建市场状态
    market_status = MarketStatus(day=1, is_running=False, initial_market_value=100000.0, current_market_value=100000.0)
    test_db.add(market_status)

    test_db.commit()
    return test_db


class TestTradingService:
    """TradingService 测试类"""

    def test_create_order_agent_not_found(self, sample_data):
        """测试创建订单时 Agent 不存在"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="nonexistent",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )
        assert result["success"] is False
        assert result["error"]["code"] == "AGENT_NOT_FOUND"

    def test_create_order_stock_not_found(self, sample_data):
        """测试创建订单时股票不存在"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="agent_001",
            stock_id="nonexistent",
            order_type="buy",
            price=100.0,
            quantity=10
        )
        assert result["success"] is False
        assert result["error"]["code"] == "STOCK_NOT_FOUND"

    def test_create_order_invalid_price(self, sample_data):
        """测试价格无效"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=0.001,  # 小于最小价格单位 0.01
            quantity=10
        )
        assert result["success"] is False
        assert result["error"]["code"] == "INVALID_ORDER"

    def test_create_buy_order_success(self, sample_data):
        """测试成功创建买单"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )
        assert result["success"] is True
        assert "order" in result

        # 验证资金被冻结
        agent = sample_data.query(Agent).filter(Agent.id == "agent_001").first()
        assert agent.frozen_cash == 1000.0  # 100 * 10

    def test_create_buy_order_insufficient_funds(self, sample_data):
        """测试资金不足"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=2000.0,  # 2000 * 10 = 20000 > 10000
            quantity=10
        )
        assert result["success"] is False
        assert result["error"]["code"] == "INSUFFICIENT_FUNDS"

    def test_create_sell_order_success(self, sample_data):
        """测试成功创建卖单"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="agent_002",
            stock_id="stock_001",
            order_type="sell",
            price=100.0,
            quantity=10
        )
        assert result["success"] is True

        # 验证持仓被冻结
        holding = sample_data.query(Holding).filter(
            Holding.agent_id == "agent_002",
            Holding.stock_id == "stock_001"
        ).first()
        assert holding.frozen_quantity == 10

    def test_create_sell_order_insufficient_holdings(self, sample_data):
        """测试持仓不足"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="agent_002",
            stock_id="stock_001",
            order_type="sell",
            price=100.0,
            quantity=200  # 只有100股
        )
        assert result["success"] is False
        assert result["error"]["code"] == "INSUFFICIENT_HOLDINGS"

    def test_create_invalid_order_type(self, sample_data):
        """测试无效订单类型"""
        service = TradingService(sample_data)
        result = service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="invalid",
            price=100.0,
            quantity=10
        )
        assert result["success"] is False
        assert result["error"]["code"] == "INVALID_ORDER"

    def test_cancel_order_not_found(self, sample_data):
        """测试撤单时订单不存在"""
        service = TradingService(sample_data)
        result = service.cancel_order("nonexistent", "agent_001")
        assert result["success"] is False
        assert result["error"]["code"] == "ORDER_NOT_FOUND"

    def test_cancel_order_success(self, sample_data):
        """测试成功撤单"""
        # 先创建订单
        service = TradingService(sample_data)
        service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )

        # 获取订单
        order = sample_data.query(Order).filter(Order.agent_id == "agent_001").first()

        # 撤单
        result = service.cancel_order(order.id, "agent_001")
        assert result["success"] is True

        # 验证资金解冻
        agent = sample_data.query(Agent).filter(Agent.id == "agent_001").first()
        assert agent.frozen_cash == 0.0

    def test_cancel_filled_order_fails(self, sample_data):
        """测试撤销已成交订单失败"""
        # 创建并成交订单
        service = TradingService(sample_data)

        # 创建买单
        result = service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )
        order_id = result["order"]["id"]

        # 修改订单状态为 filled
        order = sample_data.query(Order).filter(Order.id == order_id).first()
        order.status = "filled"

        # 尝试撤单
        result = service.cancel_order(order_id, "agent_001")
        assert result["success"] is False

    def test_get_pending_orders(self, sample_data):
        """测试获取待成交订单"""
        service = TradingService(sample_data)

        # 创建订单
        service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )

        # 获取待成交订单
        orders = service.get_pending_orders()
        assert len(orders) == 1

        # 按股票过滤
        orders = service.get_pending_orders(stock_id="stock_001")
        assert len(orders) == 1

        # 按 Agent 过滤
        orders = service.get_pending_orders(agent_id="agent_001")
        assert len(orders) == 1

    def test_match_orders_no_orders(self, sample_data):
        """测试无订单时撮合"""
        service = TradingService(sample_data)
        trades = service.match_orders("stock_001")
        assert trades == []

    def test_match_orders_single_order(self, sample_data):
        """测试只有单边订单"""
        service = TradingService(sample_data)
        service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )

        trades = service.match_orders("stock_001")
        assert trades == []  # 只有买单，没有卖单

    def test_match_orders_success(self, sample_data):
        """测试撮合成功"""
        service = TradingService(sample_data)

        # 创建买单
        service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )

        # 创建卖单
        service.create_order(
            agent_id="agent_002",
            stock_id="stock_001",
            order_type="sell",
            price=100.0,
            quantity=10
        )

        # 撮合
        trades = service.match_orders("stock_001")
        assert len(trades) == 1
        assert trades[0]["buyer_id"] == "agent_001"
        assert trades[0]["seller_id"] == "agent_002"
        assert trades[0]["quantity"] == 10

    def test_get_price_limit(self, sample_data):
        """测试涨跌停价格计算"""
        service = TradingService(sample_data)
        stock = sample_data.query(Stock).first()

        # 测试正常价格
        low, high = service.get_price_limit(stock)
        assert low == 90.0  # 100 * (1 - 0.1)
        assert high == 110.0  # 100 * (1 + 0.1)

        # 测试价格为0
        stock.price = 0
        low, high = service.get_price_limit(stock)
        assert low == 0.01
        assert high == float('inf')

        # 测试低价股票
        stock.price = 0.05
        low, high = service.get_price_limit(stock)
        # round(0.05 * 0.9, 2) = 0.05
        assert low == 0.05

    def test_get_trades(self, sample_data):
        """测试获取交易记录"""
        service = TradingService(sample_data)

        # 创建并成交订单
        service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )
        service.create_order(
            agent_id="agent_002",
            stock_id="stock_001",
            order_type="sell",
            price=100.0,
            quantity=10
        )
        service.match_orders("stock_001")

        # 获取交易记录
        trades, total = service.get_trades()
        assert len(trades) == 1
        assert total == 1

    def test_get_orders(self, sample_data):
        """测试获取订单列表"""
        service = TradingService(sample_data)

        # 创建订单
        service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )

        # 获取订单
        orders = service.get_orders()
        assert len(orders) == 1

        # 按状态过滤
        orders = service.get_orders(status="pending")
        assert len(orders) == 1

    def test_end_of_day(self, sample_data):
        """测试日终处理"""
        service = TradingService(sample_data)

        # 创建订单
        service.create_order(
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )

        # 日终处理
        service.end_of_day()

        # 刷新会话以获取最新数据
        sample_data.expire_all()

        # 验证持仓解冻
        holding = sample_data.query(Holding).filter(
            Holding.agent_id == "agent_002",
            Holding.stock_id == "stock_001"
        ).first()
        assert holding.frozen_quantity == 0

        # 验证订单被撤销 - 查找被撤销的订单
        order = sample_data.query(Order).filter(Order.status == "cancelled").first()
        assert order is not None
