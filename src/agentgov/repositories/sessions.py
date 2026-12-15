import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import Session, SessionEvent, SessionStatus, new_id


async def create_session(
    db: AsyncSession,
    *,
    project_id: str,
    title: str | None = None,
    workspace_dir: str | None = None,
) -> Session:
    """Create a session in the caller's transaction (no commit)."""
    session_id = new_id()
    session = Session(
        id=session_id,
        project_id=project_id,
        title=title,
        status=SessionStatus.CREATED.value,
        workspace_dir=workspace_dir,
        sdk_conversation_id=str(uuid.UUID(hex=session_id)),
    )
    db.add(session)
    await db.flush()
    return session


async def get_session(
    db: AsyncSession,
    *,
    project_id: str,
    session_id: str,
) -> Session | None:
    result = await db.execute(
        select(Session).where(Session.id == session_id, Session.project_id == project_id)
    )
    return result.scalar_one_or_none()


async def list_sessions(
    db: AsyncSession,
    *,
    project_id: str,
    limit: int = 50,
    offset: int = 0,
) -> list[Session]:
    result = await db.scalars(
        select(Session)
        .where(Session.project_id == project_id)
        .order_by(Session.created_at.desc(), Session.id)
        .limit(limit)
        .offset(offset)
    )
    return list(result.all())


async def append_event(
    db: AsyncSession,
    *,
    session_id: str,
    kind: str,
    payload: dict[str, Any],
    source: str | None = None,
    sdk_event_id: str | None = None,
) -> SessionEvent:
    """Append an event with the next per-session sequence number.

    Callers must ensure events for one session are appended serially. A unique
    constraint on (session_id, sequence) protects against duplicate sequences.
    """
    next_sequence = await db.scalar(
        select(func.coalesce(func.max(SessionEvent.sequence), 0) + 1).where(
            SessionEvent.session_id == session_id
        )
    )
    event = SessionEvent(
        id=new_id(),
        session_id=session_id,
        sequence=int(next_sequence or 1),
        kind=kind,
        source=source,
        sdk_event_id=sdk_event_id,
        payload=payload,
    )
    db.add(event)
    await db.flush()
    return event


async def list_events(
    db: AsyncSession,
    *,
    session_id: str,
    after_sequence: int = 0,
    limit: int = 1000,
) -> list[SessionEvent]:
    result = await db.scalars(
        select(SessionEvent)
        .where(
            SessionEvent.session_id == session_id,
            SessionEvent.sequence > after_sequence,
        )
        .order_by(SessionEvent.sequence)
        .limit(limit)
    )
    return list(result.all())
