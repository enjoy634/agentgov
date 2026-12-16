from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

from agentgov.evaluation.runner import TaskResult


class RunMetadata(BaseModel):
    dataset_name: str
    dataset_version: str
    dataset_sha256: str
    run_id: str
    started_at: datetime
    finished_at: datetime
    duration_seconds: float = Field(ge=0)
    backend: str
    model: str | None = None
    git_commit: str | None = None
    git_dirty: bool | None = None
    max_concurrency: int = Field(ge=1)
    max_attempts: int = Field(default=1, ge=1)
    compaction_max_events: int | None = None
    governance_enabled: bool = False
    runs: int = Field(default=1, ge=1)


class RunSummary(BaseModel):
    total_tasks: int
    passed: int
    failed: int
    errors: int
    timeouts: int
    pass_rate: float
    pass_rate_ci95_low: float | None
    pass_rate_ci95_high: float | None
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    mean_task_seconds: float
    failure_taxonomy: dict[str, int] = Field(default_factory=dict)


class RunReport(BaseModel):
    metadata: RunMetadata
    summary: RunSummary
    results: list[TaskResult]

    @classmethod
    def build(cls, metadata: RunMetadata, results: Sequence[TaskResult]) -> RunReport:
        counted = list(results)
        passed = sum(1 for result in counted if result.status == "passed")
        total = len(counted)
        low, high = wilson_interval(passed, total) if total else (None, None)
        summary = RunSummary(
            total_tasks=total,
            passed=passed,
            failed=sum(1 for result in counted if result.status == "failed"),
            errors=sum(1 for result in counted if result.status == "error"),
            timeouts=sum(1 for result in counted if result.status == "timeout"),
            pass_rate=(passed / total) if total else 0.0,
            pass_rate_ci95_low=low,
            pass_rate_ci95_high=high,
            prompt_tokens=sum(result.prompt_tokens for result in counted),
            completion_tokens=sum(result.completion_tokens for result in counted),
            cost_usd=sum(result.cost_usd for result in counted),
            mean_task_seconds=(
                sum(result.duration_seconds for result in counted) / total if total else 0.0
            ),
            failure_taxonomy=_failure_taxonomy(counted),
        )
        return cls(metadata=metadata, summary=summary, results=counted)


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (95% with default z)."""
    if trials <= 0:
        raise ValueError("trials must be positive")
    proportion = successes / trials
    denominator = 1 + z * z / trials
    centre = (proportion + z * z / (2 * trials)) / denominator
    margin = (
        z
        * math.sqrt(proportion * (1 - proportion) / trials + z * z / (4 * trials * trials))
        / denominator
    )
    return max(0.0, centre - margin), min(1.0, centre + margin)


def _failure_taxonomy(results: Sequence[TaskResult]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for result in results:
        if result.failure_category is not None:
            counts[result.failure_category] = counts.get(result.failure_category, 0) + 1
    return counts


def _md_cell(value: object, *, limit: int = 220) -> str:
    text = " ".join(str(value).split())
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text.replace("|", "\\|")


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def render_markdown(report: RunReport) -> str:
    metadata = report.metadata
    summary = report.summary
    lines = [
        "# AgentGov evaluation report",
        "",
        f"- Dataset: `{metadata.dataset_name}` (version `{metadata.dataset_version}`)",
        f"- Dataset SHA-256: `{metadata.dataset_sha256}`",
        f"- Run ID: `{metadata.run_id}`",
        f"- Started (UTC): {metadata.started_at.isoformat()}",
        f"- Finished (UTC): {metadata.finished_at.isoformat()}",
        f"- Wall duration: {metadata.duration_seconds:.2f}s",
        f"- Backend: {metadata.backend}",
        f"- Model: {metadata.model or 'unknown'}",
        f"- Git commit: {metadata.git_commit or 'unknown'}"
        + (" (dirty working tree)" if metadata.git_dirty else ""),
        f"- Max concurrency: {metadata.max_concurrency}",
        f"- Max attempts per task: {metadata.max_attempts}",
        f"- Compaction max events: {metadata.compaction_max_events or 'disabled'}",
        f"- Governance policy: {'enabled' if metadata.governance_enabled else 'disabled'}",
        f"- Runs: {metadata.runs}",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Tasks | {summary.total_tasks} |",
        f"| Passed | {summary.passed} |",
        f"| Failed | {summary.failed} |",
        f"| Errors | {summary.errors} |",
        f"| Timeouts | {summary.timeouts} |",
        f"| Pass rate | {summary.passed}/{summary.total_tasks} ({_percent(summary.pass_rate)}) |",
        f"| Wilson 95% CI | {_percent(summary.pass_rate_ci95_low)} – "
        f"{_percent(summary.pass_rate_ci95_high)} |",
        f"| Prompt tokens | {summary.prompt_tokens} |",
        f"| Completion tokens | {summary.completion_tokens} |",
        f"| Cost (USD) | ${summary.cost_usd:.6f} |",
        f"| Mean task duration | {summary.mean_task_seconds:.2f}s |",
        "",
        f"Pass rate uses {summary.total_tasks} tasks from {metadata.runs} run(s). The Wilson 95% "
        "interval is reported because task counts are small; this is not a multi-run variance "
        "estimate.",
        "",
        "## Failure taxonomy",
        "",
    ]
    if summary.failure_taxonomy:
        lines.extend(["| Category | Tasks |", "|---|---:|"])
        for category, count in sorted(summary.failure_taxonomy.items()):
            lines.append(f"| `{category}` | {count} |")
    else:
        lines.append("No failed, errored, or timed-out tasks in this run.")
    lines.extend(
        [
            "",
            "## Task results",
            "",
            "| Task | Status | Attempts | Detail | Duration (s) | Tokens (in/out) | Cost (USD) |",
            "|---|---|---:|---|---:|---:|---:|",
        ]
    )
    for result in report.results:
        detail = result.detail
        if result.error:
            detail = f"{detail}: {result.error}" if detail else result.error
        lines.append(
            f"| `{_md_cell(result.task_id, limit=80)}` | {result.status} | {result.attempts} | "
            f"{_md_cell(detail)} | {result.duration_seconds:.2f} | "
            f"{result.prompt_tokens}/{result.completion_tokens} | ${result.cost_usd:.6f} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_report_files(
    report: RunReport,
    *,
    markdown_path: Path,
    json_path: Path,
) -> None:
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    json_path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
