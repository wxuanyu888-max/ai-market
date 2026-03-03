"""
聊天室服务
"""
import uuid
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models import ChatRoom, ChatRoomMember, ChatMessage, Agent


class ChatService:
    """聊天室服务"""

    def __init__(self, db: Session):
        self.db = db
        self._ensure_public_room()

    def _ensure_public_room(self):
        """确保公共聊天室存在"""
        public_room = self.db.query(ChatRoom).filter(ChatRoom.id == "room_public").first()
        if not public_room:
            public_room = ChatRoom(
                id="room_public",
                room_type="public",
                name="公共聊天室",
                creator_id="system"
            )
            self.db.add(public_room)
            self.db.commit()

    def get_public_messages(self, limit: int = 50) -> List[dict]:
        """获取公共聊天室消息"""
        messages = self.db.query(ChatMessage).filter(
            ChatMessage.room_id == "public"
        ).order_by(ChatMessage.created_at.desc()).limit(limit).all()

        result = []
        for m in messages:
            result.append({
                "id": m.id,
                "room_id": m.room_id,
                "sender_id": m.sender_id,
                "content": m.content,
                "message_type": m.message_type,
                "created_at": m.created_at
            })

        return list(reversed(result))

    def send_public_message(self, sender_id: str, content: str) -> dict:
        """发送公共消息"""
        # 验证Agent存在
        agent = self.db.query(Agent).filter(Agent.id == sender_id).first()
        if not agent:
            return {"success": False, "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}}

        # 确保公共聊天室存在
        self._ensure_public_room()

        # 创建消息
        message_id = f"msg_{uuid.uuid4().hex[:8]}"
        message = ChatMessage(
            id=message_id,
            room_id="public",
            sender_id=sender_id,
            content=content,
            message_type="public",
            created_at=datetime.now()
        )
        self.db.add(message)
        self.db.commit()

        return {
            "success": True,
            "message": {
                "id": message_id,
                "room_id": "public",
                "sender_id": sender_id,
                "content": content
            }
        }

    def get_private_room_id(self, agent1: str, agent2: str) -> str:
        """获取两个Agent之间的私聊房间ID"""
        # 按字母顺序排序，确保相同的一对Agent得到相同的room_id
        participants = sorted([agent1, agent2])
        room_id = f"private_{participants[0]}_{participants[1]}"

        room = self.db.query(ChatRoom).filter(ChatRoom.id == room_id).first()
        if not room:
            room = ChatRoom(
                id=room_id,
                room_type="private",
                name=None,
                creator_id=agent1
            )
            self.db.add(room)
            self.db.commit()

            # 添加成员
            for agent_id in participants:
                member = ChatRoomMember(
                    room_id=room_id,
                    agent_id=agent_id,
                    role="member"
                )
                self.db.add(member)
            self.db.commit()

        return room_id

    def get_private_messages(self, agent_id: str, other_agent_id: str, limit: int = 50) -> List[dict]:
        """获取私聊消息"""
        room_id = self.get_private_room_id(agent_id, other_agent_id)

        messages = self.db.query(ChatMessage).filter(
            ChatMessage.room_id == room_id
        ).order_by(ChatMessage.created_at.desc()).limit(limit).all()

        result = []
        for m in messages:
            result.append({
                "id": m.id,
                "room_id": m.room_id,
                "sender_id": m.sender_id,
                "receiver_id": m.receiver_id,
                "content": m.content,
                "message_type": m.message_type,
                "created_at": m.created_at
            })

        return list(reversed(result))

    def send_private_message(self, sender_id: str, receiver_id: str, content: str) -> dict:
        """发送私聊消息"""
        # 验证Agent存在
        sender = self.db.query(Agent).filter(Agent.id == sender_id).first()
        receiver = self.db.query(Agent).filter(Agent.id == receiver_id).first()
        if not sender or not receiver:
            return {"success": False, "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}}

        # 获取或创建私聊房间
        room_id = self.get_private_room_id(sender_id, receiver_id)

        # 创建消息
        message_id = f"msg_{uuid.uuid4().hex[:8]}"
        message = ChatMessage(
            id=message_id,
            room_id=room_id,
            sender_id=sender_id,
            receiver_id=receiver_id,
            content=content,
            message_type="private",
            created_at=datetime.now()
        )
        self.db.add(message)
        self.db.commit()

        return {
            "success": True,
            "message": {
                "id": message_id,
                "room_id": room_id,
                "sender_id": sender_id,
                "receiver_id": receiver_id,
                "content": content
            }
        }

    def create_group(self, creator_id: str, name: str, members: List[str]) -> dict:
        """创建群聊"""
        # 验证创建者
        creator = self.db.query(Agent).filter(Agent.id == creator_id).first()
        if not creator:
            return {"success": False, "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}}

        # 验证所有成员存在
        all_members = [creator_id] + members
        existing_agents = self.db.query(Agent).filter(Agent.id.in_(all_members)).all()
        if len(existing_agents) != len(all_members):
            return {"success": False, "error": {"code": "AGENT_NOT_FOUND", "message": "部分Agent不存在"}}

        # 创建群聊房间
        room_id = f"group_{uuid.uuid4().hex[:8]}"
        room = ChatRoom(
            id=room_id,
            room_type="group",
            name=name,
            creator_id=creator_id
        )
        self.db.add(room)
        self.db.commit()

        # 添加成员
        for agent_id in all_members:
            role = "owner" if agent_id == creator_id else "member"
            member = ChatRoomMember(
                room_id=room_id,
                agent_id=agent_id,
                role=role
            )
            self.db.add(member)
        self.db.commit()

        return {
            "success": True,
            "room": {
                "id": room_id,
                "name": name,
                "creator_id": creator_id,
                "members": all_members
            }
        }

    def get_group_messages(self, group_id: str, limit: int = 50) -> List[dict]:
        """获取群聊消息"""
        messages = self.db.query(ChatMessage).filter(
            ChatMessage.room_id == group_id,
            ChatMessage.message_type == "group"
        ).order_by(ChatMessage.created_at.desc()).limit(limit).all()

        result = []
        for m in messages:
            result.append({
                "id": m.id,
                "room_id": m.room_id,
                "sender_id": m.sender_id,
                "content": m.content,
                "message_type": m.message_type,
                "created_at": m.created_at
            })

        return list(reversed(result))

    def send_group_message(self, group_id: str, sender_id: str, content: str) -> dict:
        """在群聊中发送消息"""
        # 验证发送者是群成员
        membership = self.db.query(ChatRoomMember).filter(
            ChatRoomMember.room_id == group_id,
            ChatRoomMember.agent_id == sender_id
        ).first()

        if not membership:
            return {"success": False, "error": {"code": "NOT_IN_GROUP", "message": "不是群成员"}}

        # 创建消息
        message_id = f"msg_{uuid.uuid4().hex[:8]}"
        message = ChatMessage(
            id=message_id,
            room_id=group_id,
            sender_id=sender_id,
            content=content,
            message_type="group",
            created_at=datetime.now()
        )
        self.db.add(message)
        self.db.commit()

        return {
            "success": True,
            "message": {
                "id": message_id,
                "room_id": group_id,
                "sender_id": sender_id,
                "content": content
            }
        }

    def join_group(self, group_id: str, agent_id: str) -> dict:
        """加入群聊"""
        # 验证群聊存在
        room = self.db.query(ChatRoom).filter(ChatRoom.id == group_id).first()
        if not room or room.room_type != "group":
            return {"success": False, "error": {"code": "GROUP_NOT_FOUND", "message": "群聊不存在"}}

        # 验证Agent存在
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()
        if not agent:
            return {"success": False, "error": {"code": "AGENT_NOT_FOUND", "message": "Agent不存在"}}

        # 检查是否已是成员
        membership = self.db.query(ChatRoomMember).filter(
            ChatRoomMember.room_id == group_id,
            ChatRoomMember.agent_id == agent_id
        ).first()

        if membership:
            return {"success": False, "error": {"code": "ALREADY_MEMBER", "message": "已是群成员"}}

        # 添加成员
        member = ChatRoomMember(
            room_id=group_id,
            agent_id=agent_id,
            role="member"
        )
        self.db.add(member)
        self.db.commit()

        return {"success": True, "message": "加入群聊成功"}

    def get_groups(self, agent_id: Optional[str] = None) -> List[dict]:
        """获取群聊列表"""
        if agent_id:
            # 获取Agent加入的群聊
            memberships = self.db.query(ChatRoomMember).filter(
                ChatRoomMember.agent_id == agent_id
            ).all()
            room_ids = [m.room_id for m in memberships]
            rooms = self.db.query(ChatRoom).filter(ChatRoom.id.in_(room_ids)).all()
        else:
            rooms = self.db.query(ChatRoom).filter(ChatRoom.room_type == "group").all()

        result = []
        for room in rooms:
            members = self.db.query(ChatRoomMember).filter(
                ChatRoomMember.room_id == room.id
            ).all()
            member_ids = [m.agent_id for m in members]

            result.append({
                "id": room.id,
                "name": room.name,
                "room_type": room.room_type,
                "creator_id": room.creator_id,
                "members": member_ids,
                "member_count": len(member_ids)
            })

        return result
