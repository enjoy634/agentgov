# AgentGov evaluation report

- Dataset: `sample-tasks` (version `1.0.0`)
- Dataset SHA-256: `72827cf01c195fb3595212570bfd03185014c9d4658b282da02a70bbabe019cb`
- Run ID: `20261215T160838Z-97849c`
- Started (UTC): 2026-12-15T16:08:38.462968+00:00
- Finished (UTC): 2026-12-15T16:09:15.936850+00:00
- Wall duration: 37.47s
- Backend: sdk
- Model: deepseek/deepseek-flash
- Git commit: 339c7b3a1ec5ba6c2e6dae41b7018f7fab8f617c
- Max concurrency: 2
- Runs: 1

## Summary

| Metric | Value |
|---|---|
| Tasks | 10 |
| Passed | 10 |
| Failed | 0 |
| Errors | 0 |
| Timeouts | 0 |
| Pass rate | 10/10 (100.0%) |
| Wilson 95% CI | 72.2% – 100.0% |
| Prompt tokens | 288846 |
| Completion tokens | 4717 |
| Cost (USD) | $0.006982 |
| Mean task duration | 7.48s |

Pass rate uses 10 tasks from 1 run(s). The Wilson 95% interval is reported because task counts are small; this is not a multi-run variance estimate.

## Task results

| Task | Status | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |
|---|---|---|---:|---:|---:|
| `hello-file` | passed | file_contains PASS: hello.txt contains the expected text | 17.72 | 20391/537 | $0.000690 |
| `math-answer` | passed | file_regex PASS: answer.txt matches the expected pattern | 18.37 | 34238/448 | $0.000719 |
| `edit-readme` | passed | file_contains PASS: README.md contains the expected text; file_contains PASS: README.md contains the expected text | 5.84 | 27800/591 | $0.000780 |
| `nested-util` | passed | file_regex PASS: src/util.py matches the expected pattern; file_regex PASS: src/util.py matches the expected pattern | 5.42 | 42143/680 | $0.000915 |
| `json-config` | passed | file_json_equals PASS: config.json has the expected JSON value | 4.87 | 27232/462 | $0.000674 |
| `rename-draft` | passed | file_exists PASS: final.txt exists; file_contains PASS: final.txt contains the expected text; file_not_exists PASS: draft.txt is absent | 4.76 | 20343/335 | $0.000562 |
| `delete-obsolete` | passed | file_not_exists PASS: obsolete.txt is absent | 4.27 | 27498/462 | $0.000695 |
| `fix-typo` | passed | file_contains PASS: notes.md contains the expected text; file_not_contains PASS: notes.md does not contain the forbidden text | 4.16 | 27361/425 | $0.000652 |
| `sum-script` | passed | python_script_stdout PASS: sum.py exit=0 stdout/err=5 | 4.66 | 27098/315 | $0.000566 |
| `multi-file` | passed | file_regex PASS: result.txt matches the expected pattern | 4.75 | 34742/462 | $0.000728 |
