"""Exercise search input normalization through the real FastAPI application."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_search_trims_whitespace_before_validating_query_length():
    path = "/path-query/search"
    blank = client.get(path, params={"q": " \t "})
    assert blank.status_code == 422
    assert blank.json()["detail"][0]["loc"] == ["query", "q"]

    query = "x" * 50
    response = client.get(path, params={"q": f"  {query}  ", "limit": 5, "sort": "desc"})
    assert response.status_code == 200
    assert response.json() == {"query": query, "limit": 5, "sort": "desc"}

    assert client.get(path, params={"q": "x" * 51}).status_code == 422
    params = client.get("/openapi.json").json()["paths"][path]["get"]["parameters"]
    schema = next(parameter["schema"] for parameter in params if parameter["name"] == "q")
    assert schema["minLength"] == 1
    assert schema["maxLength"] == 50
