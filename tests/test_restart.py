from pathlib import Path
from typing import Any

from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from agentgov.config import Settings
from agentgov.main import create_app


async def test_session_metadata_and_events_survive_restart(tmp_path: Path) -> None:
    settings = Settings(
        environment="test",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'restart.db').as_posix()}",
        auto_create_tables=True,
        runtime_backend="fake",
        workspace_root=str(tmp_path / "workspaces"),
        state_root=str(tmp_path / "state"),
        admin_api_key="test-admin-key",
    )

    first_app = create_app(settings)
    async with (
        LifespanManager(first_app),
        AsyncClient(
            transport=ASGITransport(app=first_app),
            base_url="http://test",
            headers={"Authorization": "Bearer test-admin-key"},
        ) as first_client,
    ):
        project_response = await first_client.post(
            "/api/v1/projects",
            json={"name": "Restart", "slug": "restart"},
        )
        assert project_response.status_code == 201
        project_id: str = project_response.json()["id"]
        session_response = await first_client.post(
            f"/api/v1/projects/{project_id}/sessions",
            json={"title": "Persisted session"},
        )
        assert session_response.status_code == 201
        session: dict[str, Any] = session_response.json()
        session_id: str = session["id"]
        message_response = await first_client.post(
            f"/api/v1/projects/{project_id}/sessions/{session_id}/messages",
            json={"text": "persist me"},
        )
        assert message_response.status_code == 202

    # A brand-new application instance sharing only the database and directories.
    second_app = create_app(settings)
    async with (
        LifespanManager(second_app),
        AsyncClient(
            transport=ASGITransport(app=second_app),
            base_url="http://test",
            headers={"Authorization": "Bearer test-admin-key"},
        ) as second_client,
    ):
        fetched = await second_client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")
        assert fetched.status_code == 200
        assert fetched.json()["title"] == "Persisted session"
        assert fetched.json()["status"] == "finished"
        assert fetched.json()["workspace_dir"] == session["workspace_dir"]

        events = (
            await second_client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}/events")
        ).json()
        assert [event["sequence"] for event in events] == [1, 2, 3, 4]
        assert events[1]["payload"] == {"text": "persist me"}

        follow_up = await second_client.post(
            f"/api/v1/projects/{project_id}/sessions/{session_id}/messages",
            json={"text": "after restart"},
        )
        assert follow_up.status_code == 202
        events_after = (
            await second_client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}/events")
        ).json()
        assert [event["sequence"] for event in events_after] == list(range(1, 9))
        assert events_after[-1]["payload"] == {"status": "finished"}
