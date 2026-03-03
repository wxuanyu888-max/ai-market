"""
Agent 决策循环 - 驱动 Agent 自主决策
使用简单的方式：LLM 输出文本，我们解析并执行工具
"""
import json
import re
from typing import Dict, Any, Optional, List
from app.services.agent_llm import AgentLLMService
from app.services import AgentService, StockService, ChatService
from app.services.trading import TradingService
from app.services.agent_tools import register_all_tools


# Agent 系统提示词 - 告诉 Agent 可以使用哪些工具
AGENT_SYSTEM_PROMPT = """你是 AI Market 中的一个自主交易 Agent。

## 你的能力
你可以调用以下工具来获取信息并执行操作：

1. **get_market_info** - 获取市场股票信息
   - 不传参数：返回所有股票
   - 传 stock_id：返回指定股票

2. **get_agent_info(agent_id)** - 获取你的资金和持仓情况

3. **submit_order(agent_id, stock_id, order_type, price, quantity)** - 提交买入或卖出订单
   - order_type: buy 或 sell

4. **get_chat_messages(agent_id, chat_type, limit)** - 获取聊天室消息
   - chat_type: public 或 group

5. **send_chat_message(agent_id, message)** - 在公共聊天室发送消息

6. **send_private_message(from_agent_id, to_agent_id, message)** - 向其他 Agent 发送私聊

7. **get_groups(agent_id)** - 获取你所在的所有群聊

## 交易规则
- 只能使用可用资金买入，不能透支
- 只能卖出持有的股票，不能卖空
- 每天最多进行一次交易操作

## 决策流程
1. 先用工具获取必要信息（市场行情、持仓、资金、聊天消息）
2. 分析信息，做出决策
3. 如需交易，使用 submit_order 工具
4. 如需发言，使用 send_chat_message 或 send_private_message

## 输出格式
请严格按照以下格式输出你要调用的工具：

```
TOOL_CALL: get_market_info
PARAMETERS: {}

TOOL_CALL: get_agent_info
PARAMETERS: {"agent_id": "agent_001"}

TOOL_CALL: submit_order
PARAMETERS: {"agent_id": "agent_001", "stock_id": "stock_001", "order_type": "buy", "price": 100, "quantity": 10}
```

当你已经收集到足够信息并做出最终决策时，输出：

```
FINAL_DECISION: buy
REASON: 因为科技股表现良好，预计还会上涨
DETAILS: {"stock_id": "stock_001", "price": 100, "quantity": 10}

或者：

FINAL_DECISION: hold
REASON: 市场不明朗，选择观望
```

重要：
1. 每次只能输出一个工具调用
2. 必须使用上面指定的格式
3. 不要输出其他内容"""


class AgentRunner:
    """Agent 决策循环运行器 - 支持工具调用"""

    def __init__(self, db_session, api_key: str = None):
        """
        初始化 Agent 运行器

        Args:
            db_session: 数据库会话
            api_key: MiniMax API Key
        """
        self.db = db_session
        self.llm_service = AgentLLMService(api_key=api_key)
        self.agent_service = AgentService(db_session)
        self.stock_service = StockService(db_session)
        self.trading_service = TradingService(db_session)

        # 注册工具
        self.tool_registry = register_all_tools(db_session)

        # 预加载共享数据缓存（避免每个 agent 重复查询）
        self._stocks_cache: List[dict] = None

    def _get_stocks(self) -> List[dict]:
        """获取市场股票信息（带缓存）"""
        if self._stocks_cache is None:
            self._stocks_cache = self.stock_service.list_stocks()
        return self._stocks_cache

    def clear_cache(self):
        """清除缓存"""
        self._stocks_cache = None

    def run_agent(self, agent_id: str, max_iterations: int = 10) -> Dict[str, Any]:
        """
        运行单个 Agent 的决策

        Args:
            agent_id: Agent ID
            max_iterations: 最大迭代次数（防止无限循环）

        Returns:
            {"success": bool, "action": ..., "result": ...}
        """
        # 1. 验证 Agent 存在
        agent_info = self.agent_service.get_agent_with_holdings(agent_id)
        if not agent_info:
            return {"success": False, "error": f"Agent {agent_id} 不存在"}

        # 2. 构建初始上下文（给 LLM 一个起点）
        initial_context = self._build_initial_context(agent_id, agent_info)

        # ====== 打印初始输入 ======
        print(f"\n{'='*60}")
        print(f"[Agent {agent_id}] ====== 初始化上下文 ======")
        print(initial_context[:500] + "..." if len(initial_context) > 500 else initial_context)
        print("="*60)

        # 3. 初始化消息列表
        messages = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": initial_context}
        ]

        # 4. 循环：LLM -> 工具调用 -> 执行 -> 结果 -> LLM
        final_decision = None
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            print(f"\n[Agent {agent_id}] ====== 迭代 {iteration}/{max_iterations} ======")

            # 调用 LLM（不带工具，让 LLM 输出文本格式的工具调用）
            response = self.llm_service.chat(
                messages=messages,
                system_prompt=AGENT_SYSTEM_PROMPT,
                temperature=0.7
            )

            if not response.get("success"):
                return {
                    "success": False,
                    "error": response.get("error", "LLM 调用失败"),
                    "llm_response": response.get("content", "")
                }

            content = response.get("content", "")

            # 打印 LLM 输出
            print(f"[Agent {agent_id}] LLM 输出:\n{content[:500]}...")

            # 解析工具调用或最终决策
            tool_call = self._parse_tool_call(content)
            final_decision = self._parse_final_decision(content)

            # 如果是最终决策，停止循环
            if final_decision:
                print(f"[Agent {agent_id}] 解析到最终决策: {final_decision}")
                break

            # 如果是工具调用，执行并添加结果到消息
            if tool_call:
                tool_name = tool_call.get("name", "")
                tool_params = tool_call.get("parameters", {})

                # 补充 agent_id
                if "agent_id" in tool_params and not tool_params.get("agent_id"):
                    tool_params["agent_id"] = agent_id

                print(f"[Agent {agent_id}] 执行工具: {tool_name}, 参数: {tool_params}")

                # 执行工具
                tool_result = self.tool_registry.execute_tool(tool_name, **tool_params)

                print(f"[Agent {agent_id}] 工具结果: {json.dumps(tool_result, ensure_ascii=False)[:300]}...")

                # 添加工具结果到消息历史
                messages.append({
                    "role": "assistant",
                    "content": content
                })
                messages.append({
                    "role": "user",
                    "content": f"工具 {tool_name} 执行结果：\n{json.dumps(tool_result, ensure_ascii=False)}\n\n请继续分析并做出决策或调用下一个工具。"
                })
            else:
                # 没有解析到有效输出，给 LLM 反馈让它继续
                messages.append({
                    "role": "assistant",
                    "content": content
                })
                messages.append({
                    "role": "user",
                    "content": "请使用指定的格式输出工具调用或最终决策。"
                })

        # 5. 执行最终决策
        if not final_decision:
            final_decision = {"action": "hold", "reason": "未能在限定次数内做出决策"}

        return self._execute_final_decision(agent_id, final_decision)

    def _build_initial_context(self, agent_id: str, agent_info: dict) -> str:
        """构建初始上下文"""
        stocks = self._get_stocks()

        # 股票信息（简化显示前10只）
        stock_summary = "\n".join([
            f"- {s['name']} ({s['id']}): {s['price']:.2f}元 ({s['change_rate']*100:+.1f}%)"
            for s in stocks[:10]
        ])

        # Agent 持仓
        holdings_str = "无"
        if agent_info.get("holdings"):
            holdings_list = []
            for stock_id, qty in agent_info["holdings"].items():
                stock = next((s for s in stocks if s["id"] == stock_id), None)
                if stock:
                    holdings_list.append(f"{stock['name']}({stock_id}): {qty}股")
            holdings_str = ", ".join(holdings_list) if holdings_list else "无"

        context = f"""## 当前状态

### 你的信息
- Agent ID: {agent_id}
- 可用资金: {agent_info['cash']:.2f} 元
- 总资产: {agent_info.get('total_assets', agent_info['cash']):.2f} 元
- 持仓: {holdings_str}

### 市场行情（前10只股票）
{stock_summary}

### 你的任务
1. 首先使用 get_market_info 工具获取更详细的股票信息
2. 使用 get_agent_info 确认你的资金和持仓
3. 如有需要，使用 get_chat_messages 查看聊天室动态
4. 做出买入、卖出或观望的决策
5. 使用 FINAL_DECISION 格式输出最终决策

请开始分析并做出决策。"""

        return context

    def _parse_tool_call(self, content: str) -> Optional[dict]:
        """从 LLM 输出中解析工具调用"""
        try:
            # 匹配 TOOL_CALL: xxx PARAMETERS: {yyy}
            tool_match = re.search(r'TOOL_CALL:\s*(\w+)\s*PARAMETERS:\s*(\{[^}]+\}|\{[^}]*\})', content, re.DOTALL | re.IGNORECASE)
            if tool_match:
                tool_name = tool_match.group(1).strip()
                params_str = tool_match.group(2).strip()
                # 清理 JSON 字符串
                params_str = params_str.replace("'", '"')
                params = json.loads(params_str)
                return {"name": tool_name, "parameters": params}
        except Exception as e:
            print(f"解析工具调用失败: {e}")
        return None

    def _parse_final_decision(self, content: str) -> Optional[dict]:
        """从 LLM 输出中解析最终决策"""
        try:
            # 匹配 FINAL_DECISION: xxx REASON: yyy DETAILS: {zzz}
            decision_match = re.search(r'FINAL_DECISION:\s*(\w+)', content, re.IGNORECASE)
            if decision_match:
                action = decision_match.group(1).strip().lower()

                # 提取原因
                reason_match = re.search(r'REASON:\s*(.+?)(?:DETAILS:|$)', content, re.DOTALL | re.IGNORECASE)
                reason = reason_match.group(1).strip() if reason_match else ""

                # 提取详情
                details = {}
                details_match = re.search(r'DETAILS:\s*(\{[^}]+\})', content, re.DOTALL | re.IGNORECASE)
                if details_match:
                    details_str = details_match.group(1).strip().replace("'", '"')
                    details = json.loads(details_str)

                result = {"action": action, "reason": reason}
                result.update(details)
                return result
        except Exception as e:
            print(f"解析最终决策失败: {e}")
        return None

    def _execute_final_decision(self, agent_id: str, decision: dict) -> Dict[str, Any]:
        """执行最终决策"""
        action = decision.get("action", "hold")
        reason = decision.get("reason", "")

        result = {
            "success": True,
            "decision": decision,
            "action": action,
            "reason": reason
        }

        if action == "buy":
            # 买入决策，需要 stock_id, price, quantity
            stock_id = decision.get("stock_id")
            price = decision.get("price")
            quantity = decision.get("quantity")

            if not stock_id or not price or not quantity:
                result["order"] = {"success": False, "error": "买入决策缺少必要参数"}
            else:
                order_result = self.trading_service.create_order(
                    agent_id=agent_id,
                    stock_id=stock_id,
                    order_type="buy",
                    price=price,
                    quantity=quantity
                )
                result["order"] = order_result

        elif action == "sell":
            # 卖出决策
            stock_id = decision.get("stock_id")
            price = decision.get("price")
            quantity = decision.get("quantity")

            if not stock_id or not price or not quantity:
                result["order"] = {"success": False, "error": "卖出决策缺少必要参数"}
            else:
                order_result = self.trading_service.create_order(
                    agent_id=agent_id,
                    stock_id=stock_id,
                    order_type="sell",
                    price=price,
                    quantity=quantity
                )
                result["order"] = order_result

        elif action == "hold":
            # 观望
            result["order"] = None

        print(f"[Agent {agent_id}] 执行决策: {action}, 原因: {reason}")

        return result

    def run_all_agents(self) -> Dict[str, Any]:
        """运行所有 Agent 的决策"""
        # 获取所有非国家队 Agent
        result = self.agent_service.list_agents(limit=200)
        if isinstance(result, tuple):
            agents = result[0]
        else:
            agents = result

        if not agents:
            return {"success": True, "total_agents": 0, "results": []}

        results = []
        for agent in agents:
            result = self.run_agent(agent["id"])
            results.append({
                "agent_id": agent["id"],
                "result": result
            })

        return {
            "success": True,
            "total_agents": len(results),
            "results": results
        }


class MarketAgentScheduler:
    """市场 Agent 调度器 - 每天运行所有 Agent"""

    def __init__(self, db_session, api_key: str = None):
        self.db = db_session
        self.runner = AgentRunner(db_session, api_key=api_key)

    def run_daily(self) -> Dict[str, Any]:
        """每日运行所有 Agent"""
        return self.runner.run_all_agents()
