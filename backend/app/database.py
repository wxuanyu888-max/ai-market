"""
数据库连接和初始化
"""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from app.models import Base

import os

# 使用项目目录下的数据库文件
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'ai_market.db')}"

# SQLite 性能优化配置
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    # 连接池配置
    pool_pre_ping=True,
    pool_recycle=3600,
)

# SQLite 特定优化：启用 WAL 模式和优化参数
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    # 启用 WAL 模式（提升并发读写性能）
    cursor.execute("PRAGMA journal_mode=WAL")
    # 同步模式设为 NORMAL（在保证数据安全的前提下提升性能）
    cursor.execute("PRAGMA synchronous=NORMAL")
    # 缓存大小（负数表示 KB，正数表示页数）
    cursor.execute("PRAGMA cache_size=-64000")  # 64MB 缓存
    # 启用内存映射 I/O（提升大数据库性能）
    cursor.execute("PRAGMA mmap_size=268435456")  # 256MB
    # 临时存储模式
    cursor.execute("PRAGMA temp_store=MEMORY")
    # 启用外键约束
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """初始化数据库表"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
