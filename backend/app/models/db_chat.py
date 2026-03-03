"""
SQLAlchemy 聊天模型
"""
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class ChatRoom(Base):
    """聊天室 数据库模型"""
    __tablename__ = "chat_rooms"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=True)
    room_type = Column(String, default="group")  # "group" or "private"
    creator_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    # 关系
    members = relationship("ChatRoomMember", back_populates="room")
    messages = relationship("ChatMessage", back_populates="room")


class ChatRoomMember(Base):
    """聊天室成员 数据库模型"""
    __tablename__ = "chat_room_members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    room_id = Column(String, ForeignKey("chat_rooms.id"), nullable=False)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False)
    role = Column(String, default="member")  # "owner" or "member"
    joined_at = Column(DateTime, default=datetime.now)

    # 关系
    room = relationship("ChatRoom", back_populates="members")
    agent = relationship("Agent")


class ChatMessage(Base):
    """聊天消息 数据库模型"""
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True)
    room_id = Column(String, ForeignKey("chat_rooms.id"), nullable=False)
    sender_id = Column(String, ForeignKey("agents.id"), nullable=False)
    receiver_id = Column(String, ForeignKey("agents.id"), nullable=True)
    content = Column(Text, nullable=False)
    message_type = Column(String, default="public")  # "public", "private", "group"
    created_at = Column(DateTime, default=datetime.now)

    # 关系
    room = relationship("ChatRoom", back_populates="messages")
    sender = relationship("Agent", foreign_keys=[sender_id])
    receiver = relationship("Agent", foreign_keys=[receiver_id])
