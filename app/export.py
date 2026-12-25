"""Deterministic study-guide PDF export built from verified course data."""

import html
import re
from datetime import date
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

INK = colors.HexColor("#1D2140")
MUTED = colors.HexColor("#4B5275")
SOFT = colors.HexColor("#F5F7FB")
LINE = colors.HexColor("#C9D2E3")

_STOPWORDS = {
    "and", "the", "for", "with", "from", "into", "that", "this", "these", "those",
    "your", "their", "what", "when", "where", "which", "how", "why", "are", "is",
    "was", "were", "have", "has", "can", "could", "should", "would", "will", "about",
    "using", "used", "each", "they", "them", "then", "than", "also", "more", "most",
}


def _safe(text: Any) -> str:
    """Return Latin-1-safe plain text for built-in PDF fonts."""
    raw = str(text or "")
    replacements = {
        "\u2014": "--", "\u2013": "-", "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u2022": "-",
    }
    for src, dst in replacements.items():
        raw = raw.replace(src, dst)
    return raw.encode("latin-1", "replace").decode("latin-1")


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(html.escape(_safe(text)), style)


def _topic_terms(topic: str) -> list[str]:
    words = re.findall(r"[a-z0-9][a-z0-9'-]*", str(topic).casefold())
    return [w for w in words if len(w) >= 3 and w not in _STOPWORDS][:8]


def _sentences(page_text: str) -> list[str]:
    text = str(page_text or "")
    pieces = re.split(r"(?<=[.!?])\s+|\n+", text)
    out: list[str] = []
    for piece in pieces:
        sentence = " ".join(piece.split()).strip()
        if not (35 <= len(sentence) <= 300):
            continue
        if sentence.lower().startswith(("figure ", "table ", "lecture ", "chapter ")):
            continue
        if not sentence.endswith((".", "!", "?")):
            if len(sentence) < 60:
                continue
            sentence += "."
        out.append(sentence)
    return out


def _key_points(
    pages: list[dict[str, Any]], topics: list[str], max_points: int = 10
) -> list[dict[str, Any]]:
    """Pick verbatim source sentences matched to topics; no LLM call."""
    candidates: list[tuple[int, float, dict[str, Any]]] = []
    for order, page in enumerate(pages):
        for sentence in _sentences(page["text"]):
            candidates.append(
                (order, float(len(sentence)), {"sentence": sentence, "page": page})
            )
    if not candidates:
        return []

    used: set[str] = set()
    points: list[dict[str, Any]] = []

    def add_from_topic(topic: str, wanted: int) -> None:
        terms = _topic_terms(topic)
        scored = []
        for order, _length, item in candidates:
            key = item["sentence"].casefold()
            if key in used:
                continue
            sentence_key = item["sentence"].casefold()
            overlap = sum(1 for term in terms if term in sentence_key)
            if terms and overlap == 0:
                continue
            score = overlap * 4.0 - order * 0.05 + min(len(item["sentence"]), 220) / 500.0
            scored.append((score, order, item))
        scored.sort(key=lambda row: (-row[0], row[1]))
        added = 0
        for _score, _order, item in scored:
            key = item["sentence"].casefold()
            if key in used:
                continue
            used.add(key)
            points.append(
                {
                    "topic": topic,
                    "sentence": item["sentence"],
                    "label": item["page"]["label"],
                    "page": item["page"]["page"],
                }
            )
            added += 1
            if added >= wanted or len(points) >= max_points:
                break

    topic_list = [t for t in topics if t] or ["Course material"]
    for topic in topic_list:
        if len(points) >= max_points:
            break
        add_from_topic(topic, 2)

    # Fill any remaining slots with the earliest substantive sentences.
    if len(points) < min(3, max_points):
        for _order, _length, item in sorted(candidates, key=lambda c: (c[0], -c[1])):
            key = item["sentence"].casefold()
            if key in used:
                continue
            used.add(key)
            points.append(
                {
                    "topic": topic_list[len(points) % len(topic_list)],
                    "sentence": item["sentence"],
                    "label": item["page"]["label"],
                    "page": item["page"]["page"],
                }
            )
            if len(points) >= min(3, max_points):
                break
    return points


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "GuideTitle", parent=base["Title"], fontName="Helvetica-Bold",
            fontSize=22, leading=26, textColor=INK, alignment=0, spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "GuideSubtitle", parent=base["Normal"], fontName="Helvetica",
            fontSize=10, leading=14, textColor=MUTED, spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "GuideH2", parent=base["Heading2"], fontName="Helvetica-Bold",
            fontSize=13.5, leading=17, textColor=INK, spaceBefore=12, spaceAfter=6,
        ),
        "h3": ParagraphStyle(
            "GuideH3", parent=base["Heading3"], fontName="Helvetica-Bold",
            fontSize=10.5, leading=14, textColor=INK, spaceBefore=7, spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "GuideBody", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.8, leading=14, textColor=INK, spaceAfter=4,
        ),
        "quote": ParagraphStyle(
            "GuideQuote", parent=base["Normal"], fontName="Helvetica-Oblique",
            fontSize=9.4, leading=13.2, textColor=INK, leftIndent=10, rightIndent=6,
            backColor=SOFT, borderPadding=5, spaceBefore=2, spaceAfter=5,
        ),
        "small": ParagraphStyle(
            "GuideSmall", parent=base["Normal"], fontName="Helvetica",
            fontSize=8.2, leading=11, textColor=MUTED, spaceAfter=3,
        ),
        "cell": ParagraphStyle(
            "GuideCell", parent=base["Normal"], fontName="Helvetica",
            fontSize=8.6, leading=11.4, textColor=INK,
        ),
        "cellhead": ParagraphStyle(
            "GuideCellHead", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8.4, leading=11, textColor=INK,
        ),
        "badge": ParagraphStyle(
            "GuideBadge", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=11, textColor=colors.HexColor("#16875A"),
        ),
    }


def _footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        0.75 * inch, 0.5 * inch,
        "Study Copilot - source-grounded study guide",
    )
    canvas.drawRightString(
        letter[0] - 0.75 * inch, 0.5 * inch, f"Page {doc.page}"
    )
    canvas.setStrokeColor(LINE)
    canvas.line(
        0.75 * inch, 0.62 * inch, letter[0] - 0.75 * inch, 0.62 * inch
    )
    canvas.restoreState()


def build_study_guide_pdf(data: dict[str, Any]) -> bytes:
    """Render a course study guide PDF from the payload returned by Service."""
    styles = _styles()
    course = data["course"]
    summary = data.get("summary")
    topics = [t["name"] for t in data.get("topics", [])]
    plan = data.get("plan")
    mastery = data.get("mastery", [])
    documents = data.get("documents", [])
    pages = data.get("pages", [])
    questions = data.get("questions", [])
    label_map = {d["id"]: d["label"] for d in documents}

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.8 * inch,
        title=_safe(course.get("title", "Study guide")),
        author="Study Copilot",
    )
    story: list[Any] = []
    story.append(_p(course.get("title", "Study guide"), styles["title"]))
    exam = course.get("exam_date")
    meta = f"Generated {date.today().isoformat()}"
    if exam:
        meta += f"  |  Exam date: {exam}"
    meta += f"  |  {len(documents)} source{'s' if len(documents) != 1 else ''}"
    story.append(_p(meta, styles["subtitle"]))

    # Verified summary
    story.append(_p("Verified course summary", styles["h2"]))
    if summary and summary.get("text"):
        story.append(_p(summary["text"], styles["body"]))
        citations = summary.get("citations") or []
        if citations:
            story.append(_p(
                "Checked quotes from your sources:", styles["small"]
            ))
            for idx, citation in enumerate(citations, start=1):
                label = label_map.get(citation.get("doc_id", ""), citation.get("doc_id", "Source"))
                story.append(_p(
                    f"[{idx}] {label}, p. {citation.get('page', '?')} - "
                    f"\"{citation.get('quote', '')}\"",
                    styles["quote"],
                ))
    else:
        story.append(_p(
            "No verified overview is stored for this course yet. The key points below are "
            "quoted directly from the uploaded pages.",
            styles["body"],
        ))

    # Key points
    points = _key_points(pages, topics)
    story.append(_p("Key points from your sources", styles["h2"]))
    if points:
        for point in points:
            story.append(_p(
                f"{point['topic']}  ({point['label']}, p. {point['page']})",
                styles["h3"],
            ))
            story.append(_p(f"\"{point['sentence']}\"", styles["quote"]))
    else:
        story.append(_p(
            "Upload a text-based PDF to add source excerpts here.", styles["body"]
        ))

    # Topics and mastery
    if topics or mastery:
        story.append(_p("Topics and mastery", styles["h2"]))
        mastery_by_name = {row["name"]: row for row in mastery}
        for topic in topics:
            row = mastery_by_name.get(topic)
            if row and row.get("points_possible", 0) > 0:
                pct = round(100 * row["points_earned"] / row["points_possible"])
                line = (
                    f"{topic} - {pct}% mastery "
                    f"({row.get('attempts', 0)} attempt{'s' if row.get('attempts') != 1 else ''})"
                )
            else:
                line = f"{topic} - not quizzed yet"
            story.append(_p(line, styles["body"]))

    # Study plan
    story.append(_p("Study plan", styles["h2"]))
    if plan and plan.get("schedule"):
        story.append(_p(
            f"Plan v{plan.get('version', 1)} - {plan.get('summary', '')}", styles["body"]
        ))
        if plan.get("reason_text"):
            story.append(_p(f"Why this plan: {plan['reason_text']}", styles["small"]))
        rows = [[
            _p("Day", styles["cellhead"]),
            _p("Date", styles["cellhead"]),
            _p("Focus", styles["cellhead"]),
        ]]
        for day in plan["schedule"]:
            focus = "; ".join(
                f"{item['topic']} ({item['minutes']} min)" for item in day.get("items", [])
            )
            rows.append([
                _p(str(day.get("day", "")), styles["cell"]),
                _p(str(day.get("date", "")), styles["cell"]),
                _p(focus, styles["cell"]),
            ])
        table = Table(rows, colWidths=[0.55 * inch, 0.95 * inch, 5.25 * inch], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), SOFT),
            ("GRID", (0, 0), (-1, -1), 0.4, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(table)
    else:
        story.append(_p(
            "No study plan yet. Upload source material in Study Copilot to generate one.",
            styles["body"],
        ))

    # Sources
    story.append(_p("Sources in this course", styles["h2"]))
    if documents:
        for item in documents:
            story.append(_p(
                f"{item['label']} - {item.get('page_count', '?')} pages"
                + (" (demo lecture)" if item.get("is_demo") else ""),
                styles["body"],
            ))
    else:
        story.append(_p("No sources uploaded yet.", styles["body"]))

    # Practice questions
    if questions:
        story.append(PageBreak())
        story.append(_p("Practice questions", styles["h2"]))
        story.append(_p(
            "Try each question from memory before checking the answer key below.",
            styles["small"],
        ))
        for idx, q in enumerate(questions, start=1):
            max_points = sum(int(r.get("points", 0)) for r in q.get("rubric", []))
            points_label = f" ({max_points} pts)" if max_points else ""
            story.append(_p(
                f"Q{idx}. [{q.get('topic', 'Topic')}]{points_label} {q.get('prompt', '')}",
                styles["body"],
            ))
        story.append(Spacer(1, 8))
        story.append(_p("Answer key", styles["h2"]))
        for idx, q in enumerate(questions, start=1):
            answer = q.get("expected_answer") or q.get("prompt", "")
            story.append(_p(f"Q{idx}. {answer}", styles["body"]))
            citations = q.get("citations") or []
            if citations:
                first = citations[0]
                label = label_map.get(first.get("doc_id", ""), first.get("doc_id", "Source"))
                story.append(_p(
                    f"Source: {label}, p. {first.get('page', '?')}",
                    styles["small"],
                ))

    story.append(Spacer(1, 10))
    story.append(_p(
        "Every quote in this guide comes from a page in the course sources. "
        "Check the cited page in Study Copilot before relying on it.",
        styles["small"],
    ))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
