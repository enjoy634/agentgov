from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from agentgov.models import Session
from agentgov.observability.metrics import (
    record_runtime_event,
    record_session_status,
    record_usage_delta,
)
from agentgov.observability.tracing import SessionTracer
from agentgov.repositories.approvals import create_approval
from agentgov.repositories.sessions import append_event, list_events
from agentgov.runtime.events import RuntimeEvent
from agentgov.schemas import SessionEventRead
from agentgov.security.redaction import SecretRedactor

logger = logging.getLogger(__name__)


class SessionEventHub:
    """In-process fan-out of committed session events to SSE subscribers.

    Each app instance owns one hub. A multi-worker deployment would need a shared
    bus (e.g. Redis/pub-sub) because subscribers only see events published in the
    same process.
    """

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[SessionEventRead]]] = {}

    @asynccontextmanager
    async def subscribe(self, session_id: str) -> AsyncIterator[asyncio.Queue[SessionEventRead]]:
        queue: asyncio.Queue[SessionEventRead] = asyncio.Queue()
        self._subscribers.setdefault(session_id, set()).add(queue)
        try:
            yield queue
        finally:
            subscribers = self._subscribers.get(session_id)
            if subscribers is not None:
                subscribers.discard(queue)
                if not subscribers:
                    self._subscribers.pop(session_id, None)

    def publish(self, session_id: str, event: SessionEventRead) -> None:
        for queue in self._subscribers.get(session_id, ()):
            queue.put_nowait(event)


class SessionEventRecorder:
    """Persist runtime events and status changes, then notify SSE subscribers.

    Runtime adapters call these awaitables sequentially on the application event
    loop, preserving per-session ordering.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        hub: SessionEventHub,
        tracing: SessionTracer | None = None,
        redactor: SecretRedactor | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._hub = hub
        self._tracing = tracing
        self._redactor = redactor or SecretRedactor()

    async def record_event(self, session_id: str, event: RuntimeEvent) -> None:
        event = self._redactor.redact_event(event)
        usage_delta: tuple[int, int, float] | None = None
        async with self._session_factory() as db:
            if event.kind == "usage":
                session = await db.get(Session, session_id)
                if session is not None:
                    # Runtime usage events carry the cumulative usage for one
                    # conversation plus explicit deltas. Accumulate deltas so a new
                    # conversation after a restart cannot be swallowed by an old
                    # high-water mark. Older/manual events without delta fields are
                    # treated as additive payloads.
                    prompt_delta = event.payload.get(
                        "delta_prompt_tokens", event.payload.get("prompt_tokens")
                    )
                    completion_delta = event.payload.get(
                        "delta_completion_tokens", event.payload.get("completion_tokens")
                    )
                    cost_delta = event.payload.get("delta_cost_usd", event.payload.get("cost_usd"))
                    added_prompt = (
                        max(0, int(prompt_delta)) if isinstance(prompt_delta, (int, float)) else 0
                    )
                    added_completion = (
                        max(0, int(completion_delta))
                        if isinstance(completion_delta, (int, float))
                        else 0
                    )
                    added_cost = (
                        max(0.0, float(cost_delta)) if isinstance(cost_delta, (int, float)) else 0.0
                    )
                    session.prompt_tokens += added_prompt
                    session.completion_tokens += added_completion
                    session.cost_usd += added_cost
                    usage_delta = (added_prompt, added_completion, added_cost)
            if event.kind == "approval_required":
                session = await db.get(Session, session_id)
                if session is not None:
                    raw_actions = event.payload.get("actions")
                    actions = (
                        [item for item in raw_actions if isinstance(item, dict)]
                        if isinstance(raw_actions, list)
                        else []
                    )
                    reason_value = event.payload.get("reason")
                    approval = await create_approval(
                        db,
                        project_id=session.project_id,
                        session_id=session_id,
                        actions=actions,
                        reason=str(reason_value) if reason_value is not None else None,
                    )
                    event = event.model_copy(
                        update={"payload": {**event.payload, "approval_id": approval.id}}
                    )
                else:
                    logger.warning(
                        "approval_required for unknown session %s was not recorded as an approval",
                        session_id,
                    )
            row = await append_event(
                db,
                session_id=session_id,
                kind=event.kind,
                source=event.source,
                payload=event.payload,
                sdk_event_id=event.sdk_event_id,
            )
            await db.commit()
            public = SessionEventRead.model_validate(row)
        record_runtime_event(event)
        if usage_delta is not None:
            record_usage_delta(*usage_delta)
        if self._tracing is not None:
            self._tracing.on_event(session_id, event)
        self._hub.publish(session_id, public)

    async def record_status(self, session_id: str, status: str) -> None:
        public: SessionEventRead | None = None
        project_id: str | None = None
        prompt_tokens = 0
        completion_tokens = 0
        cost_usd = 0.0
        async with self._session_factory() as db:
            session = await db.get(Session, session_id)
            if session is None:
                logger.warning("cannot record status for unknown session %s", session_id)
                return
            if session.status == status:
                return
            session.status = status
            row = await append_event(
                db,
                session_id=session_id,
                kind="session_status",
                source="platform",
                payload={"status": status},
            )
            await db.commit()
            project_id = session.project_id
            prompt_tokens = session.prompt_tokens
            completion_tokens = session.completion_tokens
            cost_usd = session.cost_usd
            public = SessionEventRead.model_validate(row)
        record_session_status(status)
        if self._tracing is not None and project_id is not None:
            self._tracing.on_status(
                session_id,
                status,
                project_id=project_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost_usd,
            )
        self._hub.publish(session_id, public)


async def stream_session_events(
    session_factory: async_sessionmaker[AsyncSession],
    hub: SessionEventHub,
    session_id: str,
    after_sequence: int = 0,
) -> AsyncIterator[SessionEventRead]:
    """Replay stored events after ``after_sequence``, then follow live events."""
    last_sent = after_sequence
    async with hub.subscribe(session_id) as queue:
        async with session_factory() as db:
            while True:
                rows = await list_events(
                    db,
                    session_id=session_id,
                    after_sequence=last_sent,
                    limit=500,
                )
                if not rows:
                    break
                for row in rows:
                    event = SessionEventRead.model_validate(row)
                    last_sent = event.sequence
                    yield event
                if len(rows) < 500:
                    break
        while True:
            event = await queue.get()
            if event.sequence <= last_sent:
                continue
            last_sent = event.sequence
            yield event
