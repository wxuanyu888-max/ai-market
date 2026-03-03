"""
Redis 缓存层
提供市场数据、股票价格、Agent状态的缓存
"""
import json
import os
from typing import Optional, Any
import redis
from app.logging_config import logger


class CacheManager:
    """缓存管理器"""

    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.enabled = False
        self._connect()

    def _connect(self):
        """连接 Redis"""
        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

        try:
            self.redis_client = redis.from_url(redis_url, decode_responses=True)
            # 测试连接
            self.redis_client.ping()
            self.enabled = True
            logger.info(f"Redis 连接成功: {redis_url}")
        except redis.ConnectionError as e:
            logger.warning(f"Redis 连接失败: {e}，缓存功能禁用")
            self.enabled = False
        except Exception as e:
            logger.warning(f"Redis 初始化失败: {e}，缓存功能禁用")
            self.enabled = False

    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        if not self.enabled or not self.redis_client:
            return None

        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.warning(f"缓存获取失败: {key}, {e}")
        return None

    def set(self, key: str, value: Any, expire: int = 300):
        """设置缓存

        Args:
            key: 缓存键
            value: 缓存值
            expire: 过期时间(秒)，默认5分钟
        """
        if not self.enabled or not self.redis_client:
            return False

        try:
            self.redis_client.setex(key, expire, json.dumps(value, ensure_ascii=False))
            return True
        except Exception as e:
            logger.warning(f"缓存设置失败: {key}, {e}")
            return False

    def delete(self, key: str):
        """删除缓存"""
        if not self.enabled or not self.redis_client:
            return False

        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.warning(f"缓存删除失败: {key}, {e}")
            return False

    def clear_pattern(self, pattern: str):
        """清除匹配的缓存"""
        if not self.enabled or not self.redis_client:
            return False

        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
            return True
        except Exception as e:
            logger.warning(f"缓存清除失败: {pattern}, {e}")
            return False

    def invalidate_market_cache(self):
        """清除市场相关缓存"""
        self.clear_pattern("market:*")
        self.clear_pattern("stock:*")
        self.clear_pattern("agent:*")


# 全局缓存实例
cache = CacheManager()

# 缓存键前缀
CACHE_KEYS = {
    "market_status": "market:status",
    "stock_list": "stock:list",
    "stock_detail": "stock:detail:{stock_id}",
    "agent_detail": "agent:detail:{agent_id}",
    "agent_holdings": "agent:holdings:{agent_id}",
    "trades": "trades:{stock_id}",
}


def get_cached_market_status(db) -> Optional[dict]:
    """获取缓存的市场状态"""
    cached = cache.get(CACHE_KEYS["market_status"])
    if cached:
        return cached

    # 从数据库获取
    from app.models import MarketStatus, Stock
    status = db.query(MarketStatus).first()
    if not status:
        return None

    stocks = db.query(Stock).all()
    current_market_value = sum(s.price * s.total_shares for s in stocks)

    result = {
        "day": status.day,
        "total_market_value": current_market_value,
        "change_rate": (current_market_value - status.prev_market_value) / status.prev_market_value if status.prev_market_value > 0 else 0,
    }

    # 缓存5分钟
    cache.set(CACHE_KEYS["market_status"], result, expire=300)
    return result


def get_cached_stocks(db) -> Optional[list]:
    """获取缓存的股票列表"""
    cached = cache.get(CACHE_KEYS["stock_list"])
    if cached:
        return cached

    from app.models import Stock
    stocks = db.query(Stock).all()
    result = [
        {
            "id": s.id,
            "name": s.name,
            "price": s.price,
            "initial_price": s.initial_price,
            "total_shares": s.total_shares,
            "change_rate": (s.price - s.initial_price) / s.initial_price if s.initial_price > 0 else 0
        }
        for s in stocks
    ]

    cache.set(CACHE_KEYS["stock_list"], result, expire=60)
    return result
