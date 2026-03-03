"""
API路由 - 聊天室
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.services.chat import ChatService
from app.schemas import (
    ChatMessageRequest, ChatMessageListResponse,
    PrivateChatCreate, GroupChatCreate, GroupChatJoin
)

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("/public")
def get_public_messages(limit: int = 50, db: Session = Depends(get_db)):
    """获取公共聊天室消息"""
    service = ChatService(db)
    messages = service.get_public_messages(limit)
    return {
        "success": True,
        "data": {"messages": messages}
    }


@router.post("/public")
def send_public_message(msg: ChatMessageRequest, db: Session = Depends(get_db)):
    """发送公共消息"""
    service = ChatService(db)
    result = service.send_public_message(msg.sender_id, msg.content)
    return result


@router.get("/private/{agent_id}")
def get_private_messages(agent_id: str, other_agent_id: str, limit: int = 50, db: Session = Depends(get_db)):
    """获取私聊消息"""
    service = ChatService(db)
    messages = service.get_private_messages(agent_id, other_agent_id, limit)
    return {
        "success": True,
        "data": {"messages": messages}
    }


@router.post("/private")
def send_private_message(msg: PrivateChatCreate, db: Session = Depends(get_db)):
    """发送私聊消息"""
    service = ChatService(db)
    result = service.send_private_message(msg.sender_id, msg.receiver_id, msg.content)
    return result


@router.post("/group")
def create_group(req: GroupChatCreate, db: Session = Depends(get_db)):
    """创建群聊"""
    service = ChatService(db)
    result = service.create_group(req.creator_id, req.name, req.members)
    return result


@router.get("/group")
def get_groups(agent_id: Optional[str] = None, db: Session = Depends(get_db)):
    """获取群聊列表"""
    service = ChatService(db)
    groups = service.get_groups(agent_id)
    return {
        "success": True,
        "data": {"groups": groups}
    }


@router.get("/group/{group_id}")
def get_group_messages(group_id: str, limit: int = 50, db: Session = Depends(get_db)):
    """获取群聊消息"""
    service = ChatService(db)
    messages = service.get_group_messages(group_id, limit)
    return {
        "success": True,
        "data": {"messages": messages}
    }


@router.post("/group/{group_id}/join")
def join_group(group_id: str, req: GroupChatJoin, db: Session = Depends(get_db)):
    """加入群聊"""
    service = ChatService(db)
    result = service.join_group(group_id, req.agent_id)
    return result


@router.post("/group/{group_id}/message")
def send_group_message(group_id: str, sender_id: str, content: str, db: Session = Depends(get_db)):
    """在群聊中发送消息"""
    service = ChatService(db)
    result = service.send_group_message(group_id, sender_id, content)
    return result
