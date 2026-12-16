from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import time
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from agentgov.evaluation.dataset import load_dataset
from agentgov.evaluation.executor import SdkAgentExecutor
from agentgov.evaluation.report import RunMetadata, RunReport, write_report_files
from agentgov.evaluation.runner import EvalRunner
from agentgov.models import PolicyEffect, PolicyRule
from agentgov.runtime.base import RuntimeNotConfiguredError
from agentgov.schemas import PolicyRuleCreate


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentgov-eval",
        description="Validate and run AgentGov evaluation datasets.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="Validate a dataset file.")
    validate_parser.add_argument("dataset", type=Path)

    run_parser = subparsers.add_parser("run", help="Run a dataset with the SDK agent.")
    run_parser.add_argument("dataset", type=Path)
    run_parser.add_argument("--output", type=Path, required=True, help="Markdown report path.")
    run_parser.add_argument(
        "--json-output",
        type=Path,
        default=None,
        help="JSON report path (default: the Markdown path with .json suffix).",
    )
    run_parser.add_argument(
        "--run-dir",
        type=Path,
        default=None,
        help="Workspace/state directory (default: .eval-runs/<run-id>).",
    )
    run_parser.add_argument(
        "--max-concurrency",
        type=int,
        default=1,
        help="Maximum tasks executed at once (default: 1).",
    )
    run_parser.add_argument("--model", default=None, help="Override LLM_MODEL.")
    run_parser.add_argument(
        "--max-attempts",
        type=int,
        default=1,
        help="Retry non-passing tasks up to this many total attempts (default: 1).",
    )
    run_parser.add_argument(
        "--compaction-max-events",
        type=int,
        default=None,
        help="Enable SDK LLM-summarizing compaction at this event threshold (minimum 8).",
    )
    run_parser.add_argument(
        "--policy-file",
        type=Path,
        default=None,
        help="JSON policy rules; require_approval is not supported in non-interactive evaluation.",
    )
    return parser


def _git_state() -> tuple[str | None, bool | None]:
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if head.returncode != 0:
            return None, None
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        dirty = bool(status.stdout.strip()) if status.returncode == 0 else None
        return head.stdout.strip() or None, dirty
    except OSError:
        return None, None


def _validate_command(path: Path) -> int:
    loaded = load_dataset(path)
    print(f"dataset: {loaded.dataset.name} v{loaded.dataset.version}")
    print(f"tasks: {len(loaded.dataset.tasks)}")
    print(f"sha256: {loaded.sha256}")
    return 0


def _load_policy_rules(path: Path) -> list[PolicyRule]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    raw_rules = data.get("rules") if isinstance(data, dict) else data
    if not isinstance(raw_rules, list) or not raw_rules:
        raise ValueError("policy file must contain a non-empty rules list")
    rules: list[PolicyRule] = []
    for index, raw in enumerate(raw_rules, start=1):
        if not isinstance(raw, dict):
            raise ValueError(f"policy rule {index} must be an object")
        validated = PolicyRuleCreate.model_validate(raw)
        if validated.effect is PolicyEffect.REQUIRE_APPROVAL:
            raise ValueError(
                "require_approval rules are not supported by non-interactive evaluation"
            )
        rules.append(
            PolicyRule(
                id=f"eval-rule-{index}",
                project_id="eval",
                name=validated.name,
                tool=validated.tool,
                effect=validated.effect.value,
                priority=validated.priority,
                conditions=validated.conditions.model_dump(exclude_none=True),
                enabled=validated.enabled,
            )
        )
    return rules


def _run_command(args: argparse.Namespace) -> int:
    loaded = load_dataset(args.dataset)
    policy_rules = _load_policy_rules(args.policy_file) if args.policy_file else []
    run_id = f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    run_dir: Path = args.run_dir or (Path(".eval-runs") / run_id)
    run_dir.mkdir(parents=True, exist_ok=True)
    output: Path = args.output
    json_output: Path = (
        args.json_output if args.json_output is not None else output.with_suffix(".json")
    )

    executor = SdkAgentExecutor(
        model=args.model,
        compaction_max_events=args.compaction_max_events,
        policy_rules=policy_rules,
    )
    runner = EvalRunner(
        executor,
        max_concurrency=args.max_concurrency,
        max_attempts=args.max_attempts,
    )
    started_at = datetime.now(UTC)
    started_monotonic = time.perf_counter()
    results = asyncio.run(runner.run(loaded.dataset, run_dir))
    finished_at = datetime.now(UTC)
    duration_seconds = time.perf_counter() - started_monotonic
    git_commit, git_dirty = _git_state()
    metadata = RunMetadata(
        dataset_name=loaded.dataset.name,
        dataset_version=loaded.dataset.version,
        dataset_sha256=loaded.sha256,
        run_id=run_id,
        started_at=started_at,
        finished_at=finished_at,
        duration_seconds=duration_seconds,
        backend="sdk",
        model=executor.model_name,
        git_commit=git_commit,
        git_dirty=git_dirty,
        max_concurrency=runner.max_concurrency,
        max_attempts=runner.max_attempts,
        compaction_max_events=executor.compaction_max_events,
        governance_enabled=executor.governance_enabled,
        runs=1,
    )
    report = RunReport.build(metadata, results)
    write_report_files(report, markdown_path=output, json_path=json_output)
    summary = report.summary
    print(
        f"run {run_id}: {summary.passed}/{summary.total_tasks} passed "
        f"({summary.pass_rate * 100:.1f}%), cost ${summary.cost_usd:.6f}"
    )
    print(f"markdown: {output}")
    print(f"json: {json_output}")
    print(f"artifacts: {run_dir}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            return _validate_command(args.dataset)
        if args.command == "run":
            return _run_command(args)
    except (OSError, ValueError, ValidationError, RuntimeNotConfiguredError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    parser.error(f"unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
