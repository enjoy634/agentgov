# Roadmap

Eight-week build plan (assumes roughly 15–20 hours per week). Each week must end in a demoable,
tested increment. Checkpoints at the end of weeks 4 and 6 decide what gets cut.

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
- [ ] Read SDK implementation details for the agent loop, confirmation hooks, and Docker workspace
- [x] Ran hello-agent with DeepSeek (`deepseek/deepseek-flash`): FACTS.txt created and a 19-event JSONL trace saved to `.hello-work/trace.jsonl` (two runs cost about $0.0017 and $0.0026; traces are git-ignored)
- [x] Create the public GitHub repository (`enjoy634/agentgov`), push `main`, and confirm CI passes (quality + agent-sdk jobs)
- [ ] Enable branch protection / required status checks on `main`

## Week 1 environment notes

- Local machine: Windows, Python 3.13.13 (managed by uv), no Docker installed.
- The core gateway installs quickly. The `agent` extra installs hundreds of packages, so it is opt-in
  and has its own CI job.
- Docker Compose and the Dockerfile were written but could not be executed locally in Week 1.

## Notes on metrics

- Report pass rate with confidence intervals (Wilson) when task counts are small, and state the number
  of runs. Do not present single-run differences as definitive.
- Fix model, dataset version, and run count when comparing baseline and candidate.
- Include governance overhead measurements (e.g., added latency) and failure rates; hiding costs makes
  results less credible, not more.
