"""Health endpoint smoke tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_health():
    client = TestClient(app)
    for path in ("/health", "/healthz"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
