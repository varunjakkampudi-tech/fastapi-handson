"""Check the timing header at the application boundary without wall-clock sleeps."""
from types import SimpleNamespace

from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

from app import main


def test_process_time_freezes_before_stream_body_finishes(monkeypatch, tmp_path):
    # Replace only the application's timing dependency, not the system clock.
    state = SimpleNamespace(now=0.0)
    monkeypatch.setattr(main, "time", SimpleNamespace(perf_counter=lambda: state.now))
    application = main.create_app(database_file=tmp_path / "lab.db")

    @application.get("/test-stream")
    async def stream():
        state.now += 0.125  # Time spent before the response exists.

        async def body():
            yield b"first "
            state.now += 0.5  # Time spent between body chunks.
            yield b"last"

        return StreamingResponse(body(), media_type="text/plain")

    with TestClient(application) as client:
        result = client.get("/test-stream")

    assert result.status_code == 200
    assert result.content == b"first last"
    assert state.now == 0.625
    assert result.headers["X-Process-Time"] == "0.1250"
