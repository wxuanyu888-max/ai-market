"""
ChatService 单元测试
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Agent, ChatRoom, ChatRoomMember, ChatMessage
from app.services.chat import ChatService


@pytest.fixture
def chat_db():
    """创建测试数据库"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture
def chat_data(chat_db):
    """创建示例数据"""
    # 创建 Agent
    agent1 = Agent(id="agent_001", name="Agent 1", cash=10000.0)
    agent2 = Agent(id="agent_002", name="Agent 2", cash=10000.0)
    agent3 = Agent(id="agent_003", name="Agent 3", cash=10000.0)
    chat_db.add(agent1)
    chat_db.add(agent2)
    chat_db.add(agent3)
    chat_db.commit()
    return chat_db


class TestChatService:
    """ChatService 测试类"""

    def test_ensure_public_room(self, chat_data):
        """测试确保公共聊天室存在"""
        service = ChatService(chat_data)
        room = chat_data.query(ChatRoom).filter(ChatRoom.id == "room_public").first()
        assert room is not None
        assert room.room_type == "public"

    def test_get_public_messages_empty(self, chat_data):
        """测试获取空公共聊天室消息"""
        service = ChatService(chat_data)
        messages = service.get_public_messages()
        assert messages == []

    def test_send_public_message_success(self, chat_data):
        """测试发送公共消息成功"""
        service = ChatService(chat_data)
        result = service.send_public_message("agent_001", "Hello world!")
        assert result["success"] is True
        assert "message" in result

    def test_send_public_message_agent_not_found(self, chat_data):
        """测试发送公共消息时 Agent 不存在"""
        service = ChatService(chat_data)
        result = service.send_public_message("nonexistent", "Hello")
        assert result["success"] is False
        assert result["error"]["code"] == "AGENT_NOT_FOUND"

    def test_get_public_messages_with_content(self, chat_data):
        """测试获取公共消息"""
        service = ChatService(chat_data)
        service.send_public_message("agent_001", "Message 1")
        service.send_public_message("agent_002", "Message 2")

        messages = service.get_public_messages()
        assert len(messages) == 2
        assert messages[0]["content"] == "Message 1"
        assert messages[1]["content"] == "Message 2"

    def test_get_private_room_id(self, chat_data):
        """测试获取私聊房间ID"""
        service = ChatService(chat_data)
        room_id = service.get_private_room_id("agent_001", "agent_002")
        assert room_id == "private_agent_001_agent_002"

        # 再次调用应该返回相同的 room_id
        room_id2 = service.get_private_room_id("agent_002", "agent_001")
        assert room_id == room_id2

    def test_get_private_messages(self, chat_data):
        """测试获取私聊消息"""
        service = ChatService(chat_data)
        room_id = service.get_private_room_id("agent_001", "agent_002")

        # 发送私聊消息
        service.send_private_message("agent_001", "agent_002", "Private message")

        messages = service.get_private_messages("agent_001", "agent_002")
        assert len(messages) == 1
        assert messages[0]["content"] == "Private message"

    def test_send_private_message_success(self, chat_data):
        """测试发送私聊消息成功"""
        service = ChatService(chat_data)
        result = service.send_private_message("agent_001", "agent_002", "Hi!")
        assert result["success"] is True

    def test_send_private_message_sender_not_found(self, chat_data):
        """测试发送私聊时发送者不存在"""
        service = ChatService(chat_data)
        result = service.send_private_message("nonexistent", "agent_002", "Hi!")
        assert result["success"] is False
        assert result["error"]["code"] == "AGENT_NOT_FOUND"

    def test_send_private_message_receiver_not_found(self, chat_data):
        """测试发送私聊时接收者不存在"""
        service = ChatService(chat_data)
        result = service.send_private_message("agent_001", "nonexistent", "Hi!")
        assert result["success"] is False

    def test_create_group_success(self, chat_data):
        """测试创建群聊成功"""
        service = ChatService(chat_data)
        result = service.create_group("agent_001", "Test Group", ["agent_002", "agent_003"])
        assert result["success"] is True
        assert "room" in result

    def test_create_group_creator_not_found(self, chat_data):
        """测试创建群聊时创建者不存在"""
        service = ChatService(chat_data)
        result = service.create_group("nonexistent", "Test Group", ["agent_002"])
        assert result["success"] is False
        assert result["error"]["code"] == "AGENT_NOT_FOUND"

    def test_create_group_member_not_found(self, chat_data):
        """测试创建群聊时成员不存在"""
        service = ChatService(chat_data)
        result = service.create_group("agent_001", "Test Group", ["nonexistent"])
        assert result["success"] is False
        assert result["error"]["code"] == "AGENT_NOT_FOUND"

    def test_get_group_messages(self, chat_data):
        """测试获取群聊消息"""
        service = ChatService(chat_data)

        # 创建群聊
        result = service.create_group("agent_001", "Test Group", ["agent_002"])
        group_id = result["room"]["id"]

        # 发送群消息
        service.send_group_message(group_id, "agent_001", "Group message")

        messages = service.get_group_messages(group_id)
        assert len(messages) == 1
        assert messages[0]["content"] == "Group message"

    def test_send_group_message_success(self, chat_data):
        """测试在群聊中发送消息成功"""
        service = ChatService(chat_data)
        result = service.create_group("agent_001", "Test Group", ["agent_002"])
        group_id = result["room"]["id"]

        result = service.send_group_message(group_id, "agent_001", "Hello group!")
        assert result["success"] is True

    def test_send_group_message_not_member(self, chat_data):
        """测试非成员在群聊中发送消息失败"""
        service = ChatService(chat_data)
        result = service.create_group("agent_001", "Test Group", ["agent_002"])
        group_id = result["room"]["id"]

        # agent_003 不是成员
        result = service.send_group_message(group_id, "agent_003", "Hello!")
        assert result["success"] is False
        assert result["error"]["code"] == "NOT_IN_GROUP"

    def test_join_group_success(self, chat_data):
        """测试加入群聊成功"""
        service = ChatService(chat_data)
        result = service.create_group("agent_001", "Test Group", ["agent_002"])
        group_id = result["room"]["id"]

        # agent_003 加入群聊
        result = service.join_group(group_id, "agent_003")
        assert result["success"] is True

    def test_join_group_not_found(self, chat_data):
        """测试加入不存在的群聊"""
        service = ChatService(chat_data)
        result = service.join_group("nonexistent", "agent_001")
        assert result["success"] is False
        assert result["error"]["code"] == "GROUP_NOT_FOUND"

    def test_join_group_already_member(self, chat_data):
        """测试重复加入群聊"""
        service = ChatService(chat_data)
        result = service.create_group("agent_001", "Test Group", ["agent_002"])
        group_id = result["room"]["id"]

        # agent_002 已经是成员
        result = service.join_group(group_id, "agent_002")
        assert result["success"] is False
        assert result["error"]["code"] == "ALREADY_MEMBER"

    def test_get_groups_all(self, chat_data):
        """测试获取所有群聊"""
        service = ChatService(chat_data)
        service.create_group("agent_001", "Group 1", ["agent_002"])
        service.create_group("agent_002", "Group 2", ["agent_003"])

        groups = service.get_groups()
        assert len(groups) == 2

    def test_get_groups_for_agent(self, chat_data):
        """测试获取指定 Agent 的群聊"""
        service = ChatService(chat_data)
        service.create_group("agent_001", "Group 1", ["agent_002"])
        service.create_group("agent_002", "Group 2", ["agent_003"])

        groups = service.get_groups("agent_001")
        assert len(groups) == 1
        assert groups[0]["name"] == "Group 1"
