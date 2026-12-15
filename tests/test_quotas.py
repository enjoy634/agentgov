from typing import Any

from fastapi import FastAPI
from httpx import AsyncClient

from agentgov.models import SessionStatus
from agentgov.runtime.events import RuntimeEvent


async def _create_project(client: AsyncClient, slug: str) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/projects",
        json={"name": slug.title(), "slug": slug},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def _create_session(client: AsyncClient, project_id: str, title: str = "s") -> Any:
    response = await client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={"title": title},
    )
    return response


async def test_session_count_quota(client: AsyncClient) -> None:
    project = await _create_project(client, "quota-sessions")
    project_id = project["id"]

    patched = await client.patch(
        f"/api/v1/projects/{project_id}/quota",
        json={"max_sessions": 1},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["max_sessions"] == 1

    first = await _create_session(client, project_id)
    assert first.status_code == 201
    second = await _create_session(client, project_id)
    assert second.status_code == 429
    assert "session quota" in second.json()["detail"].lower()

    fetched = await client.get(f"/api/v1/projects/{project_id}/quota")
    assert fetched.status_code == 200
    assert fetched.json()["max_sessions"] == 1

    cleared = await client.patch(
        f"/api/v1/projects/{project_id}/quota",
        json={"max_sessions": None},
    )
    assert cleared.status_code == 200
    assert cleared.json()["max_sessions"] is None
    third = await _create_session(client, project_id)
    assert third.status_code == 201


async def test_session_quota_role_checks(client: AsyncClient) -> None:
    project = await _create_project(client, "quota-roles")
    project_id = project["id"]
    viewer_response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": "viewer", "role": "viewer"},
    )
    viewer_headers = {
        "Authorization": f"Bearer {viewer_response.json()['api_key']}",
    }
    viewer_get = await client.get(
        f"/api/v1/projects/{project_id}/quota",
        headers=viewer_headers,
    )
    assert viewer_get.status_code == 200
    viewer_patch = await client.patch(
        f"/api/v1/projects/{project_id}/quota",
        json={"max_sessions": 1},
        headers=viewer_headers,
    )
    assert viewer_patch.status_code == 403


async def test_concurrency_quota(app: FastAPI, client: AsyncClient) -> None:
    project = await _create_project(client, "quota-concurrency")
    project_id = project["id"]
    await client.patch(
        f"/api/v1/projects/{project_id}/quota",
        json={"max_concurrent_sessions": 1},
    )
    first = await _create_session(client, project_id)
    second = await _create_session(client, project_id)
    first_id = first.json()["id"]
    second_id = second.json()["id"]

    # Simulate the first session being active while the second tries to start.
    await app.state.recorder.record_status(first_id, SessionStatus.RUNNING.value)
    blocked = await client.post(
        f"/api/v1/projects/{project_id}/sessions/{second_id}/messages",
        json={"text": "hello"},
    )
    assert blocked.status_code == 429
    assert "concurrency quota" in blocked.json()["detail"].lower()

    await app.state.recorder.record_status(first_id, SessionStatus.FINISHED.value)
    accepted = await client.post(
        f"/api/v1/projects/{project_id}/sessions/{second_id}/messages",
        json={"text": "hello"},
    )
    assert accepted.status_code == 202


async def test_token_and_cost_quota(app: FastAPI, client: AsyncClient) -> None:
    project = await _create_project(client, "quota-usage")
    project_id = project["id"]
    session = await _create_session(client, project_id)
    session_id = session.json()["id"]

    await client.patch(
        f"/api/v1/projects/{project_id}/quota",
        json={"max_tokens": 100, "max_cost_usd": 0.01},
    )
    await app.state.recorder.record_event(
        session_id,
        RuntimeEvent(
            kind="usage",
            source="platform",
            payload={
                "model": "fake",
                "prompt_tokens": 70,
                "completion_tokens": 40,
                "cost_usd": 0.005,
            },
        ),
    )
    fetched = await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")
    assert fetched.status_code == 200
    body = fetched.json()
    assert body["prompt_tokens"] == 70
    assert body["completion_tokens"] == 40
    assert body["cost_usd"] == 0.005

    token_blocked = await client.post(
        f"/api/v1/projects/{project_id}/sessions/{session_id}/messages",
        json={"text": "hello"},
    )
    assert token_blocked.status_code == 429
    assert "token quota" in token_blocked.json()["detail"].lower()

    await client.patch(
        f"/api/v1/projects/{project_id}/quota",
        json={"max_tokens": None},
    )
    accepted = await client.post(
        f"/api/v1/projects/{project_id}/sessions/{session_id}/messages",
        json={"text": "hello"},
    )
    assert accepted.status_code == 202

    await app.state.recorder.record_event(
        session_id,
        RuntimeEvent(
            kind="usage",
            source="platform",
            payload={
                "model": "fake",
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "cost_usd": 0.02,
            },
        ),
    )
    cost_blocked = await client.post(
        f"/api/v1/projects/{project_id}/sessions/{session_id}/messages",
        json={"text": "hello again"},
    )
    assert cost_blocked.status_code == 429
    assert "cost quota" in cost_blocked.json()["detail"].lower()
