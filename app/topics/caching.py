"""Topic: Caching — in-memory TTL cache used as a dependency (same idea as a Redis-backed cache)."""
import time
from fastapi import APIRouter

router = APIRouter(prefix="/caching", tags=["caching"])

_cache: dict[str, tuple[float, dict]] = {}
TTL_SECONDS = 5


def expensive_computation(key: str) -> dict:
    time.sleep(0.5)  # pretend this is a slow DB query or external API call
    return {"key": key, "computed_at": time.strftime("%X")}


@router.get("/data/{key}")
async def get_cached_data(key: str):
    now = time.time()
    if key in _cache:
        expires_at, value = _cache[key]
        if now < expires_at:
            return {**value, "source": "cache"}
    value = expensive_computation(key)
    _cache[key] = (now + TTL_SECONDS, value)
    return {**value, "source": "computed"}
