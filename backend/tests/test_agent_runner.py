"""
Agent Runner 测试 - 测试工具调用和决策功能
"""
import os
import sys

# 设置环境变量
os.environ.setdefault("MINIMAX_API_KEY", os.environ.get("MINIMAX_API_KEY", ""))

# 添加 backend 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, Agent, Stock, Holding, ChatMessage
from app.services.agent_runner import AgentRunner


def setup_test_db():
    """创建测试数据库"""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    # 创建 Agent
    agent1 = Agent(id="agent_001", name="测试Agent", cash=10000.0, initial_cash=10000.0)
    agent_market = Agent(id="agent_market", name="Market", cash=0, is_market_maker=True)
    db.add(agent1)
    db.add(agent_market)

    # 创建股票
    stock1 = Stock(id="stock_001", name="科技股", price=100.0, initial_price=100.0, total_shares=10000)
    stock2 = Stock(id="stock_002", name="银行股", price=50.0, initial_price=50.0, total_shares=20000)
    stock3 = Stock(id="stock_003", name="医药股", price=80.0, initial_price=80.0, total_shares=15000)
    db.add(stock1)
    db.add(stock2)
    db.add(stock3)

    # 创建持仓
    holding1 = Holding(agent_id="agent_001", stock_id="stock_001", quantity=50, frozen_quantity=0)
    db.add(holding1)

    # 创建聊天室
    from app.models import ChatRoom
    room1 = ChatRoom(id="room_public", name="公共聊天室", room_type="public")
    db.add(room1)

    # 创建一些聊天消息
    msg1 = ChatMessage(id="msg_001", room_id="room_public", sender_id="agent_002",
                       content="这只股票要涨！", message_type="public")
    msg2 = ChatMessage(id="msg_002", room_id="room_public", sender_id="agent_003",
                       content="我准备买入", message_type="public")
    db.add(msg1)
    db.add(msg2)

    db.commit()
    return db


def test_agent_runner_tools():
    """测试 Agent 工具调用功能"""
    print("\n" + "="*70)
    print("测试开始：Agent Runner 工具调用功能")
    print("="*70)

    # 创建测试数据库
    db = setup_test_db()

    # 检查 API Key - 优先使用 MINIMAX_API_KEY，其次使用 ANTHROPIC_AUTH_TOKEN
    api_key = os.environ.get("MINIMAX_API_KEY", "")
    if not api_key:
        api_key = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")

    if not api_key:
        print("\n⚠️  警告：未设置 MINIMAX_API_KEY 环境变量")
        print("请设置环境变量后再运行完整测试：")
        print("  export MINIMAX_API_KEY='your-api-key'")
        print("\n以下是本地功能测试（不调用 LLM）：")

        # 导入必要的服务
        from app.services.agent_tools import register_all_tools

        # 注册工具
        tool_registry = register_all_tools(db)
        tools = tool_registry.get_all_tools()

        print(f"\n✅ 已注册 {len(tools)} 个工具：")
        for tool in tools:
            func = tool.get("function", {})
            print(f"  - {func.get('name')}: {func.get('description', '')[:50]}...")

        # 测试工具执行
        print("\n" + "-"*50)
        print("测试工具执行：")
        print("-"*50)

        # 测试 get_market_info
        print("\n1. 测试 get_market_info:")
        result = tool_registry.execute_tool("get_market_info")
        print(f"   结果: {result}")

        # 测试 get_agent_info
        print("\n2. 测试 get_agent_info:")
        result = tool_registry.execute_tool("get_agent_info", agent_id="agent_001")
        print(f"   结果: {result}")

        # 测试 get_chat_messages
        print("\n3. 测试 get_chat_messages:")
        result = tool_registry.execute_tool("get_chat_messages", agent_id="agent_001", chat_type="public", limit=10)
        print(f"   结果: {result}")

        # 测试 submit_order（会失败因为价格验证）
        print("\n4. 测试 submit_order (预期会失败验证):")
        result = tool_registry.execute_tool("submit_order",
            agent_id="agent_001",
            stock_id="stock_001",
            order_type="buy",
            price=100.0,
            quantity=10
        )
        print(f"   结果: {result}")

        print("\n" + "-"*50)
        print("本地测试完成！")
        print("-"*50)

    else:
        print(f"\n✅ 已检测到 API Key: {api_key[:10]}...")
        print("开始运行完整的 Agent 测试...\n")

        # 创建 Agent Runner
        runner = AgentRunner(db, api_key=api_key)

        # 获取已注册的工具
        from app.services.agent_llm import global_tool_registry
        tools = global_tool_registry.get_all_tools()

        print(f"\n已注册工具: {len(tools)} 个")
        for tool in tools:
            func = tool.get("function", {})
            print(f"  - {func.get('name')}")

        # 运行 Agent
        print("\n" + "="*70)
        print("开始运行 Agent 决策...")
        print("="*70 + "\n")

        result = runner.run_agent("agent_001", max_iterations=5)

        print("\n" + "="*70)
        print("Agent 执行结果:")
        print("="*70)
        import json
        print(json.dumps(result, indent=2, ensure_ascii=False))

    db.close()


if __name__ == "__main__":
    test_agent_runner_tools()
