"""
Agent 工具集 - 提供给 Agent 调用的能力
"""
from app.services.tools.market_tools import GetMarketInfoTool
from app.services.tools.trading_tools import GetAgentInfoTool, SubmitOrderTool
from app.services.tools.chat_tools import (
    GetChatMessagesTool,
    SendChatMessageTool,
    SendPrivateMessageTool,
    GetGroupsTool
)
from app.services.tools.decision_tools import FinalDecisionTool


def register_all_tools(db_session):
    """注册所有工具到全局注册表"""
    from app.services.agent_llm import global_tool_registry

    # 清空现有工具
    global_tool_registry.tools.clear()

    # 注册工具
    global_tool_registry.register(GetMarketInfoTool(db_session))
    global_tool_registry.register(GetAgentInfoTool(db_session))
    global_tool_registry.register(SubmitOrderTool(db_session))
    global_tool_registry.register(GetChatMessagesTool(db_session))
    global_tool_registry.register(SendChatMessageTool(db_session))
    global_tool_registry.register(SendPrivateMessageTool(db_session))
    global_tool_registry.register(GetGroupsTool(db_session))
    global_tool_registry.register(FinalDecisionTool())

    return global_tool_registry


__all__ = [
    "GetMarketInfoTool",
    "GetAgentInfoTool",
    "SubmitOrderTool",
    "GetChatMessagesTool",
    "SendChatMessageTool",
    "SendPrivateMessageTool",
    "GetGroupsTool",
    "FinalDecisionTool",
    "register_all_tools"
]
