import redis.asyncio as redis
import json
import logging
from typing import Any, Optional, Dict
from datetime import timedelta
import os
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

class RedisCache:
    def __init__(self):
        self.redis = None
        self.redis_url = os.environ.get('REDIS_URL', 'redis://localhost:6379')
        
    async def connect(self):
        """Connect to Redis"""
        try:
            self.redis = redis.from_url(
                self.redis_url,
                encoding='utf-8',
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            await self.redis.ping()
            logger.info("Redis connected successfully")
        except Exception as e:
            logger.error(f"Redis connection failed: {e}")
            self.redis = None
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis:
            await self.redis.aclose()
            
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.redis:
            return None
            
        try:
            value = await self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set value in cache with TTL in seconds"""
        if not self.redis:
            return False
            
        try:
            serialized = json.dumps(value, default=str)
            await self.redis.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.redis:
            return False
            
        try:
            await self.redis.delete(key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get Redis stats"""
        if not self.redis:
            return {"connected": False}
            
        try:
            info = await self.redis.info()
            return {
                "connected": True,
                "used_memory": info.get('used_memory_human', '0B'),
                "connected_clients": info.get('connected_clients', 0),
                "total_commands_processed": info.get('total_commands_processed', 0),
                "keyspace_hits": info.get('keyspace_hits', 0),
                "keyspace_misses": info.get('keyspace_misses', 0),
                "hit_rate": self._calculate_hit_rate(info)
            }
        except Exception as e:
            logger.error(f"Cache stats error: {e}")
            return {"connected": False, "error": str(e)}
    
    def _calculate_hit_rate(self, info: dict) -> float:
        """Calculate cache hit rate"""
        hits = info.get('keyspace_hits', 0)
        misses = info.get('keyspace_misses', 0)
        total = hits + misses
        return (hits / total * 100) if total > 0 else 0.0

# Global cache instance
cache = RedisCache()

# Cache key generators
def job_search_key(query: str, location: str, remote: bool, user_id: str) -> str:
    """Generate cache key for job search results"""
    return f"job_search:{hash(f'{query}:{location}:{remote}:{user_id}')}"

def job_explanation_key(user_id: str, job_id: str) -> str:
    """Generate cache key for job explanations"""
    return f"job_explanation:{user_id}:{job_id}"

def user_profile_key(user_id: str) -> str:
    """Generate cache key for user profile"""
    return f"user_profile:{user_id}"

def job_recommendations_key(user_id: str) -> str:
    """Generate cache key for job recommendations"""
    return f"job_recommendations:{user_id}"