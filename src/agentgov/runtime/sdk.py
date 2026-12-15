from __future__ import annotations

import asyncio
import contextlib
import logging
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agentgov.config import LlmSettings
from agentgov.models import SessionStatus
from agentgov.runtime.base import (
    EventCallback,
    RuntimeNotConfiguredError,
    SessionBusyError,
    SessionRuntimeSpec,
    StatusCallback,
    UnknownSessionError,
)
from agentgov.runtime.events import RuntimeEvent, from_sdk_event

logger = logging.getLogger(__name__)

ConversationFactory = Callable[[SessionRuntimeSpec, Callable[[Any], None]], Any]


@dataclass(slots=True)
class _EventItem:
    session_id: str
    event: RuntimeEvent


@dataclass(slots=True)
class _StatusItem:
    session_id: str
    status: str


_QueueItem = _EventItem | _StatusItem


@dataclass(slots=True)
class _SessionRunner:
    spec: SessionRuntimeSpec
    conversation: Any | None = None
    thread: threading.Thread | None = None
    stop_requested: bool = False


class LocalSdkRuntime:
    """Run OpenHands SDK conversations in worker threads.

    Events and status changes are marshalled onto the event loop that created the
    runtime and delivered in order through a single pump task. The SDK imports are
    lazy so the core gateway and the fake runtime work without the ``agent`` extra.
    """

    def __init__(
        self,
        event_callback: EventCallback,
        status_callback: StatusCallback,
        *,
        llm_settings: LlmSettings | None = None,
        conversation_factory: ConversationFactory | None = None,
    ) -> None:
        self._event_callback = event_callback
        self._status_callback = status_callback
        self._llm_settings = llm_settings or LlmSettings()
        self._factory = conversation_factory
        self._loop = asyncio.get_running_loop()
        self._items: asyncio.Queue[_QueueItem] = asyncio.Queue()
        self._pump_task: asyncio.Task[None] = asyncio.create_task(self._pump())
        self._sessions: dict[str, _SessionRunner] = {}
        self._lock = threading.Lock()
        self._closed = False

    async def _pump(self) -> None:
        while True:
            item = await self._items.get()
            try:
                if isinstance(item, _EventItem):
                    await self._event_callback(item.session_id, item.event)
                else:
                    await self._status_callback(item.session_id, item.status)
            except Exception:
                logger.exception("runtime callback failed for session %s", item.session_id)
            finally:
                self._items.task_done()

    def _enqueue_event(self, session_id: str, event: RuntimeEvent) -> None:
        with contextlib.suppress(RuntimeError):
            self._loop.call_soon_threadsafe(self._items.put_nowait, _EventItem(session_id, event))

    def _enqueue_status(self, session_id: str, status: str) -> None:
        with contextlib.suppress(RuntimeError):
            self._loop.call_soon_threadsafe(self._items.put_nowait, _StatusItem(session_id, status))

    def _sdk_configured(self) -> bool:
        return bool(self._llm_settings.model and self._llm_settings.api_key is not None)

    async def send_message(self, spec: SessionRuntimeSpec, text: str) -> None:
        if self._closed:
            raise RuntimeError("runtime is closed")
        if self._factory is None and not self._sdk_configured():
            raise RuntimeNotConfiguredError(
                "LLM_MODEL and LLM_API_KEY must be configured for the SDK runtime."
            )

        with self._lock:
            runner = self._sessions.get(spec.session_id)
            if runner is None:
                runner = _SessionRunner(spec=spec)
                self._sessions[spec.session_id] = runner
            if runner.thread is not None and runner.thread.is_alive():
                raise SessionBusyError(f"Session {spec.session_id} is already running.")
            runner.stop_requested = False
            thread = threading.Thread(
                target=self._run,
                args=(runner, text),
                name=f"agentgov-session-{spec.session_id[:8]}",
                daemon=True,
            )
            runner.thread = thread
        thread.start()

    def _run(self, runner: _SessionRunner, text: str) -> None:
        session_id = runner.spec.session_id
        try:
            conversation = self._ensure_conversation(runner)
            if runner.stop_requested:
                self._enqueue_status(session_id, SessionStatus.STOPPED.value)
                return
            self._enqueue_status(session_id, SessionStatus.RUNNING.value)
            conversation.send_message(text)
            conversation.run()
            self._enqueue_status(
                session_id, self._resolve_status(conversation, runner.stop_requested)
            )
        except Exception as exc:
            logger.exception("SDK runtime failed for session %s", session_id)
            self._enqueue_event(
                session_id,
                RuntimeEvent(
                    kind="runtime_error",
                    source="environment",
                    payload={"type": type(exc).__name__, "message": str(exc)},
                ),
            )
            self._enqueue_status(session_id, SessionStatus.ERROR.value)

    def _ensure_conversation(self, runner: _SessionRunner) -> Any:
        with self._lock:
            if runner.conversation is not None:
                return runner.conversation

        spec = runner.spec
        Path(spec.workspace_dir).mkdir(parents=True, exist_ok=True)
        Path(spec.persistence_root).mkdir(parents=True, exist_ok=True)

        def on_sdk_event(event: Any) -> None:
            self._enqueue_event(spec.session_id, from_sdk_event(event))

        conversation = self._build_conversation(spec, on_sdk_event)
        with self._lock:
            runner.conversation = conversation
        return conversation

    def _build_conversation(
        self,
        spec: SessionRuntimeSpec,
        on_sdk_event: Callable[[Any], None],
    ) -> Any:
        if self._factory is not None:
            return self._factory(spec, on_sdk_event)
        return self._build_sdk_conversation(spec, on_sdk_event)

    def _build_sdk_conversation(
        self,
        spec: SessionRuntimeSpec,
        on_sdk_event: Callable[[Any], None],
    ) -> Any:
        import os

        os.environ.setdefault("OPENHANDS_SUPPRESS_BANNER", "1")
        from openhands.sdk import LLM, Agent, Conversation, Tool
        from openhands.tools.file_editor import FileEditorTool
        from openhands.tools.task_tracker import TaskTrackerTool
        from openhands.tools.terminal import TerminalTool

        llm_settings = self._llm_settings
        if not llm_settings.model or llm_settings.api_key is None:
            raise RuntimeNotConfiguredError(
                "LLM_MODEL and LLM_API_KEY must be configured for the SDK runtime."
            )
        llm = LLM(
            model=llm_settings.model,
            api_key=llm_settings.api_key,
            base_url=llm_settings.base_url,
        )
        agent = Agent(
            llm=llm,
            tools=[
                Tool(name=TerminalTool.name),
                Tool(name=FileEditorTool.name),
                Tool(name=TaskTrackerTool.name),
            ],
        )
        return Conversation(
            agent=agent,
            workspace=Path(spec.workspace_dir),
            persistence_dir=Path(spec.persistence_root),
            conversation_id=uuid.UUID(hex=spec.session_id),
            callbacks=[on_sdk_event],
            visualizer=None,
            delete_on_close=False,
        )

    @staticmethod
    def _resolve_status(conversation: Any, stop_requested: bool) -> str:
        if stop_requested:
            return SessionStatus.STOPPED.value
        state = getattr(conversation, "state", None)
        execution_status = getattr(state, "execution_status", None)
        value = getattr(execution_status, "value", execution_status)
        mapping = {
            "finished": SessionStatus.FINISHED.value,
            "error": SessionStatus.ERROR.value,
            "stuck": SessionStatus.ERROR.value,
            "paused": SessionStatus.STOPPED.value,
            "waiting_for_confirmation": SessionStatus.WAITING_FOR_CONFIRMATION.value,
        }
        return mapping.get(str(value), SessionStatus.FINISHED.value)

    async def stop(self, session_id: str) -> None:
        with self._lock:
            runner = self._sessions.get(session_id)
            if runner is None:
                raise UnknownSessionError(session_id)
            runner.stop_requested = True
            conversation = runner.conversation
            thread = runner.thread
        if conversation is not None and thread is not None and thread.is_alive():
            with contextlib.suppress(Exception):
                conversation.interrupt()
            return
        self._enqueue_status(session_id, SessionStatus.STOPPED.value)

    async def aclose(self) -> None:
        if self._closed:
            return
        self._closed = True
        with self._lock:
            runners = list(self._sessions.values())
        for runner in runners:
            runner.stop_requested = True
            conversation = runner.conversation
            thread = runner.thread
            if conversation is not None and thread is not None and thread.is_alive():
                with contextlib.suppress(Exception):
                    conversation.interrupt()
        await asyncio.to_thread(self._join_threads, runners)
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._items.join(), timeout=2)
        self._pump_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._pump_task

    @staticmethod
    def _join_threads(runners: list[_SessionRunner]) -> None:
        for runner in runners:
            thread = runner.thread
            if thread is not None:
                thread.join(timeout=5)
