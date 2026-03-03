"""
Agent 工具集 - 提供给 Agent 调用的能力

.. deprecated::
    请使用 :mod:`app.services.tools` 模块
"""
# 保持向后兼容，从新模块导入
from app.services.tools import (
    GetMarketInfoTool,
    GetAgentInfoTool,
    SubmitOrderTool,
    GetChatMessagesTool,
    SendChatMessageTool,
    SendPrivateMessageTool,
    GetGroupsTool,
    FinalDecisionTool,
    register_all_tools
)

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
