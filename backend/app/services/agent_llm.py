"""
Agent LLM 服务 - 支持 MiniMax API 和 Anthropic API
"""
import os
import json
import requests
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime


class AgentLLMService:
    """Agent LLM 服务 - 支持 MiniMax API 和 Anthropic API"""

    def __init__(self, api_key: str = None, base_url: str = None, provider: str = None):
        """
        初始化 Agent LLM 服务

        Args:
            api_key: API Key (MiniMax 或 Anthropic)
            base_url: API 基础 URL
            provider: "minimax" 或 "anthropic"，如果未指定则自动检测
        """
        # 优先使用传入的 api_key，否则从环境变量获取
        self.api_key = api_key or os.environ.get("MINIMAX_API_KEY", "") or os.environ.get("ANTHROPIC_AUTH_TOKEN", "")

        # 自动检测 provider
        if provider:
            self.provider = provider
        elif self.api_key.startswith("sk-ant-") or self.api_key.startswith("sk-anp-"):
            # Anthropic API key 格式 (sk-ant-, sk-anp-)
            self.provider = "anthropic"
            self.base_url = base_url or os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1")
        elif self.api_key.startswith("sk-cp-"):
            # sk-cp- 是 MiniMax 的 API key 格式
            self.provider = "minimax"
            self.base_url = base_url or os.environ.get("MINIMAX_BASE_URL", "https://api.minimax.io/anthropic/v1")
        else:
            # 默认使用 MiniMax
            self.provider = "minimax"
            self.base_url = base_url or os.environ.get("MINIMAX_BASE_URL", "https://api.minimax.io/anthropic/v1")

        if not self.api_key:
            raise ValueError("API Key 未配置，请设置 MINIMAX_API_KEY 或 ANTHROPIC_AUTH_TOKEN 环境变量")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # Anthropic 需要额外的 header
        if self.provider == "anthropic":
            self.headers["anthropic-version"] = "2023-06-01"

    def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str = None,
        temperature: float = 0.7,
        max_tokens: int = 4096
    ) -> Dict[str, Any]:
        """
        调用 LLM 获取回复

        Args:
            messages: 消息列表 [{"role": "user/assistant", "content": "..."}]
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大 token 数

        Returns:
            {"success": bool, "content": str, "error": str}
        """
        try:
            # 构建请求 - 检查是否已经有 system 消息
            all_messages = []
            has_system = any(m.get("role") == "system" for m in messages)
            if system_prompt and not has_system:
                all_messages.append({"role": "system", "content": system_prompt})
            all_messages.extend(messages)

            if self.provider == "anthropic":
                # Anthropic API 格式
                payload = {
                    "model": "claude-sonnet-4-20250514",
                    "messages": all_messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
                response = requests.post(
                    f"{self.base_url}/messages",
                    headers=self.headers,
                    json=payload,
                    timeout=30
                )
            else:
                # MiniMax API 格式
                payload = {
                    "model": "MiniMax-M2.5",
                    "messages": all_messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
                response = requests.post(
                    f"{self.base_url}/messages",
                    headers=self.headers,
                    json=payload,
                    timeout=30
                )

            if response.status_code == 200:
                result = response.json()
                # MiniMax Anthropic 兼容格式
                content = result.get("content", [])
                text = ""

                if isinstance(content, list) and len(content) > 0:
                    for item in content:
                        if item.get("type") == "text":
                            text += item.get("text", "")
                        elif item.get("type") == "thinking":
                            # 跳过思考过程
                            pass

                if not text:
                    text = str(content)

                return {
                    "success": True,
                    "content": text,
                    "usage": result.get("usage", {})
                }
            else:
                return {
                    "success": False,
                    "error": f"API Error: {response.status_code} - {response.text[:200]}",
                    "content": ""
                }

        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "API 请求超时",
                "content": ""
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"调用失败: {str(e)}",
                "content": ""
            }

    def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        tools: List[Dict[str, Any]],
        system_prompt: str = None,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        调用 LLM 并使用工具

        Args:
            messages: 消息列表
            tools: 工具定义列表
            system_prompt: 系统提示词
            temperature: 温度参数

        Returns:
            {"success": bool, "content": str, "tool_calls": [], "error": str}
        """
        try:
            # messages 已经包含 system prompt（在 role=system 的消息中）
            # 如果额外传了 system_prompt 参数，则添加到最前面
            all_messages = []
            if system_prompt:
                # 检查是否已经有 system 消息
                has_system = any(m.get("role") == "system" for m in messages)
                if not has_system:
                    all_messages.append({"role": "system", "content": system_prompt})
            all_messages.extend(messages)

            payload = {
                "model": "MiniMax-M2.5",
                "messages": all_messages,
                "tools": tools,
                "temperature": temperature,
                "max_tokens": 4096
            }

            # 尝试不同的 tools 格式 - MiniMax 可能需要 tool_choice
            if tools:
                payload["tool_choice"] = {"type": "auto"}

            response = requests.post(
                f"{self.base_url}/messages",
                headers=self.headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                content = result.get("content", [])

                # 解析文本内容
                text_content = ""
                tool_calls = []

                for item in content:
                    if item.get("type") == "text":
                        text_content += item.get("text", "")
                    elif item.get("type") == "tool_use":
                        tool_calls.append({
                            "id": item.get("id", ""),
                            "name": item.get("name", ""),
                            "input": item.get("input", {})
                        })

                return {
                    "success": True,
                    "content": text_content,
                    "tool_calls": tool_calls,
                    "usage": result.get("usage", {})
                }
            else:
                return {
                    "success": False,
                    "error": f"API Error: {response.status_code}",
                    "content": "",
                    "tool_calls": []
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"调用失败: {str(e)}",
                "content": "",
                "tool_calls": []
            }


class AgentTool:
    """Agent 工具基类"""

    def __init__(self, name: str, description: str, parameters: Dict[str, Any]):
        self.name = name
        self.description = description
        self.parameters = parameters

    def execute(self, **kwargs) -> Dict[str, Any]:
        """执行工具，返回结果"""
        raise NotImplementedError

    def to_openai_format(self) -> Dict[str, Any]:
        """转换为 OpenAI 工具格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }


class AgentToolRegistry:
    """Agent 工具注册表"""

    def __init__(self):
        self.tools: Dict[str, AgentTool] = {}

    def register(self, tool: AgentTool):
        """注册工具"""
        self.tools[tool.name] = tool

    def get_tool(self, name: str) -> Optional[AgentTool]:
        """获取工具"""
        return self.tools.get(name)

    def get_all_tools(self) -> List[Dict[str, Any]]:
        """获取所有工具定义"""
        return [tool.to_openai_format() for tool in self.tools.values()]

    def execute_tool(self, name: str, **kwargs) -> Dict[str, Any]:
        """执行工具"""
        tool = self.get_tool(name)
        if not tool:
            return {"success": False, "error": f"工具 {name} 不存在"}
        return tool.execute(**kwargs)


# 全局工具注册表
global_tool_registry = AgentToolRegistry()


def register_tool(tool: AgentTool):
    """装饰器：注册工具"""
    global_tool_registry.register(tool)
    return tool
