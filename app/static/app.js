"use strict";

const $ = (id) => document.getElementById(id);
const AGENT_ICONS = {
  Orchestrator: "icon-orchestrator",
  Retrieval: "icon-retrieval",
  Quiz: "icon-quiz",
  Verifier: "icon-verifier",
  Planner: "icon-planner",
  File: "icon-file",
  Warn: "icon-warn",
  Scan: "icon-scan",
};
const AGENT_COLORS = {
  Orchestrator: "var(--agent-orchestrator)",
  Retrieval: "var(--agent-retrieval)",
  Quiz: "var(--agent-quiz)",
  Verifier: "var(--agent-verifier)",
  Planner: "var(--agent-planner)",
};
let pollTimer = null;
let docLabels = {};
let quizState = null;
let previewTimer = null;

function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
function el(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
function icon(name, cls) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", cls || "agent-icon");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("shape-rendering", "crispEdges");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#${AGENT_ICONS[name] || "icon-orchestrator"}`);
  svg.appendChild(use);
  return svg;
}
function notice(msg) {
  const box = $("notice");
  box.textContent = msg;
  box.classList.remove("hidden");
}
async function api(path, options = {}) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({ error: { message: "Invalid response" } }));
  if (!res.ok) {
    notice((data.error && data.error.message) || `Request failed (${res.status})`);
    throw new Error((data.error && data.error.message) || res.statusText);
  }
  return data;
}
function setMobileView(view) {
  const desk = document.querySelector(".desk");
  if (desk) desk.setAttribute("data-view", view);
  document.querySelectorAll(".mobile-tabs button").forEach((b) => {
    b.setAttribute("aria-selected", b.dataset.view === view ? "true" : "false");
  });
}
function setDocLabels(docs) {
  docLabels = {};
  for (const d of docs) {
    const m = /Lecture\s+(\d+)/i.exec(d.title || "");
    docLabels[d.id] = d.is_demo && m ? `Lecture ${m[1]}` : (d.filename || d.title);
  }
}
function citationText(c) {
  return `${docLabels[c.doc_id] || c.doc_id}, p. ${c.page}`;
}
function hidePreview() {
  if (previewTimer) { clearTimeout(previewTimer); previewTimer = null; }
  const prev = $("cite-preview");
  prev.classList.add("hidden");
  prev.textContent = "";
}
function showPreview(btn, c) {
  const prev = $("cite-preview");
  clear(prev);
  prev.appendChild(el("strong", citationText(c)));
  prev.appendChild(el("span", `“${c.quote}”`, "cite-preview-quote"));
  prev.classList.remove("hidden");
  const r = btn.getBoundingClientRect();
  const box = prev.getBoundingClientRect();
  let top = r.top - box.height - 8;
  if (top < 8) top = Math.min(window.innerHeight - box.height - 8, r.bottom + 8);
  const left = Math.max(8, Math.min(window.innerWidth - box.width - 8, r.left));
  prev.style.top = `${top}px`;
  prev.style.left = `${left}px`;
}
function normalizeForMatch(text) {
  let out = "";
  const map = [];
  let prevSpace = false;
  for (let i = 0; i < text.length; i++) {
    const raw = text[i].normalize("NFKC")
      .replace(/[\u2018\u2019\u201B]/g, "'")
      .replace(/[\u201C\u201D]/g, '"')
      .replace(/[\u2013\u2014]/g, "--")
      .toLowerCase();
    for (const ch of raw) {
      if (/\s/.test(ch)) {
        if (prevSpace) continue;
        prevSpace = true;
        out += " ";
        map.push(i);
      } else {
        prevSpace = false;
        out += ch;
        map.push(i);
      }
    }
  }
  return { out, map };
}
function renderPageWithHighlight(box, pageText, quote) {
  clear(box);
  if (quote) {
    const callout = el("div", undefined, "highlight-passage");
    callout.appendChild(el("span", "Checked quote: ", "highlight-label"));
    callout.appendChild(document.createTextNode(quote));
    box.appendChild(callout);
  }
  const body = el("div", undefined, "page-text");
  let marked = false;
  if (quote) {
    const hay = normalizeForMatch(pageText);
    const needle = normalizeForMatch(quote).out;
    const at = needle ? hay.out.indexOf(needle) : -1;
    if (at >= 0) {
      const start = hay.map[at];
      const end = hay.map[at + needle.length - 1] + 1;
      if (start > 0) body.appendChild(document.createTextNode(pageText.slice(0, start)));
      const mark = el("mark", pageText.slice(start, end), "quote-highlight");
      body.appendChild(mark);
      if (end < pageText.length) body.appendChild(document.createTextNode(pageText.slice(end)));
      marked = true;
    }
  }
  if (!marked) body.appendChild(document.createTextNode(pageText));
  box.appendChild(body);
  const mark = body.querySelector("mark.quote-highlight");
  if (mark && mark.scrollIntoView) mark.scrollIntoView({ block: "center" });
}
async function openSourcePage(docId, page, quote) {
  const modal = $("source-modal");
  const label = quote ? `${docLabels[docId] || docId}, p. ${page}` : `Page ${page}`;
  $("source-title").textContent = quote ? label : `${docLabels[docId] || docId}, p. ${page}`;
  $("source-subtitle").textContent = quote
    ? "Verbatim quote highlighted in the source page."
    : "Source page from your course notes.";
  const body = $("source-body");
  clear(body);
  body.appendChild(el("p", "Loading source page…", "muted"));
  if (!modal.open) modal.showModal();
  try {
    const res = await api(`/api/sources/${encodeURIComponent(docId)}/pages/${Number(page)}`);
    $("source-title").textContent = `${res.label}, p. ${res.page} of ${res.page_count}`;
    renderPageWithHighlight(body, res.text, quote || "");
  } catch (_) {
    clear(body);
    if (quote) {
      const fallback = el("div", undefined, "highlight-passage");
      fallback.appendChild(document.createTextNode(quote));
      body.appendChild(fallback);
    } else {
      body.appendChild(el("p", "Could not load this page.", "muted"));
    }
  }
}
function citationButton(c, number) {
  const prefix = number ? `[${number}] ` : "";
  const b = el("button", `${prefix}${citationText(c)}`, "cite");
  b.type = "button";
  b.setAttribute("aria-label", `${prefix}${citationText(c)}: preview quote`);
  let hovered = false;
  b.addEventListener("mouseenter", () => { hovered = true; showPreview(b, c); });
  b.addEventListener("mouseleave", () => { hovered = false; hidePreview(); });
  b.addEventListener("focus", () => showPreview(b, c));
  b.addEventListener("blur", () => { if (!hovered) hidePreview(); });
  b.addEventListener("pointerdown", (ev) => {
    if (ev.pointerType !== "mouse") showPreview(b, c);
    else showPreview(b, c);
  });
  b.addEventListener("click", () => {
    hidePreview();
    document.querySelectorAll(".cite.selected").forEach((n) => n.classList.remove("selected"));
    b.classList.add("selected");
    openSourcePage(c.doc_id, c.page, c.quote);
  });
  return b;
}
function citationRow(citations) {
  const row = el("div", undefined, "cite-row");
  (citations || []).forEach((c, i) => row.appendChild(citationButton(c, i + 1)));
  return row;
}
function countdownText(examDate) {
  if (!examDate) return "Exam date not set";
  const today = new Date();
  const target = new Date(`${examDate.slice(0, 10)}T00:00:00`);
  const days = Math.round((target - new Date(today.getFullYear(), today.getMonth(), today.getDate())) / 86400000);
  if (days > 1) return `Exam in ${days} days`;
  if (days === 1) return "Exam tomorrow";
  if (days === 0) return "Exam today";
  return `Exam was ${Math.abs(days)} days ago`;
}
function renderCourses(state) {
  const select = $("course-select");
  clear(select);
  for (const course of state.courses || []) {
    const count = `${course.document_count} PDF${course.document_count === 1 ? "" : "s"}`;
    const label = course.is_demo ? `Demo course · ${count}` : `${course.title} · ${count}`;
    const option = el("option", label);
    option.value = String(course.id);
    select.appendChild(option);
  }
  select.value = String(state.active_course_id || (state.course && state.course.id) || "");
}
function renderSummary(summary) {
  const box = $("course-summary");
  clear(box);
  if (!summary || !summary.text) {
    box.classList.add("hidden");
    return;
  }
  box.classList.remove("hidden");
  const head = el("div", undefined, "summary-head");
  head.appendChild(el("strong", "Course summary"));
  head.appendChild(el("span", "Checked against your sources", "summary-badge"));
  box.appendChild(head);
  box.appendChild(el("p", summary.text));
  box.appendChild(citationRow(summary.citations || []));
}
function renderExamples(examples) {
  const box = $("example-questions");
  clear(box);
  const items = Array.isArray(examples) ? examples.slice(0, 3) : [];
  box.classList.toggle("hidden", !items.length);
  for (const q of items) {
    const b = el("button", q, "example-chip");
    b.type = "button";
    b.addEventListener("click", () => {
      const input = $("question-input");
      input.value = q;
      input.focus();
    });
    box.appendChild(b);
  }
}
function setTraceExpanded(expanded) {
  $("trace-panel").classList.toggle("hidden", !expanded);
  const btn = $("trace-toggle");
  btn.setAttribute("aria-expanded", expanded ? "true" : "false");
  btn.textContent = expanded ? "Hide full timeline" : "Show full timeline";
}
function clearTrace() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
  const status = $("trace-status");
  status.textContent = "Waiting for a run…";
  status.classList.remove("is-running", "is-done", "is-failed");
  clear($("trace-list"));
  setTraceExpanded(false);
}
function renderState(state) {
  setDocLabels(state.documents || []);
  renderCourses(state);
  renderSummary(state.summary);
  renderExamples(state.examples || []);
  $("course-title").textContent = state.course.title;
  $("exam-date").textContent = state.course.exam_date ? `Exam: ${state.course.exam_date}` : "No exam date set";
  $("countdown").textContent = countdownText(state.course.exam_date);
  const needsUpload = Boolean(state.needs_upload);
  $("needs-upload").classList.toggle("hidden", !needsUpload);
  $("ask-btn").disabled = needsUpload;
  $("quiz-btn").disabled = needsUpload;
  const probeAvailable = Boolean(state.probe);
  $("probe-btn").disabled = !probeAvailable;
  $("chat-probe-shortcut").disabled = !probeAvailable;
  $("probe-hint").textContent = probeAvailable ? "" : "Switch to the demo course to run the fact-checker probe.";
  $("chat-probe-shortcut").title = probeAvailable ? "" : "Switch to the demo course to run the fact-checker probe.";

  const list = $("document-list");
  clear(list);
  if (!state.documents || !state.documents.length) {
    list.appendChild(el("p", "No sources yet — upload a PDF to begin.", "empty-state"));
  }
  for (const d of state.documents || []) {
    const card = el("div", undefined, "doc-card");
    const m = /Lecture\s+(\d+)/i.exec(d.title || "");
    card.classList.add(m && d.is_demo ? `tab-${(Number(m[1]) - 1) % 4}` : "tab-upload");
    card.appendChild(icon("File", "doc-icon"));
    const docText = el("div", undefined, "doc-text");
    docText.appendChild(el("div", d.title, "doc-name"));
    docText.appendChild(el("div", `${d.page_count} pages${d.is_demo ? " · demo" : ""}`, "doc-meta"));
    card.appendChild(docText);
    list.appendChild(card);
  }
  renderPlan(state.plan, state.mastery);
}
function renderPlan(plan, mastery) {
  const why = $("plan-why");
  const bars = $("mastery-bars");
  const timeline = $("plan-timeline");
  clear(why);
  clear(bars);
  clear(timeline);
  if (!plan) {
    why.appendChild(el("p", "No plan yet. Upload a PDF to build your study plan.", "empty-state"));
    return;
  }
  why.appendChild(el("h3", `Plan v${plan.version} — ${plan.summary}`));
  why.appendChild(el("p", plan.reason_text || "Initial plan generated from your course topics.", "plan-reason"));
  if (plan.changes && plan.changes.length) {
    const ul = el("ul", undefined, "plan-changes");
    for (const c of plan.changes) {
      let line;
      if (c.topic) {
        line = `${c.topic}: ${c.delta_minutes > 0 ? "+" : ""}${c.delta_minutes} min`;
      } else if (c.type === "created") {
        line = `Plan created: ${c.detail || plan.summary}`;
      } else if (c.type === "exam_date_changed") {
        line = `Exam date set to ${c.exam_date || "none"}`;
      } else {
        line = c.detail || c.type || "Updated";
      }
      ul.appendChild(el("li", line));
    }
    const heading = plan.trigger === "upload"
      ? "What changed after upload:"
      : plan.trigger === "quiz_graded"
        ? "What moved after the quiz:"
        : "What changed in this version:";
    why.appendChild(el("strong", heading));
    why.appendChild(ul);
  } else {
    why.appendChild(el("p", "No minute changes since the previous version.", "muted"));
  }

  if (!mastery || !mastery.length) {
    bars.appendChild(el("p", "Topic mastery bars appear after you answer a quiz question.", "empty-state"));
  } else {
    for (const row of mastery) {
      const pct = row.points_possible > 0 ? Math.round(100 * row.points_earned / row.points_possible) : 0;
      const line = el("div", undefined, "mastery-row");
      line.appendChild(el("span", row.name));
      const track = el("div", undefined, "mastery-track");
      const fill = el("div", undefined, "mastery-fill");
      fill.style.width = `${pct}%`;
      track.appendChild(fill);
      line.appendChild(track);
      line.appendChild(el("span", `${pct}%`));
      bars.appendChild(line);
    }
  }

  for (const day of plan.schedule || []) {
    const d = el("div", undefined, "timeline-day");
    d.appendChild(el("div", `Day ${day.day} · ${day.date}`, "day-head"));
    const ul = el("ul");
    for (const item of day.items) ul.appendChild(el("li", `${item.topic}: ${item.minutes} min`));
    d.appendChild(ul);
    timeline.appendChild(d);
  }
}
function renderTrace(run) {
  const status = $("trace-status");
  const events = run.events || [];
  const rejected = events.filter((e) => e.status === "rejected").length;
  status.classList.remove("is-running", "is-done", "is-failed");
  if (run.status === "running") {
    const last = events[events.length - 1];
    status.classList.add("is-running");
    status.textContent = last
      ? `Checking… ${last.from_agent ? `${last.from_agent} → ` : ""}${last.agent} · ${last.action}`
      : "Checking… starting the agent run";
  } else if (run.status === "done" || run.status === "succeeded") {
    status.classList.add("is-done");
    status.textContent = `Checked · ${events.length} step${events.length === 1 ? "" : "s"}` +
      (rejected ? ` · ${rejected} rejected and repaired` : " · all checks passed");
  } else {
    status.classList.add("is-failed");
    status.textContent = `Run ${run.status}`;
  }
  const list = $("trace-list");
  clear(list);
  for (const e of events) {
    const li = el("li", undefined, "trace-item");
    li.style.setProperty("--agent-color", AGENT_COLORS[e.agent] || "var(--cyan)");
    const agentSlug = String(e.agent || "").toLowerCase();
    if (["orchestrator", "retrieval", "quiz", "verifier", "planner"].includes(agentSlug)) {
      li.classList.add(`agent-${agentSlug}`);
    }
    const wasRejected = e.status === "rejected";
    const repair = typeof e.action === "string" && e.action.includes("repair");
    const verified = !wasRejected && e.agent === "Verifier" && (e.status === "ok" || e.status === "supported");
    if (wasRejected) li.classList.add("is-rejected");
    if (repair) li.classList.add("is-repair");
    if (verified) li.classList.add("is-verified");
    const win = el("div", undefined, "trace-window");
    const head = el("div", undefined, "trace-win-title");
    head.appendChild(icon(e.agent));
    head.appendChild(el("span", `${e.from_agent ? e.from_agent + " → " : ""}${e.agent}`));
    head.appendChild(el("span", e.action, "trace-route"));
    const body = el("div", undefined, "trace-win-body");
    if (wasRejected) {
      const warn = el("div", undefined, "warning-banner");
      warn.appendChild(icon("Warn"));
      warn.appendChild(el("span", "VERIFIER REJECTED"));
      body.appendChild(warn);
    }
    if (verified) {
      const ok = el("div", undefined, "verified-banner");
      ok.appendChild(icon("Verifier"));
      ok.appendChild(el("span", "VERIFIED"));
      body.appendChild(ok);
    }
    const meta = el("div", undefined, "trace-meta");
    meta.appendChild(el("span", e.status, `status-pill status-${e.status}`));
    if (repair) meta.appendChild(el("span", "REPAIR", "repair-badge"));
    if (e.latency_ms !== null && e.latency_ms !== undefined) meta.appendChild(el("span", `${Math.round(e.latency_ms)} ms`, "muted"));
    body.appendChild(meta);
    if (e.summary) body.appendChild(el("div", e.summary, "trace-summary"));
    if (e.details) {
      const d = el("details");
      d.appendChild(el("summary", "Technical details"));
      d.appendChild(el("pre", JSON.stringify(e.details, null, 2)));
      body.appendChild(d);
    }
    win.appendChild(head);
    win.appendChild(body);
    li.appendChild(win);
    list.appendChild(li);
  }
}
function startPolling(runId) {
  if (pollTimer) clearInterval(pollTimer);
  const tick = async () => {
    try {
      const run = await api(`/api/runs/${runId}`);
      renderTrace(run);
      if (run.status !== "running") { clearInterval(pollTimer); pollTimer = null; }
    } catch (_) { clearInterval(pollTimer); pollTimer = null; }
  };
  tick();
  pollTimer = setInterval(tick, 450);
}
function track(runId) { if (runId) startPolling(runId); }
async function loadLatestRun() {
  try {
    const data = await api("/api/runs/latest");
    if (data.run) renderTrace(data.run);
  } catch (_) {}
}
function stamp(kind, text) {
  const s = el("span", undefined, `stamp ${kind} land`);
  s.appendChild(icon(kind === "verified" ? "Verifier" : "Warn"));
  s.appendChild(el("span", text));
  return s;
}
function loadingBar(label) {
  const box = el("div", undefined, "retro-loading mini-loading");
  box.setAttribute("role", "status");
  box.appendChild(el("span", label, "loading-label"));
  const track = el("div", undefined, "loading-track");
  track.appendChild(el("div", undefined, "loading-fill"));
  box.appendChild(track);
  return box;
}
function pageToReadButton(page) {
  const label = `${docLabels[page.doc_id] || page.doc_id}, p. ${page.page}`;
  const b = el("button", `Read ${label}`, "page-link");
  b.type = "button";
  b.addEventListener("click", () => openSourcePage(page.doc_id, page.page, null));
  return b;
}
function showAnswer(res, question) {
  const box = $("ask-result");
  clear(box);
  if (question) box.appendChild(el("div", question, "chat-msg chat-question"));
  const card = el("div", undefined, "card answer-card chat-msg chat-answer");
  if (res.withheld || !res.answerable) {
    card.classList.add("answer-withheld");
    card.appendChild(stamp("rejected", "NOT VERIFIED"));
    card.appendChild(el("h3", "I couldn't confirm this from your notes"));
    card.appendChild(el("p", "I did not show an unverified answer. Check the pages below or rephrase your question so it matches wording in your PDF."));
    if (res.reason === "no_matching_notes") {
      card.appendChild(el("p", "No passage in your notes matched this question closely enough.", "muted"));
    }
    const pages = res.pages_to_read || [];
    if (pages.length) {
      card.appendChild(el("h4", "Pages to read"));
      const list = el("div", undefined, "page-links");
      for (const p of pages) list.appendChild(pageToReadButton(p));
      card.appendChild(list);
    }
    card.appendChild(el("h4", "How to rephrase"));
    const tips = el("ul", undefined, "rephrase-tips");
    tips.appendChild(el("li", "Use a key term that appears in your notes."));
    tips.appendChild(el("li", "Ask about one specific lecture, definition, or formula."));
    tips.appendChild(el("li", "Shorten the question and remove extra context."));
    card.appendChild(tips);
    if (res.issues && res.issues.length) {
      card.appendChild(el("p", `Fact-checker notes: ${res.issues.join("; ")}`, "muted"));
    }
  } else {
    card.appendChild(stamp("verified", "VERIFIED"));
    card.appendChild(el("p", res.answer || "I cannot find the answer in the provided sources."));
    if (res.citations && res.citations.length) {
      card.appendChild(el("h4", "Citations"));
      card.appendChild(citationRow(res.citations));
    } else {
      card.appendChild(el("p", "No citations.", "muted"));
    }
  }
  box.appendChild(card);
  const scroll = $("chat-scroll");
  if (scroll) card.scrollIntoView({ block: "nearest", behavior: "smooth" });
}
function setProgress(index, total) {
  $("quiz-progress").classList.remove("hidden");
  $("quiz-progress-label").textContent = `Question ${index + 1} of ${total}`;
  $("quiz-progress-fill").style.width = `${Math.round(100 * (index + 1) / total)}%`;
}
function renderQuizCard() {
  const area = $("quiz-area");
  clear(area);
  if (!quizState || !quizState.questions.length) {
    $("quiz-progress").classList.add("hidden");
    area.appendChild(el("p", "Generate a quiz to start.", "empty-state"));
    return;
  }
  const { questions, index } = quizState;
  if (index >= questions.length) {
    $("quiz-progress").classList.add("hidden");
    const done = el("div", undefined, "card quiz-window");
    const doneTitle = el("div", undefined, "quiz-title");
    doneTitle.appendChild(icon("Quiz"));
    doneTitle.appendChild(el("span", "Quiz complete"));
    done.appendChild(doneTitle);
    done.appendChild(el("p", "Quiz complete. Check the study plan to see how the minute allocations moved."));
    area.appendChild(done);
    return;
  }
  setProgress(index, questions.length);
  const q = questions[index];
  const card = el("div", undefined, "card quiz-window");
  const title = el("div", undefined, "quiz-title");
  title.appendChild(icon("Quiz"));
  title.appendChild(el("span", `Question ${index + 1} of ${questions.length}`));
  card.appendChild(title);
  card.appendChild(el("h3", q.topic || "Question"));
  card.appendChild(el("p", q.prompt, "quiz-prompt"));
  if (q.citations && q.citations.length) {
    card.appendChild(el("span", "Source for this question", "field-label"));
    card.appendChild(citationRow(q.citations));
  }
  const form = el("form", undefined, "quiz-answer-form");
  const label = el("label", "Your answer", "field-label");
  label.htmlFor = `quiz-answer-${index}`;
  const input = el("textarea", undefined, "quiz-answer");
  input.id = `quiz-answer-${index}`;
  input.rows = 7;
  input.placeholder = "Write your answer using ideas from the notes…";
  input.required = true;
  const btn = el("button", "Check my answer", "primary-btn quiz-submit");
  btn.type = "submit";
  const loading = loadingBar("Checking your answer against the rubric…");
  loading.classList.add("hidden");
  form.appendChild(label);
  form.appendChild(input);
  form.appendChild(loading);
  form.appendChild(btn);
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    btn.disabled = true;
    input.disabled = true;
    btn.textContent = "Checking…";
    loading.classList.remove("hidden");
    let saved = false;
    try {
      const res = await api("/api/grade", {
        method: "POST",
        body: JSON.stringify({ question_id: q.id, answer: input.value.trim() }),
      });
      track(res.run_id);
      const out = el("div", undefined, "card quiz-result");
      if (res.saved) {
        saved = true;
        const score = el("div", undefined, "score-hero");
        score.appendChild(el("span", "Score", "score-label"));
        score.appendChild(el("strong", `${res.awarded_points} / ${res.max_points}`, "score-value"));
        out.appendChild(score);
        out.appendChild(stamp("verified", "GRADE VERIFIED"));
        out.appendChild(el("p", "This checks the grading, not whether your answer was right.", "grade-scope-note"));
        out.appendChild(el("p", res.feedback, "grade-line"));
        const missing = res.missing_points || [];
        out.appendChild(el("h4", "What was missing"));
        if (missing.length) {
          const ul = el("ul", undefined, "missing-list");
          for (const m of missing) ul.appendChild(el("li", m));
          out.appendChild(ul);
        } else {
          out.appendChild(el("p", "Nothing key was missing — the answer covered the rubric.", "muted"));
        }
        out.appendChild(el("h4", "Where to read"));
        if (res.citations && res.citations.length) {
          out.appendChild(citationRow(res.citations));
        } else {
          out.appendChild(el("p", "No source citation for this grade.", "muted"));
        }
        out.appendChild(el("p", `Plan v${res.plan_version} updated: ${res.reason_text}`, "muted"));
      } else {
        out.appendChild(stamp("rejected", "GRADE NOT VERIFIED"));
        out.appendChild(el("p", "The fact-checker could not confirm this grade, so it was not saved. Review the cited passage and try again."));
        if (res.issues && res.issues.length) {
          const ul = el("ul", undefined, "missing-list");
          for (const issue of res.issues) ul.appendChild(el("li", issue));
          out.appendChild(ul);
        }
      }
      const last = quizState.index + 1 >= quizState.questions.length;
      const next = el("button", last ? "Finish quiz" : "Next question", "primary-btn next-btn");
      next.type = "button";
      next.addEventListener("click", () => { quizState.index += 1; renderQuizCard(); });
      out.appendChild(next);
      card.appendChild(out);
      if (res.saved) await refreshState();
      next.focus();
    } catch (_) {
    } finally {
      loading.classList.add("hidden");
      if (saved) {
        btn.textContent = "Checked";
      } else {
        input.disabled = false;
        btn.disabled = false;
        btn.textContent = "Check my answer";
      }
    }
  });
  card.appendChild(form);
  area.appendChild(card);
}
function initTheme() {
  const saved = localStorage.getItem("sc-theme");
  if (saved === "dark") document.documentElement.setAttribute("data-theme", "dark");
  const btn = $("theme-toggle");
  const sync = () => {
    const dark = document.documentElement.getAttribute("data-theme") === "dark";
    btn.setAttribute("aria-pressed", dark ? "true" : "false");
    btn.textContent = dark ? "Light mode" : "Dark mode";
  };
  sync();
  btn.addEventListener("click", () => {
    const dark = document.documentElement.getAttribute("data-theme") === "dark";
    document.documentElement.setAttribute("data-theme", dark ? "light" : "dark");
    localStorage.setItem("sc-theme", dark ? "light" : "dark");
    sync();
  });
}
async function refreshState() {
  const state = await api("/api/state");
  renderState(state);
}

initTheme();
setMobileView("chat");
renderQuizCard();

document.querySelectorAll(".mobile-tabs button").forEach((btn) => {
  btn.addEventListener("click", () => setMobileView(btn.dataset.view));
});
$("trace-toggle").addEventListener("click", () => {
  setTraceExpanded($("trace-toggle").getAttribute("aria-expanded") !== "true");
});
$("ask-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const question = $("question-input").value.trim();
  if (!question) return;
  const btn = $("ask-btn");
  const loading = $("ask-loading");
  btn.disabled = true;
  loading.classList.remove("hidden");
  try {
    const res = await api("/api/ask", { method: "POST", body: JSON.stringify({ question }) });
    showAnswer(res, question);
    track(res.run_id);
  } catch (_) {
  } finally {
    btn.disabled = false;
    loading.classList.add("hidden");
  }
});
$("quiz-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const btn = $("quiz-btn");
  const loading = $("quiz-loading");
  btn.disabled = true;
  loading.classList.remove("hidden");
  try {
    const res = await api("/api/quiz", {
      method: "POST",
      body: JSON.stringify({ count: Number($("quiz-count").value), focus_weak: $("quiz-weak").checked }),
    });
    quizState = { questions: res.questions, index: 0 };
    renderQuizCard();
    track(res.run_id);
  } catch (_) {
  } finally {
    btn.disabled = false;
    loading.classList.add("hidden");
  }
});
async function runProbe() {
  const buttons = [$("probe-btn"), $("chat-probe-shortcut")];
  const loading = $("probe-loading");
  buttons.forEach((b) => { b.disabled = true; });
  loading.classList.remove("hidden");
  const box = $("probe-result");
  clear(box);
  box.appendChild(loadingBar("Running the fact-checker on a deliberately false claim…"));
  try {
    const res = await api("/api/probe", { method: "POST" });
    clear(box);
    const card = el("div", undefined, "card scan-result");
    const supported = res.verdict === "supported";
    card.appendChild(stamp(supported ? "verified" : "rejected", supported ? "VERIFIED" : "REJECTED"));
    card.appendChild(el("p", `Claim: ${res.claim}`));
    card.appendChild(el("p", `Verdict: ${res.verdict} — ${(res.issues || []).join("; ")}`));
    card.appendChild(el("p", "The quote below is real; the claim contradicts it.", "muted"));
    card.appendChild(citationButton(res.citation, 1));
    box.appendChild(card);
    track(res.run_id);
    if (window.matchMedia("(max-width: 1080px)").matches) setMobileView("tools");
  } catch (_) {
    clear(box);
  } finally {
    buttons.forEach((b) => { b.disabled = false; });
    loading.classList.add("hidden");
  }
}
$("probe-btn").addEventListener("click", runProbe);
$("chat-probe-shortcut").addEventListener("click", runProbe);
$("upload-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const file = $("upload-file").files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  const btn = ev.target.querySelector("button[type=submit]");
  const loading = $("upload-loading");
  btn.disabled = true;
  loading.classList.remove("hidden");
  try {
    const res = await fetch("/api/upload", { method: "POST", body: fd, credentials: "same-origin" });
    const data = await res.json();
    if (!res.ok) { notice(data.error.message); return; }
    $("upload-file").value = "";
    quizState = null;
    renderQuizCard();
    clearTrace();
    await refreshState();
  } catch (err) { notice(String(err)); }
  finally {
    btn.disabled = false;
    loading.classList.add("hidden");
  }
});
$("course-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("/api/courses", {
      method: "POST",
      body: JSON.stringify({ title: $("course-title-input").value.trim(), exam_date: $("exam-date-input").value || null }),
    });
    $("course-title-input").value = "";
    $("exam-date-input").value = "";
    quizState = null;
    renderQuizCard();
    clear($("ask-result"));
    clear($("probe-result"));
    clearTrace();
    await refreshState();
  } catch (_) {}
});
$("course-select").addEventListener("change", async (ev) => {
  const courseId = Number(ev.target.value);
  if (!courseId) return;
  try {
    await api("/api/courses/select", { method: "POST", body: JSON.stringify({ course_id: courseId }) });
    quizState = null;
    renderQuizCard();
    clear($("ask-result"));
    clear($("probe-result"));
    clearTrace();
    await refreshState();
  } catch (_) {}
});
$("reset-btn").addEventListener("click", async () => {
  try {
    await api("/api/reset", { method: "POST" });
    quizState = null;
    renderQuizCard();
    clear($("ask-result"));
    clear($("probe-result"));
    clearTrace();
    await refreshState();
  } catch (_) {}
});
$("close-modal").addEventListener("click", () => $("source-modal").close());
$("source-modal").addEventListener("click", (ev) => {
  if (ev.target === $("source-modal")) $("source-modal").close();
});
refreshState().catch(() => notice("Could not load your study desk."));
loadLatestRun();
