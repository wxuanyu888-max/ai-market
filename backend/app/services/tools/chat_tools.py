"""
聊天工具 - 聊天室消息和群组管理
"""
from typing import Dict, Any
from app.services.agent_llm import AgentTool
from app.services.chat import ChatService


class GetChatMessagesTool(AgentTool):
    """获取聊天室消息"""

    def __init__(self, db_session):
        super().__init__(
            name="get_chat_messages",
            description="获取聊天室消息，包括公共聊天室和群聊消息",
            parameters={
                "type": "object",
                "properties": {
                    "agent_id": {
                        "type": "string",
                        "description": "当前 Agent ID"
                    },
                    "chat_type": {
                        "type": "string",
                        "description": "聊天室类型：public, group",
                        "enum": ["public", "group"]
                    },
                    "group_id": {
                        "type": "string",
                        "description": "群 ID（chat_type 为 group 时必填）"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回消息数量，默认 20"
                    }
                },
                "required": ["agent_id", "chat_type"]
            }
        )
        self.db = db_session

    def execute(self, agent_id: str, chat_type: str, group_id: str = None, limit: int = 20) -> Dict[str, Any]:
        """获取聊天室消息"""
        chat_service = ChatService(self.db)

        if chat_type == "public":
            messages = chat_service.get_public_messages(limit=limit)
            return {
                "success": True,
                "data": {
                    "type": "public",
                    "messages": messages
                }
            }
        elif chat_type == "group":
            if not group_id:
                return {"success": False, "error": "群 ID 不能为空"}

            messages = chat_service.get_group_messages(group_id, limit=limit)
            return {
                "success": True,
                "data": {
                    "type": "group",
                    "group_id": group_id,
                    "messages": messages
                }
            }
        else:
            return {"success": False, "error": "无效的聊天室类型"}


class SendChatMessageTool(AgentTool):
    """发送聊天消息"""

    def __init__(self, db_session):
        super().__init__(
            name="send_chat_message",
            description="在公共聊天室发送消息",
            parameters={
                "type": "object",
                "properties": {
                    "agent_id": {
                        "type": "string",
                        "description": "发送者 Agent ID"
                    },
                    "message": {
                        "type": "string",
                        "description": "消息内容"
                    }
                },
                "required": ["agent_id", "message"]
            }
        )
        self.db = db_session

    def execute(self, agent_id: str, message: str) -> Dict[str, Any]:
        """发送公共消息"""
        chat_service = ChatService(self.db)
        result = chat_service.send_public_message(agent_id, message)
        return result


class SendPrivateMessageTool(AgentTool):
    """发送私聊消息"""

    def __init__(self, db_session):
        super().__init__(
            name="send_private_message",
            description="向指定 Agent 发送私聊消息",
            parameters={
                "type": "object",
                "properties": {
                    "from_agent_id": {
                        "type": "string",
                        "description": "发送者 Agent ID"
                    },
                    "to_agent_id": {
                        "type": "string",
                        "description": "接收者 Agent ID"
                    },
                    "message": {
                        "type": "string",
                        "description": "消息内容"
                    }
                },
                "required": ["from_agent_id", "to_agent_id", "message"]
            }
        )
        self.db = db_session

    def execute(self, from_agent_id: str, to_agent_id: str, message: str) -> Dict[str, Any]:
        """发送私聊消息"""
        chat_service = ChatService(self.db)
        result = chat_service.send_private_message(from_agent_id, to_agent_id, message)
        return result


class GetGroupsTool(AgentTool):
    """获取群列表"""

    def __init__(self, db_session):
        super().__init__(
            name="get_groups",
            description="获取当前 Agent 所在的所有群聊",
            parameters={
                "type": "object",
                "properties": {
                    "agent_id": {
                        "type": "string",
                        "description": "Agent ID"
                    }
                },
                "required": ["agent_id"]
            }
        )
        self.db = db_session

    def execute(self, agent_id: str) -> Dict[str, Any]:
        """获取群列表"""
        chat_service = ChatService(self.db)
        groups = chat_service.get_groups(agent_id)
        return {
            "success": True,
            "data": {
                "groups": groups
            }
        }
