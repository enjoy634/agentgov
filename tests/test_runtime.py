from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from agentgov.config import LlmSettings
from agentgov.models import SessionStatus
from agentgov.runtime.base import RuntimeNotConfiguredError, SessionRuntimeSpec
from agentgov.runtime.events import RuntimeEvent, from_sdk_event
from agentgov.runtime.fake import FakeRuntime
from agentgov.runtime.sdk import LocalSdkRuntime


@dataclass
class _FakeSdkEvent:
    kind: str
    source: str
    id: str
    payload: dict[str, Any]

    def model_dump(self, mode: str = "python") -> dict[str, Any]:
        return self.payload


class _FakeConversation:
    def __init__(self, callback: Any) -> None:
        self._callback = callback
        self.sent: list[str] = []
        self.interrupted = False
        self.state = SimpleNamespace(execution_status=SimpleNamespace(value="idle"))

    def send_message(self, text: str) -> None:
        self.sent.append(text)
        self._callback(
            _FakeSdkEvent(
                kind="message",
                source="user",
                id="sdk-user",
                payload={"text": text},
            )
        )

    def run(self) -> None:
        self._callback(
            _FakeSdkEvent(
                kind="action",
                source="agent",
                id="sdk-action",
                payload={"tool_name": "terminal"},
            )
        )
        self.state.execution_status = SimpleNamespace(value="finished")

    def interrupt(self) -> None:
        self.interrupted = True


def _spec(tmp_path: Path) -> SessionRuntimeSpec:
    return SessionRuntimeSpec(
        session_id=uuid.uuid4().hex,
        workspace_dir=str(tmp_path / "workspace"),
        persistence_root=str(tmp_path / "state"),
    )


def test_from_sdk_event_maps_fields() -> None:
    event = from_sdk_event(
        _FakeSdkEvent(
            kind="action",
            source="agent",
            id="event-1",
            payload={"tool_name": "terminal"},
        )
    )
    assert event == RuntimeEvent(
        kind="action",
        source="agent",
        sdk_event_id="event-1",
        payload={"tool_name": "terminal"},
    )


async def test_local_sdk_runtime_delivers_events_before_finished(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    events: list[RuntimeEvent] = []
    statuses: list[str] = []
    finished = asyncio.Event()
    conversations: list[_FakeConversation] = []

    async def on_event(_session_id: str, event: RuntimeEvent) -> None:
        events.append(event)

    async def on_status(_session_id: str, status: str) -> None:
        statuses.append(status)
        if status == SessionStatus.FINISHED.value:
            finished.set()

    def factory(_spec: SessionRuntimeSpec, callback: Any) -> _FakeConversation:
        conversation = _FakeConversation(callback)
        conversations.append(conversation)
        return conversation

    runtime = LocalSdkRuntime(on_event, on_status, conversation_factory=factory)
    await runtime.send_message(spec, "hello")
    await asyncio.wait_for(finished.wait(), timeout=5)
    await runtime.aclose()

    assert statuses == [
        SessionStatus.RUNNING.value,
        SessionStatus.FINISHED.value,
    ]
    assert [event.kind for event in events] == ["message", "action"]
    assert events[0].source == "user"
    assert events[0].sdk_event_id == "sdk-user"
    assert conversations[0].sent == ["hello"]
    assert (tmp_path / "workspace").is_dir()
    assert (tmp_path / "state").is_dir()


async def test_fake_runtime_emits_messages_and_status(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    events: list[RuntimeEvent] = []
    statuses: list[str] = []

    async def on_event(_session_id: str, event: RuntimeEvent) -> None:
        events.append(event)

    async def on_status(_session_id: str, status: str) -> None:
        statuses.append(status)

    runtime = FakeRuntime(on_event, on_status)
    await runtime.send_message(spec, "hello")
    assert statuses == [SessionStatus.RUNNING.value, SessionStatus.FINISHED.value]
    assert [event.kind for event in events] == ["message", "message"]
    assert events[1].source == "agent"

    await runtime.stop(spec.session_id)
    assert statuses[-1] == SessionStatus.STOPPED.value
    await runtime.aclose()


async def test_local_sdk_runtime_requires_llm_configuration(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in ("LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL"):
        monkeypatch.delenv(name, raising=False)

    async def noop(*_args: Any) -> None:
        return None

    settings = LlmSettings(_env_file=None, model=None, api_key=None, base_url=None)
    runtime = LocalSdkRuntime(noop, noop, llm_settings=settings)
    with pytest.raises(RuntimeNotConfiguredError):
        await runtime.send_message(_spec(tmp_path), "hello")
    await runtime.aclose()
