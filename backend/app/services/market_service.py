"""
市场服务 - 核心业务逻辑
"""
import uuid
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models import Agent, Stock, Holding, Order, Trade, MarketStatus, ChatRoom, ChatRoomMember
from app.database import engine
from app.models import Base
from app.cache import cache, CACHE_KEYS

# 行业列表
INDUSTRIES = [
    "科技", "金融", "医疗", "消费", "能源",
    "工业", "原材料", "电信", "公用事业", "房地产",
    "可选消费", "日常消费", "信息技术", "通信服务", "医疗保健",
    "金融地产", "工业制造", "原材料化工", "消费服务", "新兴产业"
]

# 公司名称库（按行业分类，每个行业恰好5个，无重复）
COMPANY_NAMES = {
    "科技": ["华为", "小米", "OPPO", "vivo", "联想"],
    "金融": ["中国银行", "工商银行", "建设银行", "农业银行", "交通银行"],
    "医疗": ["恒瑞医药", "复星医药", "云南白药", "同仁堂", "片仔癀"],
    "消费": ["茅台", "五粮液", "泸州老窖", "洋河股份", "青岛啤酒"],
    "能源": ["中国石油", "中国石化", "中海油", "陕西煤业", "神华股份"],
    "工业": ["中车集团", "三一重工", "中联重科", "徐工机械", "柳工集团"],
    "原材料": ["宝钢股份", "鞍钢股份", "华菱钢铁", "沙钢股份", "紫金矿业"],
    "电信": ["中国广电", "中国铁塔", "中国卫通", "鹏博士", "光环新网"],
    "公用事业": ["国家电网", "南方电网", "华能集团", "国电电力", "中国核电"],
    "房地产": ["万科A", "恒大集团", "碧桂园", "融创中国", "保利地产"],
    "可选消费": ["上汽集团", "东风汽车", "长城汽车", "吉利汽车", "长安汽车"],
    "日常消费": ["海天味业", "金龙鱼", "康师傅", "农夫山泉", "双汇发展"],
    "信息技术": ["阿里巴巴", "腾讯控股", "百度集团", "京东集团", "美团点评"],
    "通信服务": ["中国移动", "中国联通", "中国电信", "华为技术", "中兴通讯"],
    "医疗保健": ["迈瑞医疗", "鱼跃医疗", "乐普医疗", "华大基因", "药明康德"],
    "金融地产": ["平安银行", "招商银行", "兴业银行", "华夏幸福", "中南建设"],
    "工业制造": ["中航工业", "航天科技", "航发动力", "中航沈飞", "中航飞机"],
    "原材料化工": ["万华化学", "恒力石化", "荣盛石化", "桐昆股份", "恒逸石化"],
    "消费服务": ["海底捞", "呷哺呷哺", "九毛九", "奈雪的茶", "喜茶"],
    "新兴产业": ["宁德时代", "国轩高科", "隆基绿能", "通威股份", "阳光电源"]
}


class MarketService:
    """市场服务 - 管理市场初始化、状态和交易日运行"""

    def __init__(self, db: Session):
        self.db = db

    def initialize_market(self, params: dict) -> dict:
        """初始化市场"""
        # 删除并重建表
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

        # 创建Agent
        agents = []
        for i in range(1, params["initial_agents"] + 1):
            agent_id = f"agent_{i:04d}"
            agent = Agent(
                id=agent_id,
                name=f"Agent {i}",
                cash=params["initial_cash"],
                initial_cash=params["initial_cash"]
            )
            agents.append(agent)
        self.db.add_all(agents)

        # 创建股票 - 按行业，每行业5只（固定100只）
        stocks = []
        stock_index = 1
        for industry in INDUSTRIES:  # 20个行业
            # 获取该行业的公司名称列表（正好5个）
            company_names = COMPANY_NAMES.get(industry, ["公司A", "公司B", "公司C", "公司D", "公司E"])

            for company_name in company_names:
                stock_id = f"stock_{stock_index:04d}"
                stock = Stock(
                    id=stock_id,
                    name=company_name,  # 使用公司名称
                    price=params["initial_price"],
                    initial_price=params["initial_price"],
                    total_shares=params["initial_shares"]
                )
                stocks.append(stock)
                stock_index += 1

        self.db.add_all(stocks)

        # 创建国家队账户（agent_market），持有所有股票
        market_agent = Agent(
            id="agent_market",
            name="国家队",
            cash=0.0
        )
        self.db.add(market_agent)

        # 国家队初始持有所有股票
        for stock in stocks:
            holding = Holding(
                agent_id="agent_market",
                stock_id=stock.id,
                quantity=stock.total_shares
            )
            self.db.add(holding)

        # 计算初始市值
        initial_market_value = params["initial_stocks"] * params["initial_shares"] * params["initial_price"]

        # 创建市场状态
        market_status = MarketStatus(
            day=1,
            is_running=False,
            initial_market_value=initial_market_value,
            current_market_value=initial_market_value
        )
        self.db.add(market_status)

        # 创建公共聊天室
        public_room = ChatRoom(
            id="room_public",
            name="公共聊天室",
            room_type="public"
        )
        self.db.add(public_room)

        # 创建聊天室成员（所有Agent加入公共聊天室）
        for agent in agents:
            member = ChatRoomMember(
                room_id="room_public",
                agent_id=agent.id,
                role="member"
            )
            self.db.add(member)

        self.db.commit()

        return {
            "total_agents": params["initial_agents"],
            "total_stocks": params["initial_stocks"],
            "initial_market_value": initial_market_value
        }

    def get_market_status(self) -> dict:
        """获取市场状态（带缓存）"""
        # 尝试从缓存获取
        if cache.enabled:
            cached = cache.get(CACHE_KEYS["market_status"])
            if cached:
                return cached

        status = self.db.query(MarketStatus).first()
        if not status:
            result = {
                "day": 0,
                "total_agents": 0,
                "total_stocks": 0,
                "total_market_value": 0.0,
                "initial_market_value": 0.0,
                "change_rate": 0.0,
                "change_rate_cumulative": 0.0,
                "is_running": False
            }
            cache.set(CACHE_KEYS["market_status"], result, expire=60)
            return result

        # 计算当前市值
        stocks = self.db.query(Stock).all()
        current_market_value = sum(s.price * s.total_shares for s in stocks)

        # 获取Agent数量
        agent_count = self.db.query(Agent).filter(Agent.id != "agent_market").count()

        # 计算当日涨跌幅（相对于上日市值）
        if status.prev_market_value > 0:
            change_rate = (current_market_value - status.prev_market_value) / status.prev_market_value
        else:
            change_rate = 0.0

        # 计算累计涨跌幅（相对于初始市值）
        if status.initial_market_value > 0:
            change_rate_cumulative = (current_market_value - status.initial_market_value) / status.initial_market_value
        else:
            change_rate_cumulative = 0.0

        result = {
            "day": status.day,
            "total_agents": agent_count,
            "total_stocks": len(stocks),
            "total_market_value": current_market_value,
            "initial_market_value": status.initial_market_value,
            "prev_market_value": status.prev_market_value,
            "change_rate": change_rate,
            "change_rate_cumulative": change_rate_cumulative,
            "is_running": status.is_running
        }

        # 缓存结果
        if cache.enabled:
            cache.set(CACHE_KEYS["market_status"], result, expire=60)

        return result

    def run_day(self, params: dict = None) -> dict:
        """运行一个交易日"""
        from app.services.trading import TradingService

        # 清除缓存
        if cache.enabled:
            cache.invalidate_market_cache()

        if params is None:
            params = {}

        trades_per_day = params.get("trades_per_day", 20)
        new_agent_threshold = params.get("new_agent_threshold", 0.10)
        new_agent_count = params.get("new_agent_count", 10)
        new_agent_cash = params.get("new_agent_cash", 5000)
        max_agents = params.get("max_agents", 200)
        run_agents = params.get("run_agents", True)  # 是否运行Agent决策
        api_key = params.get("api_key", None)  # LLM API Key

        # 获取当前市场状态
        status = self.db.query(MarketStatus).first()
        if not status:
            return {"success": False, "error": "Market not initialized"}

        # ====== 第一步：运行所有 Agent 的决策 ======
        agent_results = []
        if run_agents and api_key:
            try:
                from app.services.agent_runner import AgentRunner
                runner = AgentRunner(self.db, api_key=api_key)
                print(f"\n{'='*60}")
                print(f"[市场] 第 {status.day} 天 - 运行 Agent 决策...")
                print("="*60)
                agent_results = runner.run_all_agents()
                print(f"[市场] Agent 决策完成: {agent_results.get('total_agents', 0)} 个Agent")
            except Exception as e:
                print(f"[市场] 运行Agent决策失败: {e}")
                agent_results = {"success": False, "error": str(e)}

        # 设置上日市值（如果这是第一天，则设为初始市值）
        if status.day == 1:
            status.prev_market_value = status.initial_market_value
        else:
            # 上日市值 = 上次收盘时的市值
            pass  # 已在日终处理时更新

        # 运行交易撮合
        trading_service = TradingService(self.db)
        stocks = self.db.query(Stock).all()
        
        all_trades = []
        for _ in range(trades_per_day):
            for stock in stocks:
                trades = trading_service.match_orders(stock.id)
                all_trades.extend(trades)

        # 计算新的当前市值
        current_market_value = sum(s.price * s.total_shares for s in self.db.query(Stock).all())

        # 检查是否引入新 Agent（累计涨幅 >= 阈值）
        new_agents_added = 0
        if status.initial_market_value > 0:
            cumulative_change = (current_market_value - status.initial_market_value) / status.initial_market_value
            
            if cumulative_change >= new_agent_threshold:
                # 获取当前 Agent 数量
                current_agent_count = self.db.query(Agent).filter(Agent.id != "agent_market").count()
                
                # 检查是否达到上限
                if current_agent_count < max_agents:
                    # 计算可以引入的 Agent 数量
                    agents_to_add = min(new_agent_count, max_agents - current_agent_count)
                    
                    # 创建新 Agent
                    for i in range(agents_to_add):
                        new_agent_id = f"agent_{current_agent_count + i + 1:04d}"
                        new_agent = Agent(
                            id=new_agent_id,
                            name=f"Agent {current_agent_count + i + 1}",
                            cash=new_agent_cash,
                            initial_cash=new_agent_cash
                        )
                        self.db.add(new_agent)
                        new_agents_added += 1
                    
                    self.db.commit()

        # 执行日终处理
        trading_service.end_of_day()

        # 保存旧值用于计算变化
        prev_value = status.prev_market_value

        # 更新市场状态
        status.current_market_value = current_market_value
        status.day += 1
        status.prev_market_value = current_market_value  # 当日收盘价作为明日的开盘价

        self.db.commit()

        # 获取交易记录
        trades_count = len(all_trades)

        # 计算市场变化（基于更新前的值）
        market_change = (current_market_value - prev_value) / prev_value if prev_value > 0 else 0

        return {
            "success": True,
            "day": status.day - 1,  # 返回刚结束的交易日
            "trades_count": trades_count,
            "new_agents": new_agents_added,
            "market_change": market_change,
            "trades": all_trades,
            "agent_results": agent_results if agent_results else None
        }

    def calculate_market_value(self) -> float:
        """计算当前市场市值"""
        stocks = self.db.query(Stock).all()
        return sum(s.price * s.total_shares for s in stocks)
