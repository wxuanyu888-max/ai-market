"""
快速启动脚本 - 初始化市场并运行Agent
"""
import os
import sys

# 添加 backend 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.services.market_service import MarketService


def main():
    # 数据库路径
    db_path = os.path.join(os.path.dirname(__file__), "ai_market.db")
    DATABASE_URL = f"sqlite:///{db_path}"

    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        # 1. 初始化市场（100个Agent）
        print("="*60)
        print("初始化市场：100个Agent + 100只股票")
        print("="*60)

        service = MarketService(db)
        result = service.initialize_market({
            "initial_agents": 100,
            "initial_cash": 10000,
            "initial_stocks": 100,
            "initial_price": 10.0,
            "initial_shares": 1000
        })

        print(f"\n✅ 初始化完成！")
        print(f"   - Agent数量: {result['total_agents']}")
        print(f"   - 股票数量: {result['total_stocks']}")
        print(f"   - 初始市值: {result['initial_market_value']:,.2f} 元")

        # 2. 获取API Key
        api_key = os.environ.get("MINIMAX_API_KEY", "")
        if not api_key:
            api_key = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")

        if not api_key:
            print("\n⚠️  未设置 API Key，无法运行Agent决策")
            print("请设置环境变量：")
            print("  export MINIMAX_API_KEY='your-api-key'")
            return

        # 3. 运行一天（包含Agent决策）
        print("\n" + "="*60)
        print("运行交易日：第1天 + Agent决策")
        print("="*60)

        result = service.run_day({
            "run_agents": True,
            "api_key": api_key,
            "trades_per_day": 10
        })

        if result.get("success"):
            print(f"\n✅ 第 {result['day']} 天运行完成！")
            print(f"   - 成交笔数: {result['trades_count']}")
            agent_results = result.get("agent_results", {})
            if agent_results:
                print(f"   - Agent数量: {agent_results.get('total_agents', 0)}")
        else:
            print(f"\n❌ 运行失败: {result.get('error')}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
