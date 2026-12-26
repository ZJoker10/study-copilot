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
let pollSeq = 0;
let docLabels = {};
let quizState = null;
let previewTimer = null;
let lastState = null;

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
function clearNotice() {
  const box = $("notice");
  box.textContent = "";
  box.classList.add("hidden");
}
function showFeedback(id, msg, kind) {
  const box = $(id);
  if (!box) return;
  if (!msg) {
    box.textContent = "";
    box.className = "form-feedback hidden";
    return;
  }
  box.textContent = msg;
  box.className = `form-feedback ${kind || "info"}`;
}
function liveLabel(labelEl, prefix) {
  const started = Date.now();
  let current = prefix;
  const render = () => {
    const secs = Math.max(0, Math.round((Date.now() - started) / 1000));
    labelEl.textContent = `${current} · ${secs}s`;
  };
  render();
  const timer = setInterval(render, 500);
  return {
    update(text) { if (text) current = text; render(); },
    stop() { clearInterval(timer); },
  };
}
function latestRunLabel(run, fallback) {
  const events = run && run.events ? run.events : [];
  const last = events[events.length - 1];
  if (!last) return fallback;
  return last.summary || last.action || fallback;
}
async function api(path, options = {}) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({ error: { message: "Invalid response" } }));
  if (!res.ok) {
    const message = (data.error && data.error.message) || `Request failed (${res.status})`;
    notice(message);
    const err = new Error(message);
    err.noticed = true;
    err.status = res.status;
    throw err;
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
  const courses = state.courses || [];
  if (!courses.length) {
    const option = el("option", "No course yet");
    option.value = "";
    select.appendChild(option);
    select.disabled = true;
    return;
  }
  select.disabled = false;
  for (const course of courses) {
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
  const badge = el("span", "Cited quotes checked verbatim", "summary-badge");
  badge.title = "The summary text is model-written; only its cited quotes are checked word-for-word against the source pages.";
  head.appendChild(badge);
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
function highlightAndReveal(node, scroll) {
  if (!node) return;
  document.querySelectorAll(".fresh-highlight").forEach((n) => n.classList.remove("fresh-highlight"));
  node.classList.remove("fresh-highlight");
  node.classList.add("fresh-highlight");
  if (scroll !== false && node.scrollIntoView) {
    node.scrollIntoView({ block: "center", behavior: "smooth" });
  }
  window.setTimeout(() => node.classList.remove("fresh-highlight"), 4000);
}
function clearTrace() {
  pollSeq += 1;
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  const status = $("trace-status");
  status.textContent = "Waiting for a run…";
  status.classList.remove("is-running", "is-done", "is-failed");
  clear($("trace-list"));
  setTraceExpanded(false);
}
function renderState(state) {
  lastState = state;
  const isEmpty = Boolean(state.empty || !state.course);
  const docs = state.documents || [];
  const limits = state.limits || {};
  const maxMb = Math.max(1, Math.round((limits.max_upload_bytes || 52428800) / 1048576));
  const maxDocs = limits.max_docs_per_course || 5;
  const examples = isEmpty ? [] : (state.examples || []);
  setDocLabels(docs);
  renderCourses(state);
  renderSummary(isEmpty ? null : state.summary);
  renderExamples(examples);
  $("suggested-wrap").classList.toggle("hidden", !examples.length);
  $("empty-state").classList.toggle("hidden", !isEmpty);
  if (isEmpty) {
    $("course-title").textContent = "No course yet";
    $("exam-date").textContent = "Upload your own PDF or try the demo course.";
    $("countdown").textContent = "Exam date not set";
  } else {
    $("course-title").textContent = state.course.title;
    $("exam-date").textContent = state.course.exam_date ? `Exam: ${state.course.exam_date}` : "No exam date set";
    $("countdown").textContent = countdownText(state.course.exam_date);
  }
  const needsUpload = Boolean(state.needs_upload);
  const isDemo = Boolean(state.course && state.course.is_demo);
  $("needs-upload").classList.toggle("hidden", isEmpty || !needsUpload);
  $("ask-btn").disabled = isEmpty || needsUpload;
  $("quiz-btn").disabled = isEmpty || needsUpload;
  // Molten orange is reserved for the single main action: Ask my notes once a course is
  // open, or Upload your PDF on the first-visit empty state.
  $("ask-btn").className = isEmpty ? "secondary-btn" : "primary-btn";

  if (isEmpty) {
    $("upload-target-hint").textContent = "Starts a new course";
    $("upload-help").textContent = "Uploading creates a new course with this PDF as its first source.";
  } else if (isDemo) {
    $("upload-target-hint").textContent = "Starts a new course of your own";
    $("upload-help").textContent = "Uploading while the demo is active creates your own course and leaves the demo untouched.";
  } else {
    $("upload-target-hint").textContent = "Adds to the active course";
    $("upload-help").textContent = `Adds to ${state.course.title} (${docs.length}/${maxDocs} sources).`;
  }
  if (!$("upload-file").files || !$("upload-file").files.length) {
    $("upload-file-name").textContent = `Choose a text-based PDF up to ${maxMb} MB.`;
  }

  const guideLink = $("guide-download");
  const guideDisabled = isEmpty || needsUpload;
  guideLink.classList.toggle("is-disabled", guideDisabled);
  guideLink.setAttribute("aria-disabled", guideDisabled ? "true" : "false");
  guideLink.href = guideDisabled ? "#" : "/api/export/study-guide.pdf";
  $("guide-hint").textContent = guideDisabled
    ? "Upload a PDF to build a printable study guide from verified course material."
    : `Printable study guide for ${state.course.title}: verified summary, key quotes, your plan and practice questions.`;

  const probeAvailable = Boolean(state.probe);
  $("probe-btn").disabled = false;
  $("chat-probe-shortcut").disabled = false;
  $("probe-hint").textContent = probeAvailable
    ? ""
    : "Runs on the demo course — clicking switches to it automatically.";
  $("chat-probe-shortcut").title = probeAvailable
    ? ""
    : "Click to switch to the demo course and run the fact-checker probe.";
  const chatProbeStatus = $("chat-probe-status");
  if (!probeAvailable && !chatProbeStatus.textContent) {
    chatProbeStatus.textContent = "Runs on the demo course — clicking switches to it automatically.";
  } else if (probeAvailable && chatProbeStatus.textContent.startsWith("Runs on the demo course")) {
    chatProbeStatus.textContent = "";
  }

  const list = $("document-list");
  clear(list);
  if (!docs.length) {
    list.appendChild(el("p", "No sources yet — upload a PDF to begin.", "empty-state"));
  }
  for (const d of docs) {
    const card = el("div", undefined, "doc-card");
    card.dataset.docId = d.id;
    const m = /Lecture\s+(\d+)/i.exec(d.title || "");
    card.classList.add(m && d.is_demo ? `tab-${(Number(m[1]) - 1) % 4}` : "tab-upload");
    card.appendChild(icon("File", "doc-icon"));
    const docText = el("div", undefined, "doc-text");
    docText.appendChild(el("div", d.title, "doc-name"));
    const pageLabel = `${d.page_count} page${d.page_count === 1 ? "" : "s"}`;
    docText.appendChild(el("div", `${pageLabel}${d.is_demo ? " · demo" : ""}`, "doc-meta"));
    card.appendChild(docText);
    list.appendChild(card);
  }
  renderPlan(state.plan, state.mastery);
  if (!quizState && !isEmpty && Array.isArray(state.questions) && state.questions.length) {
    quizState = {
      questions: state.questions,
      index: 0,
      results: {},
      submissionIds: {},
      requested: state.quiz_requested_count || state.questions.length,
      restored: true,
    };
    renderQuizCard();
  }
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
  const repaired = events.some((e) => /repair/.test(e.action || ""));
  status.classList.remove("is-running", "is-done", "is-failed");
  if (run.status === "running") {
    const last = events[events.length - 1];
    status.classList.add("is-running");
    setTraceExpanded(true);
    status.textContent = last
      ? `Checking… ${last.from_agent ? `${last.from_agent} → ` : ""}${last.agent} · ${last.action}`
      : "Checking… starting the agent run";
  } else if (run.status === "done" || run.status === "succeeded") {
    status.classList.add("is-done");
    let suffix = " · all checks passed";
    if (rejected) suffix = repaired ? ` · ${rejected} rejected and repaired` : ` · ${rejected} rejected`;
    status.textContent = `Checked · ${events.length} step${events.length === 1 ? "" : "s"}${suffix}`;
  } else {
    status.classList.add("is-failed");
    status.textContent = run.error_message ? `Run failed · ${run.error_message}` : `Run ${run.status}`;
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
    if (Number(e.attempt) > 1) meta.appendChild(el("span", `ATTEMPT ${e.attempt}`, "repair-badge"));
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
function pollRun(runId, onRun) {
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  const seq = ++pollSeq;
  return new Promise((resolve, reject) => {
    const tick = async () => {
      if (seq !== pollSeq) {
        const err = new Error("superseded");
        err.superseded = true;
        reject(err);
        return;
      }
      try {
        const run = await api(`/api/runs/${runId}`);
        if (seq !== pollSeq) {
          const err = new Error("superseded");
          err.superseded = true;
          reject(err);
          return;
        }
        renderTrace(run);
        if (onRun) onRun(run);
        if (run.status === "running") {
          pollTimer = setTimeout(tick, 400);
        } else if (run.status === "succeeded" || run.status === "done") {
          pollTimer = null;
          const result = run.result ? { ...run.result } : {};
          if (!result.run_id) result.run_id = run.id;
          resolve(result);
        } else {
          pollTimer = null;
          const err = new Error(run.error_message || "The run could not finish.");
          err.code = run.error_code || "RUN_FAILED";
          reject(err);
        }
      } catch (err) {
        if (seq === pollSeq) pollTimer = null;
        reject(err);
      }
    };
    tick();
  });
}
function startWorkflow(path, options, onRun) {
  return api(path, options).then((res) => {
    if (res && res.status === "running" && res.run_id) {
      renderTrace({ status: "running", events: [] });
      return pollRun(res.run_id, onRun);
    }
    if (res && res.status === "succeeded" && res.result) {
      return res.result;
    }
    return res;
  });
}
function track(runId, onRun) {
  if (!runId) return;
  pollRun(runId, onRun).catch(() => {});
}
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
function rubricMaxPoints(q) {
  return (q.rubric || []).reduce((sum, row) => sum + Number(row.points || 0), 0);
}
function newSubmissionId() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }
  return `sub-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}
function submissionIdFor(index) {
  if (!quizState.submissionIds) quizState.submissionIds = {};
  if (!quizState.submissionIds[index]) quizState.submissionIds[index] = newSubmissionId();
  return quizState.submissionIds[index];
}
function renderQuizSummary(area) {
  $("quiz-progress").classList.add("hidden");
  const questions = quizState.questions;
  const results = quizState.results || {};
  const rows = questions.map((q, i) => ({ q, i, result: results[i] || null }));
  const verified = rows.filter((row) => row.result && row.result.status === "verified");
  const rejected = rows.filter((row) => row.result && row.result.status === "rejected");
  const skipped = rows.filter((row) => !row.result);
  const earned = verified.reduce((sum, row) => sum + Number(row.result.awarded || 0), 0);
  const possible = verified.reduce((sum, row) => sum + Number(row.result.max || 0), 0);
  const pct = possible > 0 ? Math.round((100 * earned) / possible) : null;

  const done = el("div", undefined, "card quiz-window quiz-summary");
  const doneTitle = el("div", undefined, "quiz-title");
  doneTitle.appendChild(icon("Quiz"));
  doneTitle.appendChild(el("span", "Quiz complete"));
  done.appendChild(doneTitle);
  const score = el("div", undefined, "score-hero");
  score.appendChild(el("span", pct === null ? "Verified score" : `Verified score · ${pct}%`, "score-label"));
  score.appendChild(el("strong", `${earned} / ${possible}`, "score-value"));
  done.appendChild(score);
  done.appendChild(verified.length
    ? stamp("verified", `${verified.length} OF ${questions.length} GRADES VERIFIED`)
    : stamp("rejected", `0 OF ${questions.length} GRADES VERIFIED`));
  done.appendChild(el(
    "p",
    "Only grades confirmed by the fact-checker are saved and counted. Unverified or skipped questions are left out of this total.",
    "grade-scope-note",
  ));
  if (rejected.length || skipped.length) {
    const parts = [];
    if (rejected.length) parts.push(`${rejected.length} not verified`);
    if (skipped.length) parts.push(`${skipped.length} not answered`);
    done.appendChild(el("p", parts.join(" · "), "muted"));
  }
  if (quizState.requested && questions.length < quizState.requested) {
    const dropped = Number(quizState.dropped || 0);
    done.appendChild(el(
      "p",
      `You requested ${quizState.requested}; ${questions.length} verified question${questions.length === 1 ? " was" : "s were"} kept${dropped ? ` after ${dropped} draft${dropped === 1 ? "" : "s"} failed verification` : ""}.`,
      "muted",
    ));
  }
  done.appendChild(el("h4", "Review each question"));
  const review = el("div", undefined, "quiz-review");
  for (const row of rows) {
    const item = el("div", undefined, "quiz-review-item");
    const head = el("div", undefined, "quiz-review-head");
    head.appendChild(el("strong", `Q${row.i + 1} · ${row.q.topic || "Question"}`));
    let statusText = "Not answered";
    if (row.result && row.result.status === "verified") {
      statusText = `${row.result.awarded} / ${row.result.max} pts · verified`;
      head.appendChild(el("span", statusText, "review-status verified"));
    } else if (row.result && row.result.status === "rejected") {
      statusText = "Not saved · grade not verified";
      head.appendChild(el("span", statusText, "review-status rejected"));
    } else {
      head.appendChild(el("span", statusText, "review-status"));
    }
    item.appendChild(head);
    item.appendChild(el("p", row.q.prompt, "quiz-review-prompt"));
    if (row.result && row.result.status === "verified") {
      if (row.result.feedback) item.appendChild(el("p", row.result.feedback, "grade-line"));
      if (row.result.missing && row.result.missing.length) {
        item.appendChild(el("p", `Missing: ${row.result.missing.join("; ")}`, "muted"));
      }
    } else if (row.result && row.result.status === "rejected") {
      const issueText = (row.result.issues || []).join("; ");
      item.appendChild(el(
        "p",
        issueText
          ? `The fact-checker could not confirm this grade (${issueText}), so it was not saved.`
          : "The fact-checker could not confirm this grade, so it was not saved.",
        "muted",
      ));
    } else {
      item.appendChild(el("p", "You moved on without checking an answer for this question.", "muted"));
    }
    review.appendChild(item);
  }
  done.appendChild(review);
  const retake = el("button", "Retake this quiz", "secondary-btn");
  retake.type = "button";
  retake.addEventListener("click", () => {
    quizState = {
      questions,
      index: 0,
      results: {},
      submissionIds: {},
      requested: quizState.requested,
      dropped: quizState.dropped,
    };
    renderQuizCard();
    $("quiz-area").scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
  done.appendChild(retake);
  done.appendChild(el(
    "p",
    "Retaking reuses the same verified questions. Each new verified grade is saved as another mastery attempt; earlier saved attempts are not deleted. This on-screen summary resets only locally.",
    "muted",
  ));
  area.appendChild(done);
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
  if (!quizState.results) quizState.results = {};
  if (index >= questions.length) {
    renderQuizSummary(area);
    return;
  }
  setProgress(index, questions.length);
  const q = questions[index];
  const card = el("div", undefined, "card quiz-window");
  const title = el("div", undefined, "quiz-title");
  title.appendChild(icon("Quiz"));
  title.appendChild(el("span", `Question ${index + 1} of ${questions.length}`));
  card.appendChild(title);
  if (quizState.restored) {
    card.appendChild(el(
      "p",
      "Restored this course's latest verified quiz after reload. Earlier in-page results are not shown; answering again saves a new attempt.",
      "muted",
    ));
  }
  if (quizState.requested && questions.length < quizState.requested) {
    card.appendChild(el(
      "p",
      `Fewer questions than requested: ${questions.length} of ${quizState.requested} drafts passed verification.`,
      "muted",
    ));
  }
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
  const btn = el("button", "Check my answer", "secondary-btn quiz-submit");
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
    const live = liveLabel(loading.querySelector(".loading-label"), "Checking your answer against the rubric");
    let saved = false;
    try {
      const res = await startWorkflow(
        "/api/grade?async=1",
        {
          method: "POST",
          body: JSON.stringify({
            question_id: q.id,
            answer: input.value.trim(),
            submission_id: submissionIdFor(index),
          }),
        },
        (run) => live.update(latestRunLabel(run, "Checking your answer against the rubric")),
      );
      track(res.run_id);
      const out = el("div", undefined, "card quiz-result");
      if (res.saved) {
        saved = true;
        quizState.results[index] = {
          status: "verified",
          awarded: res.awarded_points,
          max: res.max_points,
          feedback: res.feedback || "",
          missing: res.missing_points || [],
          issues: [],
        };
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
        if (res.duplicate) {
          out.appendChild(el(
            "p",
            "This submission was already saved earlier; it was reused and not counted again.",
            "muted",
          ));
        }
        if (res.plan_version !== undefined) {
          out.appendChild(el("p", `Plan v${res.plan_version} updated: ${res.reason_text}`, "muted"));
        }
      } else {
        quizState.results[index] = {
          status: "rejected",
          awarded: 0,
          max: rubricMaxPoints(q),
          feedback: "",
          missing: [],
          issues: res.issues || [],
        };
        out.appendChild(stamp("rejected", "GRADE NOT VERIFIED"));
        out.appendChild(el("p", "The fact-checker could not confirm this grade, so it was not saved. Review the cited passage and try again."));
        if (res.issues && res.issues.length) {
          const ul = el("ul", undefined, "missing-list");
          for (const issue of res.issues) ul.appendChild(el("li", issue));
          out.appendChild(ul);
        }
      }
      const last = quizState.index + 1 >= quizState.questions.length;
      const next = el("button", last ? "Finish quiz" : "Next question", "secondary-btn next-btn");
      next.type = "button";
      next.addEventListener("click", () => { quizState.index += 1; renderQuizCard(); });
      out.appendChild(next);
      card.appendChild(out);
      quizState.restored = false;
      if (res.saved) await refreshState();
      next.focus();
    } catch (err) {
      if (err && !err.noticed && !err.superseded) notice(err.message || "Could not check your answer.");
    } finally {
      live.stop();
      loading.querySelector(".loading-label").textContent = "Checking your answer against the rubric…";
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
function resetWorkViews() {
  clearNotice();
  quizState = null;
  renderQuizCard();
  clear($("ask-result"));
  clear($("probe-result"));
  clear($("chat-probe-status"));
  clearTrace();
  showFeedback("upload-feedback", "", "");
  showFeedback("course-feedback", "", "");
}
async function selectCourse(courseId) {
  await api("/api/courses/select", {
    method: "POST",
    body: JSON.stringify({ course_id: Number(courseId) }),
  });
  resetWorkViews();
  await refreshState();
}
$("ask-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const question = $("question-input").value.trim();
  if (!question) return;
  const btn = $("ask-btn");
  const loading = $("ask-loading");
  btn.disabled = true;
  loading.classList.remove("hidden");
  const live = liveLabel(loading.querySelector(".loading-label"), "Searching your notes");
  try {
    const res = await startWorkflow(
      "/api/ask?async=1",
      { method: "POST", body: JSON.stringify({ question }) },
      (run) => live.update(latestRunLabel(run, "Searching your notes")),
    );
    showAnswer(res, question);
    if (res.cached) {
      renderCachedAnswerTrace(res);
    } else if (res.run_id) {
      track(res.run_id);
    }
  } catch (err) {
    if (err && !err.noticed && !err.superseded) notice(err.message || "Could not check the answer.");
  } finally {
    live.stop();
    loading.querySelector(".loading-label").textContent = "ASKING NOTES…";
    loading.classList.add("hidden");
    btn.disabled = Boolean(lastState && lastState.needs_upload);
  }
});
$("quiz-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  if (lastState && lastState.needs_upload) {
    notice("Upload a PDF first to generate a quiz.");
    return;
  }
  const btn = $("quiz-btn");
  const loading = $("quiz-loading");
  btn.disabled = true;
  loading.classList.remove("hidden");
  const live = liveLabel(loading.querySelector(".loading-label"), "Building a source-grounded quiz");
  try {
    const res = await startWorkflow(
      "/api/quiz?async=1",
      {
        method: "POST",
        body: JSON.stringify({ count: Number($("quiz-count").value), focus_weak: $("quiz-weak").checked }),
      },
      (run) => live.update(latestRunLabel(run, "Building a source-grounded quiz")),
    );
    track(res.run_id);
    if (!res.questions || !res.questions.length) {
      notice("No verified questions could be built from these sources. Try another PDF or the demo course.");
      return;
    }
    quizState = {
      questions: res.questions,
      index: 0,
      results: {},
      submissionIds: {},
      requested: res.requested_count || res.questions.length,
      dropped: res.dropped || 0,
    };
    renderQuizCard();
  } catch (err) {
    if (err && !err.noticed && !err.superseded) notice(err.message || "Could not generate a quiz.");
  } finally {
    live.stop();
    loading.querySelector(".loading-label").textContent = "BUILDING QUIZ…";
    loading.classList.add("hidden");
    btn.disabled = Boolean(lastState && lastState.needs_upload);
  }
});
function renderProbeResult(box, res) {
  clear(box);
  const card = el("div", undefined, "card scan-result");
  const supported = res.verdict === "supported";
  card.appendChild(stamp(supported ? "verified" : "rejected", supported ? "VERIFIED" : "REJECTED"));
  card.appendChild(el("p", `Claim: ${res.claim}`));
  card.appendChild(el("p", `Verdict: ${res.verdict} — ${(res.issues || []).join("; ")}`));
  card.appendChild(el("p", "The quote below is real; the claim contradicts it.", "muted"));
  card.appendChild(citationButton(res.citation, 1));
  box.appendChild(card);
}
function renderCachedAnswerTrace(res) {
  const withheld = Boolean(res.withheld || !res.answerable);
  renderTrace({
    status: "succeeded",
    events: [
      {
        agent: "Orchestrator",
        from_agent: null,
        action: "cached_answer",
        status: "ok",
        latency_ms: null,
        summary: withheld
          ? "Cached demo result reused; no fresh retrieval, model call, or verification. The cached result was withheld."
          : "Cached demo answer reused; no fresh retrieval, model call, or verification.",
        details: { cached: true, withheld },
      },
    ],
  });
  const status = $("trace-status");
  status.textContent = "Checked · cached demo result (no fresh model or verifier call)";
}
function renderCachedProbeTrace(res) {
  const supported = res.verdict === "supported";
  renderTrace({
    status: "succeeded",
    events: [
      {
        agent: "Verifier",
        from_agent: "Orchestrator",
        action: "check_citation",
        status: "ok",
        latency_ms: null,
        summary: "Cached demo result: quote found on the cited page.",
      },
      {
        agent: "Verifier",
        from_agent: "Orchestrator",
        action: "integrity_probe",
        status: supported ? "supported" : "rejected",
        latency_ms: null,
        summary: (res.issues || []).join("; ") || `Verdict: ${res.verdict}`,
        details: { issues: res.issues || [] },
      },
    ],
  });
  const status = $("trace-status");
  status.textContent = "Checked · cached demo result (same probe already passed the verifier)";
}
async function activateDemo() {
  await api("/api/courses/demo", { method: "POST" });
  resetWorkViews();
  await refreshState();
}
async function runProbe(options = {}) {
  const mobile = window.matchMedia("(max-width: 1080px)").matches;
  if (mobile) setMobileView("tools");
  const loading = $("probe-loading");
  const buttons = [$("probe-btn"), $("chat-probe-shortcut")];
  buttons.forEach((b) => { if (b) b.disabled = true; });
  loading.classList.remove("hidden");
  const box = $("probe-result");
  clear(box);
  const bar = loadingBar("Starting the fact-checker on a deliberately false claim…");
  box.appendChild(bar);
  const chatStatus = $("chat-probe-status");
  const started = Date.now();
  const liveMain = liveLabel(loading.querySelector(".loading-label"), "Starting the fact-checker");
  const liveBox = liveLabel(bar.querySelector(".loading-label"), "Starting the fact-checker");
  try {
    // The fact-checker always runs on the demo course, so clicking it from an
    // empty or user course switches the workspace to the demo first.
    if (!lastState || !lastState.probe) {
      chatStatus.textContent = "Switching to the demo course for the fact-checker…";
      await activateDemo();
    }
    chatStatus.textContent = "Fact-checker test started. Live progress is in Study tools.";
    const res = await startWorkflow(
      "/api/probe?async=1",
      { method: "POST" },
      (run) => {
        const text = latestRunLabel(run, "Running the fact-checker on the demo claim");
        liveMain.update(text);
        liveBox.update(text);
        const secs = Math.round((Date.now() - started) / 1000);
        chatStatus.textContent = `Fact-checker running: ${text} (${secs}s)`;
      },
    );
    renderProbeResult(box, res);
    const secs = ((Date.now() - started) / 1000).toFixed(1);
    const supported = res.verdict === "supported";
    chatStatus.textContent = `Fact-checker finished in ${secs}s: ${supported ? "supported" : "REJECTED"}. Result is in Study tools.`;
    if (res.run_id) {
      track(res.run_id);
    } else if (res.cached) {
      renderCachedProbeTrace(res);
    }
    if (window.matchMedia("(max-width: 1080px)").matches) {
      setMobileView("tools");
    } else if (options.fromChat) {
      box.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  } catch (err) {
    clear(box);
    const message = err && err.message ? err.message : "The fact-checker could not finish.";
    if (err && !err.noticed && !err.superseded) notice(message);
    if (err && !err.superseded) {
      box.appendChild(el("p", `Fact-checker test did not finish: ${message}`, "muted"));
      chatStatus.textContent = "Fact-checker test did not finish. Try again when the server is awake.";
    }
  } finally {
    liveMain.stop();
    liveBox.stop();
    loading.querySelector(".loading-label").textContent = "SCANNING…";
    loading.classList.add("hidden");
    $("probe-btn").disabled = false;
    $("chat-probe-shortcut").disabled = false;
  }
}
$("probe-btn").addEventListener("click", () => runProbe());
$("chat-probe-shortcut").addEventListener("click", () => runProbe({ fromChat: true }));
$("upload-file").addEventListener("change", () => {
  const file = $("upload-file").files[0];
  const limits = (lastState && lastState.limits) || {};
  const maxMb = Math.max(1, Math.round((limits.max_upload_bytes || 52428800) / 1048576));
  showFeedback("upload-feedback", "", "");
  if (!file) {
    $("upload-file-name").textContent = `Choose a text-based PDF up to ${maxMb} MB.`;
    return;
  }
  const sizeMb = Math.max(0.1, file.size / 1048576).toFixed(1);
  $("upload-file-name").textContent = `${file.name} · ${sizeMb} MB`;
});
$("upload-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const file = $("upload-file").files[0];
  if (!file) {
    showFeedback("upload-feedback", "Choose a PDF file first.", "error");
    return;
  }
  if (!/\.pdf$/i.test(file.name) && file.type !== "application/pdf") {
    showFeedback("upload-feedback", "That file is not a PDF. Choose a .pdf file export from your notes or slides.", "error");
    return;
  }
  const limits = (lastState && lastState.limits) || {};
  const maxBytes = limits.max_upload_bytes || 52428800;
  const maxMb = Math.max(1, Math.round(maxBytes / 1048576));
  if (file.size > maxBytes) {
    showFeedback("upload-feedback", `That PDF is larger than the ${maxMb} MB upload limit. Split it into smaller files.`, "error");
    return;
  }
  const fd = new FormData();
  fd.append("file", file);
  const btn = $("upload-submit");
  const loading = $("upload-loading");
  btn.disabled = true;
  btn.textContent = "Uploading…";
  loading.classList.remove("hidden");
  showFeedback("upload-feedback", "Uploading the PDF and checking your course summary…", "info");
  const live = liveLabel(loading.querySelector(".loading-label"), "Reading and indexing your PDF");
  try {
    const res = await fetch("/api/upload", { method: "POST", body: fd, credentials: "same-origin" });
    const data = await res.json().catch(() => ({
      error: { message: "Upload failed. Try a smaller text-based PDF." },
    }));
    if (!res.ok) {
      const message = (data.error && data.error.message) || `Upload failed (${res.status}).`;
      notice(message);
      showFeedback("upload-feedback", message, "error");
      return;
    }
    clearNotice();
    $("upload-file").value = "";
    $("upload-file-name").textContent = `Choose a text-based PDF up to ${maxMb} MB.`;
    quizState = null;
    renderQuizCard();
    clearTrace();
    const created = data.created_course ? " Created a new course for it." : "";
    const pages = `${data.page_count} page${data.page_count === 1 ? "" : "s"}`;
    const summaryNote = data.summary_verified
      ? "Verified course summary is ready."
      : "Uploaded, but a verified summary is not available yet — chat, quizzes and the study plan are ready.";
    showFeedback("upload-feedback", `Added “${data.title}” (${pages}).${created} ${summaryNote}`, "ok");
    await refreshState();
    if (window.matchMedia("(max-width: 1080px)").matches) setMobileView("sources");
    const card = Array.from(document.querySelectorAll(".doc-card")).find(
      (node) => node.dataset.docId === data.document_id,
    );
    highlightAndReveal(card || $("upload-feedback"));
  } catch (err) {
    const message = "Upload failed. Check your connection and try again.";
    notice(message);
    showFeedback("upload-feedback", message, "error");
  } finally {
    live.stop();
    loading.querySelector(".loading-label").textContent = "UPLOADING PDF…";
    loading.classList.add("hidden");
    btn.disabled = false;
    btn.textContent = "Upload PDF";
  }
});
$("course-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const title = $("course-title-input").value.trim();
  if (!title) {
    showFeedback("course-feedback", "Enter a course title first.", "error");
    return;
  }
  const btn = $("course-submit");
  btn.disabled = true;
  btn.textContent = "Creating…";
  showFeedback("course-feedback", "Creating your course…", "info");
  try {
    const created = await api("/api/courses", {
      method: "POST",
      body: JSON.stringify({
        title,
        exam_date: $("exam-date-input").value || null,
      }),
    });
    $("course-title-input").value = "";
    $("exam-date-input").value = "";
    resetWorkViews();
    await refreshState();
    showFeedback(
      "course-feedback",
      `Created “${created.title}”. Upload a PDF in Sources to add material and unlock chat, quizzes and your study guide.`,
      "ok",
    );
    if (window.matchMedia("(max-width: 1080px)").matches) setMobileView("sources");
    highlightAndReveal($("source-head"));
  } catch (err) {
    const message = err && err.message ? err.message : "Could not create the course.";
    showFeedback("course-feedback", message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Create course";
  }
});
$("course-select").addEventListener("change", async (ev) => {
  const courseId = Number(ev.target.value);
  if (!courseId) return;
  try {
    await selectCourse(courseId);
  } catch (err) {
    if (err && !err.noticed) notice(err.message || "Could not switch courses.");
  }
});
$("reset-btn").addEventListener("click", async () => {
  try {
    await api("/api/reset", { method: "POST" });
    resetWorkViews();
    await refreshState();
    if (window.matchMedia("(max-width: 1080px)").matches) setMobileView("chat");
    highlightAndReveal($("empty-state"));
  } catch (err) {
    if (err && !err.noticed) notice(err.message || "Could not reset the workspace.");
  }
});
function chooseUpload() {
  if (window.matchMedia("(max-width: 1080px)").matches) setMobileView("sources");
  $("upload-form").scrollIntoView({ block: "center", behavior: "smooth" });
  $("upload-file").focus();
}
$("empty-upload-btn").addEventListener("click", chooseUpload);
$("needs-upload-btn").addEventListener("click", chooseUpload);
async function chooseDemo() {
  try {
    await activateDemo();
    if (window.matchMedia("(max-width: 1080px)").matches) setMobileView("chat");
  } catch (err) {
    if (err && !err.noticed) notice(err.message || "Could not switch to the demo course.");
  }
}
$("empty-demo-btn").addEventListener("click", chooseDemo);
$("needs-demo-btn").addEventListener("click", chooseDemo);
$("guide-download").addEventListener("click", (ev) => {
  if (lastState && (lastState.empty || !lastState.course || lastState.needs_upload)) {
    ev.preventDefault();
    notice("Upload a PDF or open the demo course first so there is verified material for your study guide.");
  }
});
$("notice").addEventListener("click", clearNotice);
$("close-modal").addEventListener("click", () => $("source-modal").close());
$("source-modal").addEventListener("click", (ev) => {
  if (ev.target === $("source-modal")) $("source-modal").close();
});
refreshState().catch(() => notice("Could not load your study desk."));
loadLatestRun();
