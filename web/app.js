"use strict";

const HIDDEN_EVENT_KINDS = new Set([
  "ConversationStateUpdateEvent",
  "SystemPromptEvent",
  "TokenEvent",
  "LLMCompletionLogEvent",
]);

const state = {
  apiKey: "",
  me: null,
  projects: [],
  projectId: null,
  sessions: [],
  currentSessionId: null,
  currentSession: null,
  lastSequence: 0,
  seenSequences: new Set(),
  approvals: [],
  evalReports: [],
  pollTimer: null,
  polling: false,
};

const els = {};

function $(id) {
  return document.getElementById(id);
}

function el(tag, className = "", text = null) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== null && text !== undefined) node.textContent = String(text);
  return node;
}

function showError(error) {
  const message = error instanceof Error ? error.message : String(error);
  els.error.textContent = message;
  els.error.hidden = false;
}

function clearError() {
  els.error.hidden = true;
  els.error.textContent = "";
}

function setConnection(text, ok) {
  els.connection.textContent = text;
  els.connection.classList.toggle("ok", Boolean(ok));
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
}

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (state.apiKey) headers.set("Authorization", `Bearer ${state.apiKey}`);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, { ...options, headers });
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    if (data && data.detail) {
      detail =
        typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    }
    throw new Error(detail);
  }
  return data;
}

function contentText(content) {
  if (!Array.isArray(content)) return "";
  return content
    .filter((part) => part && part.type === "text" && typeof part.text === "string")
    .map((part) => part.text)
    .join("\n");
}

function approvalActionText(action) {
  const tool = action.tool_name || "tool";
  const effect = action.effect ? ` [${action.effect}]` : "";
  let detail = "";
  if (action.action && typeof action.action === "object") {
    detail =
      action.action.command ||
      action.action.path ||
      action.action.summary ||
      "";
  }
  if (!detail) detail = action.summary || "";
  const reason = action.reason ? `\n  rule: ${action.reason}` : "";
  return `${tool}${effect}: ${detail}${reason}`;
}

function eventNode(event) {
  if (HIDDEN_EVENT_KINDS.has(event.kind)) return null;
  const payload = event.payload || {};
  let title = "event";
  let category = "other";
  let body = "";
  let source = event.source || "";

  switch (event.kind) {
    case "MessageEvent": {
      const message = payload.llm_message || {};
      body =
        contentText(message.content) ||
        contentText(payload.content) ||
        JSON.stringify(payload).slice(0, 2000);
      title = event.source === "user" ? "user" : "agent";
      category =
        event.source === "user" ? "message user" : "message agent";
      source = "";
      break;
    }
    case "ActionEvent": {
      const action = payload.action || {};
      const tool = payload.tool_name || "tool";
      const parts = [];
      if (payload.summary) parts.push(payload.summary);
      if (action.command) parts.push(`$ ${action.command}`);
      else if (action.path) parts.push(action.path);
      if (action.kind) parts.push(action.kind);
      title = "action";
      category = "action";
      source = tool;
      body = parts.join("\n") || JSON.stringify(action).slice(0, 2000);
      break;
    }
    case "ObservationEvent":
    case "UserRejectObservation": {
      const observation = payload.observation || {};
      body =
        contentText(observation.content) ||
        contentText(payload.content) ||
        JSON.stringify(observation).slice(0, 2000);
      title = event.kind === "UserRejectObservation" ? "rejected" : "observation";
      category =
        event.kind === "UserRejectObservation" ? "error" : "observation";
      source = payload.tool_name || event.source || "";
      break;
    }
    case "session_status": {
      title = "status";
      category = "status";
      body = payload.status || "";
      break;
    }
    case "usage": {
      title = "usage";
      category = "usage";
      const prompt = payload.prompt_tokens ?? 0;
      const completion = payload.completion_tokens ?? 0;
      const cost = Number(payload.cost_usd || 0).toFixed(6);
      body = `${prompt} in / ${completion} out tokens · $${cost}`;
      break;
    }
    case "policy_denied": {
      title = "policy denied";
      category = "error policy_denied";
      const actions = (payload.actions || [])
        .map((action) => `- ${approvalActionText(action)}`)
        .join("\n");
      body = `${payload.reason || "Denied by policy"}\n${actions}`;
      break;
    }
    case "approval_required": {
      title = "approval required";
      category = "approval";
      const actions = (payload.actions || [])
        .map((action) => `- ${approvalActionText(action)}`)
        .join("\n");
      body = `${payload.reason || "Policy requires approval"}\n${actions}`;
      break;
    }
    case "approval_decided": {
      title = "approval decided";
      category = "approval";
      body = `status: ${payload.status || "unknown"}`;
      if (payload.reason) body += `\nreason: ${payload.reason}`;
      if (payload.decided_by) body += `\ndecided by: ${payload.decided_by}`;
      break;
    }
    case "runtime_error": {
      title = "runtime error";
      category = "error";
      body = `${payload.type || "Error"}: ${payload.message || ""}`;
      break;
    }
    default: {
      title = event.kind || "event";
      body = JSON.stringify(payload, null, 2).slice(0, 3000);
      break;
    }
  }

  const node = el("div", `event ${category}`);
  const head = el("div", "event-head");
  head.append(el("span", "badge", title));
  if (source) head.append(el("span", "muted small", source));
  head.append(el("span", "sequence", `#${event.sequence}`));
  node.append(head);
  const bodyNode = el("div", "event-body");
  bodyNode.append(el("pre", "", body));
  node.append(bodyNode);
  return node;
}

let timelineEmpty = null;

function showTimelineMessage(message) {
  timelineEmpty = el("div", "timeline-empty", message);
  els.timeline.append(timelineEmpty);
}

function appendTimelineEvent(event) {
  const node = eventNode(event);
  if (!node) return;
  if (timelineEmpty) {
    timelineEmpty.remove();
    timelineEmpty = null;
  }
  const atBottom =
    els.timeline.scrollHeight - els.timeline.scrollTop - els.timeline.clientHeight < 100;
  els.timeline.append(node);
  if (atBottom) els.timeline.scrollTop = els.timeline.scrollHeight;
}

function clearTimeline(message = "No events yet.") {
  els.timeline.replaceChildren();
  timelineEmpty = null;
  showTimelineMessage(message);
}

function updateSelectedSessionHeader() {
  const session = state.currentSession;
  if (!session) {
    els.sessionTitle.textContent = "No session selected";
    els.sessionMeta.textContent = state.currentSessionId ? "Loading session..." : "";
    els.sendButton.disabled = true;
    els.stopButton.disabled = true;
    return;
  }
  els.sessionTitle.textContent = session.title || "Untitled session";
  const parts = [
    `id: ${session.id}`,
    `status: ${session.status}`,
    `tokens: ${session.prompt_tokens ?? 0}/${session.completion_tokens ?? 0}`,
    `cost: $${Number(session.cost_usd || 0).toFixed(6)}`,
  ];
  els.sessionMeta.textContent = parts.join(" · ");
  const waiting = session.status === "waiting_for_confirmation";
  const running = session.status === "running";
  els.sendButton.disabled = waiting || running;
  els.stopButton.disabled = session.status !== "running";
}

function renderSessionList() {
  els.sessionList.replaceChildren();
  if (!state.sessions.length) {
    els.sessionList.append(
      el("li", "empty", state.projectId ? "No sessions in this project yet." : "Select a project.")
    );
    return;
  }
  for (const session of state.sessions) {
    const li = el("li");
    const button = el("button", "session-button");
    button.type = "button";
    if (session.id === state.currentSessionId) button.classList.add("active");
    button.append(el("span", "session-title", session.title || "Untitled session"));
    button.append(el("span", "session-status", session.status || "unknown"));
    button.addEventListener("click", () => {
      selectSession(session.id).catch(showError);
    });
    li.append(button);
    els.sessionList.append(li);
  }
}

async function refreshSessions() {
  if (!state.projectId) return;
  const sessions = await api(
    `/api/v1/projects/${encodeURIComponent(state.projectId)}/sessions?limit=100`
  );
  state.sessions = sessions;
  renderSessionList();
}

function renderApprovals() {
  els.approvals.replaceChildren();
  if (!state.me) {
    els.approvals.append(
      el("p", "muted small", "Connect to see pending approvals.")
    );
    return;
  }
  if (!state.approvals.length) {
    els.approvals.append(el("p", "muted small", "No pending approvals."));
    return;
  }
  for (const approval of state.approvals) {
    const card = el("div", "approval-card");
    card.append(el("h3", "", `Approval ${approval.id.slice(0, 8)}`));
    const session = state.sessions.find((item) => item.id === approval.session_id);
    const meta = el(
      "div",
      "muted small",
      `session ${session ? session.title || session.id : approval.session_id} · ${formatDate(
        approval.created_at
      )}`
    );
    card.append(meta);
    for (const action of approval.actions || []) {
      card.append(el("div", "approval-actions", approvalActionText(action)));
    }
    if (approval.reason) card.append(el("div", "muted small", approval.reason));
    const row = el("div", "button-row");
    const approve = el("button", "", "Approve");
    approve.type = "button";
    approve.addEventListener("click", () => {
      decideApproval(approval.id, "approve").catch(showError);
    });
    const reject = el("button", "danger", "Reject");
    reject.type = "button";
    reject.addEventListener("click", () => {
      decideApproval(approval.id, "reject").catch(showError);
    });
    row.append(approve, reject);
    card.append(row);
    els.approvals.append(card);
  }
}

async function refreshApprovals() {
  if (!state.projectId) {
    state.approvals = [];
    renderApprovals();
    return;
  }
  state.approvals = await api(
    `/api/v1/projects/${encodeURIComponent(state.projectId)}/approvals?status=pending`
  );
  renderApprovals();
}

async function refreshSelectedSession() {
  if (!state.currentSessionId || !state.projectId) return;
  const sessionId = state.currentSessionId;
  const base = `/api/v1/projects/${encodeURIComponent(state.projectId)}/sessions/${encodeURIComponent(
    sessionId
  )}`;
  const [session, events] = await Promise.all([
    api(base),
    api(`${base}/events?after=${state.lastSequence}&limit=500`),
  ]);
  if (state.currentSessionId !== sessionId) return;
  state.currentSession = session;
  updateSelectedSessionHeader();
  for (const event of events) {
    if (state.seenSequences.has(event.sequence)) continue;
    state.seenSequences.add(event.sequence);
    state.lastSequence = Math.max(state.lastSequence, event.sequence);
    appendTimelineEvent(event);
  }
}

async function loadProjectData() {
  if (!state.projectId) {
    state.sessions = [];
    state.approvals = [];
    renderSessionList();
    renderApprovals();
    return;
  }
  await Promise.all([refreshSessions(), refreshApprovals()]);
}

function populateProjects() {
  els.projectSelect.replaceChildren();
  if (!state.projects.length) {
    const option = el("option", "", "No projects");
    option.value = "";
    els.projectSelect.append(option);
    els.projectSelect.disabled = true;
    state.projectId = null;
    els.projectId.textContent = "Create a project via POST /api/v1/projects first.";
    return;
  }
  for (const project of state.projects) {
    const option = el("option", "", project.name || project.id);
    option.value = project.id;
    els.projectSelect.append(option);
  }
  els.projectSelect.disabled = !(state.me && state.me.is_admin);
  state.projectId = state.projects[0].id;
  els.projectSelect.value = state.projectId;
  els.projectId.textContent =
    state.me && !state.me.is_admin
      ? `Project-key scope: ${state.projectId}`
      : `${state.projects.length} project(s) available`;
}

async function changeProject() {
  state.projectId = els.projectSelect.value || null;
  state.currentSessionId = null;
  state.currentSession = null;
  state.lastSequence = 0;
  state.seenSequences = new Set();
  updateSelectedSessionHeader();
  clearTimeline("Select or create a session to see its timeline.");
  clearError();
  try {
    await loadProjectData();
  } catch (error) {
    showError(error);
  }
}

async function selectSession(sessionId) {
  if (state.currentSessionId === sessionId) return;
  state.currentSessionId = sessionId;
  state.currentSession = null;
  state.lastSequence = 0;
  state.seenSequences = new Set();
  clearTimeline("Loading events...");
  updateSelectedSessionHeader();
  renderSessionList();
  try {
    await refreshSelectedSession();
  } catch (error) {
    showError(error);
  }
}

async function decideApproval(approvalId, decision) {
  const base = `/api/v1/projects/${encodeURIComponent(
    state.projectId
  )}/approvals/${encodeURIComponent(approvalId)}/${decision}`;
  const body =
    decision === "reject"
      ? JSON.stringify({ reason: "Rejected from console" })
      : JSON.stringify({});
  clearError();
  await api(base, { method: "POST", body });
  await Promise.all([
    refreshApprovals(),
    refreshSelectedSession(),
    refreshSessions(),
  ]);
}

async function sendMessage(event) {
  event.preventDefault();
  if (!state.currentSessionId) {
    showError("Select a session first.");
    return;
  }
  const text = els.messageText.value.trim();
  if (!text) return;
  clearError();
  try {
    await api(
      `/api/v1/projects/${encodeURIComponent(
        state.projectId
      )}/sessions/${encodeURIComponent(state.currentSessionId)}/messages`,
      { method: "POST", body: JSON.stringify({ text }) }
    );
    els.messageText.value = "";
    await refreshSelectedSession();
  } catch (error) {
    showError(error);
  }
}

async function stopSession() {
  if (!state.currentSessionId) return;
  clearError();
  try {
    await api(
      `/api/v1/projects/${encodeURIComponent(
        state.projectId
      )}/sessions/${encodeURIComponent(state.currentSessionId)}/stop`,
      { method: "POST" }
    );
    await refreshSelectedSession();
  } catch (error) {
    showError(error);
  }
}

async function createSession(event) {
  event.preventDefault();
  if (!state.projectId) {
    showError("Select a project first.");
    return;
  }
  const title = els.newSessionTitle.value.trim() || "Console session";
  clearError();
  try {
    const session = await api(
      `/api/v1/projects/${encodeURIComponent(state.projectId)}/sessions`,
      { method: "POST", body: JSON.stringify({ title }) }
    );
    els.newSessionTitle.value = "";
    state.currentSessionId = null;
    await refreshSessions();
    await selectSession(session.id);
  } catch (error) {
    showError(error);
  }
}

function setTab(tab) {
  els.sessionsView.hidden = tab !== "sessions";
  els.evalsView.hidden = tab !== "evals";
  els.tabSessions.classList.toggle("active", tab === "sessions");
  els.tabEvals.classList.toggle("active", tab === "evals");
  if (tab === "evals") {
    loadEvalReports().catch(showError);
  }
}

async function connect(event) {
  event.preventDefault();
  const key = els.apiKey.value.trim();
  if (!key) {
    showError("Enter an API key.");
    return;
  }
  state.apiKey = key;
  stopPolling();
  try {
    const me = await api("/api/v1/auth/me");
    state.me = me;
    sessionStorage.setItem("agentgov-api-key", key);
    clearError();
    setConnection(`${me.is_admin ? "admin" : me.role} · connected`, true);
    els.tabEvals.hidden = !me.is_admin;
    if (me.is_admin) {
      state.projects = await api("/api/v1/projects");
    } else {
      state.projects = [{ id: me.project_id, name: me.project_id }];
    }
    populateProjects();
    state.currentSessionId = null;
    state.currentSession = null;
    state.lastSequence = 0;
    state.seenSequences = new Set();
    updateSelectedSessionHeader();
    clearTimeline("Select or create a session to see its timeline.");
    await loadProjectData();
    if (me.is_admin) {
      els.tabEvals.hidden = false;
      await loadEvalReports();
    } else {
      setTab("sessions");
    }
    startPolling();
  } catch (error) {
    state.me = null;
    state.apiKey = "";
    sessionStorage.removeItem("agentgov-api-key");
    setConnection("Not connected", false);
    stopPolling();
    showError(error);
  }
}

function populateEvalSelects() {
  const reports = state.evalReports;
  for (const select of [els.evalLeft, els.evalRight]) {
    select.replaceChildren();
    for (const report of reports) {
      const option = el(
        "option",
        "",
        `${report.dataset_name} v${report.dataset_version} · ${report.run_id} · ${report.passed}/${report.total_tasks}`
      );
      option.value = report.filename;
      select.append(option);
    }
  }
  if (!reports.length) {
    els.evalsHint.textContent = "No evaluation reports found in the reports directory.";
    els.evalCompare.disabled = true;
  } else {
    els.evalsHint.textContent =
      "Reports are read from the server's reports/ directory (admin only).";
    els.evalCompare.disabled = false;
    if (reports.length >= 2) {
      els.evalLeft.value = reports[1].filename;
      els.evalRight.value = reports[0].filename;
    } else {
      els.evalLeft.value = reports[0].filename;
      els.evalRight.value = reports[0].filename;
    }
  }
}

async function loadEvalReports() {
  if (!state.me || !state.me.is_admin) return;
  state.evalReports = await api("/api/v1/eval-reports");
  populateEvalSelects();
}

function appendReportCard(label, report) {
  const meta = report.metadata;
  const summary = report.summary;
  const card = el("div", "report-card");
  card.append(el("h4", "", label));
  card.append(
    el(
      "div",
      "value",
      `${summary.passed}/${summary.total_tasks} passed (${(summary.pass_rate * 100).toFixed(
        1
      )}%)`
    )
  );
  card.append(
    el(
      "div",
      "detail",
      `${meta.dataset_name} v${meta.dataset_version} · ${meta.model || "unknown model"} · ${meta.run_id}`
    )
  );
  card.append(
    el(
      "div",
      "detail",
      `cost $${summary.cost_usd.toFixed(6)} · tokens ${summary.prompt_tokens}/${summary.completion_tokens} · mean ${summary.mean_task_seconds.toFixed(2)}s`
    )
  );
  return card;
}

function renderEvalDiff(left, right) {
  const container = els.evalResult;
  container.replaceChildren();

  const leftMap = new Map(left.results.map((result) => [result.task_id, result]));
  const rightMap = new Map(right.results.map((result) => [result.task_id, result]));
  const leftPassed = left.summary.passed;
  const rightPassed = right.summary.passed;

  const grid = el("div", "summary-grid");
  grid.append(appendReportCard("Left", left), appendReportCard("Right", right));
  const delta = el("div", "report-card");
  delta.append(el("h4", "", "Delta (right - left)"));
  const passDelta = rightPassed - leftPassed;
  delta.append(
    el(
      "div",
      "value",
      `${passDelta >= 0 ? "+" : ""}${passDelta} passing task(s)`
    )
  );
  delta.append(
    el(
      "div",
      "detail",
      `cost ${(right.summary.cost_usd - left.summary.cost_usd >= 0 ? "+" : "")}$${(
        right.summary.cost_usd - left.summary.cost_usd
      ).toFixed(6)} · prompt tokens ${
        right.summary.prompt_tokens - left.summary.prompt_tokens
      }`
    )
  );
  grid.append(delta);
  container.append(grid);

  if (left.metadata.dataset_sha256 !== right.metadata.dataset_sha256) {
    container.append(
      el(
        "div",
        "warning",
        "The two reports use different dataset hashes; the comparison may not be like-for-like."
      )
    );
  }

  const ids = Array.from(new Set([...leftMap.keys(), ...rightMap.keys()])).sort();
  const changed = [];
  let improved = 0;
  let regressed = 0;
  for (const id of ids) {
    const l = leftMap.get(id);
    const r = rightMap.get(id);
    const leftStatus = l ? l.status : "missing";
    const rightStatus = r ? r.status : "missing";
    if (leftStatus === rightStatus) continue;
    let change = "changed";
    if (l && r) {
      const wasPassed = l.status === "passed";
      const isPassed = r.status === "passed";
      if (!wasPassed && isPassed) {
        change = "improved";
        improved += 1;
      } else if (wasPassed && !isPassed) {
        change = "regressed";
        regressed += 1;
      }
    } else if (!l) {
      change = "added";
    } else {
      change = "removed";
    }
    changed.push({ id, leftStatus, rightStatus, change, l, r });
  }

  container.append(
    el(
      "h3",
      "",
      `Changed tasks: ${changed.length} (${improved} improved, ${regressed} regressed)`
    )
  );
  if (!changed.length) {
    container.append(el("p", "empty", "No task status changes between these runs."));
    return;
  }
  const table = el("table", "data-table");
  const head = el("tr");
  for (const heading of ["Task", "Left", "Right", "Change", "Cost delta"]) {
    head.append(el("th", "", heading));
  }
  table.append(head);
  for (const row of changed) {
    const tr = el("tr");
    tr.append(el("td", "", row.id));
    tr.append(el("td", "", row.leftStatus));
    tr.append(el("td", "", row.rightStatus));
    tr.append(el("td", `change-${row.change}`, row.change));
    const leftCost = row.l ? Number(row.l.cost_usd || 0) : 0;
    const rightCost = row.r ? Number(row.r.cost_usd || 0) : 0;
    const deltaCost = rightCost - leftCost;
    tr.append(
      el("td", "", `${deltaCost >= 0 ? "+" : ""}$${deltaCost.toFixed(6)}`)
    );
    table.append(tr);
  }
  container.append(table);
}

async function compareEvalReports() {
  const leftName = els.evalLeft.value;
  const rightName = els.evalRight.value;
  if (!leftName || !rightName) {
    showError("Select two reports to compare.");
    return;
  }
  clearError();
  els.evalResult.replaceChildren(el("p", "empty", "Loading reports..."));
  try {
    const [left, right] = await Promise.all([
      api(`/api/v1/eval-reports/${encodeURIComponent(leftName)}`),
      api(`/api/v1/eval-reports/${encodeURIComponent(rightName)}`),
    ]);
    renderEvalDiff(left, right);
  } catch (error) {
    els.evalResult.replaceChildren();
    showError(error);
  }
}

async function tick() {
  if (!state.apiKey || !state.projectId || state.polling) return;
  state.polling = true;
  try {
    await Promise.all([
      refreshSessions(),
      refreshApprovals(),
      refreshSelectedSession(),
    ]);
  } catch (error) {
    showError(error);
  } finally {
    state.polling = false;
  }
}

function startPolling() {
  if (state.pollTimer) clearInterval(state.pollTimer);
  state.pollTimer = setInterval(() => {
    tick().catch(showError);
  }, 2500);
}

function stopPolling() {
  if (state.pollTimer) clearInterval(state.pollTimer);
  state.pollTimer = null;
}

function init() {
  const ids = [
    "api-key",
    "connect-form",
    "connection",
    "error",
    "tab-sessions",
    "tab-evals",
    "sessions-view",
    "evals-view",
    "project-select",
    "project-id",
    "new-session-form",
    "new-session-title",
    "session-list",
    "session-title",
    "session-meta",
    "stop-button",
    "timeline",
    "message-form",
    "message-text",
    "send-button",
    "approvals",
    "eval-left",
    "eval-right",
    "eval-compare",
    "evals-hint",
    "eval-result",
  ];
  for (const id of ids) {
    els[id.replace(/-([a-z])/g, (_, char) => char.toUpperCase())] = $(id);
  }

  els.connectForm.addEventListener("submit", (event) => {
    connect(event).catch(showError);
  });
  els.tabSessions.addEventListener("click", () => setTab("sessions"));
  els.tabEvals.addEventListener("click", () => setTab("evals"));
  els.projectSelect.addEventListener("change", () => {
    changeProject().catch(showError);
  });
  els.newSessionForm.addEventListener("submit", (event) => {
    createSession(event).catch(showError);
  });
  els.messageForm.addEventListener("submit", (event) => {
    sendMessage(event).catch(showError);
  });
  els.stopButton.addEventListener("click", () => {
    stopSession().catch(showError);
  });
  els.evalCompare.addEventListener("click", () => {
    compareEvalReports().catch(showError);
  });

  clearTimeline("Connect and select a session to see its timeline.");
  updateSelectedSessionHeader();
  renderSessionList();
  renderApprovals();

  const savedKey = sessionStorage.getItem("agentgov-api-key");
  if (savedKey) {
    els.apiKey.value = savedKey;
    els.connectForm.requestSubmit();
  }
}

document.addEventListener("DOMContentLoaded", init);
