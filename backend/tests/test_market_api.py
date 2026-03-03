"""
市场 API 集成测试
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, Agent, Stock, Holding, MarketStatus
from app.main import app


@pytest.fixture
def market_api_db():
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
def market_api_client(market_api_db):
    """创建测试客户端"""
    from app.database import get_db

    def override_get_db():
        try:
            yield market_api_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def market_api_data(market_api_db):
    """创建示例数据"""
    # 创建 Agent
    agent1 = Agent(id="agent_001", name="Agent 1", cash=10000.0)
    agent2 = Agent(id="agent_002", name="Agent 2", cash=15000.0)
    market_api_db.add(agent1)
    market_api_db.add(agent2)

    # 创建股票
    stock1 = Stock(id="stock_001", name="股票1", price=100.0, initial_price=100.0, total_shares=1000)
    stock2 = Stock(id="stock_002", name="股票2", price=50.0, initial_price=50.0, total_shares=2000)
    market_api_db.add(stock1)
    market_api_db.add(stock2)

    # 创建市场状态
    market_status = MarketStatus(day=1, is_running=False, initial_market_value=200000.0, current_market_value=200000.0)
    market_api_db.add(market_status)

    market_api_db.commit()
    return market_api_db


class TestMarketAPI:
    """市场 API 测试类"""

    def test_initialize_market(self, market_api_client, market_api_db):
        """测试初始化市场"""
        # 清空数据库
        market_api_db.query(Agent).delete()
        market_api_db.query(Stock).delete()
        market_api_db.query(MarketStatus).delete()
        market_api_db.commit()

        response = market_api_client.post("/api/market/initialize", json={
            "initial_agents": 5,
            "initial_cash": 10000.0,
            "initial_stocks": 3,
            "initial_shares": 100,
            "initial_price": 50.0
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_market_status(self, market_api_client, market_api_data):
        """测试获取市场状态"""
        response = market_api_client.get("/api/market/status")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_agents(self, market_api_client, market_api_data):
        """测试获取 Agent 列表"""
        response = market_api_client.get("/api/market/agents")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data

    def test_get_agents_with_pagination(self, market_api_client, market_api_data):
        """测试分页获取 Agent"""
        response = market_api_client.get("/api/market/agents?page=1&limit=1")
        assert response.status_code == 200

    def test_get_agent_detail(self, market_api_client, market_api_data):
        """测试获取 Agent 详情"""
        response = market_api_client.get("/api/market/agents/agent_001")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_agent_not_found(self, market_api_client, market_api_data):
        """测试获取不存在的 Agent"""
        response = market_api_client.get("/api/market/agents/nonexistent")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False

    def test_get_stocks(self, market_api_client, market_api_data):
        """测试获取股票列表"""
        response = market_api_client.get("/api/market/stocks")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]) == 2

    def test_get_stock_detail(self, market_api_client, market_api_data):
        """测试获取股票详情"""
        response = market_api_client.get("/api/market/stocks/stock_001")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == "stock_001"

    def test_get_stock_not_found(self, market_api_client, market_api_data):
        """测试获取不存在的股票"""
        response = market_api_client.get("/api/market/stocks/nonexistent")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
