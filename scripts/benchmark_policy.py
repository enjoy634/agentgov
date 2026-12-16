"""Microbenchmark the deterministic policy engine's per-decision overhead.

This measures rule evaluation only (not model latency or the SDK approval pause/resume
loop). Use the Week 6 evaluation reports for the end-to-end governance overhead.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time

from agentgov.models import PolicyRule
from agentgov.policy.engine import evaluate_policy


def build_rules() -> list[PolicyRule]:
    return [
        PolicyRule(
            id="bench-view",
            project_id="benchmark",
            name="allow source views",
            tool="file_editor",
            effect="allow",
            priority=20,
            conditions={"path_prefix": "src", "file_operation": "view"},
            enabled=True,
        ),
        PolicyRule(
            id="bench-secret-read",
            project_id="benchmark",
            name="deny secret reads",
            tool="file_editor",
            effect="deny",
            priority=100,
            conditions={"path_prefix": ".env", "file_operation": "view"},
            enabled=True,
        ),
        PolicyRule(
            id="bench-tests",
            project_id="benchmark",
            name="allow test commands",
            tool="terminal",
            effect="allow",
            priority=50,
            conditions={"command_regex": r"(pytest|python -m pytest)"},
            enabled=True,
        ),
        PolicyRule(
            id="bench-network",
            project_id="benchmark",
            name="deny curl",
            tool="terminal",
            effect="deny",
            priority=90,
            conditions={"command_regex": r"\bcurl\b"},
            enabled=True,
        ),
        PolicyRule(
            id="bench-fallback",
            project_id="benchmark",
            name="require approval elsewhere",
            tool="*",
            effect="require_approval",
            priority=1,
            conditions={},
            enabled=True,
        ),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=50000)
    args = parser.parse_args()
    if args.iterations < 1:
        raise SystemExit("--iterations must be at least 1")

    rules = build_rules()
    actions = [
        ("terminal", {"command": "pytest -q"}),
        ("terminal", {"command": "curl https://example.com"}),
        ("file_editor", {"path": "src/app.py", "command": "view"}),
        ("file_editor", {"path": ".env", "command": "view"}),
        ("other_tool", {"path": "src/app.py"}),
    ]
    for index in range(1000):
        tool, action = actions[index % len(actions)]
        evaluate_policy(rules, tool, action)

    samples_ns: list[int] = []
    started = time.perf_counter_ns()
    for index in range(args.iterations):
        tool, action = actions[index % len(actions)]
        sample_start = time.perf_counter_ns()
        evaluate_policy(rules, tool, action)
        samples_ns.append(time.perf_counter_ns() - sample_start)
    elapsed_ns = time.perf_counter_ns() - started
    if elapsed_ns <= 0:
        raise SystemExit("timer resolution too coarse")

    samples_us = sorted(sample / 1000.0 for sample in samples_ns)
    p95_index = min(len(samples_us) - 1, int(len(samples_us) * 0.95))
    result = {
        "rules": len(rules),
        "iterations": args.iterations,
        "mean_us": round(statistics.fmean(samples_us), 3),
        "p50_us": round(statistics.median(samples_us), 3),
        "p95_us": round(samples_us[p95_index], 3),
        "decisions_per_second": round(args.iterations / (elapsed_ns / 1e9)),
        "note": "Rule evaluation only; model latency and approval pauses are excluded.",
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
