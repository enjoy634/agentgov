# Week 6 summary — Ablations, observability, and measured overhead

Date: 2026-12-16 (Asia/Shanghai). Evaluation runs are UTC 05:40–15:12 on the same calendar day.

All Week 6 evaluation runs used `evals/week5_real_tasks.json` v1.0.0 (40 tasks; canonical
SHA-256 `71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`),
`deepseek/deepseek-flash`, `--max-concurrency 4`, and one run per configuration. The baseline,
compaction, and governance runs were on clean commit `04c3a88`; the retry run was on clean commit
`b343b80` (the retry workspace-isolation fix, which does not affect the other runs' behavior).

## Delivered

- Evaluation ablation flags in `agentgov-eval run`:
  - `--max-attempts N`: retry non-passing tasks in fresh attempts; per-task `attempts` and summed
    duration/tokens/cost are recorded. Retry attempts use separate `attempts/<n>/` workspaces to
    avoid deleting a workspace still held by a Windows terminal worker.
  - `--compaction-max-events N`: enable the SDK LLM-summarizing condenser at an event threshold
    (minimum 8); summary calls use the SDK's `condenser` usage id.
  - `--policy-file PATH`: run non-interactive allow/deny governance rules; `require_approval` is
    rejected because evaluation has no operator to decide it. `evals/policies/allow_all.json` is the
    allow-all control.
  - Report metadata records `max_attempts`, `compaction_max_events`, and `governance_enabled`.
- Observability:
  - `/metrics` with Prometheus HTTP, session/event, tool, approval, policy-denial, and token/cost
    counters; route labels use route templates.
  - OpenTelemetry spans for session runs, tool calls, approval waits, policy denials, and real LLM
    calls (an SDK LLM wrapper), with a JSONL sink by default or OTLP/HTTP export when configured
    (optional Langfuse OTLP ingestion is configured from `LANGFUSE_*` environment variables).
  - `AGENTGOV_LOG_FORMAT=json` structured logs.
  - Tests for metrics, tracing spans, Langfuse OTLP configuration resolution, and JSON logging.
- Dataset hash canonicalization: dataset SHA-256 now strips a UTF-8 BOM and normalizes CRLF/CR to
  LF before hashing, so checkout line-ending settings no longer change dataset identity. The Week 5
  reports' `dataset_sha256` was rehashed from the old raw-CRLF value to the canonical value; no run
  data or benchmark numbers changed. See the errata note in [week5-summary.md](week5-summary.md).
- 65 pytest tests pass; local ruff, format, mypy, and secret-scan checks pass. CI green for the code
  commits: `de816ac` (ablations), `04c3a88` (observability), `b343b80` (retry workspace fix).

## Real evaluation results

| Run | Configuration | Passed | Cost (USD) | Prompt tokens | Completion tokens | Wall (s) | Mean task (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| Week 6 baseline | defaults | 38/40 | 0.087610 | 2,285,310 | 93,132 | 167.87 | 16.19 |
| Retry | `max_attempts=2` | 39/40 | 0.069631 | 2,032,329 | 79,028 | 251.88 | 16.80 |
| Compaction | `compaction_max_events=10` | 38/40 | 0.123432 | 2,356,138 | 129,108 | 291.31 | 27.94 |
| Governance | `allow_all.json` | 39/40 | 0.069686 | 1,918,945 | 68,485 | 136.81 | 13.23 |

Context (same dataset, same model, earlier Week 5 runs without the new flags): baseline
[39/40, $0.068347, 152.25s](week5-summary.md) and repeat 40/40, $0.066976, 114.63s. The fresh Week 6
baseline is noticeably more expensive and slower than both Week 5 runs, showing that single-run
differences on this 40-task set are large. Wilson 95% intervals are 83.5%–98.6% for 38/40 and
87.1%–99.6% for 39/40; these describe task sampling, not run-to-run variance.

### Retry

- One task was retried: `csv-line-parser` used two attempts and still failed. The other 39 tasks
  passed or failed on their first attempt.
- The Week 6 retry candidate passed 39/40 versus the fresh baseline's 38/40, but the changed task was
  `chunk-list`, which passed on its *first* attempt. Therefore the pass-count delta is run variance,
  not retry recovery. The fixed retry path itself was exercised successfully: the second attempt
  ran, was scored, and its cost was included.
- The cost of the retry is visible at task level: `csv-line-parser` cost **$0.013408** across two
  failed attempts (193.87s) versus **$0.003141** for the baseline's single failed attempt (20.96s).
  On this suite, retrying task failures did not improve correctness; the retried task failed the
  hidden test on both attempts, including the ambiguous `parse_csv_line("")` contract.
- Conclusion: retry plumbing is validated, but this one-run retry policy shows no benefit. A useful
  next step is to gate retries by failure category (for example, transient executor/timeout errors)
  or investigate the retried task's prompt contract rather than retrying scoring failures blindly.

### Compaction

- The condenser was genuinely active: **71 `Condensation` events occurred across 29 of the 40
  tasks** in the SDK state for this run.
- Aggressive compaction (`max_events=10`) produced **38/40**—no pass-rate gain—while cost rose by
  **$0.035822** (+40.9% versus the fresh baseline), prompt tokens by 70,828, completion tokens by
  35,976, and wall time by 123.44s. The paired per-task duration median increased by 3.514s.
- Failures changed to two timeouts: `csv-line-parser` (180s) and `review-race-condition` (120s);
  `chunk-list` improved from failed to passed. The baseline's failures were `csv-line-parser` and
  `chunk-list`.
- Timed-out tasks report zero captured usage in the report (the usage event was not recorded before
  timeout), so the true token/cost cost of this compaction run is at least as high as reported.
- Conclusion: event-count compaction at 10 is too aggressive for these short tasks; the summary
  calls and extra runtime outweigh any reduction in prompt size, and two tasks timed out. This is a
  legitimate negative ablation result. Tune the threshold (the SDK default settings minimum is 20)
  or test token-based triggering on longer context workloads before using it as an optimization.

### Governance overhead

- The allow-all policy run produced 39/40 at $0.069686 and 136.81s, with only `csv-line-parser`
  failing. It sits inside the no-policy Week 5 reference band ($0.068347 / 152.25s and
  $0.066976 / 114.63s), so end-to-end policy overhead (including the confirmation pause/resume
  path) is not detectable above model/run noise at this sample size.
- The deterministic policy engine microbenchmark (5 representative rules, 50,000 decisions) measured
  **mean 8.009 µs**, p50 7.8 µs, p95 9.8 µs, or 122,757 decisions/s on this machine. That is the
  rule-evaluation component only; it excludes model time and the SDK confirm/resume cycle.
- Report: [week6-policy-benchmark.json](../reports/week6-policy-benchmark.json). The script is
  `scripts/benchmark_policy.py` (50,000 iterations by default).

## Observability evidence

- A real tracing smoke against the local gateway with DeepSeek produced this span set for one
  approval-gated terminal action: **2 × `agentgov.session.run`, 1 × `agentgov.approval.wait`,
  1 × `agentgov.tool.call`, 2 × `agentgov.llm.call`**. The approval and tool spans are children of
  the waiting session span; the LLM spans are separate roots (their wrapper runs on the SDK worker
  thread and is not parented to the session span).
- The sample is committed as [week6-trace-example.jsonl](../reports/week6-trace-example.jsonl). It
  contains random local session/project/approval ids, model name, span names, timings, and tool/status
  attributes; it contains no prompts, API keys, or secrets.
- `/metrics` returned HTTP 200 during the same smoke and contained the LLM token counter. The
  gateway API tests assert the HTTP/session/event metric families.
- Langfuse is optional and disabled by default. Its OTLP endpoint + Basic-auth configuration is
  unit-tested with environment overrides; no live Langfuse project was available in this
  environment, so live export is **not verified**. The platform remains fully functional without it.
- Traces are off by default and use a local JSONL file unless an OTLP/Langfuse endpoint is
  explicitly configured. Session spans do not set zero-valued usage attributes when no usage was
  recorded yet.

## Limitations and cautions

- One run per configuration, one model. Observed cost differences between identical/control runs
  (Week 5 baseline vs fresh Week 6 baseline) are large enough that single-run pass/cost deltas must
  not be presented as causal improvements. The useful confirmations here are the mechanisms
  (compaction actually condensed 29 tasks; retry ran a second attempt; governance policy executed)
  and the clear negative result for aggressive compaction.
- The retry and governance candidate pass deltas versus the fresh baseline are mostly or entirely
  run variance; the only task-level retry evidence is one twice-failed task.
- Only `max_events=10` compaction and `max_attempts=2` retry were measured. No threshold sweep,
  retry-on-error-only policy, or long-context corpus was evaluated yet.
- Evaluation still runs the agent on the host; retries and compaction do not change the Week 5
  isolation caveats. Timeout usage under-reporting is noted above.
- Observability has no trace UI or prompt-content capture; LLM spans are not nested under session
  spans; Prometheus counters are process-local and `/metrics` is unauthenticated. Langfuse live
  export is unverified.
- The retry report is on commit `b343b80` and the other three are on `04c3a88`; the only difference
  is the retry workspace-isolation fix.

## Next

Week 7 (hardening and security): fault injection (kill/restart), adversarial policy tests, secret
redaction, e2e tests, and docs. Week 6 follow-ups worth doing if time allows: gate retries by
transient failure class, tune compaction thresholds with a threshold sweep, and isolate end-to-end
governance overhead with a longer paired runtime experiment.
