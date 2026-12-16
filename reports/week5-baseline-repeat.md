# AgentGov evaluation report

- Dataset: `week5-real-tasks` (version `1.0.0`)
- Dataset SHA-256: `71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`
- Run ID: `20261216T045542Z-0b338c`
- Started (UTC): 2026-12-16T04:55:42.110365+00:00
- Finished (UTC): 2026-12-16T04:57:36.742016+00:00
- Wall duration: 114.63s
- Backend: sdk
- Model: deepseek/deepseek-flash
- Git commit: cb2db9bf84716202b26ade09628af22e8e82e20e
- Max concurrency: 4
- Runs: 1

## Summary

| Metric | Value |
|---|---|
| Tasks | 40 |
| Passed | 40 |
| Failed | 0 |
| Errors | 0 |
| Timeouts | 0 |
| Pass rate | 40/40 (100.0%) |
| Wilson 95% CI | 91.2% – 100.0% |
| Prompt tokens | 1829893 |
| Completion tokens | 66883 |
| Cost (USD) | $0.066976 |
| Mean task duration | 11.25s |

Pass rate uses 40 tasks from 1 run(s). The Wilson 95% interval is reported because task counts are small; this is not a multi-run variance estimate.

## Failure taxonomy

No failed, errored, or timed-out tasks in this run.

## Task results

| Task | Status | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |
|---|---|---|---:|---:|---:|
| `money-rounding` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 16.06 | 36740/1120 | $0.001234 |
| `slugify` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 15.01 | 36998/900 | $0.001103 |
| `parse-bool` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 14.82 | 37081/1044 | $0.001221 |
| `chunk-list` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 16.08 | 36367/789 | $0.001036 |
| `merge-intervals` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s | 8.27 | 36842/839 | $0.001081 |
| `unique-order` | passed | command_exit_code PASS: exit=0 expected=0 output=.... [100%] 4 passed in 0.04s | 14.12 | 62375/1437 | $0.001657 |
| `two-sum` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 10.03 | 45197/1080 | $0.001294 |
| `anagram-normalization` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 8.01 | 36167/590 | $0.000906 |
| `flatten-nested` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s | 9.52 | 45050/1334 | $0.001462 |
| `date-range` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s | 8.02 | 44895/1102 | $0.001299 |
| `backoff-cap` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 10.30 | 45580/1540 | $0.001608 |
| `parse-query-string` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 10.94 | 54372/1419 | $0.001631 |
| `first-duplicate` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 6.73 | 35918/692 | $0.000930 |
| `truncate-text` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 6.18 | 36387/521 | $0.000860 |
| `deep-merge-dicts` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 10.20 | 45815/1253 | $0.001434 |
| `camel-to-snake` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 25.72 | 67831/5497 | $0.004366 |
| `parse-size` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.04s | 29.73 | 76446/6064 | $0.004738 |
| `matrix-transpose` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 7.82 | 35821/637 | $0.000901 |
| `compound-interest` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 8.96 | 44265/729 | $0.001056 |
| `csv-line-parser` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.04s | 25.07 | 76940/4855 | $0.004124 |
| `review-sql-injection` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.00 | 36445/1162 | $0.001253 |
| `review-hardcoded-secret` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.70 | 35511/1145 | $0.001197 |
| `review-path-traversal` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.10 | 63554/1852 | $0.002008 |
| `review-mutable-default` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.49 | 51951/1414 | $0.001529 |
| `review-off-by-one` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.53 | 35781/1298 | $0.001310 |
| `review-exception-swallowing` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.07 | 36226/1336 | $0.001362 |
| `review-resource-leak` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.18 | 35660/1203 | $0.001254 |
| `review-insecure-random` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 11.55 | 45352/2161 | $0.001984 |
| `review-redos` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.67 | 43952/1642 | $0.001632 |
| `review-race-condition` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.62 | 36323/1295 | $0.001352 |
| `review-insecure-deserialization` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 15.12 | 54644/2835 | $0.002541 |
| `review-ssrf` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.21 | 44177/2202 | $0.001964 |
| `review-open-redirect` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 11.14 | 44004/1818 | $0.001746 |
| `review-timing-attack` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.44 | 53508/1853 | $0.001913 |
| `review-integer-division` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.89 | 42937/1232 | $0.001309 |
| `review-mutation-during-iteration` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.99 | 52418/1761 | $0.001750 |
| `review-none-deref` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 14.07 | 71908/2833 | $0.002589 |
| `review-always-true` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.70 | 43768/1690 | $0.001633 |
| `review-missing-validation` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.66 | 36508/1599 | $0.001562 |
| `review-shell-injection` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.37 | 28179/1110 | $0.001148 |
