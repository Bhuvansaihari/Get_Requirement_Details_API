"""
Caching module using aiocache
"""
from aiocache import Cache
from aiocache.serializers import JsonSerializer
from typing import Optional
import json


# Initialize cache with JSON serializer
cache = Cache(
    Cache.MEMORY,
    serializer=JsonSerializer(),
    namespace="requirement_details",
    timeout=300  # 5 minutes default TTL
)


async def get_cached_requirement(requirement_id: int) -> Optional[dict]:
    """Get cached requirement details"""
    try:
        key = f"req_{requirement_id}"
        cached_data = await cache.get(key)
        return cached_data
    except Exception:
        return None


async def set_cached_requirement(requirement_id: int, data: dict, ttl: int = 300):
    """Cache requirement details"""
    try:
        key = f"req_{requirement_id}"
        await cache.set(key, data, ttl=ttl)
    except Exception:
        pass  # Fail silently if caching fails


async def clear_cache(requirement_id: Optional[int] = None):
    """Clear cache for a specific requirement or all cache"""
    try:
        if requirement_id:
            key = f"req_{requirement_id}"
            await cache.delete(key)
        else:
            await cache.clear()
    except Exception:
        pass

