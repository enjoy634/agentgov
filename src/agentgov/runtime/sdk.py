from __future__ import annotations

import asyncio
import contextlib
import logging
import platform
import threading
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agentgov.config import LlmSettings
from agentgov.models import PolicyEffect, PolicyRule, SessionStatus
from agentgov.policy.engine import PolicyDecision, evaluate_policy
from agentgov.runtime.base import (
    EventCallback,
    PendingAction,
    RuntimeNotConfiguredError,
    SessionBusyError,
    SessionRuntimeSpec,
    StatusCallback,
    UnknownSessionError,
)
from agentgov.runtime.events import RuntimeEvent, from_sdk_event

logger = logging.getLogger(__name__)

ConversationFactory = Callable[[SessionRuntimeSpec, Callable[[Any], None]], Any]
PolicyProvider = Callable[[str], Awaitable[Sequence[PolicyRule]]]

_MAX_POLICY_CYCLES = 100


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
    workspace: Any | None = None
    thread: threading.Thread | None = None
    stop_requested: bool = False
    awaiting_approval: bool = False
    usage_snapshot: tuple[int, int, float] = (0, 0, 0)
    run_token_budget: int | None = None
    run_token_baseline: int = 0


class LocalSdkRuntime:
    """Run OpenHands SDK conversations in worker threads.

    Events and status changes are marshalled onto the event loop that created the
    runtime and delivered in order through a single pump task. The SDK imports are
    lazy so the core gateway and the fake runtime work without the ``agent`` extra.

    When a ``policy_provider`` is configured, the runtime sets the SDK confirmation
    policy to ``AlwaysConfirm`` and drives every tool batch through our deterministic
    policy evaluator: denied batches are rejected, allowed batches are implicitly
    confirmed, and batches needing approval emit an ``approval_required`` event and
    wait for an explicit ``resume``/``reject_pending`` call.
    """

    def __init__(
        self,
        event_callback: EventCallback,
        status_callback: StatusCallback,
        *,
        llm_settings: LlmSettings | None = None,
        conversation_factory: ConversationFactory | None = None,
        policy_provider: PolicyProvider | None = None,
        sandbox_image: str | None = None,
        condensation_max_events: int | None = None,
    ) -> None:
        self._event_callback = event_callback
        self._status_callback = status_callback
        self._llm_settings = llm_settings or LlmSettings()
        self._factory = conversation_factory
        self._policy_provider = policy_provider
        self._sandbox_image = sandbox_image
        if condensation_max_events is not None and condensation_max_events < 8:
            raise ValueError("condensation_max_events must be at least 8")
        self._condensation_max_events = condensation_max_events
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

    def _check_runtime_ready(self) -> None:
        if self._closed:
            raise RuntimeError("runtime is closed")
        if self._factory is None and not self._sdk_configured():
            raise RuntimeNotConfiguredError(
                "LLM_MODEL and LLM_API_KEY must be configured for the SDK runtime."
            )

    def _start_thread(
        self,
        runner: _SessionRunner,
        *,
        text: str | None,
        reject_reason: str | None,
    ) -> None:
        with self._lock:
            if runner.thread is not None and runner.thread.is_alive():
                raise SessionBusyError(f"Session {runner.spec.session_id} is already running.")
            thread = threading.Thread(
                target=self._run_worker,
                args=(runner, text, reject_reason),
                name=f"agentgov-session-{runner.spec.session_id[:8]}",
                daemon=True,
            )
            runner.thread = thread
        thread.start()

    async def send_message(self, spec: SessionRuntimeSpec, text: str) -> None:
        self._check_runtime_ready()
        with self._lock:
            runner = self._sessions.get(spec.session_id)
            if runner is None:
                runner = _SessionRunner(spec=spec)
                self._sessions[spec.session_id] = runner
            if runner.awaiting_approval:
                raise SessionBusyError(f"Session {spec.session_id} is waiting for approval.")
            runner.stop_requested = False
            runner.spec = spec
        self._start_thread(runner, text=text, reject_reason=None)

    async def resume(self, spec: SessionRuntimeSpec) -> None:
        self._check_runtime_ready()
        with self._lock:
            runner = self._sessions.get(spec.session_id)
            if runner is None:
                if self._sandbox_image is not None:
                    raise SessionBusyError(
                        "Sandbox session state is unavailable after a gateway restart."
                    )
                runner = _SessionRunner(spec=spec)
                self._sessions[spec.session_id] = runner
            if (
                runner.thread is not None
                and runner.thread.is_alive()
                and not runner.awaiting_approval
            ):
                raise SessionBusyError(f"Session {spec.session_id} is already running.")
            runner.stop_requested = False
            runner.awaiting_approval = False
            runner.thread = None
            runner.spec = spec
        self._start_thread(runner, text=None, reject_reason=None)

    async def reject_pending(self, spec: SessionRuntimeSpec, reason: str) -> None:
        self._check_runtime_ready()
        with self._lock:
            runner = self._sessions.get(spec.session_id)
            if runner is None:
                if self._sandbox_image is not None:
                    raise SessionBusyError(
                        "Sandbox session state is unavailable after a gateway restart."
                    )
                runner = _SessionRunner(spec=spec)
                self._sessions[spec.session_id] = runner
            if (
                runner.thread is not None
                and runner.thread.is_alive()
                and not runner.awaiting_approval
            ):
                raise SessionBusyError(f"Session {spec.session_id} is already running.")
            runner.stop_requested = False
            runner.awaiting_approval = False
            runner.thread = None
            runner.spec = spec
        self._start_thread(runner, text=None, reject_reason=reason)

    def _run_worker(
        self,
        runner: _SessionRunner,
        text: str | None,
        reject_reason: str | None,
    ) -> None:
        session_id = runner.spec.session_id
        conversation: Any | None = None
        try:
            conversation = self._ensure_conversation(runner)
            self._apply_run_budgets(conversation, runner)
            if runner.stop_requested:
                self._enqueue_status(session_id, SessionStatus.STOPPED.value)
                return
            self._enqueue_status(session_id, SessionStatus.RUNNING.value)
            if reject_reason is not None:
                conversation.reject_pending_actions(reject_reason)
            elif text is not None:
                conversation.send_message(text)
            self._drive(conversation, runner)
        except Exception as exc:
            runner.awaiting_approval = False
            if conversation is not None:
                with contextlib.suppress(Exception):
                    self._emit_usage_if_available(conversation, runner)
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

    def _drive(self, conversation: Any, runner: _SessionRunner) -> None:
        """Advance a conversation through policy checks until it pauses or ends."""
        session_id = runner.spec.session_id
        for _ in range(_MAX_POLICY_CYCLES):
            conversation.run()
            self._emit_usage_if_available(conversation, runner)
            if self._token_budget_exceeded(conversation, runner):
                self._fail_token_budget(conversation, runner)
                return
            if self._execution_status(conversation) != "waiting_for_confirmation":
                self._enqueue_status(
                    session_id, self._resolve_status(conversation, runner.stop_requested)
                )
                return
            if self._policy_provider is None:
                self._enqueue_status(session_id, SessionStatus.WAITING_FOR_CONFIRMATION.value)
                return

            pending = self._pending_actions(conversation)
            if not pending:
                self._enqueue_status(session_id, SessionStatus.WAITING_FOR_CONFIRMATION.value)
                return

            rules = self._load_policy_rules(session_id)
            evaluations: list[tuple[PendingAction, PolicyDecision]] = [
                (action, evaluate_policy(rules, action.tool_name, action.action))
                for action in pending
            ]

            denied = [
                (action, decision)
                for action, decision in evaluations
                if decision.effect == PolicyEffect.DENY
            ]
            if denied:
                denied_payload = [
                    {
                        "action_id": action.action_id,
                        "tool_name": action.tool_name,
                        "rule_id": decision.rule_id,
                        "rule_name": decision.rule_name,
                        "reason": decision.reason,
                    }
                    for action, decision in denied
                ]
                reason = "Denied by policy: " + ", ".join(
                    f"{item['tool_name']} ({item['rule_name'] or 'rule'})"
                    for item in denied_payload
                )
                self._enqueue_event(
                    session_id,
                    RuntimeEvent(
                        kind="policy_denied",
                        source="platform",
                        payload={"actions": denied_payload, "reason": reason},
                    ),
                )
                conversation.reject_pending_actions(reason)
                continue

            needs_approval = any(
                decision.effect == PolicyEffect.REQUIRE_APPROVAL for _, decision in evaluations
            )
            if needs_approval:
                payload_actions = [
                    {
                        "action_id": action.action_id,
                        "tool_name": action.tool_name,
                        "action": action.action,
                        "summary": action.summary,
                        "effect": decision.effect.value,
                        "rule_id": decision.rule_id,
                        "rule_name": decision.rule_name,
                        "reason": decision.reason,
                    }
                    for action, decision in evaluations
                ]
                runner.awaiting_approval = True
                self._enqueue_event(
                    session_id,
                    RuntimeEvent(
                        kind="approval_required",
                        source="platform",
                        payload={
                            "actions": payload_actions,
                            "reason": "Policy requires approval for one or more actions.",
                        },
                    ),
                )
                self._enqueue_status(session_id, SessionStatus.WAITING_FOR_CONFIRMATION.value)
                return

            # Every pending action was allowed by policy. Loop to call run() again,
            # which is the SDK's implicit-confirmation path for the pending batch.

        raise RuntimeError(f"Policy confirmation loop exceeded {_MAX_POLICY_CYCLES} iterations.")

    def _apply_run_budgets(self, conversation: Any, runner: _SessionRunner) -> None:
        spec = runner.spec
        prompt, completion, _cost = self._conversation_usage(conversation)
        runner.run_token_baseline = prompt + completion
        runner.run_token_budget = spec.max_run_tokens
        try:
            if spec.max_run_cost_usd is None:
                conversation.max_budget_per_run = None
            else:
                current_cost = self._conversation_usage(conversation)[2]
                conversation.max_budget_per_run = current_cost + max(0.0, spec.max_run_cost_usd)
        except (AttributeError, NotImplementedError):
            if spec.max_run_cost_usd is not None:
                logger.warning(
                    "Conversation for session %s does not support updating an in-run "
                    "cost budget; the cap set at conversation creation may be stale",
                    spec.session_id,
                )

    def _token_budget_exceeded(self, conversation: Any, runner: _SessionRunner) -> bool:
        if runner.run_token_budget is None:
            return False
        prompt, completion, _cost = self._conversation_usage(conversation)
        return (prompt + completion) - runner.run_token_baseline > runner.run_token_budget

    def _fail_token_budget(self, conversation: Any, runner: _SessionRunner) -> None:
        session_id = runner.spec.session_id
        prompt, completion, _cost = self._conversation_usage(conversation)
        used = max(0, (prompt + completion) - runner.run_token_baseline)
        reason = (
            "Project token quota exceeded during the run "
            f"({used} tokens used against a run budget of {runner.run_token_budget})."
        )
        runner.awaiting_approval = False
        if self._execution_status(conversation) == "waiting_for_confirmation":
            with contextlib.suppress(Exception):
                conversation.reject_pending_actions(reason)
        self._enqueue_event(
            session_id,
            RuntimeEvent(
                kind="runtime_error",
                source="environment",
                payload={"type": "TokenQuotaExceeded", "message": reason},
            ),
        )
        self._enqueue_status(session_id, SessionStatus.ERROR.value)

    @staticmethod
    def _conversation_usage(conversation: Any) -> tuple[int, int, float]:
        stats = getattr(conversation, "conversation_stats", None)
        if stats is None:
            return 0, 0, 0.0
        try:
            metrics = stats.get_combined_metrics()
            token_usage = metrics.accumulated_token_usage
            return (
                int(getattr(token_usage, "prompt_tokens", 0) or 0),
                int(getattr(token_usage, "completion_tokens", 0) or 0),
                float(getattr(metrics, "accumulated_cost", 0.0) or 0.0),
            )
        except Exception:
            logger.warning("Could not read conversation usage", exc_info=True)
            return 0, 0, 0.0

    def _emit_usage_if_available(self, conversation: Any, runner: _SessionRunner) -> None:
        stats = getattr(conversation, "conversation_stats", None)
        if stats is None:
            return
        try:
            metrics = stats.get_combined_metrics()
        except Exception:
            logger.warning(
                "Could not read usage for session %s",
                runner.spec.session_id,
                exc_info=True,
            )
            return
        prompt, completion, cost = self._conversation_usage(conversation)
        previous = runner.usage_snapshot
        delta = (
            max(0, prompt - previous[0]),
            max(0, completion - previous[1]),
            max(0.0, cost - previous[2]),
        )
        runner.usage_snapshot = (prompt, completion, cost)
        payload = {
            "model": str(getattr(metrics, "model_name", "")),
            "prompt_tokens": prompt,
            "completion_tokens": completion,
            "cost_usd": cost,
            "delta_prompt_tokens": delta[0],
            "delta_completion_tokens": delta[1],
            "delta_cost_usd": delta[2],
        }
        self._enqueue_event(
            runner.spec.session_id,
            RuntimeEvent(kind="usage", source="platform", payload=payload),
        )

    @staticmethod
    def _execution_status(conversation: Any) -> str | None:
        state = getattr(conversation, "state", None)
        execution_status = getattr(state, "execution_status", None)
        value = getattr(execution_status, "value", execution_status)
        return str(value) if value is not None else None

    def _pending_actions(self, conversation: Any) -> list[PendingAction]:
        """Extract pending tool actions from the SDK conversation state.

        Lazy SDK import; tests can override this method when using a fake
        conversation without the ``agent`` extra installed.
        """
        from openhands.sdk.conversation.state import ConversationState

        state = conversation.state
        # RemoteConversation exposes the event cache instead of active_branch().
        events = state.active_branch() if hasattr(state, "active_branch") else state.events
        pending_events = ConversationState.get_unmatched_actions(events)
        pending: list[PendingAction] = []
        for event in pending_events:
            action_obj = getattr(event, "action", None)
            if action_obj is None:
                continue
            if hasattr(action_obj, "model_dump"):
                action_data = dict(action_obj.model_dump(mode="json"))
            elif isinstance(action_obj, dict):
                action_data = dict(action_obj)
            else:
                continue
            pending.append(
                PendingAction(
                    action_id=str(event.id),
                    tool_name=str(event.tool_name),
                    action=action_data,
                    summary=getattr(event, "summary", None),
                )
            )
        return pending

    def _load_policy_rules(self, session_id: str) -> Sequence[PolicyRule]:
        provider = self._policy_provider
        if provider is None:
            return []

        async def fetch_rules() -> Sequence[PolicyRule]:
            return await provider(session_id)

        future = asyncio.run_coroutine_threadsafe(fetch_rules(), self._loop)
        return list(future.result(timeout=10))

    def _ensure_conversation(self, runner: _SessionRunner) -> Any:
        with self._lock:
            if runner.conversation is not None:
                return runner.conversation

        spec = runner.spec
        if self._sandbox_image is None:
            Path(spec.workspace_dir).mkdir(parents=True, exist_ok=True)
            Path(spec.persistence_root).mkdir(parents=True, exist_ok=True)

        def on_sdk_event(event: Any) -> None:
            self._enqueue_event(spec.session_id, from_sdk_event(event))

        conversation = self._build_conversation(runner, spec, on_sdk_event)
        with self._lock:
            runner.conversation = conversation
        return conversation

    def _build_conversation(
        self,
        runner: _SessionRunner,
        spec: SessionRuntimeSpec,
        on_sdk_event: Callable[[Any], None],
    ) -> Any:
        if self._factory is not None:
            return self._factory(spec, on_sdk_event)
        return self._build_sdk_conversation(runner, spec, on_sdk_event)

    def _build_sdk_conversation(
        self,
        runner: _SessionRunner,
        spec: SessionRuntimeSpec,
        on_sdk_event: Callable[[Any], None],
    ) -> Any:
        import os

        os.environ.setdefault("OPENHANDS_SUPPRESS_BANNER", "1")
        from openhands.sdk import LLM, Agent, Conversation, Tool
        from openhands.sdk.security.confirmation_policy import AlwaysConfirm
        from openhands.tools.file_editor import FileEditorTool
        from openhands.tools.task_tracker import TaskTrackerTool
        from openhands.tools.terminal import TerminalTool

        llm_settings = self._llm_settings
        if not llm_settings.model or llm_settings.api_key is None:
            raise RuntimeNotConfiguredError(
                "LLM_MODEL and LLM_API_KEY must be configured for the SDK runtime."
            )
        from agentgov.observability.tracing import get_active_tracer

        llm_class: Any = LLM
        if get_active_tracer() is not None:
            from agentgov.observability.llm import build_traced_llm_class

            llm_class = build_traced_llm_class(LLM)
        llm = llm_class(
            model=llm_settings.model,
            api_key=llm_settings.api_key,
            base_url=llm_settings.base_url,
        )
        agent_kwargs: dict[str, Any] = {}
        if self._condensation_max_events is not None:
            from openhands.sdk import LLMSummarizingCondenser

            condenser_llm = llm.model_copy(update={"usage_id": "condenser"})
            agent_kwargs["condenser"] = LLMSummarizingCondenser(
                llm=condenser_llm,
                max_size=self._condensation_max_events,
            )
        agent = Agent(
            llm=llm,
            tools=[
                Tool(name=TerminalTool.name),
                Tool(name=FileEditorTool.name),
                Tool(name=TaskTrackerTool.name),
            ],
            **agent_kwargs,
        )
        conversation: Any
        if self._sandbox_image is not None:
            from openhands.workspace import DockerWorkspace

            workspace = DockerWorkspace(
                server_image=self._sandbox_image,
                detach_logs=False,
                platform=self._detect_platform(),
            )
            try:
                conversation = Conversation(
                    agent=agent,
                    workspace=workspace,
                    conversation_id=uuid.UUID(hex=spec.session_id),
                    callbacks=[on_sdk_event],
                    visualizer=None,
                    delete_on_close=False,
                    max_budget_per_run=spec.max_run_cost_usd,
                )
            except Exception:
                workspace.cleanup()
                raise
            runner.workspace = workspace
        else:
            conversation = Conversation(
                agent=agent,
                workspace=Path(spec.workspace_dir),
                persistence_dir=Path(spec.persistence_root),
                conversation_id=uuid.UUID(hex=spec.session_id),
                callbacks=[on_sdk_event],
                visualizer=None,
                delete_on_close=False,
                max_budget_per_run=spec.max_run_cost_usd,
            )
        if self._policy_provider is not None:
            conversation.set_confirmation_policy(AlwaysConfirm())
        return conversation

    @staticmethod
    def _detect_platform() -> str:
        machine = platform.machine().lower()
        if "arm" in machine or "aarch64" in machine:
            return "linux/arm64"
        return "linux/amd64"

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
        await asyncio.to_thread(self._cleanup_sandbox_runners, runners)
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

    @staticmethod
    def _cleanup_sandbox_runners(runners: list[_SessionRunner]) -> None:
        for runner in runners:
            if runner.workspace is None:
                continue
            conversation = runner.conversation
            if conversation is not None:
                with contextlib.suppress(Exception):
                    conversation.close()
            with contextlib.suppress(Exception):
                runner.workspace.cleanup()
