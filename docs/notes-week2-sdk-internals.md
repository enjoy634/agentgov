# Week 2 SDK internals — runtime adapter design notes

Source: installed `openhands-sdk` / `openhands-tools` 1.69.0 (`.venv/Lib/site-packages/openhands/...`),
read on 2026-12-15. File references below are relative to `openhands/sdk/` unless stated otherwise.
The Docker runtime section also uses the Agent Server README from the upstream repository; the
Agent Server package is **not installed** in our current `agent` extra.

## 1. Conversation and agent loop

- `conversation/conversation.py`: the `Conversation` factory returns `LocalConversation` when
  `workspace` is a path / `LocalWorkspace`, and `RemoteConversation` when it is a `RemoteWorkspace`.
  `RemoteConversation` rejects `persistence_dir`.
- `conversation/impl/local_conversation.py`:
  - `send_message()` only enqueues a user message (it returns without waiting for the run).
  - `run()` calls `_run()`, which loops calling `agent.step(...)` until the execution status is
    `FINISHED`, `PAUSED`, `STUCK`, `ERROR`, or `WAITING_FOR_CONFIRMATION`.
  - Stops can also happen on `max_iteration_per_run` or `max_budget_per_run`.
  - State lives in `ConversationState` (`conversation/state.py`) with a `ConversationExecutionStatus`
    enum: `IDLE`, `RUNNING`, `PAUSED`, `WAITING_FOR_CONFIRMATION`, `FINISHED`, `ERROR`, `STUCK`,
    `DELETING`.
  - `LocalConversation` requires a `LocalWorkspace` (assertion in `__init__`); Docker/Kubernetes
    isolation is not a `LocalWorkspace` variant — it uses the Remote/Agent Server path (section 5).
- `agent/agent.py` — one `step`:
  1. If unmatched actions exist, execute them and return (this is the “implicit confirmation”
     continuation path).
  2. Otherwise prepare messages, call the LLM, parse tool calls and emit `ActionEvent`s.
  3. Ask for confirmation / security analysis when enabled.
  4. Execute the action batch and emit observations; mark `FINISHED` on a finish action.

## 2. Where tool calls can be intercepted

Verified interception points, in order of preference for AgentGov:

### 2.1 PreToolUse hooks (per action, fail-open by default)

- `hooks/conversation_hooks.py`: a hook processor sees each `ActionEvent` as it is emitted. For
  `PreToolUse`, it runs matching hooks with the tool name and the action's model dump.
- A blocking hook sets `state.block_action(action_id, reason)`.
  `_ActionBatch.emit()` (`agent/agent.py`) then emits a `UserRejectObservation` instead of executing
  the tool. So hooks can block an individual action before its tool runs.
- **Blocking semantics are specific** (`hooks/executor.py` docstring):
  - exit code `2` (or JSON `{"decision": "deny"}`) blocks;
  - any other non-zero exit code is a **non-blocking** error — the action still runs;
  - invalid/unparseable hook output falls open to allow.
- Async hooks are **not** blocking for `PreToolUse` (manager logs a warning). Enforcement hooks must
  be synchronous and must exit with code 2 / decision deny.
- Implication: these hooks are useful as an enforcement hook for AgentGov, but their fail-open
  behavior means we must not treat “hook didn't block” as proof of policy approval. Prefer evaluating
  policy in our gateway and using hooks as one enforcement layer among others, with explicit tests
  for exit-code and parse-error behavior.

### 2.2 Confirmation policy + security analyzer (batch-level)

- `conversation/state.py` holds `confirmation_policy` (default `NeverConfirm`) and optional
  `security_analyzer` (`None` by default).
- `security/confirmation_policy.py` provides `AlwaysConfirm`, `NeverConfirm`, and `ConfirmRisky`
  (threshold default `HIGH`, `confirm_unknown=True`).
- `agent/agent.py::_analyze_for_confirmation` uses the analyzer's `analyze_actions(...)`; without an
  analyzer every action gets `SecurityRisk.UNKNOWN` and a `SecurityAnalysisEvent` is only emitted
  when an analyzer exists.
- `_set_confirmation_status` sets `WAITING_FOR_CONFIRMATION` if **any** action's risk satisfies
  `should_confirm(...)`.
- `run()`'s docstring and code confirm the flow: the first call creates actions and stops; a later
  call “executes pending actions (implicit confirmation)”. There is no partial-approval API:
  `reject_pending_actions()` rejects **all** unmatched actions, and the run loop executes the whole
  pending batch once confirmation is granted.
- Implication for AgentGov's per-action policy (`allow` / `require_approval` / `deny`):
  - the native confirmation path gives us an interrupt point for approvals, but not per-action
    selective execution by itself;
  - per-action deny/approval must be enforced via PreToolUse hooks, a wrapper around tool execution,
    or splitting the batch — decide in Week 3 after testing how our gateway receives pending actions.
  - `conversation.execute_tool(...)` explicitly bypasses the agent loop and confirmation; do not use
    it for untrusted actions.
- The `security_analyzer` can be custom (there are LLM and shell-based analyzers in
  `security/`). Risk levels can be derived deterministically or by an LLM; policy stays separate.

### 2.3 Other observations

- Hooks also exist for `UserPromptSubmit`, `PostToolUse`, `SessionStart`, `SessionEnd`, and `Stop`.
  Only `PreToolUse` can block actions; `PostToolUse` cannot.
- A blocked action becomes a rejection observation the agent sees; the agent may retry with different
  arguments. Therefore “blocked once” is not “forever blocked”: audit and policy must treat each
  action, and possibly retries, separately.
- `ActionEvent` carries `tool_name`, `tool_call_id`, `llm_response_id`, `action` (pydantic model),
  `security_risk`, and `summary`. This is the structured data our policy engine should evaluate —
  never model text.

## 3. Events, callbacks, and streaming

- Callbacks receive SDK `Event` objects. `event.model_dump_json()` serializes them (verified in our
  Week 1 hello run). The callback chain is assembled in `LocalConversation.__init__`:
  visualizer → default persistence callback → caller-supplied callbacks → internal tracking helpers.
  The SDK persists the event before user callbacks run (comment: “no subscriber is told about an
  event that is not on disk yet”).
- Callbacks are part of the event-emission path under the conversation state lock; they must not do
  slow blocking I/O. Our adapter should hand events to a queue / background DB or SSE dispatcher
  rather than writing synchronously inside the callback.
- Observed event kinds in the hello trace: `SystemPromptEvent`, `MessageEvent`, `ActionEvent`,
  `ObservationEvent`. The SDK also defines `AgentErrorEvent`, `ConversationErrorEvent`,
  `SecurityAnalysisEvent`, `HookExecutionEvent`, `InterruptEvent`, `MessageEvent`,
  `ConversationStateUpdateEvent`, and others under `event/`.
- Suggested normalized gateway event record (for our DB and SSE):
  - `id`, `session_id`, `sequence`, `kind` (SDK `kind` string), `source` (SDK `source`),
    `timestamp`, `payload` (full JSON; API can filter to a compact projection later).
  - SSE `id` should be our durable `sequence` so `Last-Event-ID` can replay missed events.
  - Do not rely on SDK event JSON schema as our public API contract; keep the full payload but
    present a stable subset to clients and note the SDK version.
- The SDK emits many fine-grained events; our UI/event API should distinguish message / action /
  observation / error / status events rather than exposing every internal event equally.

## 4. Persistence and resume

- `conversation/state.py::ConversationState.create`:
  - if `base_state.json` exists under the persistence directory, it validates the conversation id,
    loads the persisted state, attaches an `EventLog`, rebuilds the cached view, and checks that the
    provided agent's tools match the persisted agent (other agent settings can be changed);
  - otherwise it creates a fresh state and writes an initial `base_state.json` snapshot;
  - without `persistence_dir` it falls back to an in-memory file store (not durable across runs).
- On-disk layout (`conversation/persistence_const.py`, `conversation/event_store.py`):
  - `base_state.json` — state snapshot; **secrets are redacted unless a cipher is supplied**
    (`_save_base_state` warns about this);
  - `events/event-{idx:05d}-{event_id}.json` — one JSON file per event, with a lock file for
    concurrent writers. The append path uses file locking; the SDK notes flock is unreliable on NFS.
  - Observation/artifact files may live under an observations directory.
- Implications for our gateway:
  - Store platform session metadata (project, status, timestamps, totals, SDK conversation id,
    persistence directory, workspace directory) in our database.
  - Use the SDK persistence directory for resuming a conversation after a gateway restart; recreate
    the conversation with the same `conversation_id` and persistence directory. Use our own
    `session_events` table for API history/SSE so the public contract is stable.
  - Keep the persistence directory outside the agent's workspace (or otherwise protected); state
    snapshots can include prompts and workspace paths. Never put provider API keys into the workspace
    or a persisted agent's secrets without a cipher.
  - Confirm the `ConversationID` type/format in the adapter tests (we will store it separately from
    our own session id rather than assuming they are interchangeable).

## 5. Docker / Kubernetes workspace path

- The SDK README states agents can use the local machine or ephemeral Docker/Kubernetes workspaces
  via the **Agent Server**. Source layout checked in the upstream repository:
  `openhands-agent-server/openhands/agent_server/` (REST API, WebSocket, conversation registry,
  persistence, auth, hooks, `docker_runtime/` with provisioning/registry/proxy, `docker/` image
  builder, etc.).
- Agent Server README describes a REST + WebSocket server with local storage, optional session API
  key auth, webhooks, and conversation lifecycle management; Docker runtime containers are
  provisioned per conversation. `ConversationRequest` has `ConversationContainerOptions` with
  `memory`, `cpus`, and `browser` settings applied by the Docker runtime.
- Client side: `RemoteWorkspace(host=..., working_dir=..., api_key=...)` +
  `RemoteConversation` (chosen automatically by the `Conversation` factory).
- The Agent Server is a **separate package** and is not in our current `agent` extra. Our local
  machine also has no Docker yet. Week 3 prerequisites:
  1. install WSL2 + Docker Desktop (or an alternative container runtime);
  2. add/pin the Agent Server package or image matching SDK 1.69.0;
  3. verify auth (`SESSION_API_KEY`), workspace mounts, network policy, and resource limits;
  4. confirm how hooks/policy enforcement behave on the remote path, and how events stream over the
     WebSocket for our SSE bridge.
- Do not assume Kubernetes support works until we verify the upstream manifests/code. For this
  project the primary sandbox target is Docker; Kubernetes is optional.
- Week 2 deliberately implements the **local runtime path only** so session APIs and tests can be
  built without Docker. The adapter interface must make the remote path swappable.

## 6. Design decisions for the Week 2 runtime adapter

1. Define an internal `SessionRuntime` protocol (start, send_message, run, stop, subscribe/close) and
   wrap the SDK behind it. API routes depend on the protocol, not directly on SDK classes.
2. Use `LocalConversation` with a per-session `LocalWorkspace`, `persistence_dir`, and a stable
   conversation id for the first implementation. Later switch to `RemoteConversation` for Docker
   isolation without changing the API layer.
3. Register a callback that normalizes and queues events; a dispatcher writes them to
   `session_events` and fans them out to SSE subscribers. Never do synchronous DB/network work
   inside the SDK callback.
4. Map SDK execution status to our session status explicitly. Keep `WAITING_FOR_CONFIRMATION` in the
   mapping even though approvals are implemented in Week 3.
5. Keep all model/provider credentials outside the workspace; pass them to the SDK as secret values
   only where needed, and plan cipher-protected persistence or ephemeral secrets for Week 3.
6. Use fake runtime objects for API/SSE tests so CI does not call a real LLM. Run a small real SDK +
   DeepSeek smoke test manually (env-gated) rather than in CI.

## 7. Open questions for Week 3

- How to enforce per-action approval with the SDK's batch-level confirmation (hooks, wrapper, or a
  custom agent/tool layer) while keeping fail-closed guarantees.
- Agent Server auth and tenant isolation: one server per deployment vs. per project, and how to keep
  provider keys out of the container.
- Container network policy and mount layout; which directories are persisted and for how long.
- How hook configurations and events from Agent Server map into the gateway's audit store.
- Resource enforcement (memory/CPU/time/concurrency) and budget accounting across interrupts/resumes.
