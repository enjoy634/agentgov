# Week 2 summary — Runtime MVP

Date: 2026-12-15. Accelerated: checklist days 1–5 were completed on the same real day under the
working-cadence acceleration rule in [roadmap.md](roadmap.md). All timestamps are real.

## Delivered

- `sessions` / `session_events` models scoped to projects, migration `0002_create_sessions`
  (upgrade and downgrade verified).
- Repository helpers for project scoping, per-session event sequence ordering, and history pagination.
- Runtime adapter:
  - `LocalSdkRuntime` wraps OpenHands SDK conversations in worker threads with lazy SDK imports and
    an ordered event/status pump; conversations use the SDK persistence directory with
    `delete_on_close=False`;
  - `RuntimeEvent` normalization decouples our event API from the SDK event schema;
  - `FakeRuntime` provides a deterministic backend for API/UI tests without model calls.
- Event services: recorder that persists events/status changes, in-process SSE hub, and a stream
  generator that replays stored events then follows live ones.
- Session API under `/api/v1/projects/{project_id}/sessions`: create, list, detail, send message,
  stop, event history, and SSE stream with `Last-Event-ID` replay.
- Configuration for LLM credentials (`.env`), runtime backend selection, and workspace/state roots.
  README updates and [Week 2 SDK internals notes](notes-week2-sdk-internals.md).

## Evidence

- Local quality gates: `ruff check`, `ruff format --check`, `mypy src` (strict) and **19 pytest
  tests** pass.
- Runtime-level real SDK smoke (DeepSeek `deepseek/deepseek-flash`): the agent created `NOTES.txt`
  containing `hello`; 8 SDK events were delivered; status went `running → finished`; SDK
  persistence produced `base_state.json` and `events/`.
- HTTP API real SDK smoke: the session reached `finished`, the event history stored 9 events
  (`session_status`, `SystemPromptEvent`, `MessageEvent`, `ActionEvent`, `ObservationEvent`,
  `ActionEvent`, `ObservationEvent`, `MessageEvent`, `session_status`), and `API_SMOKE.txt`
  contained `hello`.
- Live SSE smoke over HTTP (fake backend): replay from the start returned sequences 1–4; a request
  with `Last-Event-ID: 2` replayed only sequences 3–4.
- Restart test: a brand-new app instance sharing only the database + workspace/state directories
  returned persisted session metadata and events, and continued event sequencing after another
  message (1–8).

## Known limitations (next weeks)

- The local runtime executes tools on the host; Docker sandbox integration is Week 3 work.
- The SSE hub is in-process; a multi-worker deployment needs a shared event bus.
- No API keys/RBAC, quotas, or durable audit log yet; project scoping is enforced in route queries.
- Token/cost usage is not surfaced through the session API yet (planned with observability work).
- Native confirmation is batch-level; per-action policy/approval enforcement will be designed in
  Week 3 using the SDK findings recorded in `notes-week2-sdk-internals.md`.
- Retention/deletion endpoints for sessions and traces are not implemented yet.
