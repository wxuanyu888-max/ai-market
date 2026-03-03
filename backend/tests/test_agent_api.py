"""
Agent 路由器测试
"""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, Agent, Stock, Holding, MarketStatus, ChatRoom
from app.main import app


@pytest.fixture
def agent_db():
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
def agent_client(agent_db):
    """创建测试客户端"""
    from app.database import get_db

    def override_get_db():
        try:
            yield agent_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def agent_data(agent_db):
    """创建示例数据"""
    # 创建 Agent
    agent1 = Agent(id="agent_001", name="Agent 1", cash=10000.0, frozen_cash=0.0, initial_cash=10000.0)
    agent2 = Agent(id="agent_002", name="Agent 2", cash=10000.0, frozen_cash=0.0, initial_cash=10000.0)
    agent_db.add(agent1)
    agent_db.add(agent2)

    # 创建股票
    stock = Stock(id="stock_001", name="股票1", price=100.0, initial_price=100.0, total_shares=1000)
    agent_db.add(stock)

    # 创建市场状态
    market_status = MarketStatus(day=1, is_running=False, initial_market_value=100000.0, current_market_value=100000.0)
    agent_db.add(market_status)

    # 创建聊天室
    chat_room = ChatRoom(id="public_room", name="公共聊天室", room_type="public", creator_id="system")
    agent_db.add(chat_room)

    agent_db.commit()
    return agent_db


class TestAgentDecisionAPI:
    """Agent 决策 API 测试"""

    def test_agent_decision_success(self, agent_client, agent_data):
        """测试获取 Agent 决策信息"""
        response = agent_client.post("/api/agent/decision?agent_id=agent_001")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "input" in data
        assert data["input"]["agent_id"] == "agent_001"

    def test_agent_decision_not_found(self, agent_client, agent_data):
        """测试 Agent 不存在"""
        response = agent_client.post("/api/agent/decision?agent_id=nonexistent")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False


class TestAgentActionAPI:
    """Agent 行动 API 测试"""

    def test_agent_action_hold(self, agent_client, agent_data):
        """测试 Agent 观望行动"""
        response = agent_client.post(
            "/api/agent/action?agent_id=agent_001",
            json={"trade": {"action": "hold"}}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_agent_action_buy(self, agent_client, agent_data):
        """测试 Agent 买入行动"""
        response = agent_client.post(
            "/api/agent/action?agent_id=agent_001",
            json={
                "trade": {
                    "action": "buy",
                    "stock_id": "stock_001",
                    "price": 100.0,
                    "quantity": 10
                }
            }
        )
        assert response.status_code == 200

    def test_agent_action_sell(self, agent_client, agent_data):
        """测试 Agent 卖出行动"""
        # 先给 agent_001 创建持仓
        holding = Holding(agent_id="agent_001", stock_id="stock_001", quantity=100, frozen_quantity=0)
        agent_data.add(holding)
        agent_data.commit()

        response = agent_client.post(
            "/api/agent/action?agent_id=agent_001",
            json={
                "trade": {
                    "action": "sell",
                    "stock_id": "stock_001",
                    "price": 100.0,
                    "quantity": 10
                }
            }
        )
        assert response.status_code == 200

    def test_agent_action_with_chat(self, agent_client, agent_data):
        """测试 Agent 带聊天行动"""
        response = agent_client.post(
            "/api/agent/action?agent_id=agent_001",
            json={
                "chat": {
                    "public": "Hello everyone!"
                }
            }
        )
        assert response.status_code == 200

    def test_agent_action_with_private_chat(self, agent_client, agent_data):
        """测试 Agent 私聊行动"""
        response = agent_client.post(
            "/api/agent/action?agent_id=agent_001",
            json={
                "chat": {
                    "private": {
                        "agent_id": "agent_002",
                        "message": "Hello"
                    }
                }
            }
        )
        assert response.status_code == 200

    def test_agent_action_create_group(self, agent_client, agent_data):
        """测试创建群聊"""
        response = agent_client.post(
            "/api/agent/action?agent_id=agent_001",
            json={
                "chat": {
                    "create_group": ["agent_001", "agent_002"]
                }
            }
        )
        assert response.status_code == 200


class TestAgentRunAPI:
    """Agent 运行 API 测试"""

    @patch.dict("os.environ", {"MINIMAX_API_KEY": "test_key"})
    def test_run_agent_no_api_key(self, agent_client, agent_data):
        """测试运行 Agent 但无 API key"""
        # 清除环境变量
        import os
        original = os.environ.get("MINIMAX_API_KEY")
        try:
            os.environ.pop("MINIMAX_API_KEY", None)
            os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)

            response = agent_client.post("/api/agent/run?agent_id=agent_001")
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is False
            assert "API_KEY" in data["error"]["code"]
        finally:
            if original:
                os.environ["MINIMAX_API_KEY"] = original
