from __future__ import annotations

import asyncio
import shutil
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from agentgov.evaluation.dataset import EvalDataset, EvalTask, safe_workspace_path
from agentgov.evaluation.executor import AgentExecutor, AgentOutcome
from agentgov.evaluation.scorers import ScoreContext, score_task

TaskStatus = Literal["passed", "failed", "error", "timeout"]


class TaskResult(BaseModel):
    task_id: str
    title: str | None = None
    status: TaskStatus
    passed: bool
    detail: str
    duration_seconds: float
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    error: str | None = None
    failure_category: str | None = None
    attempts: int = 1


class EvalRunner:
    def __init__(
        self,
        executor: AgentExecutor,
        *,
        max_concurrency: int = 1,
        max_attempts: int = 1,
    ) -> None:
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be at least 1")
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self._executor = executor
        self._max_concurrency = max_concurrency
        self._max_attempts = max_attempts

    @property
    def max_concurrency(self) -> int:
        return self._max_concurrency

    @property
    def max_attempts(self) -> int:
        return self._max_attempts

    async def run(self, dataset: EvalDataset, run_dir: Path) -> list[TaskResult]:
        run_root = Path(run_dir)
        (run_root / "workspaces").mkdir(parents=True, exist_ok=True)
        (run_root / "state").mkdir(parents=True, exist_ok=True)
        semaphore = asyncio.Semaphore(self._max_concurrency)

        async def guarded(task: EvalTask) -> TaskResult:
            async with semaphore:
                return await self._run_task(task, run_root)

        return list(await asyncio.gather(*(guarded(task) for task in dataset.tasks)))

    async def _run_task(self, task: EvalTask, run_root: Path) -> TaskResult:
        attempts = 0
        prompt_tokens = 0
        completion_tokens = 0
        cost_usd = 0.0
        duration_seconds = 0.0
        result: TaskResult | None = None
        for attempt in range(1, self._max_attempts + 1):
            attempts = attempt
            result = await self._run_task_once(task, run_root, attempt)
            prompt_tokens += result.prompt_tokens
            completion_tokens += result.completion_tokens
            cost_usd += result.cost_usd
            duration_seconds += result.duration_seconds
            if result.status == "passed":
                break
        if result is None:
            raise RuntimeError("no attempt was executed")
        return result.model_copy(
            update={
                "attempts": attempts,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "cost_usd": cost_usd,
                "duration_seconds": round(duration_seconds, 3),
            }
        )

    async def _run_task_once(
        self,
        task: EvalTask,
        run_root: Path,
        attempt: int = 1,
    ) -> TaskResult:
        if attempt == 1:
            workspace_dir = run_root / "workspaces" / task.id
            state_dir = run_root / "state" / task.id
        else:
            # A retry gets fresh directories instead of deleting and recreating the
            # previous attempt's workspace. On Windows the SDK/terminal worker may still
            # hold handles briefly, which otherwise makes retry setup fail with WinError 32.
            workspace_dir = run_root / "attempts" / str(attempt) / "workspaces" / task.id
            state_dir = run_root / "attempts" / str(attempt) / "state" / task.id
        started = time.perf_counter()

        def finish(result: TaskResult) -> TaskResult:
            return result.model_copy(
                update={"duration_seconds": round(time.perf_counter() - started, 3)}
            )

        try:
            self._prepare_task(task, workspace_dir, state_dir)
        except Exception as exc:
            return finish(
                TaskResult(
                    task_id=task.id,
                    title=task.title,
                    status="error",
                    passed=False,
                    detail="task setup failed",
                    duration_seconds=0.0,
                    prompt_tokens=0,
                    completion_tokens=0,
                    cost_usd=0.0,
                    error=f"{type(exc).__name__}: {exc}",
                    failure_category="setup_error",
                )
            )

        try:
            outcome = await self._executor.run(
                task,
                workspace_dir=workspace_dir,
                state_dir=state_dir,
            )
        except Exception as exc:
            return finish(
                TaskResult(
                    task_id=task.id,
                    title=task.title,
                    status="error",
                    passed=False,
                    detail="agent execution failed",
                    duration_seconds=0.0,
                    prompt_tokens=0,
                    completion_tokens=0,
                    cost_usd=0.0,
                    error=f"{type(exc).__name__}: {exc}",
                    failure_category="executor_error",
                )
            )

        return finish(await self._result_for_outcome(task, outcome, workspace_dir))

    async def _result_for_outcome(
        self,
        task: EvalTask,
        outcome: AgentOutcome,
        workspace_dir: Path,
    ) -> TaskResult:
        base = {
            "task_id": task.id,
            "title": task.title,
            "duration_seconds": 0.0,
            "prompt_tokens": outcome.prompt_tokens,
            "completion_tokens": outcome.completion_tokens,
            "cost_usd": outcome.cost_usd,
        }
        if outcome.status == "timeout":
            return TaskResult(
                **base,
                status="timeout",
                passed=False,
                detail="agent run timed out",
                error=outcome.error,
                failure_category="timeout",
            )
        if outcome.status != "finished":
            message = outcome.error or f"agent ended with status: {outcome.status}"
            return TaskResult(
                **base,
                status="error",
                passed=False,
                detail=message,
                error=message,
                failure_category="agent_error",
            )
        try:
            self._write_scoring_files(task, workspace_dir)
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            return TaskResult(
                **base,
                status="error",
                passed=False,
                detail="scoring setup failed",
                error=message,
                failure_category="scoring_setup_error",
            )
        try:
            score = await asyncio.to_thread(
                score_task,
                task.scorers,
                ScoreContext(
                    workspace=workspace_dir,
                    final_message=outcome.final_message,
                    events=outcome.events,
                ),
            )
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            return TaskResult(
                **base,
                status="error",
                passed=False,
                detail="scorer error",
                error=message,
                failure_category="scorer_error",
            )
        return TaskResult(
            **base,
            status="passed" if score.passed else "failed",
            passed=score.passed,
            detail=score.detail,
            failure_category=None if score.passed else "task_failed",
        )

    @staticmethod
    def _prepare_task(task: EvalTask, workspace_dir: Path, state_dir: Path) -> None:
        for directory in (workspace_dir, state_dir):
            if directory.exists():
                shutil.rmtree(directory)
            directory.mkdir(parents=True, exist_ok=True)
        for relative, content in task.setup_files.items():
            target = safe_workspace_path(workspace_dir, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

    @staticmethod
    def _write_scoring_files(task: EvalTask, workspace_dir: Path) -> None:
        for relative, content in task.scoring_files.items():
            target = safe_workspace_path(workspace_dir, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
