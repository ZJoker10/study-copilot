"""Capture real ForgeHacks EMBER/INFERNO screenshots from a running local app.

Requires playwright (Python) and the deterministic demo server:
    env -u PYTHONPATH .venv/bin/python scripts/dev_demo_server.py &
    /usr/bin/python3 scripts/capture_forgehacks_screenshots.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent.parent / "docs" / "evidence" / "forgehacks"
BASE = "http://127.0.0.1:8123"
OUT.mkdir(parents=True, exist_ok=True)


def shot(page, name: str) -> None:
    path = OUT / name
    page.screenshot(path=str(path), full_page=False)
    print(f"captured {path.name}", flush=True)


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

        # 1. Landing / empty workspace
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(600)
        shot(page, "landing-screenshot.png")

        # 2. Load demo course
        page.click("#empty-demo-btn")
        page.wait_for_selector("#course-summary:not(.hidden)", timeout=15000)
        page.wait_for_timeout(500)
        shot(page, "workspace-screenshot.png")

        # 3. Ask a grounded question and open citation preview
        page.fill("#question-input", "What is the time complexity of merge sort?")
        page.click("#ask-btn")
        page.wait_for_selector("#ask-result .cite", timeout=25000)
        page.wait_for_timeout(500)
        first_cite = page.locator("#ask-result .cite").first
        first_cite.hover()
        page.wait_for_timeout(300)
        shot(page, "answer-citation.png")
        first_cite.click()
        page.wait_for_selector("#source-modal[open] .quote-highlight", timeout=10000)
        page.wait_for_timeout(300)
        shot(page, "citation-highlight-modal.png")
        page.click("#close-modal")
        page.wait_for_timeout(200)

        # 4. Fact-checker rejection probe
        page.click("#chat-probe-shortcut")
        page.wait_for_selector("#probe-result .stamp.rejected", timeout=30000)
        page.wait_for_timeout(400)
        page.locator("#probe-result").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        shot(page, "evidence-gate-rejection.png")

        # 5. Generate quiz, answer Q1 correctly (verified grade), Q2 wrong (rejected)
        page.fill("#quiz-count", "2")
        page.click("#quiz-btn")
        page.wait_for_selector("#quiz-area .quiz-answer", timeout=30000)
        page.wait_for_timeout(300)
        page.fill(
            "#quiz-answer-0",
            "Merge sort runs in Theta(n log n) time in the best, average, and worst cases, "
            "because its recurrence T(n) = 2T(n/2) + Theta(n) is solved by the Master Theorem.",
        )
        page.click("#quiz-area .quiz-submit")
        page.wait_for_selector("#quiz-area .quiz-result", timeout=30000)
        page.wait_for_timeout(500)
        page.locator("#quiz-area .quiz-result").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        shot(page, "quiz-grade-verified.png")

        page.click("#quiz-area .next-btn")
        page.wait_for_selector("#quiz-answer-1", timeout=10000)
        page.fill(
            "#quiz-answer-1",
            "Dijkstra's algorithm works with any edge weights, including negative ones.",
        )
        page.click("#quiz-area .quiz-submit")
        page.wait_for_selector("#quiz-area .quiz-result", timeout=30000)
        page.wait_for_timeout(500)
        page.locator("#quiz-area .quiz-result").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        shot(page, "quiz-grade-rejected.png")

        page.click("#quiz-area .next-btn")
        page.wait_for_selector("#quiz-area .quiz-summary", timeout=10000)
        page.wait_for_timeout(400)
        page.locator("#quiz-area .quiz-summary").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        shot(page, "quiz-summary.png")

        # 6. Show verification trace timeline from the top of the tools panel
        if page.get_attribute("#trace-toggle", "aria-expanded") != "true":
            page.click("#trace-toggle")
        page.wait_for_timeout(400)
        page.locator(".tools-panel").evaluate("el => { el.scrollTop = 0; }")
        page.wait_for_timeout(300)
        shot(page, "verification-trace.png")

        # 7. Adaptive study plan (updated after the verified grade)
        page.locator('section[aria-label="Study plan"]').evaluate(
            "el => el.scrollIntoView({block: 'start'})"
        )
        page.wait_for_timeout(400)
        shot(page, "study-plan.png")

        # 8. Mobile viewport responsive check
        mobile = browser.new_context(viewport={"width": 390, "height": 844})
        mpage = mobile.new_page()
        mpage.goto(BASE, wait_until="networkidle")
        mpage.wait_for_timeout(600)
        shot(mpage, "mobile-landing.png")
        mobile.close()

        browser.close()
        print(f"console/page errors: {errors}", flush=True)
        return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
