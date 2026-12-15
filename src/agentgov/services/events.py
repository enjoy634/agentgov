from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from agentgov.models import Session
from agentgov.repositories.approvals import create_approval
from agentgov.repositories.sessions import append_event, list_events
from agentgov.runtime.events import RuntimeEvent
from agentgov.schemas import SessionEventRead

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
    ) -> None:
        self._session_factory = session_factory
        self._hub = hub

    async def record_event(self, session_id: str, event: RuntimeEvent) -> None:
        async with self._session_factory() as db:
            if event.kind == "usage":
                session = await db.get(Session, session_id)
                if session is not None:
                    prompt = event.payload.get("prompt_tokens")
                    completion = event.payload.get("completion_tokens")
                    cost = event.payload.get("cost_usd")
                    if isinstance(prompt, (int, float)):
                        session.prompt_tokens = max(session.prompt_tokens, int(prompt))
                    if isinstance(completion, (int, float)):
                        session.completion_tokens = max(session.completion_tokens, int(completion))
                    if isinstance(cost, (int, float)):
                        session.cost_usd = max(session.cost_usd, float(cost))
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
        self._hub.publish(session_id, public)

    async def record_status(self, session_id: str, status: str) -> None:
        public: SessionEventRead | None = None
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
            public = SessionEventRead.model_validate(row)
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
