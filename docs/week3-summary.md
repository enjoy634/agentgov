# Week 3 summary — Governance and Docker sandbox

Date: 2026-12-15. Accelerated: daily checklist items were completed on the same real day under the
working-cadence acceleration rule in [roadmap.md](roadmap.md). All timestamps are real.

## Delivered

- Project API keys (SHA-256 hashed at rest, shown once), admin bootstrap key, RBAC roles
  (`viewer` / `member` / `owner`), and cross-project isolation.
- Policy rules and deterministic evaluate-before-execute enforcement for tool name, shell-command
  regex, path prefix, and file-operation conditions, with priority/specificity/strictness precedence.
- Batch-level approval flow: persisted requests, atomic decisions, owner/member permissions, and
  `approval_required` / `approval_decided` session events.
- Project quotas for total sessions, active concurrency, tokens, and cost; SDK token/cost usage is
  captured into session records and `usage` events.
- Append-only audit log for project creation, API-key lifecycle, policy-rule changes, quota updates,
  and approval decisions, with an owner-only read API.
- Optional Docker sandbox mode via `AGENTGOV_SANDBOX_ENABLED=true`: `LocalSdkRuntime` uses
  `openhands-workspace` 1.69.0 `DockerWorkspace` and `RemoteConversation` with the
  `ghcr.io/openhands/agent-server:1.69.0-python` image. Policy evaluation and approvals stay in the
  gateway; tool execution happens in the per-session container.
- `openhands-workspace` and `openhands-agent-server` are pinned to the same 1.69.x line as the SDK
  in the `agent` extra; `scripts/check_sdk.py` imports them and `scripts/check_docker_sandbox.py`
  checks a live workspace.
- README, architecture, compliance, threat model, and roadmap updated with implemented behavior and
  limits.

## Evidence (real runs)

- Local quality gates: `ruff check`, `ruff format --check`, `mypy src` (strict), and **44 pytest
  tests** pass.
- Migrations `0004_create_policy_rules` through `0007_create_audit_logs` were upgraded and
  downgraded successfully on SQLite.
- Real SDK HTTP smoke (local runtime, DeepSeek `deepseek/deepseek-flash`):
  - a denied `mkdir` produced `policy_denied` and the session reached `finished`;
  - a `require_approval` `echo` batch paused at `waiting_for_confirmation`, was approved, executed,
    and the session reached `finished` with the observation containing `hello-approval`;
  - usage capture recorded 6552 prompt / 67 completion tokens and $0.000289176; a configured token
    quota made the next message return 429; audit entries included project, session, and quota
    actions.
- Real sandbox HTTP smoke (`AGENTGOV_SANDBOX_ENABLED=true`, Docker Desktop 4.103, image 1.69.0):
  - a denied sandbox command produced `policy_denied` and reached `finished`;
  - an approval-required `id; echo hello-sandbox-approval` batch paused while Agent Server
    containers were running, was approved, reached `finished`, and the observation contained both
    `hello-sandbox-approval` and `uid=10001(openhands)` from inside the container;
  - the sandbox session recorded 13238 prompt / 306 completion tokens and $0.000306516.
- `scripts/check_docker_sandbox.py` started a real `DockerWorkspace` and returned
  `AGENTGOV_SANDBOX_OK` from the container.
- CI runs for the Auth, Policy, Approval, and Governance commits passed both `quality` and
  `agent-sdk` jobs.

## Known limitations

- Approvals are batch-level (one decision covers the pending batch), not per-action; policy is not
  re-evaluated when an already-approved batch resumes.
- Policy inputs do not include network hosts; unmatched actions are allowed by default; there is no
  per-project default-deny setting yet.
- Token/cost quotas are checked before a run starts, not as an in-run hard cap.
- The audit log covers key admin/policy/approval/quota actions but not every policy denial, event,
  or authentication failure.
- Sandbox sessions are container-local: they are not restart-persistent, do not mount the host
  workspace by default, and have no explicit per-container CPU/memory limit or network allowlist.
  Containers are cleaned up on graceful gateway shutdown; a hard-killed gateway can leave
  `agent-server-*` containers running. The sandbox has not been independently audited.
- The sandbox image tag is pinned to SDK 1.69.x and must be upgraded together with the SDK. Docker
  Desktop/WSL2 is required, and on this machine Docker Hub was unreachable (a Docker Hub registry
  mirror was configured) while GHCR was slow (the image was pulled from `ghcr.nju.edu.cn` and
  retagged to the official reference). These are local-machine settings, not repository defaults.
- Docker sandbox behavior is verified by manual HTTP smoke, not by a Docker-enabled pytest/CI job.
  CI checks package imports only. Docker Compose verification is still a separate follow-up.
