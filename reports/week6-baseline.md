# AgentGov evaluation report

- Dataset: `week5-real-tasks` (version `1.0.0`)
- Dataset SHA-256: `71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`
- Run ID: `20261216T054049Z-a653c0`
- Started (UTC): 2026-12-16T05:40:49.893022+00:00
- Finished (UTC): 2026-12-16T05:43:37.766590+00:00
- Wall duration: 167.87s
- Backend: sdk
- Model: deepseek/deepseek-flash
- Git commit: 04c3a888c57cd12a0cccb2a33a59aad1efff4f64
- Max concurrency: 4
- Max attempts per task: 1
- Compaction max events: disabled
- Governance policy: disabled
- Runs: 1

## Summary

| Metric | Value |
|---|---|
| Tasks | 40 |
| Passed | 38 |
| Failed | 2 |
| Errors | 0 |
| Timeouts | 0 |
| Pass rate | 38/40 (95.0%) |
| Wilson 95% CI | 83.5% – 98.6% |
| Prompt tokens | 2285310 |
| Completion tokens | 93132 |
| Cost (USD) | $0.087610 |
| Mean task duration | 16.19s |

Pass rate uses 40 tasks from 1 run(s). The Wilson 95% interval is reported because task counts are small; this is not a multi-run variance estimate.

## Failure taxonomy

| Category | Tasks |
|---|---:|
| `task_failed` | 2 |

## Task results

| Task | Status | Attempts | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |
|---|---|---:|---|---:|---:|---:|
| `money-rounding` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 25.35 | 45189/1727 | $0.001568 |
| `slugify` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 21.89 | 36126/1042 | $0.000983 |
| `parse-bool` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 25.84 | 53579/1444 | $0.001433 |
| `chunk-list` | failed | 1 | command_exit_code FAIL: exit=1 expected=0 output=F..... [100%] ================================== FAILURES =================================== _______________________ test_tuple_input_returns_lists _____________________… | 23.66 | 54276/1053 | $0.001209 |
| `merge-intervals` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 9.69 | 44399/881 | $0.000998 |
| `unique-order` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=.... [100%] 4 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_f… | 11.98 | 52559/1529 | $0.001444 |
| `two-sum` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 14.62 | 67578/2072 | $0.002442 |
| `anagram-normalization` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 19.31 | 105313/2907 | $0.003053 |
| `flatten-nested` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 15.43 | 63950/1788 | $0.001747 |
| `date-range` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 14.40 | 59915/1722 | $0.002212 |
| `backoff-cap` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 83.12 | 260749/14249 | $0.011140 |
| `parse-query-string` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 16.98 | 47434/2939 | $0.002575 |
| `first-duplicate` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 10.74 | 59892/1146 | $0.001468 |
| `truncate-text` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 6.80 | 36316/594 | $0.000930 |
| `deep-merge-dicts` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 12.84 | 56967/2262 | $0.002282 |
| `camel-to-snake` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 19.56 | 53963/3994 | $0.003190 |
| `parse-size` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 55.90 | 192499/10883 | $0.009006 |
| `matrix-transpose` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 8.29 | 35972/649 | $0.000931 |
| `compound-interest` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 11.03 | 67067/1532 | $0.002023 |
| `csv-line-parser` | failed | 1 | command_exit_code FAIL: exit=1 expected=0 output=F.... [100%] ================================== FAILURES =================================== _______________________________ test_empty_line _____________________________… | 20.96 | 46744/3929 | $0.003141 |
| `review-sql-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.58 | 35664/929 | $0.001090 |
| `review-hardcoded-secret` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 14.22 | 44190/1757 | $0.001699 |
| `review-path-traversal` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.28 | 45302/1979 | $0.001867 |
| `review-mutable-default` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.15 | 44571/1616 | $0.001615 |
| `review-off-by-one` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.46 | 52019/2075 | $0.001935 |
| `review-exception-swallowing` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.76 | 28842/1117 | $0.001177 |
| `review-resource-leak` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 20.30 | 77046/3360 | $0.003186 |
| `review-insecure-random` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.94 | 28995/1130 | $0.001189 |
| `review-redos` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 5.77 | 20780/738 | $0.000850 |
| `review-race-condition` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 23.41 | 68791/4720 | $0.003912 |
| `review-insecure-deserialization` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.41 | 43800/1416 | $0.001436 |
| `review-ssrf` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.78 | 29464/1594 | $0.001500 |
| `review-open-redirect` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.35 | 36393/1745 | $0.001614 |
| `review-timing-attack` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 11.25 | 43401/1509 | $0.001507 |
| `review-integer-division` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.69 | 37062/1795 | $0.001688 |
| `review-mutation-during-iteration` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.85 | 45168/1604 | $0.001622 |
| `review-none-deref` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.78 | 36703/1796 | $0.001691 |
| `review-always-true` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.69 | 51344/1450 | $0.001516 |
| `review-missing-validation` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.53 | 28559/1127 | $0.001159 |
| `review-shell-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.05 | 46729/1333 | $0.001581 |
