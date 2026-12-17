# Week 7 summary — Hardening, fail-closed recovery, and security tests

Date: 2026-12-17 (Asia/Shanghai). Code commit: `90802a2`; CI run
[50042955322](https://github.com/enjoy634/agentgov/actions/runs/50042955322) (quality + agent-sdk)
passed. The final docs/report commit is separate.

> **Post-release correction:** the v0.1.1 patch fixes a JSON exception-redaction bypass and
> mapping-key masking gap in this Week 7 work, plus quota/usage defects recorded in
> [v0.1.1 release notes](releases/v0.1.1.md). This summary remains a historical record.

## Delivered

- **Fail-closed startup reconciliation** (`services/recovery.py`):
  - Sessions left in `running` or `waiting_for_confirmation` by a previous gateway process are
    marked `error` on the next startup.
  - Pending approvals for those sessions are rejected atomically, audited with
    `actor=system:restart`, and emitted as `approval_decided` events with a restart reason.
  - An explanatory `runtime_error` (`type=GatewayRestart`) is appended. The operator can start a
    new turn on the same session; the database event history stays intact.
  - The SDK state directory is moved to `<state_root>/interrupted/<session_id>-<timestamp>-<suffix>`;
    a new turn therefore starts from clean conversation state rather than resuming a half-written
    history. Workspace files are deliberately kept. Prometheus counters report reconciled sessions
    and rejected stale approvals.
- **Secret redaction** (`security/redaction.py`, recorder/audit/logging hooks):
  - Patterns cover provider keys, AgentGov keys, bearer/basic auth, `password`/`token`-style
    key-value pairs, private-key blocks, and JWT-like tokens.
  - Known secret values (admin key, LLM API key, URL passwords, secret-like environment values) are
    masked in text.
  - Redaction is recursive over runtime event payloads and approval action snapshots, applied to
    audit details, and installed as a logging filter (message, args, extra fields, traceback).
  - LLM trace spans now record only the exception type, not provider exception text.
  - The secret scanner also checks AgentGov project keys (`ag_…`) and JWT-like tokens.
- **Adversarial policy tests** (`tests/test_policy_adversarial.py`): shell chaining/case/newline
  variants with robust policy rules, anchored-rule limitations, priority/stricter-effect conflicts,
  path traversal and Windows case handling, invalid conditions, and cross-project approval IDOR.
- **E2E/fault-injection tests** (`tests/test_e2e_http.py`): a real `uvicorn` subprocess with isolated
  SQLite/directories runs an HTTP session flow, `/metrics`, `/console/`, and a hard-kill/restart
  fault-injection scenario (two sessions active, server killed, restarted, reconciled, and recovered
  via fresh turns).
- **Unit/integration recovery test** (`tests/test_recovery.py`): creates orphaned running and
  waiting sessions plus a pending approval, restarts the app, verifies rejection/quarantine/events,
  and completes a fresh turn.
- **Redaction tests** (`tests/test_secret_redaction.py`): pattern/literal masking, recursive values,
  log filter, stored event and approval action redaction, and audit redaction.
- 80 pytest tests pass; ruff, format, mypy, and secret scan pass locally.

## Measured fault-injection result

Definition: after a hard kill, a session is counted as **recovered** only if startup reconciliation
brings it to a clean fail-closed state and a new operator turn on that session reaches `finished`.
Interrupted in-flight work is explicitly not replayed.

- `test_kill_and_restart_gateway_recovers_with_a_fresh_turn` (real uvicorn subprocess, fake runtime
  with a deterministic delay, two sessions active when hard-killed):
  - both sessions were marked `error` with a `GatewayRestart` event after restart;
  - both accepted a new message and reached `finished`;
  - **2/2 sessions recovered, recovery rate 1.0** for this injected fault. This is a single small
    fault-injection scenario, not a reliability estimate.
- The automated integration recovery test verifies the pending-approval path with one waiting
  session: the stale approval becomes `rejected`, the old state is quarantined, and a fresh turn
  finishes.
- Manual real-SDK smoke (graceful restart while waiting for approval): one waiting session was
  reconciled to `error`, its pending approval was rejected, and a fresh turn completed with
  `deepseek/deepseek-flash`. A separate early attempt to *continue* the waiting approval after
  restart failed inside the SDK with malformed tool-call history
  (`LLMMalformedConversationHistoryError`); this is the reason the design chooses fail-closed
  reconciliation rather than replaying interrupted work.

## Security test findings and limits

- **Policy engine is syntactic.** Robust rules with `(?i)` or unanchored tokens catch common
  chained/case/newline evasions in tests, but the engine does not parse shell syntax. Anchored rules
  such as `^curl` can miss leading whitespace or `echo ok && curl`; the limitation is explicitly
  tested and documented. Path checks normalize `..`/mixed separators and Windows case, but they are
  lexical and do not resolve symlinks. Use a default-deny posture and well-formed patterns.
- **Policy revalidation is still absent.** Restart reconciliation prevents stale approvals from being
  replayed, but an approval that was already granted and resumed in-process is still not re-policy
  checked. Per-action approvals remain future work.
- **Recovery is fail-closed by design.** A fresh turn loses the interrupted conversation context
  (SDK state quarantined) though it preserves database history and workspace files. Pending approvals
  are rejected, not auto-resumed. Sandbox containers from a hard-killed gateway may be orphaned and
  must be cleaned up externally.
- **Fault-injection coverage is limited.** The process-kill E2E test uses the fake runtime and one
  fault mode; real-SDK hard-kill automation is not in CI because it needs model credentials. The
  real-SDK recovery result above was a manual graceful-restart smoke.
- **Redaction is not DLP.** Pattern/literal masking covers stored events, approval snapshots, audit
  details, and logs, but workspace files, session titles, encoded/obfuscated secrets, and provider
  formats outside the pattern set are not scrubbed. The raw prompt is still sent to the configured
  model provider by design.
- `/metrics` remains unauthenticated and process-local; Langfuse export remains configuration-tested
  but not live-verified.

## Next

Week 8 (release): final evaluation report from committed measurements, demo/video and blog, v0.1.0
release, and resume bullets with numbers reproducible from scripts and reports.
