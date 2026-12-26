"""Static UI smoke tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_index_and_assets():
    client = TestClient(app)
    index = client.get("/")
    assert index.status_code == 200
    assert "Study Copilot" in index.text
    assert "STUDY COPILOT" in index.text
    assert "Evidence-gated exam prep" in index.text
    assert 'rel="icon"' in index.text
    assert "Test the fact-checker" in index.text
    assert "Evidence Gate probe" in index.text
    assert "SYSTEM_SCAN.EXE" not in index.text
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
    assert index.text.count('id="guide-download"') == 1
    assert 'id="source-guide-link"' not in index.text
    assert 'id="upload-feedback"' in index.text
    assert 'id="course-feedback"' in index.text
    assert 'id="empty-state"' in index.text
    assert 'id="empty-upload-btn"' in index.text
    assert 'id="empty-demo-btn"' in index.text
    assert "Upload your PDF" in index.text
    assert "Try the demo course" in index.text
    assert 'id="probe-switch-demo"' not in index.text
    assert 'id="needs-upload-btn"' in index.text
    assert 'id="needs-demo-btn"' in index.text
    # Molten orange is reserved for the single main action on the first-visit screen.
    assert index.text.count("primary-btn") == 1
    # How this was checked is the first card in the right column.
    tools = index.text.split('class="pane-body tools-scroll"', 1)[1]
    assert tools.index("How this was checked") < tools.index("Study guide PDF")
    assert tools.index("How this was checked") < tools.index("Evidence Gate probe")
    # Truthfulness copy: no over-claimed summary badge, retake reset claim, or
    # outdated 20-40s promise; cached trace and reload restore are labelled.
    assert "Checked against your sources" not in js
    assert "resets this quiz's saved score" not in js
    assert "20–40 seconds" not in index.text
    assert "Cited quotes checked verbatim" in js
    assert "earlier saved attempts are not deleted" in js
    assert "Fewer questions than requested" in js
    assert "Cached demo answer reused" in js
    assert "Restored this course's latest verified quiz after reload" in js
    assert "free-tier model calls can take a minute or more" in index.text
    assert "submission_id" in js
    assert "apply to a new problem" not in js
    assert "primary-btn" in js and "secondary-btn" in js
    css = client.get("/static/app.css").text
    # EMBER / INFERNO replacement colors (old Y2K palette removed).
    assert "#E2E8F0" not in css
    assert "#FFFFFF" not in css
    assert "#1D2140" not in css
    assert "#FF47A3" not in css
    assert "#00D4FF" not in css
    assert "#16875A" not in css
    assert "#C4342D" not in css
    # New EMBER / INFERNO palette is present.
    assert "#ff6b35" in css  # molten orange
    assert "#ff5252" in css  # hot coral / accent
    assert "#e63946" in css  # restrained red
    assert "#48bb78" in css  # verified warm green
    assert "#fbbf24" in css  # pending amber
    assert "#7a7a7a" in css  # muted warm-grey
    assert "#f0f0f0" in css  # warm off-white ink
    assert "#4a5568" in css  # agent charcoal
    assert "#e53e3e" in css  # agent restrained red
    assert "#f6ad55" in css  # agent bright amber
    # Dark mode selector preserved.
    assert '#data-theme="dark"' in css or '[data-theme="dark"]' in css
    assert "prefers-reduced-motion" in css
    # Calmer EMBER: pixel font only on the app name and no thick 2px borders.
    assert css.count("Press Start 2P") == 1
    assert "border: 2px" not in css
    assert "win-controls" not in css
