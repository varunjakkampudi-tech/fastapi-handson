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


def test_book_list_pages_are_bounded_and_follow_increasing_ids(tmp_path):
    from app.main import create_app

    with TestClient(create_app(database_file=tmp_path / "page.db")) as client:
        for index in range(51):
            response = client.post("/db/books", json={"title": f"Book {index}", "author": "Example"})
            assert response.status_code == 200
        first = client.get("/db/books")
        assert first.status_code == 200
        assert [book["id"] for book in first.json()] == list(range(1, 51))
        page = client.get("/db/books", params={"after_id": first.json()[-1]["id"], "limit": 2})
        assert page.status_code == 200
        assert [book["id"] for book in page.json()] == [51]
        window = client.get("/db/books", params={"after_id": 1, "limit": 2})
        assert [book["id"] for book in window.json()] == [2, 3]
        assert client.get("/db/books", params={"after_id": 51}).json() == []
        assert client.get("/db/books", params={"after_id": 2**63 - 1}).json() == []

        for params in ({"limit": 0}, {"limit": 101}, {"after_id": -1}, {"after_id": 2**63}):
            assert client.get("/db/books", params=params).status_code == 422
