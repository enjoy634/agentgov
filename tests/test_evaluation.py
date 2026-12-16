from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from agentgov.evaluation.cli import _load_policy_rules, main
from agentgov.evaluation.dataset import (
    CommandExitCodeScorer,
    EvalDataset,
    EvalTask,
    FileContainsScorer,
    FileExistsScorer,
    FileJsonEqualsScorer,
    FileNotContainsScorer,
    FileNotExistsScorer,
    FileRegexScorer,
    FinalMessageContainsScorer,
    PythonScriptStdoutScorer,
    load_dataset,
)
from agentgov.evaluation.executor import AgentOutcome
from agentgov.evaluation.report import RunMetadata, RunReport, render_markdown, wilson_interval
from agentgov.evaluation.runner import EvalRunner, TaskResult
from agentgov.evaluation.scorers import ScoreContext, score_task
from agentgov.runtime.events import RuntimeEvent

SAMPLE_DATASET = Path(__file__).resolve().parents[1] / "evals" / "sample_tasks.json"
WEEK5_DATASET = Path(__file__).resolve().parents[1] / "evals" / "week5_real_tasks.json"


def _task(
    task_id: str,
    *,
    setup_files: dict[str, str] | None = None,
    scoring_files: dict[str, str] | None = None,
    scorers: list[dict[str, Any]] | None = None,
) -> EvalTask:
    return EvalTask.model_validate(
        {
            "id": task_id,
            "prompt": "do the task",
            "setup_files": setup_files or {},
            "scoring_files": scoring_files or {},
            "scorers": scorers or [{"type": "file_exists", "path": "out.txt"}],
        }
    )


def _dataset(*tasks: EvalTask) -> EvalDataset:
    return EvalDataset.model_validate(
        {"name": "unit", "version": "1.0.0", "tasks": [task.model_dump() for task in tasks]}
    )


def test_sample_dataset_is_valid() -> None:
    loaded = load_dataset(SAMPLE_DATASET)
    assert loaded.dataset.name == "sample-tasks"
    assert len(loaded.dataset.tasks) == 10
    assert len({task.id for task in loaded.dataset.tasks}) == 10
    assert len(loaded.sha256) == 64


def test_dataset_hash_is_independent_of_line_endings(tmp_path: Path) -> None:
    path = tmp_path / "dataset.json"
    text = json.dumps(
        {
            "name": "canonical",
            "version": "1.0.0",
            "tasks": [
                {
                    "id": "one",
                    "prompt": "create out.txt",
                    "scorers": [{"type": "file_exists", "path": "out.txt"}],
                }
            ],
        },
        indent=2,
    )
    path.write_text(text, encoding="utf-8")
    lf_hash = load_dataset(path).sha256
    path.write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"))
    crlf_bom_hash = load_dataset(path).sha256
    assert lf_hash == crlf_bom_hash


def test_week5_dataset_shape() -> None:
    loaded = load_dataset(WEEK5_DATASET)
    tasks = loaded.dataset.tasks
    assert len(tasks) == 40
    code_tasks = [task for task in tasks if "code" in task.tags]
    review_tasks = [task for task in tasks if "review" in task.tags]
    assert len(code_tasks) == 20
    assert len(review_tasks) == 20
    assert all(task.scoring_files for task in code_tasks)
    assert all(scorer.type == "command_exit_code" for task in code_tasks for scorer in task.scorers)
    assert all(
        scorer.type in {"file_contains", "file_regex"}
        for task in review_tasks
        for scorer in task.scorers
    )


def test_dataset_rejects_duplicate_ids() -> None:
    duplicate = {
        "name": "bad",
        "version": "1",
        "tasks": [_task("same").model_dump(), _task("same").model_dump()],
    }
    with pytest.raises(ValidationError, match="duplicate task id"):
        EvalDataset.model_validate(duplicate)


def test_dataset_rejects_unknown_scorers_and_escaping_paths() -> None:
    with pytest.raises(ValidationError):
        _task("unknown", scorers=[{"type": "nope", "path": "x"}])
    with pytest.raises(ValidationError):
        _task("escape", scorers=[{"type": "file_exists", "path": "../secret"}])
    with pytest.raises(ValidationError):
        _task("bad-regex", scorers=[{"type": "file_regex", "path": "x", "pattern": "["}])


def test_file_scorers(tmp_path: Path) -> None:
    (tmp_path / "hello.txt").write_text("Hello AgentGov", encoding="utf-8")
    (tmp_path / "data.json").write_text('{"enabled": true, "retries": 3}', encoding="utf-8")
    (tmp_path / "sum.py").write_text("print(5)\n", encoding="utf-8")
    context = ScoreContext(workspace=tmp_path, final_message="Final answer: ready")

    assert score_task([FileExistsScorer(type="file_exists", path="hello.txt")], context).passed
    assert score_task(
        [
            FileContainsScorer(
                type="file_contains", path="hello.txt", text="agentgov", case_sensitive=False
            )
        ],
        context,
    ).passed
    assert not score_task(
        [FileContainsScorer(type="file_contains", path="hello.txt", text="missing")],
        context,
    ).passed
    assert score_task(
        [FileRegexScorer(type="file_regex", path="hello.txt", pattern="^Hello\\s+AgentGov$")],
        context,
    ).passed
    assert score_task(
        [
            FileJsonEqualsScorer(
                type="file_json_equals",
                path="data.json",
                expected={"enabled": True, "retries": 3},
            )
        ],
        context,
    ).passed
    assert score_task(
        [FileNotExistsScorer(type="file_not_exists", path="absent.txt")], context
    ).passed
    assert score_task(
        [FileNotContainsScorer(type="file_not_contains", path="hello.txt", text="missing")],
        context,
    ).passed
    assert score_task(
        [PythonScriptStdoutScorer(type="python_script_stdout", path="sum.py", expected_stdout="5")],
        context,
    ).passed
    assert score_task(
        [
            CommandExitCodeScorer(
                type="command_exit_code",
                command=["{python}", "-c", "print('ok')"],
                expected_exit_code=0,
            )
        ],
        context,
    ).passed
    assert score_task(
        [FinalMessageContainsScorer(type="final_message_contains", text="ready")],
        context,
    ).passed


class _MockExecutor:
    def __init__(
        self,
        *,
        files: dict[str, dict[str, str]] | None = None,
        errors: set[str] | None = None,
        outcomes: dict[str, AgentOutcome] | None = None,
        delay: float = 0.0,
    ) -> None:
        self._files = files or {}
        self._errors = errors or set()
        self._outcomes = outcomes or {}
        self._delay = delay
        self.active = 0
        self.max_active = 0
        self.calls: list[str] = []

    async def run(
        self,
        task: EvalTask,
        *,
        workspace_dir: Path,
        state_dir: Path,
    ) -> AgentOutcome:
        self.calls.append(task.id)
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            if self._delay:
                await asyncio.sleep(self._delay)
            if task.id in self._errors:
                raise RuntimeError("mock executor failure")
            if task.id in self._outcomes:
                return self._outcomes[task.id]
            for relative, content in self._files.get(task.id, {}).items():
                target = workspace_dir / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            return AgentOutcome(
                status="finished",
                final_message="done",
                prompt_tokens=12,
                completion_tokens=3,
                cost_usd=0.002,
            )
        finally:
            self.active -= 1


async def test_runner_classifies_results(tmp_path: Path) -> None:
    dataset = _dataset(
        _task("pass"),
        _task("fail"),
        _task("error"),
        _task("timeout"),
    )
    executor = _MockExecutor(
        files={"pass": {"out.txt": "ok"}},
        errors={"error"},
        outcomes={"timeout": AgentOutcome(status="timeout", error="too slow")},
    )
    results = await EvalRunner(executor).run(dataset, tmp_path / "run")
    by_id = {result.task_id: result for result in results}

    assert by_id["pass"].status == "passed"
    assert by_id["pass"].passed
    assert by_id["pass"].prompt_tokens == 12
    assert by_id["fail"].status == "failed"
    assert by_id["error"].status == "error"
    assert "mock executor failure" in (by_id["error"].error or "")
    assert by_id["timeout"].status == "timeout"
    assert by_id["pass"].failure_category is None
    assert by_id["fail"].failure_category == "task_failed"
    assert by_id["error"].failure_category == "executor_error"
    assert by_id["timeout"].failure_category == "timeout"
    assert (tmp_path / "run" / "workspaces" / "pass").is_dir()
    report = RunReport.build(_metadata(), results)
    assert report.summary.failure_taxonomy == {
        "task_failed": 1,
        "executor_error": 1,
        "timeout": 1,
    }


async def test_runner_writes_scoring_files_after_agent(tmp_path: Path) -> None:
    task = _task(
        "hidden",
        setup_files={"tests/test_visible.py": "def test_placeholder(): pass\n"},
        scoring_files={
            "out.txt": "canonical",
            "tests/test_hidden.py": "from pathlib import Path\n\n"
            "def test_hidden():\n    assert Path('out.txt').read_text() == 'canonical'\n",
        },
        scorers=[
            {"type": "file_contains", "path": "out.txt", "text": "canonical"},
            {"type": "file_exists", "path": "tests/test_hidden.py"},
        ],
    )

    class _WrongExecutor:
        async def run(
            self,
            task: EvalTask,
            *,
            workspace_dir: Path,
            state_dir: Path,
        ) -> AgentOutcome:
            (workspace_dir / "out.txt").write_text("agent output", encoding="utf-8")
            return AgentOutcome(status="finished")

    results = await EvalRunner(_WrongExecutor()).run(_dataset(task), tmp_path / "run")
    assert results[0].status == "passed"
    assert (tmp_path / "run" / "workspaces" / "hidden" / "tests" / "test_hidden.py").is_file()


async def test_runner_bounds_concurrency(tmp_path: Path) -> None:
    dataset = _dataset(*(_task(f"task-{i}") for i in range(4)))
    executor = _MockExecutor(
        files={f"task-{i}": {"out.txt": "ok"} for i in range(4)},
        delay=0.05,
    )
    results = await EvalRunner(executor, max_concurrency=2).run(dataset, tmp_path / "run")
    assert all(result.status == "passed" for result in results)
    assert executor.max_active == 2
    assert sorted(executor.calls) == [f"task-{i}" for i in range(4)]


async def test_runner_retries_non_passing_tasks_and_accumulates_usage(tmp_path: Path) -> None:
    class _FlakyExecutor:
        def __init__(self) -> None:
            self.calls = 0

        async def run(
            self,
            task: EvalTask,
            *,
            workspace_dir: Path,
            state_dir: Path,
        ) -> AgentOutcome:
            self.calls += 1
            content = "wrong" if self.calls == 1 else "good"
            (workspace_dir / "out.txt").write_text(content, encoding="utf-8")
            return AgentOutcome(
                status="finished",
                prompt_tokens=10,
                completion_tokens=2,
                cost_usd=0.001,
            )

    task = _task(
        "retry",
        scorers=[{"type": "file_contains", "path": "out.txt", "text": "good"}],
    )
    executor = _FlakyExecutor()
    results = await EvalRunner(executor, max_attempts=2).run(_dataset(task), tmp_path / "run")
    assert executor.calls == 2
    result = results[0]
    assert result.status == "passed"
    assert result.attempts == 2
    assert result.prompt_tokens == 20
    assert result.completion_tokens == 4
    assert result.cost_usd == pytest.approx(0.002)
    assert (tmp_path / "run" / "attempts" / "2" / "workspaces" / "retry" / "out.txt").is_file()

    executor = _FlakyExecutor()
    results = await EvalRunner(executor, max_attempts=1).run(_dataset(task), tmp_path / "run-once")
    assert executor.calls == 1
    assert results[0].status == "failed"
    assert results[0].attempts == 1


def test_policy_loader_accepts_allow_rules_and_rejects_approval(tmp_path: Path) -> None:
    allow_path = tmp_path / "allow.json"
    allow_path.write_text(
        '{"rules":[{"name":"allow-all","tool":"*","effect":"allow","priority":0}]}',
        encoding="utf-8",
    )
    rules = _load_policy_rules(allow_path)
    assert len(rules) == 1
    assert rules[0].effect == "allow"
    assert rules[0].project_id == "eval"

    approval_path = tmp_path / "approval.json"
    approval_path.write_text(
        '{"rules":[{"name":"ask","tool":"terminal","effect":"require_approval"}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="require_approval"):
        _load_policy_rules(approval_path)


def test_report_helpers_and_markdown() -> None:
    empty_summary = RunReport.build(_metadata(), []).summary
    assert empty_summary.total_tasks == 0
    low, high = wilson_interval(5, 10)
    assert 0.0 <= low < 0.5 < high <= 1.0
    with pytest.raises(ValueError):
        wilson_interval(0, 0)

    report = RunReport.build(
        _metadata(),
        [
            TaskResult(
                task_id="a",
                status="passed",
                passed=True,
                detail="file_exists PASS",
                duration_seconds=1.0,
                prompt_tokens=10,
                completion_tokens=2,
                cost_usd=0.001,
            ),
            TaskResult(
                task_id="b",
                status="failed",
                passed=False,
                detail="file_exists FAIL",
                duration_seconds=2.0,
                prompt_tokens=5,
                completion_tokens=1,
                cost_usd=0.0005,
                failure_category="task_failed",
            ),
        ],
    )
    markdown = render_markdown(report)
    assert "# AgentGov evaluation report" in markdown
    assert "Wilson 95% CI" in markdown
    assert "## Failure taxonomy" in markdown
    assert "`task_failed` | 1" in markdown
    assert "| a |" not in markdown  # task IDs are rendered as inline code
    assert "`a`" in markdown
    assert "1/2 (50.0%)" in markdown
    assert "`b`" in markdown
    dumped = json.loads(report.model_dump_json())
    assert dumped["summary"]["passed"] == 1
    assert dumped["metadata"]["dataset_name"] == "unit"


def _metadata() -> RunMetadata:
    return RunMetadata(
        dataset_name="unit",
        dataset_version="1.0.0",
        dataset_sha256="0" * 64,
        run_id="run-1",
        started_at=datetime(2026, 12, 15, 12, 0, tzinfo=UTC),
        finished_at=datetime(2026, 12, 15, 12, 1, tzinfo=UTC),
        duration_seconds=60.0,
        backend="mock",
        model="mock-model",
        git_commit="deadbeef",
        git_dirty=False,
        max_concurrency=1,
        runs=1,
    )


def test_cli_validate(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", str(SAMPLE_DATASET)]) == 0
    output = capsys.readouterr().out
    assert "tasks: 10" in output
    assert "sample-tasks" in output


def test_extract_final_message_from_runtime_events() -> None:
    from agentgov.evaluation.executor import extract_final_message

    events = [
        RuntimeEvent(
            kind="MessageEvent",
            source="agent",
            payload={
                "llm_message": {
                    "content": [
                        {"type": "text", "text": "first"},
                        {"type": "text", "text": "final"},
                    ]
                }
            },
        ),
        RuntimeEvent(kind="MessageEvent", source="user", payload={"text": "ignored"}),
    ]
    assert extract_final_message(events) == "first\nfinal"
