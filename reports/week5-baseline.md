# AgentGov evaluation report

- Dataset: `week5-real-tasks` (version `1.0.0`)
- Dataset SHA-256: `71bce2aaa5167dddb2ea7ecaeaa23c32adf18854d59ea187ba818e2842c90692`
- Run ID: `20261216T045226Z-8b684d`
- Started (UTC): 2026-12-16T04:52:26.327495+00:00
- Finished (UTC): 2026-12-16T04:54:58.578693+00:00
- Wall duration: 152.25s
- Backend: sdk
- Model: deepseek/deepseek-flash
- Git commit: 91fd79b1308eb97159fcfd8d68cf1b75c93284fb
- Max concurrency: 4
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
| Prompt tokens | 1935213 |
| Completion tokens | 67580 |
| Cost (USD) | $0.068347 |
| Mean task duration | 13.64s |

Pass rate uses 40 tasks from 1 run(s). The Wilson 95% interval is reported because task counts are small; this is not a multi-run variance estimate.

## Failure taxonomy

| Category | Tasks |
|---|---:|
| `task_failed` | 1 |

## Task results

| Task | Status | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |
|---|---|---|---:|---:|---:|
| `money-rounding` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 19.39 | 36878/1197 | $0.001301 |
| `slugify` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 20.41 | 35785/1246 | $0.001261 |
| `parse-bool` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 19.39 | 45147/832 | $0.001175 |
| `chunk-list` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 20.09 | 36966/1070 | $0.001219 |
| `merge-intervals` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 7.06 | 36214/750 | $0.000990 |
| `unique-order` | passed | command_exit_code PASS: exit=0 expected=0 output=.... [100%] 4 passed in 0.02s | 9.59 | 36471/1423 | $0.001413 |
| `two-sum` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 7.30 | 36640/855 | $0.001060 |
| `anagram-normalization` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 12.65 | 61497/1630 | $0.001717 |
| `flatten-nested` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.03s | 9.06 | 44842/1106 | $0.001294 |
| `date-range` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 7.20 | 36590/836 | $0.001079 |
| `backoff-cap` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 9.49 | 45135/1470 | $0.001556 |
| `parse-query-string` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 8.89 | 44783/1156 | $0.001333 |
| `first-duplicate` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 13.88 | 44656/2344 | $0.002065 |
| `truncate-text` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 6.34 | 37005/609 | $0.000930 |
| `deep-merge-dicts` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 9.79 | 45864/1505 | $0.001592 |
| `camel-to-snake` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.02s | 9.33 | 36471/1371 | $0.001401 |
| `parse-size` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s | 14.57 | 47044/2774 | $0.002455 |
| `matrix-transpose` | passed | command_exit_code PASS: exit=0 expected=0 output=..... [100%] 5 passed in 0.02s | 8.93 | 43780/903 | $0.001125 |
| `compound-interest` | passed | command_exit_code PASS: exit=0 expected=0 output=...... [100%] 6 passed in 0.03s | 7.09 | 36896/760 | $0.001042 |
| `csv-line-parser` | failed | command_exit_code FAIL: exit=1 expected=0 output=F.... [100%] ================================== FAILURES =================================== _______________________________ test_empty_line _____________________________… | 17.75 | 64939/3200 | $0.002799 |
| `review-sql-injection` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.32 | 35688/1236 | $0.001278 |
| `review-hardcoded-secret` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.61 | 44064/1443 | $0.001530 |
| `review-path-traversal` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.84 | 35997/1381 | $0.001392 |
| `review-mutable-default` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.57 | 54601/1599 | $0.001792 |
| `review-off-by-one` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 70.03 | 176677/6667 | $0.006003 |
| `review-exception-swallowing` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 13.20 | 68103/2350 | $0.002481 |
| `review-resource-leak` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.38 | 35945/1111 | $0.001223 |
| `review-insecure-random` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.09 | 44155/1595 | $0.001578 |
| `review-redos` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 14.32 | 52124/2086 | $0.001977 |
| `review-race-condition` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.63 | 36502/1291 | $0.001339 |
| `review-insecure-deserialization` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 9.13 | 44448/1344 | $0.001490 |
| `review-ssrf` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 12.31 | 44770/2356 | $0.002108 |
| `review-open-redirect` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 13.07 | 63696/2381 | $0.002365 |
| `review-timing-attack` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.24 | 35433/822 | $0.001010 |
| `review-integer-division` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 8.90 | 43088/1479 | $0.001480 |
| `review-mutation-during-iteration` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 53.97 | 43996/2104 | $0.001878 |
| `review-none-deref` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 23.00 | 107421/5180 | $0.004488 |
| `review-always-true` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 10.37 | 43995/1942 | $0.001800 |
| `review-missing-validation` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 6.85 | 35396/972 | $0.001076 |
| `review-shell-injection` | passed | file_contains PASS: review.md contains the expected text; file_regex PASS: review.md matches the expected pattern | 7.52 | 35511/1204 | $0.001251 |
