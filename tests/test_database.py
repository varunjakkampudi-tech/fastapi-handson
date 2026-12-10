"""Exercise the SQLite lesson through the ASGI lifespan and HTTP routes."""
import os
from pathlib import Path
import subprocess
import sys

from fastapi.testclient import TestClient


def test_fresh_application_import_does_not_create_database(tmp_path):
    source_root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONPATH=str(source_root), PYTHONDONTWRITEBYTECODE="1")
    subprocess.run(
        [sys.executable, "-c", "from app.main import app"],
        cwd=tmp_path,
        env=env,
        check=True,
        timeout=20,
    )
    assert not (tmp_path / "handson.db").exists()


def test_startup_and_http_book_flow_use_only_configured_database(tmp_path, monkeypatch):
    from app.main import create_app

    monkeypatch.chdir(tmp_path)
    db_file = tmp_path / "books # test.db"
    application = create_app(database_file=db_file)
    assert not db_file.exists()

    with TestClient(application) as client:
        assert db_file.is_file()
        assert client.get("/db/books").json() == []
        book = {"title": "A Synthetic Book", "author": "Example Author"}
        created = client.post("/db/books", json=book)
        assert created.status_code == 200
        assert created.json() == {"id": 1, **book}
        listed = client.get("/db/books")
        assert listed.status_code == 200
        assert listed.json() == [created.json()]
        found = client.get("/db/books/1")
        assert found.status_code == 200
        assert found.json() == created.json()
        missing = client.get("/db/books/999")
        assert missing.status_code == 404
        assert missing.json() == {"detail": "Book not found"}

    assert not hasattr(application.state, "db_session_factory")

    with TestClient(create_app(database_file=db_file)) as reopened:
        assert reopened.get("/db/books/1").json() == created.json()

    assert not (tmp_path / "handson.db").exists()
