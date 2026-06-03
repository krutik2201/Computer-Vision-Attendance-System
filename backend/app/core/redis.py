import json
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Fallback in-memory cache if Redis is unavailable
_MOCK_CACHE = {}

async def init_redis() -> None:
    logger.warning("Redis is disabled. Using in-memory cache.")

async def close_redis() -> None:
    pass

async def cache_set(key: str, value: Any, ttl: int = 3600) -> None:
    _MOCK_CACHE[key] = value

async def cache_get(key: str) -> Optional[Any]:
    return _MOCK_CACHE.get(key)

async def cache_delete(key: str) -> None:
    _MOCK_CACHE.pop(key, None)

async def cache_delete_pattern(pattern: str) -> None:
    keys_to_delete = [k for k in _MOCK_CACHE.keys() if pattern.replace('*', '') in k]
    for k in keys_to_delete:
        _MOCK_CACHE.pop(k, None)

async def check_redis_health() -> bool:
    return True
