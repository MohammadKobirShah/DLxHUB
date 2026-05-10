"""
DL x HUB - Redis Connection Pool
================================
Redis async connection pool with singleton pattern and proper lifecycle.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import logging
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from redis.asyncio.connection import ConnectionPool, Connection

from app.config import settings

logger = logging.getLogger(__name__)

_pool: Optional[ConnectionPool] = None
_client: Optional[aioredis.Redis] = None
_initialized: bool = False


async def init_redis_pool() -> None:
    global _pool, _initialized
    
    if _initialized:
        logger.debug("Redis pool already initialized")
        return
    
    logger.info(f"Initializing Redis connection pool: {settings.REDIS_URL}")
    
    try:
        _pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            decode_responses=True,
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True,
            health_check_interval=30,
        )
        
        _client = aioredis.Redis(connection_pool=_pool)
        
        await _client.ping()
        
        _initialized = True
        logger.info("Redis connection pool initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Redis pool: {e}")
        _pool = None
        _client = None
        _initialized = False
        raise


async def close_redis_pool() -> None:
    global _pool, _client, _initialized
    
    logger.info("Closing Redis connection pool...")
    
    if _client:
        await _client.close()
        _client = None
    
    if _pool:
        await _pool.disconnect()
        _pool = None
    
    _initialized = False
    logger.info("Redis connection pool closed")


def get_client() -> aioredis.Redis:
    global _client, _initialized
    
    if not _initialized:
        raise RuntimeError("Redis pool not initialized. Call init_redis_pool() first.")
    
    if _client is None:
        raise RuntimeError("Redis client is None. Pool may be corrupted.")
    
    return _client


@asynccontextmanager
async def get_redis():
    client = get_client()
    try:
        yield client
    except Exception as e:
        logger.error(f"Redis operation failed: {e}")
        raise


async def health_check() -> Dict[str, Any]:
    try:
        client = get_client()
        start = await client.ping()
        
        info = await client.info("server")
        db_info = await client.info("clients")
        
        return {
            "status": "connected",
            "server_version": info.get("redis_version", "unknown"),
            "connected_clients": db_info.get("connected_clients", 0),
            "used_memory_human": info.get("used_memory_human", "unknown"),
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }


async def get_pubsub() -> aioredis.client.PubSub:
    client = get_client()
    return client.pubsub()


class RedisManager:
    _instance: Optional['RedisManager'] = None
    
    def __init__(self):
        self._client: Optional[aioredis.Redis] = None
        self._pool: Optional[ConnectionPool] = None
        self._initialized = False
    
    async def initialize(self) -> None:
        if self._initialized:
            return
        
        await init_redis_pool()
        self._client = _client
        self._pool = _pool
        self._initialized = True
    
    async def close(self) -> None:
        await close_redis_pool()
        self._client = None
        self._pool = None
        self._initialized = False
    
    @property
    def client(self) -> aioredis.Redis:
        if not self._initialized:
            raise RuntimeError("RedisManager not initialized")
        return get_client()
    
    async def ping(self) -> bool:
        try:
            return await self.client.ping()
        except Exception:
            return False
    
    async def get(self, key: str) -> Optional[str]:
        return await self.client.get(key)
    
    async def set(self, key: str, value: str, ex: int = None) -> bool:
        return await self.client.set(key, value, ex=ex)
    
    async def delete(self, *keys: str) -> int:
        return await self.client.delete(*keys)
    
    async def exists(self, key: str) -> bool:
        return await self.client.exists(key) > 0
    
    async def expire(self, key: str, seconds: int) -> bool:
        return await self.client.expire(key, seconds)
    
    async def ttl(self, key: str) -> int:
        return await self.client.ttl(key)
    
    async def hset(self, name: str, key: str = None, value: str = None, mapping: Dict = None) -> int:
        if mapping:
            return await self.client.hset(name, mapping=mapping)
        return await self.client.hset(name, key, value)
    
    async def hget(self, name: str, key: str) -> Optional[str]:
        return await self.client.hget(name, key)
    
    async def hgetall(self, name: str) -> Dict[str, str]:
        return await self.client.hgetall(name)
    
    async def hincrby(self, name: str, key: str, amount: int = 1) -> int:
        return await self.client.hincrby(name, key, amount)
    
    async def zadd(self, name: str, mapping: Dict[str, float]) -> int:
        return await self.client.zadd(name, mapping)
    
    async def zscore(self, name: str, member: str) -> Optional[float]:
        return await self.client.zscore(name, member)
    
    async def zrange(self, name: str, start: int = 0, end: int = -1) -> list:
        return await self.client.zrange(name, start, end)
    
    async def zpopmin(self, name: str, count: int = 1) -> list:
        return await self.client.zpopmin(name, count)
    
    async def zrem(self, name: str, *members: str) -> int:
        return await self.client.zrem(name, *members)
    
    async def zcard(self, name: str) -> int:
        return await self.client.zcard(name)
    
    async def lpush(self, name: str, *values: str) -> int:
        return await self.client.lpush(name, *values)
    
    async def rpop(self, name: str) -> Optional[str]:
        return await self.client.rpop(name)


redis_manager = RedisManager()