# Week 5 summary — Real tasks, baseline, and minimal console

Date: 2026-12-16 (Asia/Shanghai; evaluation runs are UTC 2026-12-16T04:52–04:57).
Accelerated: checklist items were completed in one real working session under the acceleration rule
in [roadmap.md](roadmap.md). All timestamps and numbers below came from real runs.

## Delivered

- `evals/week5_real_tasks.json`: 40 tasks.
  - 20 code tasks across money rounding, slugify, boolean parsing, chunking, intervals, ordering,
    two-sum, anagrams, flattening, inclusive date ranges, capped backoff, query parsing,
    first-duplicate detection, truncation, deep merge, camel-to-snake, size parsing, matrix
    transpose, compound interest, and CSV parsing.
  - Each code task has visible tests in `setup_files`, canonical test/hidden test files in
    `scoring_files` (written after the agent finishes), and a `command_exit_code` scorer running
    pytest with `--noconftest` and `-o addopts=`.
  - 20 review tasks with one seeded correctness/security issue each, scored by function-name and
    issue-keyword checks in `review.md`.
  - `scripts/build_week5_dataset.py --check` verifies every code task fails with its starter and
    passes with its reference implementation.
- Evaluation harness additions: `scoring_files`, `failure_category` per task, and a failure
  taxonomy section in Markdown/JSON reports.
- Baseline and stability repeat reports:
  [reports/week5-baseline.md](../reports/week5-baseline.md),
  [reports/week5-baseline-repeat.md](../reports/week5-baseline-repeat.md), with JSON siblings.
- Console backend:
  - `GET /api/v1/auth/me` for admin/project-key identity;
  - admin-only `GET /api/v1/eval-reports` and `GET /api/v1/eval-reports/{filename}` reading
    `AGENTGOV_REPORTS_ROOT` (default `./reports`);
  - static `/console/` serving and `/` redirect; Dockerfile copies `web/`, `evals/`, `reports/`.
- Console frontend (`web/`): connect with admin/project API key, project selector, session list and
  creation, polling timeline, message send/stop, pending approvals with approve/reject, and an
  admin-only eval diff view. Model/tool output is rendered as text (`textContent`), not HTML.
- Tests: image/report API tests, identity tests, console static serving; **58 pytest tests** in
  total.

## Evidence (real runs)

- Quality gates: `ruff check`, `ruff format --check`, `mypy src` (strict), `pytest` (58 passed),
  `node --check web/app.js`, and the secret scan passed locally.
- CI: `49721608642` (fix commit) and `49723792362` (console commit) passed both `quality` and
  `agent-sdk`.
- Baseline (`week5-real-tasks` v1.0.0, `deepseek/deepseek-flash`, max concurrency 4, clean commit
  `91fd79b`, run `20261216T045226Z-8b684d`):
  - **39/40 passed** (97.5%, Wilson 95% CI 87.1%–99.6%) in 1 run;
  - 1,935,213 prompt / 67,580 completion tokens; **$0.068347**; 152.25s wall; mean task 13.64s;
  - failure taxonomy: `task_failed: 1`; the task was `csv-line-parser`.
  - The failure: the agent implementation returned `['']` for `parse_csv_line("")`; the hidden
    test expects `[]`. The prompt says "per standard CSV rules" without an explicit empty-line
    contract, so this is an edge-case specification ambiguity as well as a test failure.
- Stability repeat (same model/dataset, clean commit `cb2db9b`, run
  `20261216T045542Z-0b338c`, explicitly not an optimization candidate):
  - **40/40 passed** in 1 run; 1,829,893 prompt / 66,883 completion tokens; **$0.066976**;
    114.63s wall; mean task 11.25s; failure taxonomy empty.
  - Run-to-run variance moved the single boundary-case task; treat a single run as the reported
    unit, which is why the reports state runs and Wilson intervals.
- Browser flow against a local gateway (`uvicorn` with the local SDK runtime and DeepSeek):
  - connected as admin, project "Console Demo" loaded; created session "Console approval demo";
  - sent `echo console-approval` through the terminal tool; policy required approval; session
    timeline showed `waiting_for_confirmation` and the approvals panel showed
    `terminal [require_approval]: echo console-approval`;
  - clicked Approve in the console; timeline recorded `approval_decided`, `running`, observation
    `console-approval`, and `finished`; the final session usage was 13,275 prompt / 142 completion
    tokens and $0.000383; no server errors were logged;
  - the Eval diff tab listed `week5-baseline.json` and `week5-baseline-repeat.json`, and comparing
    them reported "Changed tasks: 1 (1 improved, 0 regressed)" with `csv-line-parser` moving
    failed→passed.
- The demo server was stopped after verification; no demo database or web assets were committed.

## Known limitations

- The Week 5 benchmark is synthetic mini-repos, not an external benchmark. The 20 code tasks are
  small and single-file; the 20 review tasks are seeded snippets with deterministic keyword checks.
  Review keyword scoring can over- or under-credit subtle reviews.
- The empty-line CSV contract is ambiguous in v1.0.0. Tighten that prompt before using this task for
  strong claims; the baseline and repeat reports preserve the results as observed.
- Evaluation runs the agent locally (not the Docker sandbox), so file scorers inspect the host
  workspace. `scoring_files` are hidden until after the agent finishes, visible tests are restored
  from canonical copies, and pytest runs with `--noconftest`; this is mitigation, not full
  isolation. Agents still have host-level tool access during the run, and scorer commands are
  trusted code.
- Only one model (`deepseek/deepseek-flash`) was measured. One baseline and one repeat are not a
  candidate optimization or a variance study; the console diff is a real comparison of those two
  reports only.
- The console is a minimal operator UI: polling (2.5s) rather than SSE, no project/key/policy
  management, no pagination beyond the event query limit, and admin-only eval reports read files
  from the server's reports directory. It has API tests plus a manually exercised browser flow, not
  an automated browser test. API keys are held in browser `sessionStorage`.
- Evaluation reports are files, not database rows, and there is no eval-run API persistence yet.
- The Docker Compose verification remains a follow-up item from Week 1.

## Errata (added with Week 6)

The dataset SHA-256 recorded in the committed Week 5 reports originally hashed the working-tree
bytes, which happened to use CRLF line endings (`d356e5d9…`). Dataset hashing now strips a UTF-8
BOM and normalizes CRLF/CR to LF before hashing. The Week 5 reports' `dataset_sha256` fields were
recomputed to the canonical value (`71bce2aa…`) so they compare like-for-like with Week 6 reports;
no run data, pass rates, costs, tokens, or timestamps were changed. The JSON dataset content was
identical, only its line endings differed.
