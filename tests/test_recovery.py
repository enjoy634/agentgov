from pathlib import Path
from typing import Any

from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from agentgov.config import Settings
from agentgov.main import create_app
from agentgov.models import Session
from agentgov.repositories.approvals import create_approval

ADMIN = {"Authorization": "Bearer test-admin-key"}


async def _create_project(client: AsyncClient, slug: str) -> dict[str, Any]:
    response = await client.post("/api/v1/projects", json={"name": slug.title(), "slug": slug})
    assert response.status_code == 201, response.text
    return response.json()


async def _create_session(client: AsyncClient, project_id: str, title: str) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={"title": title},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_startup_reconciliation_fails_closed_and_allows_fresh_turn(
    tmp_path: Path,
) -> None:
    settings = Settings(
        environment="test",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'recovery.db').as_posix()}",
        auto_create_tables=True,
        runtime_backend="fake",
        workspace_root=str(tmp_path / "workspaces"),
        state_root=str(tmp_path / "state"),
        reports_root=str(tmp_path / "reports"),
        admin_api_key="test-admin-key",
    )

    app1 = create_app(settings)
    async with (
        LifespanManager(app1),
        AsyncClient(
            transport=ASGITransport(app=app1),
            base_url="http://test",
            headers=ADMIN,
        ) as client,
    ):
        project = await _create_project(client, "recovery")
        running_session = await _create_session(client, project["id"], "Running")
        waiting_session = await _create_session(client, project["id"], "Waiting")

        # Simulate a previous process that died leaving one running session and one
        # waiting session with a pending approval.
        async with app1.state.session_factory() as db:
            running = await db.get(Session, running_session["id"])
            waiting = await db.get(Session, waiting_session["id"])
            assert running is not None and waiting is not None
            running.status = "running"
            waiting.status = "waiting_for_confirmation"
            approval = await create_approval(
                db,
                project_id=project["id"],
                session_id=waiting_session["id"],
                actions=[{"tool_name": "terminal", "action": {"command": "echo stale"}}],
                reason="Policy requires approval.",
            )
            await db.commit()
            approval_id = approval.id
            waiting_id = waiting_session["id"]

    state_dir = tmp_path / "state" / waiting_id
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "base_state.json").write_text("{}", encoding="utf-8")

    app2 = create_app(settings)
    async with (
        LifespanManager(app2),
        AsyncClient(
            transport=ASGITransport(app=app2),
            base_url="http://test",
            headers=ADMIN,
        ) as client,
    ):
        running_after = (
            await client.get(f"/api/v1/projects/{project['id']}/sessions/{running_session['id']}")
        ).json()
        waiting_after = (
            await client.get(f"/api/v1/projects/{project['id']}/sessions/{waiting_session['id']}")
        ).json()
        assert running_after["status"] == "error"
        assert waiting_after["status"] == "error"

        pending = (
            await client.get(f"/api/v1/projects/{project['id']}/approvals?status=pending")
        ).json()
        assert pending == []
        rejected = (
            await client.get(f"/api/v1/projects/{project['id']}/approvals?status=rejected")
        ).json()
        assert [approval["id"] for approval in rejected] == [approval_id]
        assert rejected[0]["decided_by"] == "system:restart"

        waiting_events = (
            await client.get(
                f"/api/v1/projects/{project['id']}/sessions/{waiting_session['id']}/events"
            )
        ).json()
        kinds = [event["kind"] for event in waiting_events]
        assert kinds[-1] == "session_status"
        assert waiting_events[-1]["payload"] == {"status": "error"}
        assert any(
            event["kind"] == "runtime_error" and event["payload"].get("type") == "GatewayRestart"
            for event in waiting_events
        )
        assert any(
            event["kind"] == "approval_decided"
            and event["payload"].get("status") == "rejected"
            and event["payload"].get("decided_by") == "system:restart"
            for event in waiting_events
        )

        # The old SDK state was quarantined, so a new turn starts from a clean state.
        assert not state_dir.exists()
        quarantined = list((tmp_path / "state" / "interrupted").glob(f"{waiting_id}-*"))
        assert len(quarantined) == 1

        follow_up = await client.post(
            f"/api/v1/projects/{project['id']}/sessions/{waiting_session['id']}/messages",
            json={"text": "fresh turn after restart"},
        )
        assert follow_up.status_code == 202, follow_up.text
        final = (
            await client.get(f"/api/v1/projects/{project['id']}/sessions/{waiting_session['id']}")
        ).json()
        assert final["status"] == "finished"
