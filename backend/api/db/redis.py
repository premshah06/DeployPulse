import json
from typing import Any, Optional
import redis.asyncio as aioredis

from backend.config import get_settings

settings = get_settings()

_redis_client: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def close_redis():
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


# Key builders — centralized to avoid typos across modules
def live_deployment_key(deployment_id: str) -> str:
    return f"deploy:live:{deployment_id}"


def service_deployment_key(service_id: str) -> str:
    return f"deploy:service:{service_id}"


GLOBAL_STATS_KEY = "deploy:stats:global"


async def set_deployment_state(redis: aioredis.Redis, deployment_id: str, state: dict) -> None:
    key = live_deployment_key(deployment_id)
    await redis.set(key, json.dumps(state), ex=86400)  # 24h TTL


async def get_deployment_state(redis: aioredis.Redis, deployment_id: str) -> Optional[dict]:
    key = live_deployment_key(deployment_id)
    data = await redis.get(key)
    return json.loads(data) if data else None


async def set_service_latest(redis: aioredis.Redis, service_id: str, deployment_id: str) -> None:
    key = service_deployment_key(service_id)
    await redis.set(key, deployment_id)


async def get_service_latest(redis: aioredis.Redis, service_id: str) -> Optional[str]:
    key = service_deployment_key(service_id)
    return await redis.get(key)


async def increment_global_counter(redis: aioredis.Redis, field: str, amount: int = 1) -> None:
    await redis.hincrby(GLOBAL_STATS_KEY, field, amount)


async def get_global_stats(redis: aioredis.Redis) -> dict:
    data = await redis.hgetall(GLOBAL_STATS_KEY)
    return {k: int(v) for k, v in data.items()}
