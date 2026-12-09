"""Topic: Caching - a small process-local TTL cache with a blocking data source."""
from time import monotonic, sleep, strftime

from fastapi import APIRouter
from starlette.concurrency import run_in_threadpool

router = APIRouter(prefix="/caching", tags=["caching"])

_cache: dict[str, tuple[float, dict]] = {}
TTL_SECONDS = 5


def expensive_computation(key: str) -> dict:
    sleep(0.5)  # pretend this is a slow synchronous DB query or external API call
    return {"key": key, "computed_at": strftime("%X")}


@router.get("/data/{key}")
async def get_cached_data(key: str):
    cached = _cache.get(key)
    if cached is not None:
        expires_at, value = cached
        if monotonic() < expires_at:
            return {**value, "source": "cache"}

    # Calling a synchronous helper directly here would block the event loop.
    value = await run_in_threadpool(expensive_computation, key)
    _cache[key] = (monotonic() + TTL_SECONDS, value)
    return {**value, "source": "computed"}
