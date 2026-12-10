"""Check the request exercise's scheduling without benchmarking wall-clock time."""
import asyncio
from threading import get_ident

import httpx

from app.main import app
from app.topics import async_concurrency


def test_sequential_waits_for_task_a_before_starting_task_b(monkeypatch):
    async def exercise():
        first_started = asyncio.Event()
        first_released = asyncio.Event()
        order = []

        async def controlled_io(_seconds, label):
            order.append((label, "start"))
            if label == "task A":
                first_started.set()
                await first_released.wait()
            else:
                assert first_released.is_set(), "task B started before task A was released"
            order.append((label, "finish"))
            return label

        monkeypatch.setattr(async_concurrency, "fake_async_io", controlled_io)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            request = asyncio.create_task(client.get("/async/sequential"))
            try:
                await asyncio.wait_for(first_started.wait(), timeout=5)
            finally:
                first_released.set()
                response = await request

        assert response.status_code == 200
        assert [(key, response.json()[key]) for key in ("a", "b")] == [
            ("a", "task A"),
            ("b", "task B"),
        ]
        assert order == [
            ("task A", "start"),
            ("task A", "finish"),
            ("task B", "start"),
            ("task B", "finish"),
        ]

    asyncio.run(exercise())


def test_parallel_starts_both_tasks_before_releasing_either(monkeypatch):
    async def exercise():
        started = set()
        both_started = asyncio.Event()
        release = asyncio.Event()

        async def controlled_io(_seconds, label):
            started.add(label)
            if started == {"task A", "task B"}:
                both_started.set()
            await release.wait()
            return label

        monkeypatch.setattr(async_concurrency, "fake_async_io", controlled_io)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            request = asyncio.create_task(client.get("/async/parallel"))
            try:
                await asyncio.wait_for(both_started.wait(), timeout=5)
            finally:
                release.set()
                response = await request

        assert response.status_code == 200
        assert response.json()["a"] == "task A"
        assert response.json()["b"] == "task B"

    asyncio.run(exercise())


def test_sync_work_runs_outside_the_event_loop_thread(monkeypatch):
    async def exercise():
        event_loop_thread = get_ident()
        work_threads = []

        def record_thread():
            work_threads.append(get_ident())
            return 123

        monkeypatch.setattr(async_concurrency, "blocking_cpu_work", record_thread)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/async/sync-route")

        assert response.status_code == 200
        assert response.json()["result"] == 123
        assert len(work_threads) == 1
        assert work_threads[0] != event_loop_thread

    asyncio.run(exercise())
