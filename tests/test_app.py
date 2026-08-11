"""Topic: Testing — FastAPI's TestClient (built on httpx), no running server needed.
Run: pytest
"""
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_index():
    res = client.get("/")
    assert res.status_code == 200
    assert "message" in res.json()


def test_path_query_params_valid():
    res = client.get("/path-query/users/5")
    assert res.status_code == 200
    assert res.json() == {"id": 5}


def test_path_query_params_invalid_type():
    res = client.get("/path-query/users/not-a-number")
    assert res.status_code == 422  # FastAPI auto-validates the path param type


def test_pydantic_model_validation_rejects_minor():
    res = client.post("/pydantic/users", json={"name": "Zed", "email": "zed@example.com", "age": 12})
    assert res.status_code == 422  # our custom validator requires age >= 18


def test_pydantic_model_accepts_valid_user():
    res = client.post("/pydantic/users", json={"name": "Aria", "email": "aria@example.com", "age": 25})
    assert res.status_code == 200
    assert res.json()["name"] == "Aria"
    assert "email" not in res.json()  # response_model excludes it


def test_custom_exception_handler():
    res = client.get("/errors/custom-exception")
    assert res.status_code == 409
    assert "out of stock" in res.json()["error"].lower()


def test_jwt_auth_flow():
    login = client.post("/auth/token", data={"username": "aria", "password": "password123"})
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "aria"


def test_jwt_rejects_missing_token():
    res = client.get("/auth/me")
    assert res.status_code == 401
