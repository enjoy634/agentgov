# AgentGov evaluation report

- Dataset: `week5-real-tasks` (version `1.0.0`)
- Dataset SHA-256: `71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`
- Run ID: `20261216T054730Z-e70f38`
- Started (UTC): 2026-12-16T05:47:30.524942+00:00
- Finished (UTC): 2026-12-16T05:52:21.835733+00:00
- Wall duration: 291.31s
- Backend: sdk
- Model: deepseek/deepseek-flash
- Git commit: 04c3a888c57cd12a0cccb2a33a59aad1efff4f64
- Max concurrency: 4
- Max attempts per task: 1
- Compaction max events: 10
- Governance policy: disabled
- Runs: 1

## Summary

| Metric | Value |
|---|---|
| Tasks | 40 |
| Passed | 38 |
| Failed | 0 |
| Errors | 0 |
| Timeouts | 2 |
| Pass rate | 38/40 (95.0%) |
| Wilson 95% CI | 83.5% – 98.6% |
| Prompt tokens | 2356138 |
| Completion tokens | 129108 |
| Cost (USD) | $0.123432 |
| Mean task duration | 27.94s |

Pass rate uses 40 tasks from 1 run(s). The Wilson 95% interval is reported because task counts are small; this is not a multi-run variance estimate.

## Failure taxonomy

| Category | Tasks |
|---|---:|
| `timeout` | 2 |

## Task results

| Task | Status | Attempts | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |
|---|---|---:|---|---:|---:|---:|
| `money-rounding` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 23.44 | 37790/1802 | $0.001933 |
| `slugify` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 21.01 | 36558/1010 | $0.001179 |
| `parse-bool` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 24.25 | 44870/1851 | $0.001952 |
| `chunk-list` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 26.70 | 37811/2489 | $0.002348 |
| `merge-intervals` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 7.70 | 36986/718 | $0.001030 |
| `unique-order` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=.... [100%] 4 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_f… | 12.00 | 45197/1766 | $0.001893 |
| `two-sum` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 12.82 | 37139/2031 | $0.001991 |
| `anagram-normalization` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 6.51 | 28890/552 | $0.000826 |
| `flatten-nested` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 29.36 | 104863/4416 | $0.004850 |
| `date-range` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 21.68 | 83002/3796 | $0.004172 |
| `backoff-cap` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 35.96 | 112930/5425 | $0.005706 |
| `parse-query-string` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 74.87 | 206210/12943 | $0.011866 |
| `first-duplicate` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 50.76 | 97412/9226 | $0.007691 |
| `truncate-text` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 18.12 | 45235/1934 | $0.002019 |
| `deep-merge-dicts` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 20.86 | 61954/3650 | $0.003467 |
| `camel-to-snake` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.01s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 9.87 | 37302/1456 | $0.001520 |
| `parse-size` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 20.33 | 47319/3731 | $0.003240 |
| `matrix-transpose` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 14.01 | 45664/1971 | $0.002030 |
| `compound-interest` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 14.09 | 45480/2427 | $0.002314 |
| `csv-line-parser` | timeout | 1 | agent run timed out: agent run timed out after 180.0s | 185.04 | 0/0 | $0.000000 |
| `review-sql-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 21.27 | 79661/3983 | $0.003953 |
| `review-hardcoded-secret` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.22 | 35792/1083 | $0.001183 |
| `review-path-traversal` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 16.77 | 52861/2745 | $0.002614 |
| `review-mutable-default` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.18 | 28503/928 | $0.001031 |
| `review-off-by-one` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 63.21 | 170597/14443 | $0.012504 |
| `review-exception-swallowing` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 37.24 | 116410/7370 | $0.006812 |
| `review-resource-leak` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.00 | 35235/955 | $0.001079 |
| `review-insecure-random` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.50 | 27710/915 | $0.000980 |
| `review-redos` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 19.01 | 46403/3126 | $0.002815 |
| `review-race-condition` | timeout | 1 | agent run timed out: agent run timed out after 120.0s | 125.01 | 0/0 | $0.000000 |
| `review-insecure-deserialization` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.48 | 36356/1610 | $0.001546 |
| `review-ssrf` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 26.62 | 70302/4986 | $0.004486 |
| `review-open-redirect` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 20.85 | 68464/3346 | $0.003246 |
| `review-timing-attack` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 39.83 | 111522/6881 | $0.006143 |
| `review-integer-division` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.50 | 52841/2183 | $0.002236 |
| `review-mutation-during-iteration` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 16.36 | 52858/3067 | $0.002788 |
| `review-none-deref` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 20.30 | 61293/3398 | $0.003029 |
| `review-always-true` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.82 | 35369/986 | $0.001099 |
| `review-missing-validation` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.86 | 35736/1312 | $0.001312 |
| `review-shell-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 13.02 | 45613/2597 | $0.002548 |
