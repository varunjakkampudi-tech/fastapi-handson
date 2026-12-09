"""Behavioral checks for the in-memory cache lesson."""
import asyncio
from threading import Event

import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.topics import caching


def test_cache_ttl_starts_after_the_value_is_computed(monkeypatch):
    now = 100.0
    calls = []

    def fake_compute(key):
        nonlocal now
        calls.append(key)
        now += 3
        return {"key": key, "computed_at": str(len(calls))}

    monkeypatch.setattr(caching, "_cache", {})
    monkeypatch.setattr(caching, "monotonic", lambda: now)
    monkeypatch.setattr(caching, "expensive_computation", fake_compute)

    with TestClient(app) as client:
        first = client.get("/caching/data/demo")
        assert first.status_code == 200
        assert first.json() == {"key": "demo", "computed_at": "1", "source": "computed"}

        now = 107.9  # Less than five seconds after computation finished at 103.
        hit = client.get("/caching/data/demo")
        assert hit.status_code == 200
        assert hit.json() == {"key": "demo", "computed_at": "1", "source": "cache"}

        now = 108.0
        expired = client.get("/caching/data/demo")
        assert expired.status_code == 200
        assert expired.json() == {"key": "demo", "computed_at": "2", "source": "computed"}
        assert calls == ["demo", "demo"]


def test_cache_miss_does_not_block_an_unrelated_request(monkeypatch):
    started = Event()
    release = Event()

    def wait_for_unrelated_request(key):
        started.set()
        # A bounded wait lets this test fail cleanly if run on the original code.
        return {"key": key, "computed_at": "released" if release.wait(3) else "timed out"}

    monkeypatch.setattr(caching, "_cache", {})
    monkeypatch.setattr(caching, "expensive_computation", wait_for_unrelated_request)

    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            miss = asyncio.create_task(client.get("/caching/data/slow"))
            try:
                assert await asyncio.to_thread(started.wait, 3), "cache miss never started"
                assert (await client.get("/")).status_code == 200
            finally:
                release.set()
                result = await miss

            assert result.status_code == 200
            assert result.json() == {"key": "slow", "computed_at": "released", "source": "computed"}

    asyncio.run(check())
