import asyncio
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from httpx import AsyncClient

from agentgov.runtime.base import SessionRuntimeSpec
from agentgov.services.events import stream_session_events


async def _create_project(client: AsyncClient, slug: str = "demo") -> dict[str, Any]:
    response = await client.post(
        "/api/v1/projects",
        json={"name": slug.title(), "slug": slug},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def _create_session(
    client: AsyncClient,
    project_id: str,
    title: str | None = "Test session",
) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={"title": title},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_create_list_and_get_session(client: AsyncClient) -> None:
    project = await _create_project(client)
    other_project = await _create_project(client, "other")
    session = await _create_session(client, project["id"])

    assert session["project_id"] == project["id"]
    assert session["status"] == "created"
    assert session["title"] == "Test session"
    assert session["sdk_conversation_id"]
    assert session["workspace_dir"]
    assert Path(session["workspace_dir"]).is_dir()

    listed = await client.get(f"/api/v1/projects/{project['id']}/sessions")
    assert listed.status_code == 200
    assert [row["id"] for row in listed.json()] == [session["id"]]

    fetched = await client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == session["id"]

    wrong_project = await client.get(
        f"/api/v1/projects/{other_project['id']}/sessions/{session['id']}"
    )
    assert wrong_project.status_code == 404

    missing_project = await client.post(
        "/api/v1/projects/does-not-exist/sessions",
        json={"title": "x"},
    )
    assert missing_project.status_code == 404


async def test_session_title_validation(client: AsyncClient) -> None:
    project = await _create_project(client)
    too_long = await client.post(
        f"/api/v1/projects/{project['id']}/sessions",
        json={"title": "x" * 201},
    )
    assert too_long.status_code == 422


async def test_send_message_records_events_and_history(client: AsyncClient) -> None:
    project = await _create_project(client)
    session = await _create_session(client, project["id"])

    accepted = await client.post(
        f"/api/v1/projects/{project['id']}/sessions/{session['id']}/messages",
        json={"text": "  hello world  "},
    )
    assert accepted.status_code == 202, accepted.text
    assert accepted.json() == {"session_id": session["id"], "accepted": True}

    fetched = await client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "finished"

    events_response = await client.get(
        f"/api/v1/projects/{project['id']}/sessions/{session['id']}/events"
    )
    assert events_response.status_code == 200
    events = events_response.json()
    assert [event["sequence"] for event in events] == [1, 2, 3, 4]
    assert [event["kind"] for event in events] == [
        "session_status",
        "message",
        "message",
        "session_status",
    ]
    assert events[0]["payload"] == {"status": "running"}
    assert events[1]["source"] == "user"
    assert events[1]["payload"] == {"text": "hello world"}
    assert events[2]["source"] == "agent"
    assert events[2]["payload"] == {"text": "Fake response to: hello world"}
    assert events[3]["payload"] == {"status": "finished"}

    after_two = await client.get(
        f"/api/v1/projects/{project['id']}/sessions/{session['id']}/events?after=2"
    )
    assert after_two.status_code == 200
    assert [event["sequence"] for event in after_two.json()] == [3, 4]


async def test_message_validation_and_missing_session(client: AsyncClient) -> None:
    project = await _create_project(client)
    session = await _create_session(client, project["id"])

    blank = await client.post(
        f"/api/v1/projects/{project['id']}/sessions/{session['id']}/messages",
        json={"text": "   "},
    )
    assert blank.status_code == 422

    missing = await client.post(
        f"/api/v1/projects/{project['id']}/sessions/does-not-exist/messages",
        json={"text": "hello"},
    )
    assert missing.status_code == 404


async def test_stop_session_records_stopped_status(client: AsyncClient) -> None:
    project = await _create_project(client)
    session = await _create_session(client, project["id"])

    stopped = await client.post(f"/api/v1/projects/{project['id']}/sessions/{session['id']}/stop")
    assert stopped.status_code == 202, stopped.text

    fetched = await client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "stopped"

    events = (
        await client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}/events")
    ).json()
    assert events[-1]["kind"] == "session_status"
    assert events[-1]["payload"] == {"status": "stopped"}


async def test_stream_replays_history_then_follows_live_events(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    project = await _create_project(client)
    session = await _create_session(client, project["id"])
    session_id = session["id"]

    accepted = await client.post(
        f"/api/v1/projects/{project['id']}/sessions/{session_id}/messages",
        json={"text": "first"},
    )
    assert accepted.status_code == 202

    settings = app.state.settings
    session_factory = app.state.session_factory
    hub = app.state.hub
    stream = stream_session_events(session_factory, hub, session_id)

    replayed = [await asyncio.wait_for(anext(stream), timeout=2) for _ in range(4)]
    assert [event.sequence for event in replayed] == [1, 2, 3, 4]

    spec = SessionRuntimeSpec(
        session_id=session_id,
        workspace_dir=session["workspace_dir"],
        persistence_root=settings.state_root,
    )
    await app.state.runtime.send_message(spec, "live")
    live = await asyncio.wait_for(anext(stream), timeout=2)
    assert live.sequence == 5
    assert live.kind == "session_status"
    assert live.payload == {"status": "running"}
    await stream.aclose()


async def test_stream_replays_from_a_given_sequence(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    project = await _create_project(client)
    session = await _create_session(client, project["id"])
    session_id = session["id"]
    accepted = await client.post(
        f"/api/v1/projects/{project['id']}/sessions/{session_id}/messages",
        json={"text": "first"},
    )
    assert accepted.status_code == 202

    stream = stream_session_events(
        app.state.session_factory,
        app.state.hub,
        session_id,
        after_sequence=2,
    )
    replayed = [await asyncio.wait_for(anext(stream), timeout=2) for _ in range(2)]
    assert [event.sequence for event in replayed] == [3, 4]
    await stream.aclose()
