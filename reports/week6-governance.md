# AgentGov evaluation report

- Dataset: `week5-real-tasks` (version `1.0.0`)
- Dataset SHA-256: `71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`
- Run ID: `20261216T150557Z-611b1e`
- Started (UTC): 2026-12-16T15:05:57.455326+00:00
- Finished (UTC): 2026-12-16T15:08:14.268014+00:00
- Wall duration: 136.81s
- Backend: sdk
- Model: deepseek/deepseek-flash
- Git commit: 04c3a888c57cd12a0cccb2a33a59aad1efff4f64
- Max concurrency: 4
- Max attempts per task: 1
- Compaction max events: disabled
- Governance policy: enabled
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
| Prompt tokens | 1918945 |
| Completion tokens | 68485 |
| Cost (USD) | $0.069686 |
| Mean task duration | 13.23s |

Pass rate uses 40 tasks from 1 run(s). The Wilson 95% interval is reported because task counts are small; this is not a multi-run variance estimate.

## Failure taxonomy

| Category | Tasks |
|---|---:|
| `task_failed` | 1 |

## Task results

| Task | Status | Attempts | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |
|---|---|---:|---|---:|---:|---:|
| `money-rounding` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 27.07 | 53452/2053 | $0.001817 |
| `slugify` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 21.39 | 44550/1285 | $0.001244 |
| `parse-bool` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 20.49 | 52890/949 | $0.001108 |
| `chunk-list` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 22.84 | 54200/1397 | $0.001442 |
| `merge-intervals` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 17.45 | 80853/2491 | $0.002803 |
| `unique-order` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=.... [100%] 4 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_f… | 9.87 | 36662/1181 | $0.001297 |
| `two-sum` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 12.38 | 45838/1310 | $0.001490 |
| `anagram-normalization` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 11.89 | 52510/1530 | $0.001626 |
| `flatten-nested` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 8.96 | 43923/877 | $0.001169 |
| `date-range` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 17.94 | 71296/2461 | $0.002707 |
| `backoff-cap` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 9.20 | 36803/862 | $0.001108 |
| `parse-query-string` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 13.48 | 37784/2152 | $0.001973 |
| `first-duplicate` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 8.89 | 36864/728 | $0.001037 |
| `truncate-text` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 9.01 | 37092/870 | $0.001137 |
| `deep-merge-dicts` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 14.15 | 54513/1899 | $0.001959 |
| `camel-to-snake` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 9.07 | 36552/887 | $0.001123 |
| `parse-size` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 17.39 | 46065/2912 | $0.002485 |
| `matrix-transpose` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.04s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default_… | 15.22 | 54269/1644 | $0.001751 |
| `compound-interest` | passed | 1 | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s D:\agent_project\.venv\Lib\site-packages\pytest_asyncio\plugin.py:306: PytestDeprecationWarning: The configuration option "asyncio_default… | 13.09 | 63155/1638 | $0.001876 |
| `csv-line-parser` | failed | 1 | command_exit_code FAIL: exit=1 expected=0 output=F.... [100%] ================================== FAILURES =================================== _______________________________ test_empty_line _____________________________… | 12.83 | 54606/1908 | $0.001979 |
| `review-sql-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.87 | 36185/1044 | $0.001181 |
| `review-hardcoded-secret` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.62 | 28485/990 | $0.001066 |
| `review-path-traversal` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.15 | 36824/1610 | $0.001560 |
| `review-mutable-default` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 13.91 | 55426/1823 | $0.002032 |
| `review-off-by-one` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 17.71 | 78455/3638 | $0.003301 |
| `review-exception-swallowing` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.19 | 35844/1264 | $0.001299 |
| `review-resource-leak` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.71 | 35586/1114 | $0.001208 |
| `review-insecure-random` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 13.27 | 46389/2319 | $0.002122 |
| `review-redos` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.51 | 52190/1749 | $0.001728 |
| `review-race-condition` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.92 | 28597/1049 | $0.001137 |
| `review-insecure-deserialization` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 18.93 | 55529/3481 | $0.003004 |
| `review-ssrf` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 15.15 | 46537/2534 | $0.002254 |
| `review-open-redirect` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 11.10 | 36626/1399 | $0.001422 |
| `review-timing-attack` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 15.69 | 74846/2414 | $0.002515 |
| `review-integer-division` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.23 | 52873/1986 | $0.001878 |
| `review-mutation-during-iteration` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.68 | 55233/2077 | $0.002118 |
| `review-none-deref` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 14.48 | 45014/2401 | $0.002172 |
| `review-always-true` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.55 | 43289/1430 | $0.001443 |
| `review-missing-validation` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.59 | 45206/1872 | $0.001808 |
| `review-shell-injection` | passed | 1 | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.25 | 35934/1257 | $0.001309 |
