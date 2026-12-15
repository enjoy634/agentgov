from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from agentgov.db import Base
from agentgov.models import Project, SessionStatus
from agentgov.repositories.sessions import (
    append_event,
    create_session,
    get_session,
    list_events,
    list_sessions,
)


@pytest.fixture
async def db(tmp_path: Path) -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path.as_posix()}/models.db")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()


async def _project(db: AsyncSession, slug: str) -> Project:
    project = Project(name=slug.title(), slug=slug)
    db.add(project)
    await db.flush()
    return project


async def test_sessions_are_scoped_to_their_project(db: AsyncSession) -> None:
    alpha = await _project(db, "alpha")
    beta = await _project(db, "beta")

    alpha_session = await create_session(db, project_id=alpha.id, title="Alpha run")
    beta_session = await create_session(db, project_id=beta.id, title="Beta run")
    await db.commit()

    found = await get_session(db, project_id=alpha.id, session_id=alpha_session.id)
    assert found is not None
    assert found.id == alpha_session.id
    assert found.status == SessionStatus.CREATED.value

    assert await get_session(db, project_id=beta.id, session_id=alpha_session.id) is None

    alpha_sessions = await list_sessions(db, project_id=alpha.id)
    assert [session.id for session in alpha_sessions] == [alpha_session.id]
    assert alpha_session.id not in {
        session.id for session in await list_sessions(db, project_id=beta.id)
    }
    assert beta_session.id != alpha_session.id


async def test_events_get_ordered_sequence_numbers(db: AsyncSession) -> None:
    project = await _project(db, "events")
    session = await create_session(db, project_id=project.id)
    await db.flush()

    first = await append_event(
        db,
        session_id=session.id,
        kind="message",
        source="user",
        payload={"text": "hello"},
        sdk_event_id="sdk-event-1",
    )
    second = await append_event(
        db,
        session_id=session.id,
        kind="action",
        source="agent",
        payload={"tool": "terminal"},
    )
    await db.commit()

    assert (first.sequence, second.sequence) == (1, 2)

    events = await list_events(db, session_id=session.id)
    assert [event.sequence for event in events] == [1, 2]
    assert [event.kind for event in events] == ["message", "action"]
    assert events[0].payload == {"text": "hello"}

    newer = await list_events(db, session_id=session.id, after_sequence=1)
    assert [event.id for event in newer] == [second.id]
