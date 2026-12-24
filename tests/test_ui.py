"""Static UI smoke tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_index_and_assets():
    client = TestClient(app)
    index = client.get("/")
    assert index.status_code == 200
    assert "Study Copilot" in index.text
    assert "Test the fact-checker" in index.text
    assert "Bricolage+Grotesque" in index.text
    assert "Nunito+Sans" in index.text
    assert "countdown" in index.text
    assert 'id="course-select"' in index.text
    assert 'id="needs-upload"' in index.text
    for asset in ("/static/app.css", "/static/app.js"):
        res = client.get(asset)
        assert res.status_code == 200
        assert len(res.content) > 100
    js = client.get("/static/app.js").text
    assert "innerHTML" not in js
    css = client.get("/static/app.css").text
    for color in ("#F1F4FF", "#FFFFFF", "#1D2140", "#4B45D6", "#FFE45C", "#16875A", "#D63D4A"):
        assert color in css
    assert 'data-theme="dark"' in css or '[data-theme="dark"]' in css
    assert "prefers-reduced-motion" in css
