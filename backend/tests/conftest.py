"""
Pytest 配置文件 - 共享 fixtures
"""
import sys
from pathlib import Path
import tempfile
import os

# 添加项目根目录到 Python 路径
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Agent, Stock, Holding, MarketStatus


@pytest.fixture
def test_db():
    """创建测试数据库"""
    # 使用临时数据库
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_url = f"sqlite:///{f.name}"

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        engine.dispose()
        os.unlink(f.name)


@pytest.fixture
def sample_agent(test_db):
    """创建示例 Agent"""
    agent = Agent(
        id="test_agent_001",
        name="Test Agent",
        cash=10000.0
    )
    test_db.add(agent)
    test_db.commit()
    test_db.refresh(agent)
    return agent


@pytest.fixture
def sample_stock(test_db):
    """创建示例股票"""
    stock = Stock(
        id="stock_001",
        name="测试股票",
        price=100.0,
        initial_price=100.0,
        total_shares=1000
    )
    test_db.add(stock)
    test_db.commit()
    test_db.refresh(stock)
    return stock


@pytest.fixture
def market_with_data(test_db):
    """创建已初始化的市场"""
    # 创建 Agent
    agents = []
    for i in range(10):
        agent = Agent(
            id=f"agent_{i+1:04d}",
            name=f"Agent {i+1}",
            cash=10000.0
        )
        agents.append(agent)
    test_db.add_all(agents)
    
    # 创建国家队
    market_agent = Agent(id="agent_market", name="国家队", cash=0.0)
    test_db.add(market_agent)
    
    # 创建股票
    stocks = []
    for i in range(5):
        stock = Stock(
            id=f"stock_{i+1:04d}",
            name=f"股票 {i+1}",
            price=100.0,
            initial_price=100.0,
            total_shares=100
        )
        stocks.append(stock)
    test_db.add_all(stocks)
    
    # 国家队持有所有股票
    for stock in stocks:
        holding = Holding(
            agent_id="agent_market",
            stock_id=stock.id,
            quantity=stock.total_shares
        )
        test_db.add(holding)
    
    # 创建市场状态
    market_status = MarketStatus(
        day=1,
        is_running=False,
        initial_market_value=50000.0,
        current_market_value=50000.0,
        prev_market_value=50000.0
    )
    test_db.add(market_status)
    
    test_db.commit()
    
    return test_db
