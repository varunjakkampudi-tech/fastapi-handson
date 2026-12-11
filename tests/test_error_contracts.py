from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def documented_response(path, status):
    document = client.get("/openapi.json").json()
    response = document["paths"][path]["get"]["responses"][str(status)]
    return response, document["components"]["schemas"]


def test_http_exception_header_and_body_are_documented():
    path = "/errors/http-exception"
    response = client.get(path)
    assert response.status_code == 404
    assert response.json() == {"detail": "Resource not found"}
    contract, schemas = documented_response(path, response.status_code)
    assert set(schemas["HttpErrorBody"]["required"]) == response.json().keys()
    assert contract["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/HttpErrorBody"
    )
    assert contract["headers"]["X-Error-Type"]["schema"]["enum"] == [
        response.headers["X-Error-Type"]
    ]


def test_custom_exception_body_is_documented():
    path = "/errors/custom-exception"
    response = client.get(path)
    assert response.status_code == 409
    assert response.json() == {"error": "Widget is out of stock"}
    contract, schemas = documented_response(path, response.status_code)
    assert set(schemas["StockConflictBody"]["required"]) == response.json().keys()
    assert contract["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/StockConflictBody"
    )


def test_documented_count_distinguishes_business_rule_and_invalid_type():
    path = "/errors/validated/{count}"
    assert client.get("/errors/validated/0").json() == {"count": 0}
    negative = client.get("/errors/validated/-1")
    assert negative.status_code == 400
    assert negative.json() == {"detail": "count must be non-negative"}
    contract, _ = documented_response(path, negative.status_code)
    assert contract["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/HttpErrorBody"
    )
    invalid = client.get("/errors/validated/not-a-number")
    assert invalid.status_code == 422
    assert invalid.json()["detail"][0]["loc"] == ["path", "count"]
    documented_response(path, invalid.status_code)


def test_error_only_routes_do_not_advertise_success():
    paths = client.get("/openapi.json").json()["paths"]
    assert set(paths["/errors/http-exception"]["get"]["responses"]) == {"404"}
    assert set(paths["/errors/custom-exception"]["get"]["responses"]) == {"409"}
