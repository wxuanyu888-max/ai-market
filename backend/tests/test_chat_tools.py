"""
聊天工具测试
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, Agent, ChatRoom, ChatRoomMember, ChatMessage
from app.services.tools.chat_tools import (
    GetChatMessagesTool,
    SendChatMessageTool,
    SendPrivateMessageTool,
    GetGroupsTool
)


@pytest.fixture
def chat_tools_db():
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
def chat_data(chat_tools_db):
    """创建聊天测试数据"""
    # 创建 Agent
    agent1 = Agent(id="agent_001", name="Agent 1", cash=10000.0)
    agent2 = Agent(id="agent_002", name="Agent 2", cash=10000.0)
    chat_tools_db.add(agent1)
    chat_tools_db.add(agent2)

    # 创建公共聊天室
    public_room = ChatRoom(id="public_room", name="公共聊天室", room_type="public", creator_id="system")
    chat_tools_db.add(public_room)

    # 创建群聊
    group_room = ChatRoom(id="group_001", name="测试群", room_type="group", creator_id="agent_001")
    chat_tools_db.add(group_room)

    # 添加群成员
    member1 = ChatRoomMember(room_id="group_001", agent_id="agent_001", role="owner")
    member2 = ChatRoomMember(room_id="group_001", agent_id="agent_002", role="member")
    chat_tools_db.add(member1)
    chat_tools_db.add(member2)

    # 添加消息
    msg1 = ChatMessage(id="msg_001", room_id="public_room", sender_id="agent_001", content="Hello", message_type="public")
    msg2 = ChatMessage(id="msg_002", room_id="group_001", sender_id="agent_001", content="Group Hello", message_type="group")
    chat_tools_db.add(msg1)
    chat_tools_db.add(msg2)

    chat_tools_db.commit()
    return chat_tools_db


class TestGetChatMessagesTool:
    """获取聊天消息工具测试"""

    def test_get_public_messages(self, chat_tools_db, chat_data):
        """测试获取公共消息"""
        tool = GetChatMessagesTool(chat_tools_db)
        result = tool.execute(agent_id="agent_001", chat_type="public", limit=10)

        assert result["success"] is True
        assert result["data"]["type"] == "public"

    def test_get_group_messages(self, chat_tools_db, chat_data):
        """测试获取群消息"""
        tool = GetChatMessagesTool(chat_tools_db)
        result = tool.execute(agent_id="agent_001", chat_type="group", group_id="group_001", limit=10)

        assert result["success"] is True
        assert result["data"]["type"] == "group"
        assert result["data"]["group_id"] == "group_001"

    def test_get_group_messages_no_group_id(self, chat_tools_db, chat_data):
        """测试获取群消息但不提供 group_id"""
        tool = GetChatMessagesTool(chat_tools_db)
        result = tool.execute(agent_id="agent_001", chat_type="group")

        assert result["success"] is False

    def test_get_invalid_chat_type(self, chat_tools_db, chat_data):
        """测试无效的聊天类型"""
        tool = GetChatMessagesTool(chat_tools_db)
        result = tool.execute(agent_id="agent_001", chat_type="invalid")

        assert result["success"] is False


class TestSendChatMessageTool:
    """发送聊天消息工具测试"""

    def test_send_public_message(self, chat_tools_db, chat_data):
        """测试发送公共消息"""
        tool = SendChatMessageTool(chat_tools_db)
        result = tool.execute(agent_id="agent_001", message="Test message")

        assert result["success"] is True


class TestSendPrivateMessageTool:
    """发送私聊消息工具测试"""

    def test_send_private_message(self, chat_tools_db, chat_data):
        """测试发送私聊消息"""
        tool = SendPrivateMessageTool(chat_tools_db)
        result = tool.execute(from_agent_id="agent_001", to_agent_id="agent_002", message="Private message")

        assert result["success"] is True


class TestGetGroupsTool:
    """获取群列表工具测试"""

    def test_get_groups(self, chat_tools_db, chat_data):
        """测试获取群列表"""
        tool = GetGroupsTool(chat_tools_db)
        result = tool.execute(agent_id="agent_001")

        assert result["success"] is True
        assert "groups" in result["data"]
