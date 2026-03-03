"""
API 集成测试
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, Agent, Stock, Order, Trade, Holding, MarketStatus
from app.main import app


@pytest.fixture
def api_db():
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
def api_client(api_db, monkeypatch):
    """创建测试客户端，mock 数据库依赖"""
    from app.database import get_db

    def override_get_db():
        try:
            yield api_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_api_data(api_db):
    """创建示例数据"""
    # 创建 Agent
    agent1 = Agent(id="agent_001", name="Agent 1", cash=10000.0)
    agent2 = Agent(id="agent_002", name="Agent 2", cash=10000.0)
    api_db.add(agent1)
    api_db.add(agent2)

    # 创建股票
    stock = Stock(id="stock_001", name="股票1", price=100.0, initial_price=100.0, total_shares=1000)
    api_db.add(stock)

    # 创建持仓
    holding = Holding(agent_id="agent_002", stock_id="stock_001", quantity=100, frozen_quantity=0)
    api_db.add(holding)

    # 创建市场状态
    market_status = MarketStatus(day=1, is_running=False, initial_market_value=100000.0, current_market_value=100000.0)
    api_db.add(market_status)

    api_db.commit()
    return api_db


class TestOrderAPI:
    """订单 API 测试类"""

    def test_create_order(self, api_client, sample_api_data):
        """测试创建订单 API"""
        response = api_client.post("/api/orders", json={
            "agent_id": "agent_001",
            "stock_id": "stock_001",
            "order_type": "buy",
            "price": 100.0,
            "quantity": 10
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "order" in data

    def test_create_order_invalid_agent(self, api_client, sample_api_data):
        """测试创建订单时 Agent 不存在"""
        response = api_client.post("/api/orders", json={
            "agent_id": "nonexistent",
            "stock_id": "stock_001",
            "order_type": "buy",
            "price": 100.0,
            "quantity": 10
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False

    def test_cancel_order(self, api_client, sample_api_data):
        """测试撤单 API"""
        # 先创建订单
        response = api_client.post("/api/orders", json={
            "agent_id": "agent_001",
            "stock_id": "stock_001",
            "order_type": "buy",
            "price": 100.0,
            "quantity": 10
        })
        order_id = response.json()["order"]["id"]

        # 撤单
        response = api_client.delete(f"/api/orders/{order_id}?agent_id=agent_001")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_orders(self, api_client, sample_api_data):
        """测试获取订单列表 API"""
        # 先创建订单
        api_client.post("/api/orders", json={
            "agent_id": "agent_001",
            "stock_id": "stock_001",
            "order_type": "buy",
            "price": 100.0,
            "quantity": 10
        })

        response = api_client.get("/api/orders")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) >= 1

    def test_get_orders_with_filters(self, api_client, sample_api_data):
        """测试带过滤条件的获取订单 API"""
        response = api_client.get("/api/orders?agent_id=agent_001&status=pending")
        assert response.status_code == 200

    def test_get_trades(self, api_client, sample_api_data):
        """测试获取交易记录 API"""
        response = api_client.get("/api/trades")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "total" in data
