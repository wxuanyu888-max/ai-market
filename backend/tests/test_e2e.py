"""
E2E 测试 - 关键用户流程
需要先启动后端: uvicorn app.main:app --reload
"""
import pytest
import requests

BASE_URL = "http://localhost:8000"


def is_server_running():
    """检查服务器是否运行"""
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False


@pytest.fixture
def check_server():
    """确保服务器运行"""
    if not is_server_running():
        pytest.skip("Backend server not running. Start with: uvicorn app.main:app --reload")


class TestMarketFlow:
    """市场流程测试"""

    def test_health_check(self, check_server):
        """测试健康检查"""
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_root_endpoint(self, check_server):
        """测试根端点"""
        response = requests.get(f"{BASE_URL}/")
        assert response.status_code == 200
        assert "version" in response.json()

    def test_initialize_market(self, check_server):
        """测试初始化市场"""
        response = requests.post(
            f"{BASE_URL}/api/market/initialize",
            json={
                "initial_agents": 10,
                "initial_cash": 10000.0,
                "initial_stocks": 5,
                "initial_shares": 100,
                "initial_price": 100.0,
                "trades_per_day": 20,
                "new_agent_threshold": 0.10,
                "new_agent_count": 2,
                "new_agent_cash": 5000.0
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_market_status(self, check_server):
        """测试获取市场状态"""
        response = requests.get(f"{BASE_URL}/api/market/status")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_stocks(self, check_server):
        """测试获取股票列表"""
        response = requests.get(f"{BASE_URL}/api/market/stocks")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_agents(self, check_server):
        """测试获取 Agent 列表"""
        response = requests.get(f"{BASE_URL}/api/market/agents")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestTradingFlow:
    """交易流程测试"""

    def test_create_order(self, check_server):
        """测试创建订单"""
        # 先获取一个 agent 和 stock
        agents_resp = requests.get(f"{BASE_URL}/api/market/agents")
        stocks_resp = requests.get(f"{BASE_URL}/api/market/stocks")

        if not agents_resp.json().get("data") or not stocks_resp.json().get("data"):
            pytest.skip("No agents or stocks available")

        agent_id = agents_resp.json()["data"][0]["id"]
        stock_id = stocks_resp.json()["data"][0]["id"]

        response = requests.post(
            f"{BASE_URL}/api/orders",
            json={
                "agent_id": agent_id,
                "stock_id": stock_id,
                "order_type": "buy",
                "price": 100.0,
                "quantity": 1
            }
        )
        assert response.status_code == 200

    def test_get_orders(self, check_server):
        """测试获取订单列表"""
        response = requests.get(f"{BASE_URL}/api/orders")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestChatFlow:
    """聊天流程测试"""

    def test_get_public_messages(self, check_server):
        """测试获取公共消息"""
        response = requests.get(f"{BASE_URL}/api/chat/public")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_send_public_message(self, check_server):
        """测试发送公共消息"""
        # 先获取一个 agent
        agents_resp = requests.get(f"{BASE_URL}/api/market/agents")
        if not agents_resp.json().get("data"):
            pytest.skip("No agents available")

        agent_id = agents_resp.json()["data"][0]["id"]

        response = requests.post(
            f"{BASE_URL}/api/chat/public",
            json={
                "sender_id": agent_id,
                "content": "Test message"
            }
        )
        assert response.status_code == 200

    def test_get_groups(self, check_server):
        """测试获取群聊列表"""
        response = requests.get(f"{BASE_URL}/api/chat/group")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
