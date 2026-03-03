"""
股票服务 - 股票信息管理
"""
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models import Stock
from app.cache import cache, CACHE_KEYS


class StockService:
    """股票服务 - 管理股票信息查询"""

    def __init__(self, db: Session):
        self.db = db

    def get_stock(self, stock_id: str) -> Optional[Stock]:
        """获取股票信息"""
        return self.db.query(Stock).filter(Stock.id == stock_id).first()

    def list_stocks(self) -> List[dict]:
        """获取股票列表（带缓存）"""
        # 尝试从缓存获取
        if cache.enabled:
            cached = cache.get(CACHE_KEYS["stock_list"])
            if cached:
                return cached

        stocks = self.db.query(Stock).all()
        result = []
        for s in stocks:
            change_rate = (s.price - s.initial_price) / s.initial_price if s.initial_price > 0 else 0
            result.append({
                "id": s.id,
                "name": s.name,
                "price": s.price,
                "initial_price": s.initial_price,
                "total_shares": s.total_shares,
                "change_rate": change_rate
            })

        # 缓存结果
        if cache.enabled:
            cache.set(CACHE_KEYS["stock_list"], result, expire=60)

        return result

    def get_price_limit(self, stock_id: str, day: int) -> Tuple[float, float]:
        """获取股票涨跌停价格"""
        stock = self.db.query(Stock).filter(Stock.id == stock_id).first()
        if not stock:
            return 0.0, float('inf')

        if day == 1:
            # 第一天无涨跌幅限制
            return 0.01, float('inf')

        # 日常涨跌幅10%
        limit = 0.1
        return stock.price * (1 - limit), stock.price * (1 + limit)
