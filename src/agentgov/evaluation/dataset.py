from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EVAL_SCHEMA_VERSION = 1


def validate_relative_path(value: str) -> str:
    """Validate a workspace-relative POSIX path from a trusted dataset."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("path must be a non-empty relative path")
    if "\\" in value:
        raise ValueError("use forward slashes in dataset paths")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("path must not be absolute or contain empty, '.' or '..' segments")
    return value


def safe_workspace_path(workspace: Path, relative: str) -> Path:
    checked = validate_relative_path(relative)
    root = workspace.resolve()
    target = (root / checked).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"path escapes the workspace: {relative}")
    return target


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _PathScorer(_StrictModel):
    path: str

    @field_validator("path")
    @classmethod
    def _check_path(cls, value: str) -> str:
        return validate_relative_path(value)


class FileExistsScorer(_PathScorer):
    type: Literal["file_exists"]


class FileNotExistsScorer(_PathScorer):
    type: Literal["file_not_exists"]


class FileContainsScorer(_PathScorer):
    type: Literal["file_contains"]
    text: str = Field(min_length=1)
    case_sensitive: bool = True


class FileNotContainsScorer(_PathScorer):
    type: Literal["file_not_contains"]
    text: str = Field(min_length=1)
    case_sensitive: bool = True


class FileRegexScorer(_PathScorer):
    type: Literal["file_regex"]
    pattern: str = Field(min_length=1)

    @field_validator("pattern")
    @classmethod
    def _compile(cls, value: str) -> str:
        try:
            re.compile(value, re.MULTILINE)
        except re.error as exc:
            raise ValueError(f"invalid regular expression: {exc}") from exc
        return value


class FileJsonEqualsScorer(_PathScorer):
    type: Literal["file_json_equals"]
    expected: Any


class PythonScriptStdoutScorer(_PathScorer):
    type: Literal["python_script_stdout"]
    expected_stdout: str
    timeout_seconds: float = Field(default=30.0, gt=0, le=600)


class CommandExitCodeScorer(_StrictModel):
    type: Literal["command_exit_code"]
    command: list[str] = Field(min_length=1)
    expected_exit_code: int = 0
    timeout_seconds: float = Field(default=60.0, gt=0, le=600)


class FinalMessageContainsScorer(_StrictModel):
    type: Literal["final_message_contains"]
    text: str = Field(min_length=1)
    case_sensitive: bool = True


ScorerSpec = Annotated[
    FileExistsScorer
    | FileNotExistsScorer
    | FileContainsScorer
    | FileNotContainsScorer
    | FileRegexScorer
    | FileJsonEqualsScorer
    | PythonScriptStdoutScorer
    | CommandExitCodeScorer
    | FinalMessageContainsScorer,
    Field(discriminator="type"),
]


class EvalTask(_StrictModel):
    id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    title: str | None = None
    prompt: str = Field(min_length=1)
    setup_files: dict[str, str] = Field(default_factory=dict)
    # Files written only after the agent finishes, before scoring. Use this for
    # hidden tests or scoring fixtures that the agent must not see or edit.
    scoring_files: dict[str, str] = Field(default_factory=dict)
    scorers: list[ScorerSpec] = Field(min_length=1)
    timeout_seconds: float = Field(default=180.0, gt=0, le=3600)
    tags: list[str] = Field(default_factory=list)

    @field_validator("setup_files", "scoring_files")
    @classmethod
    def _check_files(cls, value: dict[str, str]) -> dict[str, str]:
        return {validate_relative_path(path): content for path, content in value.items()}


class EvalDataset(_StrictModel):
    schema_version: Literal[1] = 1
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: str | None = None
    tasks: list[EvalTask] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique_task_ids(self) -> EvalDataset:
        seen: set[str] = set()
        for task in self.tasks:
            if task.id in seen:
                raise ValueError(f"duplicate task id: {task.id}")
            seen.add(task.id)
        return self


@dataclass(frozen=True, slots=True)
class LoadedDataset:
    dataset: EvalDataset
    path: Path
    sha256: str


def load_dataset(path: str | Path) -> LoadedDataset:
    dataset_path = Path(path)
    raw = dataset_path.read_bytes()
    data = json.loads(raw.decode("utf-8-sig"))
    dataset = EvalDataset.model_validate(data)
    # Hash the decoded text bytes with canonical LF newlines and no UTF-8 BOM so
    # checkout line-ending settings (CRLF vs LF) do not change dataset identity.
    canonical = raw.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return LoadedDataset(
        dataset=dataset,
        path=dataset_path,
        sha256=hashlib.sha256(canonical).hexdigest(),
    )
