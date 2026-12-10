"""Topic: Async & Concurrency — async def vs def, threadpool offloading, parallel awaits."""
import asyncio
import time
from fastapi import APIRouter

router = APIRouter(prefix="/async", tags=["async"])


async def fake_async_io(seconds: float, label: str):
    await asyncio.sleep(seconds)  # non-blocking — frees the event loop while waiting
    return f"{label} done after {seconds}s"


@router.get("/sequential")
async def sequential():
    t0 = time.perf_counter()
    a = await fake_async_io(0.3, "task A")
    b = await fake_async_io(0.3, "task B")
    return {"a": a, "b": b, "elapsed": round(time.perf_counter() - t0, 2)}


@router.get("/parallel")
async def parallel():
    t0 = time.perf_counter()
    a, b = await asyncio.gather(fake_async_io(0.3, "task A"), fake_async_io(0.3, "task B"))
    return {"a": a, "b": b, "elapsed": round(time.perf_counter() - t0, 2), "note": "runs in ~0.3s, not 0.6s"}


def blocking_cpu_work():
    total = 0
    for i in range(5_000_000):
        total += i
    return total


@router.get("/sync-route")
def sync_route():
    # FastAPI offloads a plain `def` handler to a thread pool rather than
    # running it on the event-loop thread. CPU-heavy Python can still compete
    # for the GIL; a thread pool does not make it parallel or contention-free.
    result = blocking_cpu_work()
    return {"result": result, "note": "ran in a threadpool, not on the event loop"}
