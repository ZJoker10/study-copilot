"use strict";

const $ = (id) => document.getElementById(id);
let pollTimer = null;
let docLabels = {};
let docQuotes = {};

function docLabel(c) {
  return docLabels[c.doc_id] || c.doc_id;
}
function citationText(c) {
  return `${docLabel(c)}, p. ${c.page}`;
}
function setDocLabels(docs, chunksByDoc) {
  docLabels = {};
  docQuotes = chunksByDoc || {};
  for (const d of docs) {
    const m = /Lecture\s+(\d+)/i.exec(d.title || "");
    docLabels[d.id] = d.is_demo && m ? `Lecture ${m[1]}` : (d.filename || d.title);
  }
}

function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
function el(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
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
function citationButton(c) {
  const b = el("button", citationText(c), "cite");
  b.type = "button";
  b.addEventListener("click", () => {
    $("source-title").textContent = citationText(c);
    $("source-body").textContent = c.quote;
    $("source-modal").showModal();
  });
  return b;
}
function renderState(state) {
  setDocLabels(state.documents || []);
  $("course-title").textContent = state.course.title;
  $("exam-date").textContent = state.course.exam_date ? `Exam: ${state.course.exam_date}` : "";
  clear($("document-list"));
  for (const d of state.documents) {
    const li = el("li", `${d.title} (${d.page_count} pages${d.is_demo ? ", demo" : ""})`);
    $("document-list").appendChild(li);
  }
  if (state.plan) renderPlan(state.plan);
  if (state.questions && state.questions.length) renderQuestions(state.questions);
}
function renderPlan(plan) {
  const box = $("plan-result");
  clear(box);
  box.appendChild(el("h3", `Plan v${plan.version} — ${plan.summary}`));
  if (plan.reason_text) box.appendChild(el("p", `Why it changed: ${plan.reason_text}`));
  if (plan.changes && plan.changes.length) {
    const ul = el("ul");
    for (const c of plan.changes) ul.appendChild(el("li", JSON.stringify(c)));
    box.appendChild(ul);
  }
  for (const day of plan.schedule || []) {
    const card = el("div", undefined, "card");
    card.appendChild(el("strong", `Day ${day.day} (${day.date})`));
    const ul = el("ul");
    for (const item of day.items) ul.appendChild(el("li", `${item.topic}: ${item.minutes} min`));
    card.appendChild(ul);
    box.appendChild(card);
  }
}
function renderQuestions(questions) {
  const box = $("quiz-result");
  clear(box);
  for (const q of questions) {
    const card = el("div", undefined, "card");
    card.appendChild(el("p", q.prompt));
    for (const c of q.citations || []) card.appendChild(citationButton(c));
    const form = el("form");
    const input = el("textarea");
    input.rows = 2;
    input.placeholder = "Your answer";
    const btn = el("button", "Submit answer");
    btn.type = "submit";
    form.appendChild(input);
    form.appendChild(btn);
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      try {
        const res = await api("/api/grade", {
          method: "POST",
          body: JSON.stringify({ question_id: q.id, answer: input.value.trim() }),
        });
        const out = el("div", res.saved
          ? `Grade: ${res.awarded_points}/${res.max_points} — ${res.feedback}. Plan v${res.plan_version}: ${res.reason_text}`
          : `Grade withheld by verifier: ${(res.issues || []).join("; ")}`);
        card.appendChild(out);
        if (res.saved) await refreshState();
      } catch (_) { /* notice already shown */ }
    });
    card.appendChild(form);
    box.appendChild(card);
  }
}
function renderTrace(run) {
  $("trace-status").textContent = `Run ${run.id}: ${run.status}`;
  clear($("trace-list"));
  for (const e of run.events || []) {
    const li = el("li");
    li.appendChild(el("span", `${e.from_agent ? e.from_agent + " → " : ""}${e.agent} · ${e.action} · `));
    const st = el("span", e.status, `status-${e.status}`);
    li.appendChild(st);
    if (e.latency_ms !== null) li.appendChild(el("span", ` (${Math.round(e.latency_ms)} ms)`));
    li.appendChild(el("div", e.summary || "", "muted"));
    if (e.details) {
      const d = el("details");
      d.appendChild(el("summary", "details"));
      d.appendChild(el("pre", JSON.stringify(e.details, null, 2)));
      li.appendChild(d);
    }
    $("trace-list").appendChild(li);
  }
}
function startPolling(runId) {
  if (pollTimer) clearInterval(pollTimer);
  const tick = async () => {
    try {
      const run = await api(`/api/runs/${runId}`);
      renderTrace(run);
      if (run.status !== "running") {
        clearInterval(pollTimer);
        pollTimer = null;
      }
    } catch (_) { clearInterval(pollTimer); pollTimer = null; }
  };
  tick();
  pollTimer = setInterval(tick, 450);
}
function track(runId) {
  if (runId) startPolling(runId);
}
async function refreshState() {
  const state = await api("/api/state");
  renderState(state);
}
function showAnswer(res) {
  const box = $("ask-result");
  clear(box);
  if (res.withheld) { box.appendChild(el("p", `Answer withheld by verifier: ${(res.issues || []).join("; ")}`)); return; }
  box.appendChild(el("p", res.answer || "No answer found."));
  for (const c of res.citations || []) box.appendChild(citationButton(c));
}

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
  try {
    const res = await api("/api/ask", { method: "POST", body: JSON.stringify({ question }) });
    showAnswer(res);
    track(res.run_id);
  } catch (_) {}
});
$("quiz-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    const res = await api("/api/quiz", {
      method: "POST",
      body: JSON.stringify({ count: Number($("quiz-count").value), focus_weak: $("quiz-weak").checked }),
    });
    renderQuestions(res.questions);
    track(res.run_id);
  } catch (_) {}
});
$("plan-btn").addEventListener("click", async () => {
  try { const res = await api("/api/plan", { method: "POST", body: "{}" }); renderPlan(res); track(res.run_id); }
  catch (_) {}
});
$("probe-btn").addEventListener("click", async () => {
  try {
    const res = await api("/api/probe", { method: "POST" });
    const box = $("probe-result");
    clear(box);
    box.appendChild(el("p", `Claim: ${res.claim}`));
    box.appendChild(el("p", `Verdict: ${res.verdict} — ${(res.issues || []).join("; ")}`));
    box.appendChild(citationButton(res.citation));
    track(res.run_id);
  } catch (_) {}
});
$("upload-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const file = $("upload-file").files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  try {
    const res = await fetch("/api/upload", { method: "POST", body: fd, credentials: "same-origin" });
    const data = await res.json();
    if (!res.ok) { notice(data.error.message); return; }
    await refreshState();
  } catch (err) { notice(String(err)); }
});
$("course-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("/api/courses", {
      method: "POST",
      body: JSON.stringify({ title: $("course-title-input").value.trim(), exam_date: $("exam-date-input").value || null }),
    });
    await refreshState();
  } catch (_) {}
});
$("reset-btn").addEventListener("click", async () => {
  try { await api("/api/reset", { method: "POST" }); await refreshState(); } catch (_) {}
});
$("close-modal").addEventListener("click", () => $("source-modal").close());
refreshState().catch(() => notice("Could not load initial state."));
