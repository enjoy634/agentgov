from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from agentgov.api.auth import ProjectMember, ProjectViewer
from agentgov.api.deps import get_db
from agentgov.models import Project, SessionStatus
from agentgov.repositories import sessions as repo
from agentgov.runtime.base import (
    RuntimeNotConfiguredError,
    SessionBusyError,
    SessionRuntimeSpec,
    UnknownSessionError,
)
from agentgov.schemas import (
    MessageCreate,
    SessionActionResponse,
    SessionCreate,
    SessionEventRead,
    SessionRead,
)
from agentgov.services.events import stream_session_events

router = APIRouter(prefix="/projects/{project_id}/sessions", tags=["sessions"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


def _session_spec(
    session_id: str, workspace_dir: str | None, settings: object
) -> SessionRuntimeSpec:
    workspace_root = Path(getattr(settings, "workspace_root", "./data/workspaces"))
    state_root = str(getattr(settings, "state_root", "./data/sessions"))
    workspace = workspace_dir or str((workspace_root / session_id).resolve())
    return SessionRuntimeSpec(
        session_id=session_id,
        workspace_dir=workspace,
        persistence_root=state_root,
    )


@router.post(
    "",
    response_model=SessionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a session in a project",
)
async def create_session(
    project_id: str,
    payload: SessionCreate,
    request: Request,
    db: DbSession,
    _access: ProjectMember,
) -> SessionRead:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    session = await repo.create_session(db, project_id=project_id, title=payload.title)
    workspace_root = Path(request.app.state.settings.workspace_root)
    workspace_dir = (workspace_root / session.id).resolve()
    workspace_dir.mkdir(parents=True, exist_ok=True)
    session.workspace_dir = str(workspace_dir)
    await db.commit()
    await db.refresh(session)
    return SessionRead.model_validate(session)


@router.get("", response_model=list[SessionRead], summary="List sessions in a project")
async def list_sessions(
    project_id: str,
    db: DbSession,
    _access: ProjectViewer,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[SessionRead]:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    rows = await repo.list_sessions(db, project_id=project_id, limit=limit, offset=offset)
    return [SessionRead.model_validate(row) for row in rows]


@router.get("/{session_id}", response_model=SessionRead, summary="Get a session")
async def get_session(
    project_id: str,
    session_id: str,
    db: DbSession,
    _access: ProjectViewer,
) -> SessionRead:
    session = await repo.get_session(db, project_id=project_id, session_id=session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    return SessionRead.model_validate(session)


@router.post(
    "/{session_id}/messages",
    response_model=SessionActionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Send a message to a session",
)
async def send_message(
    project_id: str,
    session_id: str,
    payload: MessageCreate,
    request: Request,
    _access: ProjectMember,
) -> SessionActionResponse:
    settings = request.app.state.settings
    async with request.app.state.session_factory() as db:
        session = await repo.get_session(db, project_id=project_id, session_id=session_id)
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
        spec = _session_spec(session.id, session.workspace_dir, settings)

    try:
        await request.app.state.runtime.send_message(spec, payload.text)
    except SessionBusyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except RuntimeNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return SessionActionResponse(session_id=session_id)


@router.post(
    "/{session_id}/stop",
    response_model=SessionActionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Stop a session's active run",
)
async def stop_session(
    project_id: str,
    session_id: str,
    request: Request,
    _access: ProjectMember,
) -> SessionActionResponse:
    async with request.app.state.session_factory() as db:
        session = await repo.get_session(db, project_id=project_id, session_id=session_id)
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    try:
        await request.app.state.runtime.stop(session_id)
    except UnknownSessionError:
        await request.app.state.recorder.record_status(session_id, SessionStatus.STOPPED.value)
    return SessionActionResponse(session_id=session_id)


@router.get(
    "/{session_id}/events",
    response_model=list[SessionEventRead],
    summary="List stored session events after a sequence number",
)
async def list_session_events(
    project_id: str,
    session_id: str,
    db: DbSession,
    _access: ProjectViewer,
    after: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=1000)] = 500,
) -> list[SessionEventRead]:
    session = await repo.get_session(db, project_id=project_id, session_id=session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    rows = await repo.list_events(
        db,
        session_id=session_id,
        after_sequence=after,
        limit=limit,
    )
    return [SessionEventRead.model_validate(row) for row in rows]


@router.get(
    "/{session_id}/stream",
    summary="Stream session events over SSE",
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def stream_session(
    project_id: str,
    session_id: str,
    request: Request,
    _access: ProjectViewer,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> EventSourceResponse:
    async with request.app.state.session_factory() as db:
        session = await repo.get_session(db, project_id=project_id, session_id=session_id)
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    if last_event_id is None or last_event_id == "":
        last_sequence = 0
    else:
        try:
            last_sequence = int(last_event_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Last-Event-ID must be a non-negative integer.",
            ) from exc
        if last_sequence < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Last-Event-ID must be a non-negative integer.",
            )

    session_factory = request.app.state.session_factory
    hub = request.app.state.hub

    async def event_generator() -> AsyncIterator[dict[str, str]]:
        async for event in stream_session_events(
            session_factory,
            hub,
            session_id,
            after_sequence=last_sequence,
        ):
            yield {"id": str(event.sequence), "data": event.model_dump_json()}

    return EventSourceResponse(event_generator(), ping=15)
