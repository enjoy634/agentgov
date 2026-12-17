from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from agentgov.models import PolicyRule, SessionStatus
from agentgov.runtime.base import PendingAction, SessionBusyError, SessionRuntimeSpec
from agentgov.runtime.events import RuntimeEvent
from agentgov.runtime.sdk import LocalSdkRuntime


class _Status:
    def __init__(self, value: str) -> None:
        self.value = value


class _ScriptedConversation:
    def __init__(self, batches: list[list[PendingAction]]) -> None:
        self.state = SimpleNamespace(execution_status=_Status("idle"))
        self._batches = list(batches)
        self.pending_actions: list[PendingAction] = []
        self.rejected_reasons: list[str] = []
        self.run_calls = 0
        self.sent: list[str] = []

    def send_message(self, text: str) -> None:
        self.sent.append(text)

    def run(self) -> None:
        self.run_calls += 1
        status = self.state.execution_status.value
        if status == "waiting_for_confirmation":
            self.pending_actions = []
            self.state.execution_status = _Status("finished")
            return
        if status == "idle" and self._batches:
            self.pending_actions = self._batches.pop(0)
            self.state.execution_status = _Status("waiting_for_confirmation")
            return
        self.pending_actions = []
        self.state.execution_status = _Status("finished")

    def reject_pending_actions(self, reason: str) -> None:
        self.rejected_reasons.append(reason)
        self.pending_actions = []
        self.state.execution_status = _Status("idle")

    def interrupt(self) -> None:
        return None


class _TestRuntime(LocalSdkRuntime):
    def _pending_actions(self, conversation: Any) -> list[PendingAction]:
        return list(conversation.pending_actions)


class _MeteredConversation(_ScriptedConversation):
    def __init__(
        self,
        batches: list[list[PendingAction]],
        *,
        tokens_per_run: int = 10,
        cost_per_run: float = 0.001,
    ) -> None:
        super().__init__(batches)
        self._tokens_per_run = tokens_per_run
        self._cost_per_run = cost_per_run
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.accumulated_cost = 0.0
        self.max_budget_per_run: float | None = None
        self.budgets_at_run_start: list[float | None] = []

    @property
    def conversation_stats(self) -> Any:
        return SimpleNamespace(
            get_combined_metrics=lambda: SimpleNamespace(
                model_name="fake",
                accumulated_cost=self.accumulated_cost,
                accumulated_token_usage=SimpleNamespace(
                    prompt_tokens=self.prompt_tokens,
                    completion_tokens=self.completion_tokens,
                ),
            )
        )

    def run(self) -> None:
        self.budgets_at_run_start.append(self.max_budget_per_run)
        super().run()
        self.prompt_tokens += self._tokens_per_run
        self.completion_tokens += 1
        self.accumulated_cost += self._cost_per_run


def _rule(
    rule_id: str,
    *,
    tool: str,
    effect: str,
    conditions: dict[str, Any],
) -> PolicyRule:
    return PolicyRule(
        id=rule_id,
        project_id="project",
        name=rule_id,
        tool=tool,
        effect=effect,
        priority=100,
        conditions=conditions,
        enabled=True,
    )


async def _make_runtime(
    tmp_path: Path,
    batches: list[list[PendingAction]],
    rules: list[PolicyRule],
) -> tuple[
    _TestRuntime,
    SessionRuntimeSpec,
    list[RuntimeEvent],
    list[str],
    asyncio.Event,
    asyncio.Event,
    list[_ScriptedConversation],
]:
    events: list[RuntimeEvent] = []
    statuses: list[str] = []
    finished = asyncio.Event()
    waiting = asyncio.Event()
    conversations: list[_ScriptedConversation] = []

    async def on_event(_session_id: str, event: RuntimeEvent) -> None:
        events.append(event)

    async def on_status(_session_id: str, status: str) -> None:
        statuses.append(status)
        if status == SessionStatus.FINISHED.value:
            finished.set()
        if status == SessionStatus.WAITING_FOR_CONFIRMATION.value:
            waiting.set()

    async def policy_provider(_session_id: str) -> list[PolicyRule]:
        return rules

    def factory(_spec: SessionRuntimeSpec, _callback: Any) -> _ScriptedConversation:
        conversation = _ScriptedConversation(batches)
        conversations.append(conversation)
        return conversation

    runtime = _TestRuntime(
        on_event,
        on_status,
        conversation_factory=factory,
        policy_provider=policy_provider,
    )
    spec = SessionRuntimeSpec(
        session_id=uuid.uuid4().hex,
        workspace_dir=str(tmp_path / "workspace"),
        persistence_root=str(tmp_path / "state"),
    )
    return runtime, spec, events, statuses, finished, waiting, conversations


async def test_allowed_batch_is_confirmed_automatically(tmp_path: Path) -> None:
    batches = [[PendingAction(action_id="a1", tool_name="terminal", action={"command": "ls"})]]
    rules = [
        _rule("allow-ls", tool="terminal", effect="allow", conditions={"command_regex": r"^ls\b"})
    ]
    runtime, spec, events, statuses, finished, _waiting, conversations = await _make_runtime(
        tmp_path, batches, rules
    )
    await runtime.send_message(spec, "list files")
    await asyncio.wait_for(finished.wait(), timeout=5)
    await runtime.aclose()

    assert conversations[0].run_calls == 2
    assert statuses == [
        SessionStatus.RUNNING.value,
        SessionStatus.FINISHED.value,
    ]
    assert not any(event.kind in {"approval_required", "policy_denied"} for event in events)


async def test_denied_batch_is_rejected_and_agent_continues(tmp_path: Path) -> None:
    batches = [
        [
            PendingAction(
                action_id="a1",
                tool_name="terminal",
                action={"command": "rm -rf /"},
            )
        ]
    ]
    rules = [
        _rule(
            "deny-rm",
            tool="terminal",
            effect="deny",
            conditions={"command_regex": r"rm\s+-rf"},
        )
    ]
    runtime, spec, events, statuses, finished, _waiting, conversations = await _make_runtime(
        tmp_path, batches, rules
    )
    await runtime.send_message(spec, "delete everything")
    await asyncio.wait_for(finished.wait(), timeout=5)
    await runtime.aclose()

    assert statuses == [
        SessionStatus.RUNNING.value,
        SessionStatus.FINISHED.value,
    ]
    assert conversations[0].run_calls == 2
    assert conversations[0].rejected_reasons
    denied = [event for event in events if event.kind == "policy_denied"]
    assert len(denied) == 1
    assert denied[0].payload["actions"][0]["action_id"] == "a1"
    assert not any(event.kind == "approval_required" for event in events)


async def test_approval_required_pauses_and_resume_executes(tmp_path: Path) -> None:
    batches = [
        [
            PendingAction(
                action_id="a2",
                tool_name="terminal",
                action={"command": "curl https://example.com"},
            )
        ]
    ]
    rules = [
        _rule(
            "approve-curl",
            tool="terminal",
            effect="require_approval",
            conditions={"command_regex": r"^curl\b"},
        )
    ]
    runtime, spec, events, statuses, finished, waiting, conversations = await _make_runtime(
        tmp_path, batches, rules
    )
    await runtime.send_message(spec, "fetch the page")
    await asyncio.wait_for(waiting.wait(), timeout=5)

    approval_events = [event for event in events if event.kind == "approval_required"]
    assert len(approval_events) == 1
    assert approval_events[0].payload["actions"][0]["action_id"] == "a2"
    assert conversations[0].run_calls == 1
    assert not finished.is_set()

    with pytest.raises(SessionBusyError):
        await runtime.send_message(spec, "another message")

    await runtime.resume(spec)
    await asyncio.wait_for(finished.wait(), timeout=5)
    await runtime.aclose()

    assert statuses == [
        SessionStatus.RUNNING.value,
        SessionStatus.WAITING_FOR_CONFIRMATION.value,
        SessionStatus.RUNNING.value,
        SessionStatus.FINISHED.value,
    ]
    assert conversations[0].run_calls == 2


async def test_reject_pending_continues_conversation(tmp_path: Path) -> None:
    batches = [
        [
            PendingAction(
                action_id="a3",
                tool_name="terminal",
                action={"command": "curl https://example.com"},
            )
        ]
    ]
    rules = [
        _rule(
            "approve-curl",
            tool="terminal",
            effect="require_approval",
            conditions={"command_regex": r"^curl\b"},
        )
    ]
    runtime, spec, _events, statuses, finished, waiting, conversations = await _make_runtime(
        tmp_path, batches, rules
    )
    await runtime.send_message(spec, "fetch the page")
    await asyncio.wait_for(waiting.wait(), timeout=5)
    await runtime.reject_pending(spec, "not allowed")
    await asyncio.wait_for(finished.wait(), timeout=5)
    await runtime.aclose()

    assert conversations[0].rejected_reasons == ["not allowed"]
    assert statuses == [
        SessionStatus.RUNNING.value,
        SessionStatus.WAITING_FOR_CONFIRMATION.value,
        SessionStatus.RUNNING.value,
        SessionStatus.FINISHED.value,
    ]
    assert conversations[0].run_calls == 2


async def test_sandbox_approvals_are_not_recoverable_after_restart(tmp_path: Path) -> None:
    async def on_event(_session_id: str, _event: RuntimeEvent) -> None:
        return None

    async def on_status(_session_id: str, _status: str) -> None:
        return None

    runtime = LocalSdkRuntime(
        on_event,
        on_status,
        conversation_factory=lambda _spec, _callback: SimpleNamespace(),
        sandbox_image="ghcr.io/openhands/agent-server:1.69.0-python",
    )
    spec = SessionRuntimeSpec(
        session_id=uuid.uuid4().hex,
        workspace_dir=str(tmp_path / "workspace"),
        persistence_root=str(tmp_path / "state"),
    )
    with pytest.raises(SessionBusyError, match="Sandbox session state"):
        await runtime.resume(spec)
    with pytest.raises(SessionBusyError, match="Sandbox session state"):
        await runtime.reject_pending(spec, "no")
    await runtime.aclose()


async def _metered_runtime(
    tmp_path: Path,
    batches: list[list[PendingAction]],
    *,
    tokens_per_run: int = 10,
    cost_per_run: float = 0.001,
) -> tuple[
    _TestRuntime,
    list[RuntimeEvent],
    list[str],
    asyncio.Event,
    list[_MeteredConversation],
]:
    events: list[RuntimeEvent] = []
    statuses: list[str] = []
    finished = asyncio.Event()
    conversations: list[_MeteredConversation] = []

    async def on_event(_session_id: str, event: RuntimeEvent) -> None:
        events.append(event)

    async def on_status(_session_id: str, status: str) -> None:
        statuses.append(status)
        if status == SessionStatus.FINISHED.value:
            finished.set()

    def factory(_spec: SessionRuntimeSpec, _callback: Any) -> _MeteredConversation:
        conversation = _MeteredConversation(
            batches, tokens_per_run=tokens_per_run, cost_per_run=cost_per_run
        )
        conversations.append(conversation)
        return conversation

    async def allow_echo(_session_id: str) -> list[PolicyRule]:
        return [
            _rule(
                "allow-echo",
                tool="terminal",
                effect="allow",
                conditions={"command_regex": r"^echo\b"},
            )
        ]

    runtime = _TestRuntime(
        on_event,
        on_status,
        conversation_factory=factory,
        policy_provider=allow_echo,
    )
    return runtime, events, statuses, finished, conversations


async def test_token_budget_emits_usage_and_stops_the_run(tmp_path: Path) -> None:
    runtime, events, statuses, _finished, conversations = await _metered_runtime(
        tmp_path,
        [[PendingAction(action_id="a1", tool_name="terminal", action={"command": "echo hi"})]],
        tokens_per_run=10,
        cost_per_run=0.001,
    )
    spec = SessionRuntimeSpec(
        session_id=uuid.uuid4().hex,
        workspace_dir=str(tmp_path / "workspace"),
        persistence_root=str(tmp_path / "state"),
        max_run_tokens=5,
    )
    await runtime.send_message(spec, "spend too much")
    for _ in range(200):
        if SessionStatus.ERROR.value in statuses:
            break
        await asyncio.sleep(0.01)
    await runtime.aclose()

    assert SessionStatus.ERROR.value in statuses
    assert conversations[0].rejected_reasons
    assert "token quota" in conversations[0].rejected_reasons[0].lower()
    error = next(event for event in events if event.kind == "runtime_error")
    assert error.payload["type"] == "TokenQuotaExceeded"
    usage = next(event for event in events if event.kind == "usage")
    assert usage.payload["prompt_tokens"] == 10
    assert usage.payload["delta_prompt_tokens"] == 10
    assert usage.payload["delta_cost_usd"] == pytest.approx(0.001)


async def test_usage_deltas_and_cost_budget_are_applied_per_run(tmp_path: Path) -> None:
    runtime, events, statuses, finished, conversations = await _metered_runtime(
        tmp_path,
        [[PendingAction(action_id="a1", tool_name="terminal", action={"command": "echo hi"})]],
        tokens_per_run=1,
        cost_per_run=0.001,
    )
    first_spec = SessionRuntimeSpec(
        session_id=uuid.uuid4().hex,
        workspace_dir=str(tmp_path / "workspace"),
        persistence_root=str(tmp_path / "state"),
        max_run_cost_usd=0.01,
    )
    await runtime.send_message(first_spec, "first")
    await asyncio.wait_for(finished.wait(), timeout=5)
    for _ in range(200):
        runner = runtime._sessions.get(first_spec.session_id)
        if runner is None or runner.thread is None or not runner.thread.is_alive():
            break
        await asyncio.sleep(0.01)
    finished.clear()
    second_spec = SessionRuntimeSpec(
        session_id=first_spec.session_id,
        workspace_dir=str(tmp_path / "workspace"),
        persistence_root=str(tmp_path / "state"),
        max_run_cost_usd=0.02,
    )
    await runtime.send_message(second_spec, "second")
    await asyncio.wait_for(finished.wait(), timeout=5)
    await runtime.aclose()

    conversation = conversations[0]
    # Two runs in the first send, one run in the second send. The accumulated
    # conversation cost is added to headroom so the cap is not reduced by prior spend.
    assert conversation.budgets_at_run_start[0] == pytest.approx(0.01)
    assert conversation.budgets_at_run_start[1] == pytest.approx(0.01)
    assert conversation.budgets_at_run_start[2] == pytest.approx(0.022)
    usage_events = [event.payload for event in events if event.kind == "usage"]
    assert len(usage_events) == 3
    assert [payload["prompt_tokens"] for payload in usage_events] == [1, 2, 3]
    assert [payload["delta_prompt_tokens"] for payload in usage_events] == [1, 1, 1]
    assert [payload["delta_cost_usd"] for payload in usage_events] == pytest.approx(
        [0.001, 0.001, 0.001]
    )
    assert statuses == [
        SessionStatus.RUNNING.value,
        SessionStatus.FINISHED.value,
        SessionStatus.RUNNING.value,
        SessionStatus.FINISHED.value,
    ]
