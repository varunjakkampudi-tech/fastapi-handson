"""Exercise the dependencies through FastAPI's request handling."""
import asyncio

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(database_file=tmp_path / "lab.db")) as test_client:
        yield test_client


@pytest.mark.parametrize(
    ("params", "skip", "limit"),
    [({}, 0, 10), ({"skip": 4, "limit": 1}, 4, 1), ({"skip": 0, "limit": 100}, 0, 100)],
)
def test_items_injects_validated_pagination_with_existing_response_shape(client, params, skip, limit):
    response = client.get("/di/items", params=params)
    assert response.status_code == 200
    assert response.json() == {
        "db_connected": True,
        "page": {"skip": skip, "limit": limit, "note": "sub-dependency built on top of pagination"},
    }


@pytest.mark.parametrize(("field", "value"), [("skip", -1), ("limit", 0), ("limit", -1), ("limit", 101)])
def test_items_rejects_pagination_outside_its_bounds(client, field, value):
    response = client.get("/di/items", params={field: value})
    assert response.status_code == 422
    assert [issue["loc"] for issue in response.json()["detail"]] == [["query", field]]


def test_items_openapi_exposes_pagination_bounds(client):
    operation = client.get("/openapi.json").json()["paths"]["/di/items"]["get"]
    query = {param["name"]: param["schema"] for param in operation["parameters"] if param["in"] == "query"}
    assert query["skip"]["minimum"] == 0
    assert query["limit"]["minimum"] == 1
    assert query["limit"]["maximum"] == 100

def test_yield_dependency_closes_before_asgi_response_is_sent(tmp_path, capsys):
    app = create_app(database_file=tmp_path / "lab.db")
    scope = {
        "type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"},
        "http_version": "1.1", "method": "GET", "scheme": "http",
        "path": "/di/items", "root_path": "", "query_string": b"",
        "headers": [], "server": ("testserver", 80),
    }
    events = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        if message["type"] == "http.response.start":
            assert message["status"] == 200
            assert capsys.readouterr().out.splitlines() == [
                "[di] opening fake db session",
                "[di] closing fake db session",
            ]
        events.append(message["type"])

    asyncio.run(app(scope, receive, send))
    assert events[0] == "http.response.start"
    assert "http.response.body" in events[1:]
