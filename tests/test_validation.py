"""Verify the validation lesson's documented responses against its HTTP behavior."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def response_fields(document, path, method, status):
    response = document["paths"][path][method]["responses"][str(status)]
    schema = response["content"]["application/json"]["schema"]
    name = schema["$ref"].rsplit("/", 1)[-1]
    return set(document["components"]["schemas"][name]["required"])


@pytest.mark.parametrize("product_id", [1, 1000])
def test_product_lookup_returns_the_documented_sample(product_id):
    path = "/validation/products/{product_id}"
    response = client.get(path.format(product_id=product_id))
    assert response.status_code == 200
    assert response.json() == {"id": product_id, "name": "Sample Product"}
    document = client.get("/openapi.json").json()
    assert response_fields(document, path, "get", 200) == response.json().keys()


def test_product_lookup_distinguishes_invalid_id_from_missing_sample():
    path = "/validation/products/{product_id}"
    for product_id in ("-1", "0", "not-an-integer"):
        invalid = client.get(path.format(product_id=product_id))
        assert invalid.status_code == 422
        assert invalid.json()["detail"][0]["loc"] == ["path", "product_id"]

    missing = client.get(path.format(product_id=1001))
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Product 1001 not found"}
    document = client.get("/openapi.json").json()
    assert document["paths"][path]["get"]["parameters"][0]["schema"]["minimum"] == 1
    assert response_fields(document, path, "get", 404) == missing.json().keys()


def test_product_body_validates_input_and_documents_the_response_envelope():
    path = "/validation/products"
    product = {"name": "Notebook", "price": 2.5, "quantity": 0}
    response = client.post(path, json=product)
    assert response.status_code == 200
    assert response.json() == {"created": product}

    invalid = client.post(path, json={**product, "price": 0, "quantity": -1})
    assert invalid.status_code == 422
    assert {tuple(error["loc"]) for error in invalid.json()["detail"]} == {
        ("body", "price"),
        ("body", "quantity"),
    }

    document = client.get("/openapi.json").json()
    assert response_fields(document, path, "post", 200) == response.json().keys()
