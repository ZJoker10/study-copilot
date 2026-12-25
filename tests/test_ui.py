"""Static UI smoke tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_index_and_assets():
    client = TestClient(app)
    index = client.get("/")
    assert index.status_code == 200
    assert "Study Copilot" in index.text
    assert "STUDY_COPILOT.EXE" in index.text
    assert "Test the fact-checker" in index.text
    assert "SYSTEM_SCAN.EXE" in index.text
    assert "Press+Start+2P" in index.text
    assert "Space+Mono" in index.text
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
    assert js.count("track(res.run_id)") >= 4
    for copy in (
        "GRADE VERIFIED",
        "This checks the grading, not whether your answer was right.",
        "I couldn't confirm this from your notes",
        "How to rephrase",
        "What was missing",
        "Where to read",
        "Show full timeline",
        "Test the fact-checker",
        "Verified score",
        "Retake this quiz",
        "Review each question",
        "Only grades confirmed by the fact-checker are saved and counted.",
        "/api/ask?async=1",
        "/api/quiz?async=1",
        "/api/grade?async=1",
        "/api/probe?async=1",
        "/api/export/study-guide.pdf",
    ):
        joined = index.text + js
        assert copy in joined, copy
    assert 'data-pane="sources"' in index.text
    assert 'data-pane="chat"' in index.text
    assert 'data-pane="tools"' in index.text
    assert 'class="mobile-tabs"' in index.text
    assert 'id="course-summary"' in index.text
    assert 'id="trace-toggle"' in index.text
    assert 'id="chat-probe-shortcut"' in index.text
    assert 'id="cite-preview"' in index.text
    assert 'id="guide-download"' in index.text
    assert 'id="source-guide-link"' in index.text
    assert 'id="upload-feedback"' in index.text
    assert 'id="course-feedback"' in index.text
    assert 'id="probe-switch-demo"' in index.text
    assert 'id="needs-upload-btn"' in index.text
    assert 'id="needs-demo-btn"' in index.text
    css = client.get("/static/app.css").text
    for color in ("#E2E8F0", "#FFFFFF", "#1D2140", "#FF47A3", "#00D4FF", "#16875A", "#C4342D"):
        assert color in css
    assert 'data-theme="dark"' in css or '[data-theme="dark"]' in css
    assert "prefers-reduced-motion" in css
    # Calmer Y2K: pixel font only on the app name and no thick 2px borders.
    assert css.count("Press Start 2P") == 1
    assert "border: 2px" not in css
    assert "win-controls" not in css
