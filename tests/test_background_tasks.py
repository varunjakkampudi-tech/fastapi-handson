from fastapi.testclient import TestClient
from app.main import create_app
from app.topics import background_tasks as background


def test_signup_describes_lab_without_claiming_delivery(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(background, "sleep", lambda seconds: None)
    address = "learner@example.com"

    with TestClient(create_app(database_file=tmp_path / "lab.db")) as client:
        response = client.post("/background/signup", params={"email": address})

    assert response.status_code == 200
    assert response.json()["message"] == "Signup received for the lab. No email is sent."
    output = capsys.readouterr().out
    assert "[background] simulated welcome job completed" in output
    assert "[background] audit log: signup requested" in output
    assert address not in output


def test_invalid_signup_address_does_not_queue_jobs(monkeypatch, tmp_path):
    def unexpected_job():
        raise AssertionError("invalid signup should not queue a welcome job")

    monkeypatch.setattr(background, "simulate_welcome_job", unexpected_job)

    with TestClient(create_app(database_file=tmp_path / "lab.db")) as client:
        response = client.post("/background/signup", params={"email": "not-an-address"})
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["query", "email"]
        schema = client.get("/openapi.json").json()
        parameter = schema["paths"]["/background/signup"]["post"]["parameters"][0]
        assert parameter["schema"]["format"] == "email"
