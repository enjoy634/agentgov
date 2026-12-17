# AgentGov v0.1.0 — final evaluation report

> **Post-release correction (v0.1.1):** the benchmark numbers below are unchanged and no new model
> runs were made. A later code review found that v0.1.0's security/budget summary was too broad:
> the JSON log formatter could bypass exception redaction, mapping keys were not redacted, quota
> checks were not serialized and some approval paths skipped them, usage accounting could lose new
> conversation increments, there was no in-run cost budget, timed-out usage was a lower bound, and
> third-party notices were incomplete. These are addressed or bounded in
> [v0.1.1](../docs/releases/v0.1.1.md); the open legal/privacy items are tracked in the
> [checklist](../docs/legal-review-checklist.md). The v0.1.0 report remains a historical record.

Compiled on 2026-12-17 from committed reports. **No new model runs were executed for this report.**
The target is `evals/week5_real_tasks.json` version `1.0.0`, canonical SHA-256
`71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`, model
`deepseek/deepseek-flash`, `--max-concurrency 4`, one run per configuration.

The 40 tasks are a synthetic mini-suite: 20 small Python code tasks with hidden pytest checks and
20 seeded code-review tasks. They are for harness validation and A/B comparison, not an external
benchmark or a measure of production reliability.

## Results

| Run | Configuration | Passed | Cost (USD) | Prompt tokens | Completion tokens | Wall (s) | Notes / failures |
|---|---|---:|---:|---:|---:|---:|---|
| Week 5 baseline | defaults | 39/40 | 0.068347 | 1,935,213 | 67,580 | 152.25 | `csv-line-parser`: empty-line edge case |
| Week 5 repeat | defaults | 40/40 | 0.066976 | 1,829,893 | 66,883 | 114.63 | stability repeat, not a candidate |
| Week 6 baseline | defaults | 38/40 | 0.087610 | 2,285,310 | 93,132 | 167.87 | `chunk-list`, `csv-line-parser` |
| Week 6 retry | `--max-attempts 2` | 39/40 | 0.069631 | 2,032,329 | 79,028 | 251.88 | `csv-line-parser` retried twice, failed both times |
| Week 6 compaction | `--compaction-max-events 10` | 38/40 | 0.123432 | 2,356,138 | 129,108 | 291.31 | two timeouts; 71 condensation events across 29 tasks |
| Week 6 governance | allow-all policy | 39/40 | 0.069686 | 1,918,945 | 68,485 | 136.81 | `csv-line-parser` failed |

Week 6 baseline/compaction/governance ran on clean commit `04c3a88`; Week 6 retry ran on clean
commit `b343b80` (the retry workspace-isolation fix). Full reports:
[week5 baseline](../reports/week5-baseline.md),
[week5 repeat](../reports/week5-baseline-repeat.md),
[week6 baseline](../reports/week6-baseline.md), [week6 retry](../reports/week6-retry.md),
[week6 compaction](../reports/week6-compaction.md), [week6 governance](../reports/week6-governance.md).

Wilson 95% intervals are 83.5%–98.6% for 38/40 and 87.1%–99.6% for 39/40. They describe task
sampling, not run-to-run variance; the two Week 5 runs alone differ by one task and about 33% in
wall time.

## Interpretation

- **Baseline variance is real.** The fresh Week 6 baseline cost 30.8% more than the Week 5 repeat
  and was 38/40 versus 40/40. Single-run cost/pass deltas between configurations should not be read
  as causal improvements without repeats.
- **Retry did not recover the failed task.** `csv-line-parser` failed both attempts; the Week 6
  retry candidate's pass-count difference came from `chunk-list` passing on its first attempt.
  The retried task cost $0.013408 across two attempts versus $0.003141 for the baseline's single
  failed attempt. Retry machinery, usage accumulation, and fresh attempt workspaces are verified;
  benefit is not shown on this suite.
- **Aggressive compaction is a negative result.** At `max_events=10` the condenser ran on 29 tasks
  (71 `Condensation` events), raised cost by **$0.035822 (+40.9%)** versus the fresh baseline, and
  produced two timeouts. Timed-out tasks report zero captured usage, so the true cost is at least
  this high. This threshold is not recommended for short tasks without a threshold sweep.
- **Governance overhead was not detectable end-to-end above run noise.** The allow-all policy run
  (39/40, $0.069686, 136.81s) sits inside the Week 5 no-policy reference band. The deterministic
  rule engine microbenchmark measured **8.009 µs mean per decision** (p50 7.8 µs, p95 9.8 µs,
  122,757 decisions/s; 5 rules, 50,000 decisions). It excludes model latency and the SDK
  confirm/resume loop. See [week6-policy-benchmark.json](week6-policy-benchmark.json).
- **Fail-closed recovery was measured separately from task success.** A real-uvicorn hard-kill
  E2E test killed two active sessions (fake runtime with a deterministic delay); after restart both
  were reconciled fail-closed and both completed a fresh turn (**2/2 recovery by that definition**).
  This is one injected scenario, not a reliability estimate. Details are in
  [Week 7 summary](../docs/week7-summary.md).

## Security and operational validation (not a benchmark)

- 80 pytest tests passed at v0.1.0: unit, API/integration, policy adversarial cases,
  secret-redaction tests, startup recovery, real HTTP E2E, and the process-kill fault-injection
  test. v0.1.1 adds 9 regression tests for redaction and budget/admission defects (89 pass locally).
- Secret scanner passes; `.env` is not tracked and was never tracked in repository history; commit
  author emails use the GitHub noreply address.
- Secret redaction covers event payloads, approval action snapshots, audit details, and logs using
  common credential patterns plus configured secret values. It is not DLP. v0.1.1 fixes a JSON
  exception-traceback bypass and masks mapping keys.
- This report is compiled from committed raw reports; no new model calls were made for it.
  Re-running the benchmark commands yourself requires your own LLM credentials and incurs
  provider charges.

## Limits

- Synthetic, small, single-file tasks; one model; one run per configuration; no external benchmark.
- The retry/compaction/governance ablations do not establish general performance improvements.
- No multi-run variance study, rubric LLM judge, repository-scale tasks, or Docker-sandbox
  evaluation yet.
- Policy rules are syntactic (Python regex + lexical paths); shell syntax, symlinks, and
  re-evaluating an already-approved batch are not handled. See the
  [threat model](../docs/security/threat-model.md) and [Week 7 summary](../docs/week7-summary.md).
- v0.1.1 quota admission is process-local; concurrent runs can each receive remaining headroom,
  token budgets are checked per policy cycle, and a timed-out worker thread may outlive the
  timeout. Per-run SDK cost budgets are guardrails, not a project-wide provider hard limit. Set
  provider-side spend limits. Licensing and data-protection review remains a human task (see the
  [legal checklist](../docs/legal-review-checklist.md)).
- The release demo is the console/API flow already exercised in tests and documented in the
  repository; no video was produced.

## Reproduce

The full command shapes are in [evals/README.md](../evals/README.md) and the release notes.
Summary:

```bash
uv sync --extra agent
# configure .env (LLM_MODEL, LLM_API_KEY, LLM_BASE_URL; never commit it)
uv run --extra agent agentgov-eval validate evals/week5_real_tasks.json
uv run --extra agent agentgov-eval run evals/week5_real_tasks.json \
  --output /tmp/week6-baseline.md \
  --run-dir .eval-runs/week6-baseline \
  --max-concurrency 4
```

The exact committed commands for the ablation runs are in
[docs/week6-summary.md](../docs/week6-summary.md) and [docs/roadmap.md](../docs/roadmap.md).

## Fresh-clone verification (2026-12-17)

A fresh `--depth 1` clone was installed with `uv sync --frozen` (core/dev dependencies) and the
test suite was run without model credentials: clone **56.6 s**, clone + install **65.8 s**
cumulative, clone + install + **80 tests passed** in **97.9 s** cumulative. The test phase itself
was 18.72 s. This verifies the core install/test path; real sessions and evaluation runs still need
the `agent` extra and `.env`.
