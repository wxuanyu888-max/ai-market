"""
Agent 记忆服务 - 负责记忆的记录、检索、归档和摘要生成
"""
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from app.models.db_memory import Memory, MemorySummary, MemoryIndex
from app.models.db_trade import Trade
from app.models.db_order import Order


class MemoryService:
    """Agent 记忆服务"""

    # 记忆类型常量
    TYPE_PERCEPTION = "perception"  # 感官输入
    TYPE_DECISION = "decision"  # 决策过程
    TYPE_ACTION = "action"  # 行动输出
    TYPE_RESULT = "result"  # 结果反馈
    TYPE_EXPERIENCE = "experience"  # 经验总结

    def __init__(self, db: Session):
        self.db = db

    def remember(
        self,
        agent_id: str,
        memory_type: str,
        content: Dict[str, Any],
        importance: float = 0.5,
        keywords: List[str] = None
    ) -> Memory:
        """
        记录一条新记忆

        Args:
            agent_id: Agent ID
            memory_type: 记忆类型
            content: 记忆内容 (dict，会转为 JSON 存储)
            importance: 重要性评分 0-1
            keywords: 关键词列表

        Returns:
            Memory 对象
        """
        # 将内容转为 JSON 字符串
        if isinstance(content, dict):
            content_str = json.dumps(content, ensure_ascii=False)
        else:
            content_str = str(content)

        # 处理关键词
        keyword_str = ",".join(keywords) if keywords else self._extract_keywords(content_str)

        memory = Memory(
            agent_id=agent_id,
            memory_type=memory_type,
            content=content_str,
            importance=importance,
            keywords=keyword_str
        )
        self.db.add(memory)
        self.db.commit()
        self.db.refresh(memory)

        # 索引关键词
        if keywords:
            self._index_keywords(memory.id, agent_id, keywords)

        return memory

    def recall(
        self,
        agent_id: str,
        query: str = None,
        memory_type: str = None,
        limit: int = 10,
        include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        """
        根据上下文检索相关记忆

        Args:
            agent_id: Agent ID
            query: 查询文本 (用于关键词匹配)
            memory_type: 记忆类型过滤
            limit: 返回数量限制
            include_archived: 是否包含已归档的记忆

        Returns:
            记忆列表
        """
        query = query or ""
        keywords = self._extract_keywords(query)

        # 构建基础查询
        conditions = [Memory.agent_id == agent_id]

        if not include_archived:
            conditions.append(Memory.is_archived == 0)

        if memory_type:
            conditions.append(Memory.memory_type == memory_type)

        # 如果有关键词，优先搜索索引
        if keywords:
            # 先尝试从索引匹配
            keyword_conditions = [MemoryIndex.keyword.like(f"%{kw}%") for kw in keywords[:3]]
            indexed_memories = self.db.query(MemoryIndex).filter(
                and_(
                    MemoryIndex.agent_id == agent_id,
                    or_(*keyword_conditions)
                )
            ).limit(limit * 2).all()

            if indexed_memories:
                memory_ids = list(set([idx.memory_id for idx in indexed_memories]))
                memories = self.db.query(Memory).filter(
                    and_(*conditions, Memory.id.in_(memory_ids))
                ).order_by(desc(Memory.importance), desc(Memory.created_at)).limit(limit).all()
            else:
                # 回退到全文搜索
                memories = self.db.query(Memory).filter(
                    and_(*conditions, or_(
                        Memory.content.like(f"%{query}%"),
                        Memory.keywords.like(f"%{query}%")
                    ))
                ).order_by(desc(Memory.importance), desc(Memory.created_at)).limit(limit).all()
        else:
            # 无关键词，按时间顺序返回
            memories = self.db.query(Memory).filter(
                and_(*conditions)
            ).order_by(desc(Memory.created_at)).limit(limit).all()

        # 更新访问记录
        for mem in memories:
            mem.accessed_at = datetime.now()
            mem.access_count += 1
        self.db.commit()

        # 转换为字典列表
        result = []
        for mem in memories:
            try:
                content = json.loads(mem.content)
            except:
                content = mem.content

            result.append({
                "id": mem.id,
                "memory_type": mem.memory_type,
                "content": content,
                "importance": mem.importance,
                "created_at": mem.created_at.isoformat(),
                "access_count": mem.access_count
            })

        return result

    def get_recent_memories(
        self,
        agent_id: str,
        days: int = 7,
        memory_type: str = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """获取最近的记忆"""
        since = datetime.now() - timedelta(days=days)

        conditions = [
            Memory.agent_id == agent_id,
            Memory.created_at >= since,
            Memory.is_archived == 0
        ]

        if memory_type:
            conditions.append(Memory.memory_type == memory_type)

        memories = self.db.query(Memory).filter(
            and_(*conditions)
        ).order_by(desc(Memory.created_at)).limit(limit).all()

        result = []
        for mem in memories:
            try:
                content = json.loads(mem.content)
            except:
                content = mem.content

            result.append({
                "id": mem.id,
                "memory_type": mem.memory_type,
                "content": content,
                "importance": mem.importance,
                "created_at": mem.created_at.isoformat()
            })

        return result

    def get_all_memories(
        self,
        agent_id: str,
        memory_type: str = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """获取所有记忆（分页）"""
        conditions = [Memory.agent_id == agent_id]

        if memory_type:
            conditions.append(Memory.memory_type == memory_type)

        total = self.db.query(Memory).filter(and_(*conditions)).count()
        memories = self.db.query(Memory).filter(
            and_(*conditions)
        ).order_by(desc(Memory.created_at)).offset(offset).limit(limit).all()

        result = []
        for mem in memories:
            try:
                content = json.loads(mem.content)
            except:
                content = mem.content

            result.append({
                "id": mem.id,
                "memory_type": mem.memory_type,
                "content": content,
                "importance": mem.importance,
                "is_archived": bool(mem.is_archived),
                "created_at": mem.created_at.isoformat()
            })

        return {
            "total": total,
            "memories": result
        }

    def archive_old_memories(self, agent_id: str, days: int = 7) -> int:
        """
        归档旧记忆（标记为已归档）

        Args:
            agent_id: Agent ID
            days: 超过多少天归档

        Returns:
            归档的记忆数量
        """
        cutoff = datetime.now() - timedelta(days=days)

        # 归档不重要且超过期限的记忆
        count = self.db.query(Memory).filter(
            and_(
                Memory.agent_id == agent_id,
                Memory.created_at < cutoff,
                Memory.is_archived == 0,
                Memory.importance < 0.7,  # 低重要性的记忆归档
                Memory.memory_type.in_([self.TYPE_PERCEPTION, self.TYPE_DECISION])
            )
        ).update({"is_archived": 1})

        self.db.commit()
        return count

    def generate_summary(
        self,
        agent_id: str,
        period_days: int = 7
    ) -> Optional[MemorySummary]:
        """
        生成周期性摘要

        Args:
            agent_id: Agent ID
            period_days: 周期天数

        Returns:
            MemorySummary 对象
        """
        period_end = datetime.now()
        period_start = period_end - timedelta(days=period_days)

        # 获取该周期的记忆
        memories = self.db.query(Memory).filter(
            and_(
                Memory.agent_id == agent_id,
                Memory.created_at >= period_start,
                Memory.created_at < period_end
            )
        ).order_by(Memory.created_at).all()

        if not memories:
            return None

        # 统计交易
        trades = self.db.query(Trade).join(Order).filter(
            and_(
                Order.agent_id == agent_id,
                Trade.created_at >= period_start,
                Trade.created_at < period_end
            )
        ).all()

        total_profit = sum(t.profit or 0 for t in trades)

        # 生成摘要内容
        # 按类型分组
        type_counts = {}
        key_events = []
        for mem in memories:
            type_counts[mem.memory_type] = type_counts.get(mem.memory_type, 0) + 1

            # 提取重要决策和结果
            if mem.importance >= 0.7:
                try:
                    content = json.loads(mem.content)
                    if isinstance(content, dict):
                        key_events.append(content.get("action", content.get("decision", str(content)[:100])))
                except:
                    pass

        summary_text = f"本周期共记录 {len(memories)} 条记忆，交易 {len(trades)} 笔。"
        if total_profit != 0:
            summary_text += f"总体盈亏: {total_profit:.2f} 元。"

        # 关键决策
        key_decisions_json = json.dumps(key_events[:10], ensure_ascii=False)

        # 学到的教训
        lessons = self._analyze_lessons(memories, trades)
        lessons_json = json.dumps(lessons, ensure_ascii=False)

        summary = MemorySummary(
            agent_id=agent_id,
            period_start=period_start,
            period_end=period_end,
            summary=summary_text,
            key_decisions=key_decisions_json,
            lessons_learned=lessons_json,
            total_trades=len(trades),
            total_profit=total_profit
        )

        self.db.add(summary)
        self.db.commit()
        self.db.refresh(summary)

        return summary

    def get_summaries(self, agent_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """获取记忆摘要列表"""
        summaries = self.db.query(MemorySummary).filter(
            MemorySummary.agent_id == agent_id
        ).order_by(desc(MemorySummary.period_start)).limit(limit).all()

        result = []
        for s in summaries:
            result.append({
                "id": s.id,
                "period_start": s.period_start.isoformat(),
                "period_end": s.period_end.isoformat(),
                "summary": s.summary,
                "key_decisions": s.key_decisions,
                "lessons_learned": s.lessons_learned,
                "total_trades": s.total_trades,
                "total_profit": s.total_profit,
                "created_at": s.created_at.isoformat()
            })

        return result

    def record_perception(self, agent_id: str, content: Dict[str, Any], keywords: List[str] = None):
        """记录感官输入"""
        return self.remember(agent_id, self.TYPE_PERCEPTION, content, importance=0.3, keywords=keywords)

    def record_decision(self, agent_id: str, content: Dict[str, Any], keywords: List[str] = None):
        """记录决策过程"""
        return self.remember(agent_id, self.TYPE_DECISION, content, importance=0.6, keywords=keywords)

    def record_action(self, agent_id: str, content: Dict[str, Any], keywords: List[str] = None):
        """记录行动输出"""
        return self.remember(agent_id, self.TYPE_ACTION, content, importance=0.7, keywords=keywords)

    def record_result(self, agent_id: str, content: Dict[str, Any], keywords: List[str] = None):
        """记录结果反馈"""
        return self.remember(agent_id, self.TYPE_RESULT, content, importance=0.8, keywords=keywords)

    def record_experience(self, agent_id: str, content: Dict[str, Any], keywords: List[str] = None):
        """记录经验总结"""
        return self.remember(agent_id, self.TYPE_EXPERIENCE, content, importance=0.9, keywords=keywords)

    def _extract_keywords(self, text: str) -> List[str]:
        """从文本中提取关键词（简化版）"""
        # 简单提取：股票代码、股票名称、数字等
        import re
        keywords = []

        # 提取股票代码
        stock_codes = re.findall(r'(stock_\d+)', text)
        keywords.extend(stock_codes)

        # 提取 agent ID
        agent_ids = re.findall(r'(agent_\d+)', text)
        keywords.extend(agent_ids)

        # 提取操作类型
        actions = re.findall(r'\b(buy|sell|hold|order|trade|chat|message)\b', text, re.IGNORECASE)
        keywords.extend([a.lower() for a in actions])

        return list(set(keywords))[:10]  # 限制数量

    def _index_keywords(self, memory_id: int, agent_id: str, keywords: List[str]):
        """索引关键词"""
        for kw in keywords[:10]:
            idx = MemoryIndex(
                memory_id=memory_id,
                agent_id=agent_id,
                keyword=kw.lower()
            )
            self.db.add(idx)
        self.db.commit()

    def _analyze_lessons(self, memories: List[Memory], trades: List[Trade]) -> List[str]:
        """分析学到的教训"""
        lessons = []

        if not trades:
            return lessons

        # 简单分析：盈利的交易 vs 亏损的交易
        winning_trades = [t for t in trades if (t.profit or 0) > 0]
        losing_trades = [t for t in trades if (t.profit or 0) < 0]

        if len(winning_trades) > len(losing_trades):
            lessons.append("本期交易胜率较高")
        elif len(losing_trades) > len(winning_trades):
            lessons.append("本期交易亏损较多，需要反思策略")

        # 统计交易类型
        buy_count = sum(1 for m in memories if 'buy' in m.content.lower())
        sell_count = sum(1 for m in memories if 'sell' in m.content.lower())

        if buy_count > sell_count * 2:
            lessons.append("本期以买入为主")
        elif sell_count > buy_count * 2:
            lessons.append("本期以卖出为主")

        return lessons[:5]
