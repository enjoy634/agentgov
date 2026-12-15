# Week 4 summary — Evaluation skeleton

Date: 2026-12-16 (Asia/Shanghai; the recorded evaluation run is UTC 2026-12-15T16:08–16:09).
Accelerated: checklist items were completed in one real working session under the acceleration rule
in [roadmap.md](roadmap.md). All timestamps are real.

## Delivered

- `agentgov.evaluation` package:
  - dataset schema (`src/agentgov/evaluation/dataset.py`): versioned JSON, unique task IDs,
    relative-path validation, setup files, discriminated scorer configs;
  - 9 scorer types (`scorers.py`): file existence/content/absence/JSON/regex, Python script stdout,
    command exit code, and final-message content;
  - SDK executor (`executor.py`) over the local `LocalSdkRuntime`, with final-message and
    usage extraction, timeout handling, and clean runtime shutdown;
  - runner (`runner.py`): fresh per-task workspace/state, bounded concurrency, setup files,
    agent-error/timeout/scorer-error classification, and per-task durations/tokens/cost;
  - Markdown + JSON reports (`report.py`): dataset SHA-256, run ID, UTC timestamps, backend/model,
    git commit/dirty state, pass rate, Wilson 95% CI, per-task results and totals;
  - CLI (`cli.py`): `agentgov-eval validate` and `agentgov-eval run`, exposed as a project script.
- `evals/sample_tasks.json`: 10 small deterministic tasks exercising file create/edit/rename/delete,
  JSON, regex, nested paths, script output, and multi-file reasoning.
- `evals/README.md`: dataset/scorer format, trusted-code warning, and run commands.
- Committed sample run: [reports/week4-sample-eval.md](../reports/week4-sample-eval.md) and
  [reports/week4-sample-eval.json](../reports/week4-sample-eval.json).
- Tests: `tests/test_evaluation.py` covering schema validation, all scorer types, result
  classification, concurrency bounds, report rendering/JSON, CLI validation, and message extraction.
- `pyproject.toml` `agentgov-eval` console-script entry; `.eval-runs/` git-ignored.

## Evidence (real runs)

- Quality gates: `ruff check`, `ruff format --check`, `mypy src` (strict), **53 pytest tests** pass.
- Harness commit `339c7b3a1ec5ba6c2e6dae41b7018f7fab8f617c`; CI run
  `49584929911` passed both `quality` and `agent-sdk` jobs.
- Real sample evaluation executed on a clean working tree at that commit:
  - dataset `sample-tasks` v1.0.0, SHA-256
    `72827cf01c195fb3595212570bfd03185014c9d4658b282da02a70bbabe019cb`;
  - model `deepseek/deepseek-flash`, backend `sdk`, max concurrency 2, 1 run;
  - **10/10 tasks passed**, 288,846 prompt tokens, 4,717 completion tokens, $0.006982,
    37.47s wall time, mean task duration 7.48s;
  - report metadata records the clean harness commit (no dirty-tree marker), and the report and
    JSON were committed as artifacts.
- A single-task real smoke before the full run passed 1/1 (20.8s, $0.000926) and exercised the CLI,
  executor, scorer, report writer, and Markdown rendering.

## Known limitations

- This is a harness-validation set: 10 synthetic, simple tasks, one run. The 10/10 result is not a
  benchmark or evidence of general coding-agent capability; Wilson 95% CI is 72.2%–100.0%.
- The evaluator uses the local SDK runtime, not the Docker sandbox; file-based scorers inspect the
  host workspace. Running untrusted agent code in evaluation is not isolated yet.
- Datasets and scorers are trusted code: command/script scorers execute programs. There is no
  sandboxing for scorers.
- No database persistence or API for eval datasets/runs yet; results are file-based reports.
- No model baseline comparison, retries, repeated-run variance, LLM judge, failure taxonomy, or CI
  regression gate yet; these are Week 5–6 work. The report notes the single-run limitation.
- `command_exit_code` and Python script scorers use the current interpreter/environment and may be
  platform-dependent. Setup commands are not part of the Week 4 dataset schema.
- The CLI's real backend requires the `agent` extra and LLM credentials; `validate` works without
  the extra. API keys are never written to reports.
