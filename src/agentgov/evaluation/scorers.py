from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from agentgov.evaluation.dataset import (
    CommandExitCodeScorer,
    FileContainsScorer,
    FileExistsScorer,
    FileJsonEqualsScorer,
    FileNotContainsScorer,
    FileNotExistsScorer,
    FileRegexScorer,
    FinalMessageContainsScorer,
    PythonScriptStdoutScorer,
    ScorerSpec,
    safe_workspace_path,
)
from agentgov.runtime.events import RuntimeEvent

_TAIL_CHARS = 300


@dataclass(frozen=True, slots=True)
class ScoreContext:
    workspace: Path
    final_message: str | None = None
    events: Sequence[RuntimeEvent] = ()


@dataclass(frozen=True, slots=True)
class ScoreOutcome:
    passed: bool
    detail: str


def _tail(value: str, limit: int = _TAIL_CHARS) -> str:
    text = " ".join(value.split())
    if len(text) <= limit:
        return text
    return text[:limit] + "…"


def _read_text(path: Path) -> tuple[str | None, str | None]:
    try:
        return path.read_text(encoding="utf-8"), None
    except OSError as exc:
        return None, f"cannot read {path.name}: {exc}"
    except UnicodeDecodeError as exc:
        return None, f"{path.name} is not valid UTF-8: {exc}"


def _score_file_contains(spec: FileContainsScorer, context: ScoreContext) -> ScoreOutcome:
    target = safe_workspace_path(context.workspace, spec.path)
    if not target.is_file():
        return ScoreOutcome(False, f"{spec.path} does not exist")
    text, error = _read_text(target)
    if text is None:
        return ScoreOutcome(False, error or f"could not read {spec.path}")
    haystack = text if spec.case_sensitive else text.casefold()
    needle = spec.text if spec.case_sensitive else spec.text.casefold()
    return ScoreOutcome(
        needle in haystack,
        f"{spec.path} {'contains' if needle in haystack else 'does not contain'} the expected text",
    )


def _score_file_not_contains(spec: FileNotContainsScorer, context: ScoreContext) -> ScoreOutcome:
    target = safe_workspace_path(context.workspace, spec.path)
    if not target.is_file():
        return ScoreOutcome(False, f"{spec.path} does not exist")
    text, error = _read_text(target)
    if text is None:
        return ScoreOutcome(False, error or f"could not read {spec.path}")
    haystack = text if spec.case_sensitive else text.casefold()
    needle = spec.text if spec.case_sensitive else spec.text.casefold()
    passed = needle not in haystack
    return ScoreOutcome(
        passed,
        f"{spec.path} {'does not contain' if passed else 'still contains'} the forbidden text",
    )


def _score_file_regex(spec: FileRegexScorer, context: ScoreContext) -> ScoreOutcome:
    target = safe_workspace_path(context.workspace, spec.path)
    if not target.is_file():
        return ScoreOutcome(False, f"{spec.path} does not exist")
    text, error = _read_text(target)
    if text is None:
        return ScoreOutcome(False, error or f"could not read {spec.path}")
    passed = re.search(spec.pattern, text, re.MULTILINE) is not None
    return ScoreOutcome(
        passed,
        f"{spec.path} {'matches' if passed else 'does not match'} the expected pattern",
    )


def _score_file_json_equals(spec: FileJsonEqualsScorer, context: ScoreContext) -> ScoreOutcome:
    target = safe_workspace_path(context.workspace, spec.path)
    if not target.is_file():
        return ScoreOutcome(False, f"{spec.path} does not exist")
    text, error = _read_text(target)
    if text is None:
        return ScoreOutcome(False, error or f"could not read {spec.path}")
    try:
        actual = json.loads(text)
    except json.JSONDecodeError as exc:
        return ScoreOutcome(False, f"{spec.path} is not valid JSON: {exc}")
    if actual == spec.expected:
        return ScoreOutcome(True, f"{spec.path} has the expected JSON value")
    return ScoreOutcome(False, f"{spec.path} JSON value differs from the expected value")


def _score_script_stdout(spec: PythonScriptStdoutScorer, context: ScoreContext) -> ScoreOutcome:
    target = safe_workspace_path(context.workspace, spec.path)
    if not target.is_file():
        return ScoreOutcome(False, f"{spec.path} does not exist")
    try:
        proc = subprocess.run(
            [sys.executable, str(target)],
            cwd=context.workspace,
            capture_output=True,
            text=True,
            timeout=spec.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return ScoreOutcome(False, f"{spec.path} timed out after {spec.timeout_seconds}s")
    except OSError as exc:
        return ScoreOutcome(False, f"could not run {spec.path}: {exc}")
    passed = proc.stdout.strip() == spec.expected_stdout.strip()
    output = _tail((proc.stdout + proc.stderr).strip()) or "(no output)"
    return ScoreOutcome(
        passed,
        f"{spec.path} exit={proc.returncode} stdout/err={output}",
    )


def _score_command_exit_code(spec: CommandExitCodeScorer, context: ScoreContext) -> ScoreOutcome:
    command = [part.replace("{python}", sys.executable) for part in spec.command]
    try:
        proc = subprocess.run(
            command,
            cwd=context.workspace,
            capture_output=True,
            text=True,
            timeout=spec.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return ScoreOutcome(False, f"command timed out after {spec.timeout_seconds}s")
    except OSError as exc:
        return ScoreOutcome(False, f"could not run command: {exc}")
    passed = proc.returncode == spec.expected_exit_code
    output = _tail((proc.stdout + proc.stderr).strip()) or "(no output)"
    return ScoreOutcome(
        passed,
        f"exit={proc.returncode} expected={spec.expected_exit_code} output={output}",
    )


def _score_final_message(spec: FinalMessageContainsScorer, context: ScoreContext) -> ScoreOutcome:
    message = context.final_message or ""
    haystack = message if spec.case_sensitive else message.casefold()
    needle = spec.text if spec.case_sensitive else spec.text.casefold()
    passed = needle in haystack
    return ScoreOutcome(
        passed,
        f"final message {'contains' if passed else 'does not contain'} the expected text",
    )


def _score_one(spec: ScorerSpec, context: ScoreContext) -> ScoreOutcome:
    if isinstance(spec, FileExistsScorer):
        target = safe_workspace_path(context.workspace, spec.path)
        passed = target.is_file()
        return ScoreOutcome(passed, f"{spec.path} {'exists' if passed else 'does not exist'}")
    if isinstance(spec, FileNotExistsScorer):
        target = safe_workspace_path(context.workspace, spec.path)
        passed = not target.exists()
        return ScoreOutcome(passed, f"{spec.path} {'is absent' if passed else 'still exists'}")
    if isinstance(spec, FileContainsScorer):
        return _score_file_contains(spec, context)
    if isinstance(spec, FileNotContainsScorer):
        return _score_file_not_contains(spec, context)
    if isinstance(spec, FileRegexScorer):
        return _score_file_regex(spec, context)
    if isinstance(spec, FileJsonEqualsScorer):
        return _score_file_json_equals(spec, context)
    if isinstance(spec, PythonScriptStdoutScorer):
        return _score_script_stdout(spec, context)
    if isinstance(spec, CommandExitCodeScorer):
        return _score_command_exit_code(spec, context)
    if isinstance(spec, FinalMessageContainsScorer):
        return _score_final_message(spec, context)
    raise TypeError(f"unsupported scorer type: {type(spec).__name__}")


def score_task(scorers: Sequence[ScorerSpec], context: ScoreContext) -> ScoreOutcome:
    """Run every scorer for a task; all must pass."""
    outcomes = [(spec, _score_one(spec, context)) for spec in scorers]
    passed = all(outcome.passed for _, outcome in outcomes)
    detail = "; ".join(
        f"{spec.type} {'PASS' if outcome.passed else 'FAIL'}: {outcome.detail}"
        for spec, outcome in outcomes
    )
    return ScoreOutcome(passed=passed, detail=detail)
