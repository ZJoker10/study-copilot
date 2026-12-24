"""Static UI smoke tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_index_and_assets():
    client = TestClient(app)
    index = client.get("/")
    assert index.status_code == 200
    assert "Study Copilot" in index.text
    for asset in ("/static/app.css", "/static/app.js"):
        res = client.get(asset)
        assert res.status_code == 200
        assert len(res.content) > 100
    assert "innerHTML" not in client.get("/static/app.js").text
