from fastapi.testclient import TestClient
from app.main import app
from app.topics import background_tasks as background


def test_signup_describes_lab_without_claiming_delivery(monkeypatch, capsys):
    monkeypatch.setattr(background, "sleep", lambda seconds: None)
    address = "learner@example.test"

    with TestClient(app) as client:
        response = client.post("/background/signup", params={"email": address})

    assert response.status_code == 200
    assert response.json()["message"] == "Signup received for the lab. No email is sent."
    output = capsys.readouterr().out
    assert "[background] simulated welcome job completed" in output
    assert "[background] audit log: signup requested" in output
    assert address not in output
