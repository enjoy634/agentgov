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
