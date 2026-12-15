from typing import Any

from fastapi import FastAPI
from httpx import AsyncClient

from agentgov.models import SessionStatus
from agentgov.runtime.events import RuntimeEvent


async def _project_and_session(
    client: AsyncClient,
    slug: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    project_response = await client.post(
        "/api/v1/projects",
        json={"name": slug.title(), "slug": slug},
    )
    assert project_response.status_code == 201, project_response.text
    project: dict[str, Any] = project_response.json()
    session_response = await client.post(
        f"/api/v1/projects/{project['id']}/sessions",
        json={"title": "Needs approval"},
    )
    assert session_response.status_code == 201, session_response.text
    return project, session_response.json()


async def _queue_approval(app: FastAPI, session_id: str) -> None:
    await app.state.recorder.record_event(
        session_id,
        RuntimeEvent(
            kind="approval_required",
            source="platform",
            payload={
                "actions": [
                    {
                        "action_id": "act-1",
                        "tool_name": "terminal",
                        "effect": "require_approval",
                        "action": {"command": "curl https://example.com"},
                        "summary": "Fetch a page",
                        "rule_name": "approve-curl",
                    }
                ],
                "reason": "Policy requires approval for one or more actions.",
            },
        ),
    )
    await app.state.recorder.record_status(session_id, SessionStatus.WAITING_FOR_CONFIRMATION.value)


async def _create_key(client: AsyncClient, project_id: str, role: str) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": f"test-{role}", "role": role},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_approval_is_created_listed_and_approved(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    project, session = await _project_and_session(client, "approval-ok")
    project_id = project["id"]
    session_id = session["id"]
    await _queue_approval(app, session_id)

    listed = await client.get(f"/api/v1/projects/{project_id}/approvals?status=pending")
    assert listed.status_code == 200
    approvals = listed.json()
    assert len(approvals) == 1
    approval = approvals[0]
    assert approval["session_id"] == session_id
    assert approval["status"] == "pending"
    assert approval["actions"][0]["action_id"] == "act-1"

    events = (
        await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}/events")
    ).json()
    approval_event = next(event for event in events if event["kind"] == "approval_required")
    assert approval_event["payload"]["approval_id"] == approval["id"]
    assert any(
        event["kind"] == "session_status"
        and event["payload"] == {"status": "waiting_for_confirmation"}
        for event in events
    )

    viewer = await _create_key(client, project_id, "viewer")
    member = await _create_key(client, project_id, "member")
    viewer_headers = {"Authorization": f"Bearer {viewer['api_key']}"}
    member_headers = {"Authorization": f"Bearer {member['api_key']}"}

    viewer_list = await client.get(
        f"/api/v1/projects/{project_id}/approvals",
        headers=viewer_headers,
    )
    assert viewer_list.status_code == 200
    viewer_approve = await client.post(
        f"/api/v1/projects/{project_id}/approvals/{approval['id']}/approve",
        headers=viewer_headers,
    )
    assert viewer_approve.status_code == 403

    approved = await client.post(
        f"/api/v1/projects/{project_id}/approvals/{approval['id']}/approve",
        headers=member_headers,
    )
    assert approved.status_code == 200, approved.text
    body = approved.json()
    assert body["status"] == "approved"
    assert body["decided_at"] is not None
    assert body["decided_by"] == member["id"]

    again = await client.post(
        f"/api/v1/projects/{project_id}/approvals/{approval['id']}/approve",
        headers=member_headers,
    )
    assert again.status_code == 409

    session_after = await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")
    assert session_after.status_code == 200
    assert session_after.json()["status"] == "finished"

    events_after = (
        await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}/events")
    ).json()
    decided = next(event for event in events_after if event["kind"] == "approval_decided")
    assert decided["payload"]["approval_id"] == approval["id"]
    assert decided["payload"]["status"] == "approved"

    audit_logs = (await client.get(f"/api/v1/projects/{project_id}/audit-logs")).json()
    assert any(
        entry["action"] == "approval.approved" and entry["resource_id"] == approval["id"]
        for entry in audit_logs
    )


async def test_reject_approval_records_decision_and_resumes(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    project, session = await _project_and_session(client, "approval-no")
    project_id = project["id"]
    session_id = session["id"]
    await _queue_approval(app, session_id)

    approvals = (await client.get(f"/api/v1/projects/{project_id}/approvals?status=pending")).json()
    approval_id = approvals[0]["id"]
    member = await _create_key(client, project_id, "member")
    headers = {"Authorization": f"Bearer {member['api_key']}"}

    rejected = await client.post(
        f"/api/v1/projects/{project_id}/approvals/{approval_id}/reject",
        headers=headers,
        json={"reason": "too risky"},
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "rejected"

    session_after = await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")
    assert session_after.json()["status"] == "finished"

    events = (
        await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}/events")
    ).json()
    decided = next(event for event in events if event["kind"] == "approval_decided")
    assert decided["payload"]["status"] == "rejected"
    assert decided["payload"]["reason"] == "too risky"
    assert any(
        event["kind"] == "message" and event["payload"].get("text") == "Action rejected: too risky"
        for event in events
    )

    cross_project = await client.get(
        f"/api/v1/projects/{project_id}/approvals",
        headers={"Authorization": "Bearer " + member["api_key"]},
    )
    assert cross_project.status_code == 200
