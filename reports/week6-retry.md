# AgentGov evaluation report

- Dataset: `week5-real-tasks` (version `1.0.0`)
- Dataset SHA-256: `71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`
- Run ID: `20261216T150817Z-4aa6ae`
- Started (UTC): 2026-12-16T15:08:17.143215+00:00
- Finished (UTC): 2026-12-16T15:12:29.024195+00:00
- Wall duration: 251.88s
- Backend: sdk
- Model: deepseek/deepseek-flash
- Git commit: b343b8000c4acbd1f6273bf90bb772279625dc6e
- Max concurrency: 4
- Max attempts per task: 2
- Compaction max events: disabled
- Governance policy: disabled
- Runs: 1

## Summary

| Metric | Value |
|---|---|
| Tasks | 40 |
| Passed | 39 |
| Failed | 1 |
| Errors | 0 |
| Timeouts | 0 |
| Pass rate | 39/40 (97.5%) |
| Wilson 95% CI | 87.1% – 99.6% |
| Prompt tokens | 2032329 |
| Completion tokens | 79028 |
| Cost (USD) | $0.069631 |
| Mean task duration | 16.80s |

Pass rate uses 40 tasks from 1 run(s). The Wilson 95% interval is reported because task counts are small; this is not a multi-run variance estimate.

## Failure taxonomy

| Category | Tasks |
|---|---:|
| `task_failed` | 1 |

## Task results

| Task | Status | Attempts | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |
|---|---|---:|---|---:|---:|---:|
| `money-rounding` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 17.25 | 36976/1455 | $0.001283 |
| `slugify` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 19.60 | 52922/1348 | $0.001334 |
| `parse-bool` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 16.17 | 36688/857 | $0.000937 |
| `chunk-list` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 20.55 | 45154/1015 | $0.001079 |
| `merge-intervals` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 9.00 | 37143/1079 | $0.001101 |
| `unique-order` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=.... [100%] 4 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_f… | 8.55 | 35897/703 | $0.000782 |
| `two-sum` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 12.13 | 46017/1688 | $0.001556 |
| `anagram-normalization` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 13.16 | 59393/1522 | $0.001468 |
| `flatten-nested` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 13.49 | 44913/1945 | $0.001657 |
| `date-range` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 7.88 | 44888/959 | $0.001024 |
| `backoff-cap` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 23.24 | 76452/3842 | $0.003198 |
| `parse-query-string` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 15.63 | 57108/2117 | $0.002141 |
| `first-duplicate` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 10.50 | 36182/1009 | $0.000971 |
| `truncate-text` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 7.88 | 36210/625 | $0.000745 |
| `deep-merge-dicts` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 9.40 | 37298/1077 | $0.001085 |
| `camel-to-snake` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 11.46 | 37415/1950 | $0.001627 |
| `parse-size` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 12.45 | 38106/1783 | $0.001592 |
| `matrix-transpose` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 7.88 | 35910/606 | $0.000707 |
| `compound-interest` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 7.05 | 36512/621 | $0.000750 |
| `csv-line-parser` | failed | 2 | command_exit_code FAIL: exit=1 expected=0 output=F.... [100%] ================================== FAILURES =================================== _______________________________ test_empty_line _____________________________… | 193.87 | 265803/17519 | $0.013408 |
| `review-sql-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.62 | 36455/1767 | $0.001448 |
| `review-hardcoded-secret` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 22.34 | 115122/3827 | $0.003721 |
| `review-path-traversal` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.23 | 35995/1210 | $0.001083 |
| `review-mutable-default` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 5.22 | 20843/645 | $0.000597 |
| `review-off-by-one` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.61 | 35584/1113 | $0.001000 |
| `review-exception-swallowing` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.45 | 35819/1304 | $0.001131 |
| `review-resource-leak` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.46 | 43150/1304 | $0.001177 |
| `review-insecure-random` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.79 | 35877/1494 | $0.001273 |
| `review-redos` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 39.64 | 115344/5158 | $0.004309 |
| `review-race-condition` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.12 | 38758/1972 | $0.001766 |
| `review-insecure-deserialization` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.07 | 35620/1176 | $0.001044 |
| `review-ssrf` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.74 | 36215/1542 | $0.001315 |
| `review-open-redirect` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.26 | 35830/1246 | $0.001098 |
| `review-timing-attack` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.25 | 44805/1631 | $0.001452 |
| `review-integer-division` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 13.79 | 74460/2506 | $0.002324 |
| `review-mutation-during-iteration` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.32 | 36471/1387 | $0.001241 |
| `review-none-deref` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.66 | 43552/1618 | $0.001388 |
| `review-always-true` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.06 | 35422/1026 | $0.000924 |
| `review-missing-validation` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 11.04 | 35839/1520 | $0.001302 |
| `review-shell-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.13 | 44181/1862 | $0.001592 |
