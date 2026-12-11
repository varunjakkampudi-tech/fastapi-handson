"""Behavioral checks for the in-memory cache lesson."""
import asyncio
from threading import Event

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app, app
from app.topics import caching


def test_cache_ttl_starts_after_the_value_is_computed(monkeypatch, tmp_path):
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

    with TestClient(create_app(database_file=tmp_path / "lab.db")) as client:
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


def test_same_key_misses_coalesce_without_waiting_on_a_different_key(monkeypatch):
    monkeypatch.setattr(caching, "_cache", {})

    async def check():
        calls = []
        release = asyncio.Event()
        first_started = asyncio.Event()
        other_finished = asyncio.Event()

        async def compute(_worker, key):
            calls.append(key)
            if key == "shared":
                first_started.set()
                await release.wait()
            else:
                other_finished.set()
            return {"key": key, "computed_at": "fixture"}

        monkeypatch.setattr(caching, "run_in_threadpool", compute)
        first = asyncio.create_task(caching.get_cached_data("shared"))
        await asyncio.wait_for(first_started.wait(), timeout=3)
        second = asyncio.create_task(caching.get_cached_data("shared"))
        other = asyncio.create_task(caching.get_cached_data("independent"))
        try:
            await asyncio.wait_for(other_finished.wait(), timeout=3)
            assert await other == {"key": "independent", "computed_at": "fixture", "source": "computed"}
            assert not first.done(), "a pending key should not block different keys"
        finally:
            release.set()
            results = await asyncio.gather(first, second, other)

        expected = {"key": "shared", "computed_at": "fixture", "source": "computed"}
        assert results[0] == results[1] == expected
        assert calls == ["shared", "independent"]
        assert (await caching.get_cached_data("shared"))["source"] == "cache"

    asyncio.run(check())


def test_cancelled_waiter_does_not_cancel_shared_work(monkeypatch):
    monkeypatch.setattr(caching, "_cache", {})

    async def check():
        started = asyncio.Event()
        release = asyncio.Event()
        calls = 0

        async def compute(_worker, key):
            nonlocal calls
            calls += 1
            started.set()
            await release.wait()
            return {"key": key, "computed_at": "fixture"}

        monkeypatch.setattr(caching, "run_in_threadpool", compute)
        first = asyncio.create_task(caching.get_cached_data("shared"))
        await asyncio.wait_for(started.wait(), timeout=3)
        second = asyncio.create_task(caching.get_cached_data("shared"))
        first.cancel()
        await asyncio.gather(first, return_exceptions=True)
        release.set()
        result = await asyncio.wait_for(second, timeout=3)
        assert result == {"key": "shared", "computed_at": "fixture", "source": "computed"}
        assert calls == 1

    asyncio.run(check())


def test_failed_fill_can_be_retried(monkeypatch):
    monkeypatch.setattr(caching, "_cache", {})

    async def check():
        attempts = 0

        async def compute(_worker, key):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise RuntimeError("synthetic upstream failure")
            return {"key": key, "computed_at": "fixture"}

        monkeypatch.setattr(caching, "run_in_threadpool", compute)
        with pytest.raises(RuntimeError, match="synthetic upstream failure"):
            await caching.get_cached_data("retry")
        assert "retry" not in caching._cache
        assert (await caching.get_cached_data("retry"))["source"] == "computed"
        assert attempts == 2

    asyncio.run(check())

def test_cache_evicts_the_least_recently_used_completed_value(monkeypatch, tmp_path):
    calls = []

    def fake_compute(key):
        calls.append(key)
        return {"key": key, "computed_at": str(len(calls))}

    monkeypatch.setattr(caching, "_cache", {})
    monkeypatch.setattr(caching, "MAX_CACHE_ENTRIES", 2, raising=False)
    monkeypatch.setattr(caching, "monotonic", lambda: 100.0)
    monkeypatch.setattr(caching, "expensive_computation", fake_compute)

    with TestClient(create_app(database_file=tmp_path / "lab.db")) as client:
        def request(key):
            response = client.get(f"/caching/data/{key}")
            assert response.status_code == 200
            return response.json()

        assert request("first")["source"] == "computed"
        assert request("second")["source"] == "computed"
        assert request("first")["source"] == "cache"  # Refresh recency, not TTL.
        assert request("third")["source"] == "computed"
        assert set(caching._cache) == {"first", "third"}
        assert request("first")["computed_at"] == "1"
        assert request("second") == {
            "key": "second", "computed_at": "4", "source": "computed"
        }
        assert set(caching._cache) == {"first", "second"}
        assert calls == ["first", "second", "third", "second"]
