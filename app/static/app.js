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
function citationButton(c) {
  const b = el("button", citationText(c), "cite");
  b.type = "button";
  b.addEventListener("click", () => {
    document.querySelectorAll(".cite.selected").forEach((n) => n.classList.remove("selected"));
    b.classList.add("selected");
    $("source-title").textContent = citationText(c);
    $("source-body").textContent = c.quote;
    $("source-modal").showModal();
  });
  return b;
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
function renderExamples(examples) {
  const box = $("example-questions");
  clear(box);
  const items = Array.isArray(examples) ? examples : [];
  box.classList.toggle("hidden", !items.length);
  for (const q of items) {
    const b = el("button", q, "example-chip");
    b.type = "button";
    b.addEventListener("click", () => { $("question-input").value = q; });
    box.appendChild(b);
  }
}
function clearTrace() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
  $("trace-status").textContent = "Waiting for a run…";
  clear($("trace-list"));
}
function renderState(state) {
  setDocLabels(state.documents || []);
  renderCourses(state);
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
  $("probe-hint").textContent = probeAvailable ? "" : "Switch to the demo course to run the fact-checker probe.";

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
  why.appendChild(el("p", plan.reason_text || "Initial plan generated from your course topics.", "card"));
  if (plan.changes && plan.changes.length) {
    const ul = el("ul");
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
  $("trace-status").textContent = `Run ${run.id}: ${run.status}`;
  const list = $("trace-list");
  clear(list);
  for (const e of run.events || []) {
    const li = el("li", undefined, "trace-item");
    li.style.setProperty("--agent-color", AGENT_COLORS[e.agent] || "var(--cyan)");
    const agentSlug = String(e.agent || "").toLowerCase();
    if (["orchestrator", "retrieval", "quiz", "verifier", "planner"].includes(agentSlug)) {
      li.classList.add(`agent-${agentSlug}`);
    }
    const rejected = e.status === "rejected";
    const repair = typeof e.action === "string" && e.action.includes("repair");
    const verified = !rejected && e.agent === "Verifier" && (e.status === "ok" || e.status === "supported");
    if (rejected) li.classList.add("is-rejected");
    if (repair) li.classList.add("is-repair");
    if (verified) li.classList.add("is-verified");
    const win = el("div", undefined, "trace-window");
    const head = el("div", undefined, "trace-win-title");
    head.appendChild(icon(e.agent));
    head.appendChild(el("span", `${e.from_agent ? e.from_agent + " → " : ""}${e.agent}`));
    head.appendChild(el("span", e.action, "trace-route"));
    const body = el("div", undefined, "trace-win-body");
    if (rejected) {
      const warn = el("div", undefined, "warning-banner");
      warn.appendChild(icon("Warn"));
      warn.appendChild(el("span", "WARNING: VERIFIER REJECTED"));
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
    if (e.latency_ms !== null) meta.appendChild(el("span", `${Math.round(e.latency_ms)} ms`, "muted"));
    body.appendChild(meta);
    if (e.summary) body.appendChild(el("div", e.summary, "trace-summary"));
    if (e.details) {
      const d = el("details");
      d.appendChild(el("summary", "details"));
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
function showAnswer(res, question) {
  const box = $("ask-result");
  clear(box);
  if (question) box.appendChild(el("div", question, "chat-msg chat-question"));
  const card = el("div", undefined, "card answer-card chat-msg chat-answer");
  if (res.withheld) {
    card.appendChild(stamp("rejected", "WITHHELD"));
    card.appendChild(el("p", `The Verifier rejected the answer: ${(res.issues || []).join("; ")}`));
  } else {
    card.appendChild(stamp("verified", "VERIFIED"));
    card.appendChild(el("p", res.answer || "I cannot find the answer in the provided sources."));
    for (const c of res.citations || []) card.appendChild(citationButton(c));
    if (!res.citations || !res.citations.length) card.appendChild(el("p", "No citations.", "muted"));
  }
  box.appendChild(card);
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
    doneTitle.appendChild(el("span", "QUIZ_COMPLETE.EXE"));
    done.appendChild(doneTitle);
    done.appendChild(el("p", "Quiz complete. Review the plan tab to see what moved."));
    area.appendChild(done);
    return;
  }
  setProgress(index, questions.length);
  const q = questions[index];
  const card = el("div", undefined, "card quiz-window");
  const title = el("div", undefined, "quiz-title");
  title.appendChild(icon("Quiz"));
  title.appendChild(el("span", `QUESTION_${String(index + 1).padStart(2, "0")}.EXE`));
  card.appendChild(title);
  card.appendChild(el("h3", q.topic || "Question"));
  card.appendChild(el("p", q.prompt));
  for (const c of q.citations || []) card.appendChild(citationButton(c));
  const form = el("form");
  const input = el("textarea");
  input.rows = 3;
  input.placeholder = "Write your answer…";
  input.required = true;
  const btn = el("button", "Check my answer");
  btn.type = "submit";
  const loading = loadingBar("GRADING…");
  loading.classList.add("hidden");
  form.appendChild(input);
  form.appendChild(loading);
  form.appendChild(btn);
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    btn.disabled = true;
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
        out.appendChild(stamp("verified", "PASS"));
        out.appendChild(el("p", `Grade: ${res.awarded_points}/${res.max_points} — ${res.feedback}`, "grade-line"));
        out.appendChild(el("p", `Plan v${res.plan_version}: ${res.reason_text}`, "muted"));
      } else {
        out.appendChild(stamp("rejected", "RETRY"));
        out.appendChild(el("p", "The verifier could not confirm this grade. Not quite — review the cited passage and try again."));
      }
      const next = el("button", quizState.index + 1 < quizState.questions.length ? "Next question" : "Finish quiz");
      next.type = "button";
      next.addEventListener("click", () => { quizState.index += 1; renderQuizCard(); });
      out.appendChild(next);
      card.appendChild(out);
      if (res.saved) await refreshState();
    } catch (_) {
    } finally {
      loading.classList.add("hidden");
      if (saved) {
        btn.textContent = "Checked";
      } else {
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
  const sync = () => btn.setAttribute("aria-pressed", document.documentElement.getAttribute("data-theme") === "dark" ? "true" : "false");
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
renderQuizCard();

document.querySelectorAll(".tabs button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", "false"));
    btn.setAttribute("aria-selected", "true");
    document.querySelectorAll(".tab-content").forEach((c) => c.classList.add("hidden"));
    $(`tab-${btn.dataset.tab}`).classList.remove("hidden");
  });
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
$("probe-btn").addEventListener("click", async () => {
  const btn = $("probe-btn");
  const loading = $("probe-loading");
  btn.disabled = true;
  loading.classList.remove("hidden");
  try {
    const res = await api("/api/probe", { method: "POST" });
    const box = $("probe-result");
    clear(box);
    const card = el("div", undefined, "card scan-result");
    card.appendChild(stamp(res.verdict === "supported" ? "verified" : "rejected",
      res.verdict === "supported" ? "VERIFIED" : "REJECTED"));
    card.appendChild(el("p", `Claim: ${res.claim}`));
    card.appendChild(el("p", `Verdict: ${res.verdict} — ${(res.issues || []).join("; ")}`));
    card.appendChild(citationButton(res.citation));
    box.appendChild(card);
    track(res.run_id);
  } catch (_) {
  } finally {
    btn.disabled = false;
    loading.classList.add("hidden");
  }
});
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
refreshState().catch(() => notice("Could not load your study desk."));
