# Roadmap

Eight-week build plan (assumes roughly 15–20 hours per week). Each week must end in a demoable,
tested increment. Checkpoints at the end of weeks 4 and 6 decide what gets cut.

**Status (2026-12-17): the eight-week plan is complete, and a post-release hardening patch
(v0.1.1) is the current pre-release.** It is not production-hardened or legally cleared; see the
open items below. Week 8's scope was adjusted with the user: a repository-internal technical
retrospective instead of an external blog, and no demo video, PyPI package, or Docker image
publication.

| Week | Goal | Deliverables | Acceptance |
|---|---|---|---|
| 1 | Foundation and SDK spike | Repo scaffold, CI, ADRs, health/project API, `scripts/check_sdk.py` | CI green; local service serves `/healthz` and project CRUD; SDK import check passes |
| 2 | Runtime MVP | Session API, Postgres persistence, SSE event stream, runtime adapter over the SDK | Create/stream/stop a session via API; metadata survives a restart |
| 3 | Governance | Docker workspace integration, policy engine, approval flow, RBAC/API keys, quotas, audit log | Dangerous calls blocked; approval end-to-end; 403 on cross-project access; tests |
| 4 | Evaluation skeleton | Dataset format, runner, scorer interface, Markdown report, eval CLI | 10 sample tasks run reproducibly; mock-based unit tests |
| 5 | Real tasks, baseline, UI | 20–30 real code tasks + ~20 review tasks, baseline run, minimal console (timeline, approvals, eval diff) | Baseline report, failure taxonomy, one full web flow demoed |
| 6 | Optimization and observability | Context compaction/retry ablation, OTel + Prometheus, optional Langfuse, governance overhead measurement | Same eval set shows measured token/cost effect; traces visible |
| 7 | Hardening and security | Fault injection (kill/restart), adversarial policy tests, secret redaction, e2e tests, docs | Recovery rate measured; security tests green; CI covers unit + integration |
| 8 | Release | Final eval report, demo video, blog post, v0.1.0, resume bullets with measured numbers; optional upstream PR | Fresh clone runs in ~10 minutes; every resume number reproduced by scripts |

## Working cadence

- Work is delivered in small increments, each with a testable change, a few well-scoped commits, a
  push, and green CI. The normal cadence targets Monday–Friday, roughly 2–4 hours per day.
- When the user asks to accelerate (for example, to meet a deadline), several checklist days may be
  completed on the same real day. Commit timestamps are still real: never backdate commits, create
  empty commits, or fake activity for the contribution graph.
- Tick checklist items as they complete and record real measurements (tokens, cost, latency).

## Milestone gates

- **End of week 4:** if the evaluation runner is not working, drop the web console and non-essentials;
  protect evaluation above all.
- **End of week 6:** if behind, drop Langfuse and Kubernetes delivery; protect runtime, governance, evaluation.

## Week 1 checklist

- [x] Repository scaffold (`src/` layout, uv, ruff, mypy, pytest, pre-commit)
- [x] FastAPI app with `/healthz`, `/readyz`, project create/list
- [x] SQLAlchemy async models + Alembic migration
- [x] Docker Compose definition (not yet verified: Docker unavailable locally)
- [x] GitHub Actions CI workflow definition
- [x] ADRs 0001–0004 and threat model draft
- [x] Core API verified locally: ruff, mypy, 5 pytest cases, `alembic upgrade head` (tables checked), live uvicorn smoke (`/healthz` + project create/list)
- [x] SDK spike script (`scripts/check_sdk.py`) — the SDK lives in the optional `agent` extra
- [x] SDK extra installed and `scripts/check_sdk.py` returns 0 (openhands-sdk 1.69.0, openhands-tools 1.69.0)
- [x] Read SDK docs/examples and record notes in [notes-week1-sdk.md](notes-week1-sdk.md)
- [x] Read SDK implementation details for the agent loop, confirmation hooks, and Docker workspace (completed 2026-12-15, see [notes-week2-sdk-internals.md](notes-week2-sdk-internals.md))
- [x] Ran hello-agent with DeepSeek (`deepseek/deepseek-flash`): FACTS.txt created and a 19-event JSONL trace saved to `.hello-work/trace.jsonl` (two runs cost about $0.0017 and $0.0026; traces are git-ignored)
- [x] Create the public GitHub repository (`enjoy634/agentgov`), push `main`, and confirm CI passes (quality + agent-sdk jobs)
- [ ] Enable branch protection / required status checks on `main`

## Week 1 environment notes

- Local machine: Windows, Python 3.13.13 (managed by uv), no Docker installed.
- The core gateway installs quickly. The `agent` extra installs hundreds of packages, so it is opt-in
  and has its own CI job.
- Docker Compose and the Dockerfile were written but could not be executed locally in Week 1.

## Week 2 (Runtime MVP) — daily checklist

**Status: complete (accelerated, 2026-12-15).** See [week2-summary.md](week2-summary.md).

Week 2 acceptance: create, stream, and stop a session through the API; session metadata and events
survive a gateway restart.

### Day 1 — SDK internals and runtime design

- [x] Read the SDK implementation for the conversation loop, confirmation hooks, persistence, and
  the Docker/Kubernetes workspace path (2026-12-15).
- [x] Write [notes-week2-sdk-internals.md](notes-week2-sdk-internals.md) answering: where tool calls
  can be intercepted, how pending actions are grouped, how conversation persistence works, and how
  SDK events map to our session event stream.
- Commit scope: documentation only. (Committed 2026-12-15.)

### Day 2 — Session and event persistence

- [x] Add `sessions` and `session_events` models scoped to projects, with an Alembic migration
  (2026-12-15; migration `0002_create_sessions`, upgrade and downgrade verified).
- [x] Add repository helpers and model tests (SQLite) covering ordering and project scoping
  (7 tests passing).
- Commit scope: `feat(session): ...`.

### Day 3 — Runtime adapter

- [x] Add an internal runtime adapter over the OpenHands SDK using conversation callbacks
  (2026-12-15). Worker-thread execution, ordered event/status pump, lazy SDK import, and
  `delete_on_close=False` to preserve persisted conversations.
- [x] Normalize SDK events into our event payloads; provide a fake runtime for API tests
  (11 tests passing; real SDK smoke with DeepSeek created `NOTES.txt` = `hello` and persisted
  `base_state.json` + `events/`).
- Commit scope: `feat(runtime): ...`.

### Day 4 — Session API and SSE

- [x] Add session create/list/get, send-message, and stop endpoints under a project
  (2026-12-15).
- [x] Add event history plus an SSE stream (with `Last-Event-ID` replay) backed by stored events
  (tested through the stream generator; live HTTP SSE smoke is part of Day 5).
- [x] Add API tests for create, stream, stop, and validation failures (18 tests passing).
- Commit scope: `feat(api): ...`.

### Day 5 — Integration, restart, and weekly close

- [x] Add an end-to-end test proving session metadata and events survive a gateway restart
  (2026-12-15; 19 tests passing).
- [x] Run real SDK smokes: runtime-level and HTTP API-level sessions with DeepSeek finished and wrote
  their files; live SSE replay with `Last-Event-ID` verified. Token/cost is not exposed by the
  session API yet and is deferred to the observability work.
- [x] Update docs (README, [week2-summary.md](week2-summary.md)), keep CI green, record the weekly
  summary.

## Week 3 (Governance) — daily checklist

**Status: complete (accelerated, 2026-12-15).** See [week3-summary.md](week3-summary.md).

Week 3 acceptance: dangerous calls blocked; approval end-to-end; 403 on cross-project access; tests.
All met; see the summary for evidence and limits.

### Day 1 — API keys, RBAC, and project isolation

- [x] `ApiKey` model + migration `0003_create_api_keys` (SHA-256 hash of high-entropy tokens,
  display prefix, `revoked_at`); upgrade/downgrade verified (2026-12-15).
- [x] `Authorization: Bearer` / `X-API-Key` authentication, admin bootstrap key, project roles
  (`viewer` / `member` / `owner`), and 403 on cross-project access.
- [x] Project API-key endpoints: create (raw key shown once), list (no secret), revoke.
- [x] Auth/RBAC tests (21 tests passing at Day 1 close).
- Commit scope: `feat(auth): ...`.

### Day 2 — Policy rules and deterministic evaluator

- [x] Add policy rule model + migration `0004_create_policy_rules` and owner-only rule management
  endpoints (create/list/update/delete; viewer can list) (2026-12-15; migration upgrade/downgrade
  verified).
- [x] Implement deterministic evaluator for tool, shell-command regex, path prefix, and
  file-operation conditions with priority/specificity/strictness precedence; tests cover
  allow/deny/require_approval and rule precedence (31 tests passing).
- Commit scope: `feat(policy): ...`.

### Day 3 — Approval flow and runtime enforcement

- [x] Persist approval requests/decisions; add list/get/approve/reject endpoints and status events
  (2026-12-15). Approvals are batch-level, matching the SDK confirmation granularity; decisions are
  recorded as session events (`approval_decided`).
- [x] Enforce policy before tool execution in the runtime; tests cover policy allow/deny and an
  approval round trip (37 tests passing). Real SDK HTTP smoke: deny produced `policy_denied` and
  `finished`; a `require_approval` tool batch paused, was approved, executed, and finished.
- Commit scope: `feat(approvals): ...`.

### Day 4 — Quotas and audit log

- [x] Add quota limits (max sessions, concurrent sessions, tokens, cost) with owner `GET`/`PATCH`
  `/quota`, usage captured from SDK metrics into session records and `usage` events, and 429
  enforcement at session creation and before a run starts; tests (2026-12-15).
- [x] Add an append-only audit log for project creation, API-key lifecycle, policy rules, quota
  updates, and approval decisions, with an owner-only read API; tests (43 tests passing).
  Real SDK smoke confirmed token/cost capture and a 429 quota block.
- Commit scope: `feat(governance): ...`.

### Day 5 — Docker sandbox integration and weekly close

- [x] Integrate the Docker/Agent Server workspace path (2026-12-15): optional
  `AGENTGOV_SANDBOX_ENABLED=true` makes `LocalSdkRuntime` create a per-session
  `DockerWorkspace`/`RemoteConversation` using the pinned 1.69.0 Agent Server image.
- [x] End-to-end test: real sandboxed HTTP smoke with policy + approval (deny produced
  `policy_denied`; approval paused, approved, and finished; container observation contained
  `hello-sandbox-approval` and `uid=10001(openhands)`); docs and [Week 3 summary](week3-summary.md)
  updated with limitations. 44 tests passing; Docker sandbox behavior smoke-verified outside CI.
- Commit scope: `feat(sandbox): ...`.

## Week 4 (Evaluation skeleton) — daily checklist

**Status: complete (accelerated, 2026-12-16).** See [week4-summary.md](week4-summary.md).

Week 4 acceptance: 10 sample tasks run reproducibly; mock-based unit tests.

### Day 1 — Dataset format and sample tasks

- [x] Add a versioned JSON dataset schema (`schema_version`, name/version, tasks) with unique IDs,
  relative-path validation, setup files, and discriminated scorer configs (2026-12-16).
- [x] Add 10 deterministic sample tasks in `evals/sample_tasks.json` covering file
  create/edit/rename/delete, JSON, regex, nested paths, script output, and multi-file reasoning.

### Day 2 — Scorer interface and runner

- [x] Implement the scorer interface with 9 scorer types (`file_exists`, `file_not_exists`,
  `file_contains`, `file_not_contains`, `file_regex`, `file_json_equals`,
  `python_script_stdout`, `command_exit_code`, `final_message_contains`) and tests.
- [x] Implement the runner with fresh per-task workspaces/state, bounded concurrency, agent
  timeouts, error/timeout/failed classification, usage capture, and mock-based tests; 53 tests pass.

### Day 3 — Reports and CLI

- [x] Add Markdown + JSON reports with dataset SHA-256, model, git commit/dirty state, pass rate,
  Wilson 95% CI, per-task durations, tokens, and costs.
- [x] Add the `agentgov-eval` CLI (`validate`, `run`) and the `pyproject.toml` console-script entry;
  `.eval-runs/` run artifacts are git-ignored.

### Day 4 — Real sample run

- [x] Run the 10 sample tasks on a clean harness commit (`339c7b3`) with
  `deepseek/deepseek-flash`: 10/10 passed in 1 run, 288,846 prompt tokens, 4,717 completion
  tokens, $0.006982, 37.47s wall time, max concurrency 2. Committed
  [reports/week4-sample-eval.md](../reports/week4-sample-eval.md) and JSON. This is a harness
  smoke run on simple tasks, not a benchmark.
- [x] Report metadata records dataset hash, model, clean git commit, and run count; the committed
  report is reproducible with the same dataset and model (single-run CI is shown, not a variance
  estimate).

### Day 5 — Docs and weekly close

- [x] Document dataset/scorer format in `evals/README.md`, update README, architecture, and write
  [week4-summary.md](week4-summary.md) with limitations and evidence.
- [x] CI green on the harness commit (`49584929911`: quality + agent-sdk jobs).

## Week 5 (Real tasks, baseline, minimal console) — daily checklist

**Status: complete (accelerated, 2026-12-16).** See [week5-summary.md](week5-summary.md).

Week 5 acceptance: baseline report, failure taxonomy, one full web flow demoed.

### Day 1 — Real code and review task set

- [x] Add hidden scoring files (`scoring_files`, written only after the agent finishes and before
  scoring) and failure taxonomy categories to the evaluation harness (2026-12-16).
- [x] Generate `evals/week5_real_tasks.json`: 20 small Python code tasks with visible tests plus
  hidden pytest checks and 20 seeded review tasks with deterministic keyword checks, via
  `scripts/build_week5_dataset.py`. Every code task is self-checked: starter fails, reference passes.

### Day 2 — Baseline and stability repeat

- [x] Run the 40-task baseline on clean commit `91fd79b` with `deepseek/deepseek-flash`: **39/40**,
  1 `task_failed`, 1,935,213 prompt / 67,580 completion tokens, $0.068347, 152.25s, concurrency 4;
  committed [reports/week5-baseline.md](../reports/week5-baseline.md) + JSON (2026-12-16).
  The failure is `csv-line-parser` (`parse_csv_line("")` returned `['']`; hidden test expects `[]`).
- [x] Run a same-model, same-dataset stability repeat on clean commit `cb2db9b`: **40/40**,
  1,829,893 prompt / 66,883 completion tokens, $0.066976, 114.63s; committed
  [reports/week5-baseline-repeat.md](../reports/week5-baseline-repeat.md) + JSON. Explicitly a repeat,
  not a candidate optimization. No failed tasks in the repeat.

### Day 3 — Console backend

- [x] Add `GET /api/v1/auth/me` (admin vs project-key identity), admin-only
  `/api/v1/eval-reports` list/detail from `AGENTGOV_REPORTS_ROOT`, and static `/console/` serving
  with `/` redirect; write `web/` assets and copy `web/`, `evals/`, `reports/` in the Dockerfile.
- [x] Add API tests for identity, eval report permissions/traversal, and console serving;
  **58 tests passing**. CI green on `5b2e3b1` (`49723792362`).

### Day 4 — Console frontend and browser flow

- [x] Implement session sidebar, new-session form, polling timeline, message send/stop, pending
  approvals with approve/reject, and admin eval-diff view comparing report JSON files.
- [x] Exercise the flow in a real browser against a local gateway with DeepSeek: connect as admin,
  create session, send a command requiring approval, approve in the console, observe
  `approval_decided`/`running`/`observation console-approval`/`finished`; Eval diff showed baseline vs
  repeat with 1 improved task (`csv-line-parser`). Demo server logs had no errors.

### Day 5 — Docs and weekly close

- [x] Add Week 5 reports, [week5-summary.md](week5-summary.md), README/architecture/roadmap updates,
  and document known limits (synthetic tasks, ambiguous baseline edge case, polling console,
  admin-only eval diff, no DB eval persistence).
- [x] Quality gates green locally; CI on the console commit is green.

## Week 6 (Ablations and observability) — daily checklist

**Status: complete (accelerated, 2026-12-16).** See [week6-summary.md](week6-summary.md).

Week 6 acceptance: same eval set shows measured token/cost effect; traces visible.

### Day 1 — Evaluation ablations

- [x] Add `--max-attempts`, `--compaction-max-events`, and `--policy-file` to the evaluation CLI;
  record them in report metadata and per-task attempts. Retry attempts use fresh
  `attempts/<n>/` workspaces after the first attempt.
- [x] Fix Windows retry setup (`WinError 32` from deleting a workspace still held by a terminal
  worker) by isolating attempt workspaces (`b343b80`).
- [x] Unit tests for retry usage accumulation, policy loading, and rejection of
  `require_approval` in non-interactive evaluation.

### Day 2 — Observability

- [x] Add Prometheus `/metrics` (HTTP middleware, session/event status counters, tool calls,
  approval requests/decisions, policy denials, token/cost deltas).
- [x] Add OTel `SessionTracer` spans for session runs, tool calls, approval waits, and policy
  denials; wrap the SDK LLM to create `agentgov.llm.call` spans when tracing is enabled.
- [x] Add JSONL file exporter by default with opt-in OTLP/HTTP export; optional Langfuse OTLP
  settings (Basic auth) configured from environment. Langfuse live export is not verified.
- [x] Add `AGENTGOV_LOG_FORMAT=json` structured logs and tests for metrics, tracing, Langfuse
  config resolution, and the JSON formatter.

### Day 3 — Data integrity and controlled overhead

- [x] Canonicalize dataset SHA-256 across UTF-8 BOM and CRLF/LF line endings; add a test. Rehash
  the Week 5 reports' dataset SHA-256 (no metrics changed) and record the errata.
- [x] Add the deterministic policy-engine microbenchmark (`scripts/benchmark_policy.py`):
  5 rules, 50,000 decisions, mean 8.009 µs, p50 7.8 µs, p95 9.8 µs.
- [x] Verify a real approval-gated session emits session, tool, approval, and LLM spans; save the
  sample trace.

### Day 4 — Real evaluation runs (same 40-task set, one run each)

- [x] Fresh baseline: **38/40**, $0.087610, 167.87s (clean `04c3a88`).
- [x] Retry (`max_attempts=2`): **39/40**, $0.069631, 251.88s; only `csv-line-parser` was retried
  and still failed. No retry recovery; the pass-count change came from run variance (clean `b343b80`).
- [x] Compaction (`max_events=10`): **38/40**, $0.123432, 291.31s; 71 condensation events across
  29 tasks and two timeouts. Aggressive compaction is a measured negative result (clean `04c3a88`).
- [x] Governance allow-all policy: **39/40**, $0.069686, 136.81s; end-to-end overhead is below
  run-to-run noise, while the policy-engine microbenchmark measures rule evaluation directly
  (clean `04c3a88`).

### Day 5 — Reports, docs, and close

- [x] Commit Week 6 reports, trace sample, policy microbenchmark, [week6-summary.md](week6-summary.md),
  README/architecture/roadmap/threat-model updates, and the Week 5 errata.
- [x] 65 tests pass locally; CI green on code commits `de816ac`, `04c3a88`, `b343b80`.
- [x] Limitations documented: single run per config, one model, run variance, aggressive
  compaction threshold, retry gating, timeout usage under-reporting, and process-local/unprotected
  observability endpoints.

## Week 7 (Hardening and security) — daily checklist

**Status: complete (accelerated, 2026-12-17).** See [week7-summary.md](week7-summary.md).

Week 7 acceptance: recovery rate measured; security tests green; CI covers unit + integration.

### Day 1 — Fail-closed restart reconciliation

- [x] Add startup reconciliation for sessions left `running`/`waiting_for_confirmation`: mark them
  `error`, reject pending approvals with audit entries and `approval_decided` events, emit a
  `GatewayRestart` error, and quarantine their SDK state. Add Prometheus counters.
- [x] Do not replay interrupted work. A later turn starts from fresh SDK state; old workspace files
  and the database event history remain. Document the manual real-SDK finding that continuing a
  waiting conversation produced malformed tool-call history.

### Day 2 — Fault injection

- [x] Add a real-uvicorn, hard-kill/restart E2E test with two active sessions; after restart both
  are reconciled and both complete fresh turns (2/2, recovery rate 1.0 for this injected scenario).
- [x] Add an automated integration test for a stale pending approval: it is rejected, SDK state is
  quarantined, and a fresh turn finishes. Manually verify the same fail-closed path with the real
  SDK and DeepSeek.

### Day 3 — Secret redaction

- [x] Add pattern + known-secret redaction for runtime event payloads, approval action snapshots,
  audit details, and logging (message/args/extras/traceback). Keep live tool arguments untouched.
- [x] Remove provider exception text from LLM spans; extend the secret scanner with AgentGov
  project-key and JWT-like patterns.

### Day 4 — Adversarial policy and E2E tests

- [x] Add adversarial policy tests: case/chaining/newline patterns, anchored-rule limitations,
  precedence conflicts, path traversal and Windows case handling, malformed conditions, and
  cross-project approval IDOR.
- [x] Add a live HTTP E2E test for session flow, metrics, and console, plus subprocess fault
  injection; these run in CI.
- [x] 80 tests pass locally; ruff, format, mypy, and secret scan pass.

### Day 5 — Docs and close

- [x] Add [week7-summary.md](week7-summary.md), update README/architecture/threat model/roadmap,
  and record known limits (fail-closed context loss, sandbox orphan containers, pattern redaction
  is not DLP, syntactic policy engine, approval revalidation still missing).
- [x] CI green for code commit `90802a2` (run `50042955322`: quality + agent-sdk).

## Week 8 (Final evaluation and release) — daily checklist

**Status: complete (scope adjusted, 2026-12-17).** See [week8-summary.md](week8-summary.md).

Week 8 acceptance: fresh clone runs in ~10 minutes; every resume number is traceable to committed
reports/scripts.

### Day 1 — Final evidence and release notes

- [x] Compile [final-evaluation.md](../reports/final-evaluation.md) from committed Week 5/6 reports
  and Week 7 validation; no new model runs. Record negative results, variance, and limits.
- [x] Write [release notes v0.1.0](releases/v0.1.0.md) with features, measured highlights, quick
  start, limitations, and pre-release status.
- [x] Write [Week 8 summary](week8-summary.md) and [resume bullets](resume-bullets.md) (English and
  Chinese) with an explicit "do not claim" list.

### Day 2 — Retrospective and docs

- [x] Write the repository-internal [design/evaluation retrospective](blog/design-evaluation-retrospective.md);
  do not publish an external blog.
- [x] Update README/README.zh-CN, roadmap, documentation index, and release badges for v0.1.0.

### Day 3 — Pre-release checks

- [x] Fresh `--depth 1` clone: clone 56.6s, clone + core/dev `uv sync --frozen` 65.8s cumulative,
  all 80 tests pass by 97.9s cumulative (test phase 18.72s).
- [x] Pre-release audit: secret scan passed (153 files); no secret-bearing tracked files; `.env`
  never tracked in history; commit emails use GitHub noreply; no Windows user paths/emails in
  tracked files. Four Week 6 reports contain the local project path `D:\agent_project`, without a
  username or credential.

### Day 4 — Version release

- [x] Create annotated tag `v0.1.0` on the final commit and create the GitHub Release marked as a
  pre-release with the committed release notes; no binaries/packages attached.
- [x] Scope records: no externally published blog, no demo video, no PyPI upload, no Docker image
  push.

### Day 5 — Close

- [x] README status and release links updated; final quality gates and CI green.

## Post-release review and v0.1.1 hardening (2026-12-17)

**Status: technical patch complete as a pre-release; legal/privacy review items remain open.**
See [v0.1.1 release notes](releases/v0.1.1.md) and the
[legal review checklist](legal-review-checklist.md).

- [x] Fix JSON log exception redaction bypass; mask mapping keys recursively; add regression tests.
- [x] Add a process-local admission lock for session creation, message start, and approval/rejection;
  mark sessions `running` before dispatch; re-check quotas on approval/rejection continuation.
- [x] Replace max() usage high-water accounting with additive runtime deltas across conversations.
- [x] Pass remaining cost headroom to SDK `max_budget_per_run`; check token headroom after each
  policy cycle; expose `TokenQuotaExceeded` as a runtime error.
- [x] Improve timeout usage capture (bounded wait after interrupt; emit usage on runtime exception).
- [x] Normalize unknown HTTP metrics method labels; add optional `AGENTGOV_METRICS_TOKEN` bearer.
- [x] Update direct third-party notices; add generated transitive inventory and open legal/privacy
  checklist. These are review aids, not a legal opinion or a completed compliance audit.

Still open (explicitly not claimed as fixed):

- [ ] File/workspace isolation from host and `.env`; the default SDK still runs with user privileges.
- [ ] Cross-process/multi-worker atomic quota coordination; concurrent-run project-wide budget
  reservation; per-LLM-call token cutoff; forcibly terminating timed-out worker threads/processes.
- [ ] Human verification of transitive license obligations, provider terms, data-protection
  requirements, and trademark/branding before commercial or customer-data use.
- [ ] Provider-side spending limits as the final backstop (user/account action, not code).

## Notes on metrics

- Report pass rate with confidence intervals (Wilson) when task counts are small, and state the number
  of runs. Do not present single-run differences as definitive.
- Fix model, dataset version, and run count when comparing baseline and candidate.
- Include governance overhead measurements (e.g., added latency) and failure rates; hiding costs makes
  results less credible, not more.
