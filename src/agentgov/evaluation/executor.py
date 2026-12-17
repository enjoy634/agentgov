from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from agentgov.config import LlmSettings
from agentgov.evaluation.dataset import EvalTask
from agentgov.models import PolicyRule
from agentgov.runtime.base import RuntimeNotConfiguredError, SessionRuntimeSpec
from agentgov.runtime.events import RuntimeEvent
from agentgov.runtime.sdk import LocalSdkRuntime

_TERMINAL_STATUSES = {"finished", "error", "stopped", "waiting_for_confirmation"}


@dataclass(slots=True)
class AgentOutcome:
    status: str
    final_message: str | None = None
    events: list[RuntimeEvent] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    error: str | None = None
    session_id: str | None = None


class AgentExecutor(Protocol):
    async def run(
        self,
        task: EvalTask,
        *,
        workspace_dir: Path,
        state_dir: Path,
    ) -> AgentOutcome: ...


def extract_final_message(events: Sequence[RuntimeEvent]) -> str | None:
    for event in reversed(events):
        if event.kind != "MessageEvent" or event.source != "agent":
            continue
        llm_message = event.payload.get("llm_message")
        if not isinstance(llm_message, dict):
            continue
        content = llm_message.get("content")
        if not isinstance(content, list):
            continue
        parts = [
            str(part.get("text", ""))
            for part in content
            if isinstance(part, dict) and part.get("type") == "text" and part.get("text")
        ]
        text = "\n".join(parts).strip()
        if text:
            return text
    return None


def _usage_from_events(events: Sequence[RuntimeEvent]) -> tuple[int, int, float]:
    for event in reversed(events):
        if event.kind != "usage":
            continue
        prompt = event.payload.get("prompt_tokens")
        completion = event.payload.get("completion_tokens")
        cost = event.payload.get("cost_usd")
        return (
            int(prompt) if isinstance(prompt, (int, float)) else 0,
            int(completion) if isinstance(completion, (int, float)) else 0,
            float(cost) if isinstance(cost, (int, float)) else 0.0,
        )
    return 0, 0, 0.0


def _error_from_events(events: Sequence[RuntimeEvent]) -> str | None:
    for event in reversed(events):
        if event.kind == "runtime_error":
            message = event.payload.get("message")
            if message:
                return str(message)
    return None


class SdkAgentExecutor:
    """Run one evaluation task in a fresh local OpenHands SDK conversation."""

    def __init__(
        self,
        *,
        llm_settings: LlmSettings | None = None,
        model: str | None = None,
        compaction_max_events: int | None = None,
        policy_rules: Sequence[PolicyRule] | None = None,
    ) -> None:
        settings = llm_settings or LlmSettings()
        if model is not None:
            settings = settings.model_copy(update={"model": model})
        if importlib.util.find_spec("openhands.sdk") is None:
            raise RuntimeNotConfiguredError(
                "The agent extra is not installed; run `uv sync --extra agent`."
            )
        if not settings.model or settings.api_key is None:
            raise RuntimeNotConfiguredError(
                "LLM_MODEL and LLM_API_KEY must be configured for SDK evaluation."
            )
        self._llm_settings = settings
        if compaction_max_events is not None and compaction_max_events < 8:
            raise ValueError("compaction_max_events must be at least 8")
        self._compaction_max_events = compaction_max_events
        self._policy_rules = tuple(policy_rules or ())

    @property
    def model_name(self) -> str:
        return self._llm_settings.model or ""

    @property
    def governance_enabled(self) -> bool:
        return bool(self._policy_rules)

    @property
    def compaction_max_events(self) -> int | None:
        return self._compaction_max_events

    async def run(
        self,
        task: EvalTask,
        *,
        workspace_dir: Path,
        state_dir: Path,
    ) -> AgentOutcome:
        session_id = uuid.uuid4().hex
        events: list[RuntimeEvent] = []
        statuses: list[str] = []
        done = asyncio.Event()

        async def on_event(_session_id: str, event: RuntimeEvent) -> None:
            events.append(event)

        async def on_status(_session_id: str, status: str) -> None:
            statuses.append(status)
            if status in _TERMINAL_STATUSES:
                done.set()

        async def provide_rules(_session_id: str) -> Sequence[PolicyRule]:
            return self._policy_rules

        runtime = LocalSdkRuntime(
            on_event,
            on_status,
            llm_settings=self._llm_settings,
            policy_provider=provide_rules if self._policy_rules else None,
            condensation_max_events=self._compaction_max_events,
        )
        spec = SessionRuntimeSpec(
            session_id=session_id,
            workspace_dir=str(workspace_dir),
            persistence_root=str(state_dir),
        )
        timed_out = False
        try:
            await runtime.send_message(spec, task.prompt)
            try:
                await asyncio.wait_for(done.wait(), timeout=task.timeout_seconds)
            except TimeoutError:
                timed_out = True
                with contextlib.suppress(Exception):
                    await runtime.stop(session_id)
                # Give a cooperative interrupt a short chance to finish so its
                # final usage events can be captured. If the worker does not stop,
                # aclose() below still only waits a bounded time; reported cost for
                # such a leaked worker remains a lower bound.
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(done.wait(), timeout=10.0)
        finally:
            with contextlib.suppress(Exception):
                await runtime.aclose()

        prompt_tokens, completion_tokens, cost_usd = _usage_from_events(events)
        if timed_out:
            return AgentOutcome(
                status="timeout",
                events=events,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost_usd,
                error=f"agent run timed out after {task.timeout_seconds}s",
                session_id=session_id,
            )
        status = statuses[-1] if statuses else "error"
        if status != "finished":
            error = _error_from_events(events) or f"agent ended with status: {status}"
            return AgentOutcome(
                status="error",
                events=events,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost_usd,
                error=error,
                session_id=session_id,
            )
        return AgentOutcome(
            status="finished",
            final_message=extract_final_message(events),
            events=events,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost_usd,
            session_id=session_id,
        )
