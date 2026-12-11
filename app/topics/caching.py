"""Topic: Caching - a bounded process-local TTL cache with a blocking data source."""
import asyncio
from time import monotonic, sleep, strftime

from fastapi import APIRouter
from starlette.concurrency import run_in_threadpool

router = APIRouter(prefix="/caching", tags=["caching"])

_cache: dict[str, tuple[float, dict]] = {}
_in_flight: dict[str, asyncio.Task[dict]] = {}
TTL_SECONDS = 5
MAX_CACHE_ENTRIES = 128


def expensive_computation(key: str) -> dict:
    sleep(0.5)  # pretend this is a slow synchronous DB query or external API call
    return {"key": key, "computed_at": strftime("%X")}


async def _fill_cache(key: str) -> dict:
    try:
        # The simulated source is synchronous; keep it off the request loop.
        value = await run_in_threadpool(expensive_computation, key)
        _cache[key] = (monotonic() + TTL_SECONDS, value)
        if len(_cache) > MAX_CACHE_ENTRIES:
            del _cache[next(iter(_cache))]  # least recently used
        return value
    finally:
        _in_flight.pop(key, None)


def _observe_failure(task: asyncio.Task[dict]) -> None:
    # All callers may leave before the shared fill completes. Mark any error
    # observed to avoid an unhandled-task warning; remaining callers still raise it.
    if not task.cancelled():
        task.exception()


@router.get("/data/{key}")
async def get_cached_data(key: str):
    # Remove expired entries on lookup; reinsert fresh hits as most recently used.
    cached = _cache.pop(key, None)
    if cached is not None:
        expires_at, value = cached
        if monotonic() < expires_at:
            _cache[key] = cached
            return {**value, "source": "cache"}

    fill = _in_flight.get(key)
    if fill is None:
        fill = asyncio.create_task(_fill_cache(key))
        _in_flight[key] = fill
        fill.add_done_callback(_observe_failure)

    # Cancelling a single request must not stop a fill shared by other requests.
    value = await asyncio.shield(fill)
    return {**value, "source": "computed"}
