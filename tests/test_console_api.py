from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI
from httpx import AsyncClient

from agentgov.evaluation.report import RunMetadata, RunReport
from agentgov.evaluation.runner import TaskResult


def _report_text() -> str:
    metadata = RunMetadata(
        dataset_name="console-sample",
        dataset_version="1.0.0",
        dataset_sha256="0" * 64,
        run_id="run-1",
        started_at=datetime(2026, 12, 16, 4, 0, tzinfo=UTC),
        finished_at=datetime(2026, 12, 16, 4, 1, tzinfo=UTC),
        duration_seconds=60.0,
        backend="sdk",
        model="deepseek/deepseek-flash",
        git_commit="abc123",
        git_dirty=False,
        max_concurrency=1,
    )
    report = RunReport.build(
        metadata,
        [
            TaskResult(
                task_id="one",
                status="passed",
                passed=True,
                detail="ok",
                duration_seconds=1.0,
                prompt_tokens=10,
                completion_tokens=2,
                cost_usd=0.001,
            )
        ],
    )
    return report.model_dump_json(indent=2)


async def test_auth_me_describes_admin_and_project_keys(
    client: AsyncClient,
    anonymous_client: AsyncClient,
) -> None:
    admin_me = await client.get("/api/v1/auth/me")
    assert admin_me.status_code == 200
    assert admin_me.json() == {
        "is_admin": True,
        "project_id": None,
        "role": "owner",
        "api_key_id": None,
    }

    project = await client.post(
        "/api/v1/projects", json={"name": "Console", "slug": "console-auth"}
    )
    project_id: str = project.json()["id"]
    key_response = await client.post(
        f"/api/v1/projects/{project_id}/api-keys",
        json={"name": "console-member", "role": "member"},
    )
    key = key_response.json()["api_key"]
    headers = {"Authorization": f"Bearer {key}"}
    member_me = await anonymous_client.get("/api/v1/auth/me", headers=headers)
    assert member_me.status_code == 200
    body = member_me.json()
    assert body["is_admin"] is False
    assert body["project_id"] == project_id
    assert body["role"] == "member"
    assert body["api_key_id"]

    assert (await anonymous_client.get("/api/v1/auth/me")).status_code == 401
    assert (
        await anonymous_client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid"})
    ).status_code == 401


async def test_eval_report_listing_get_and_permissions(
    app: FastAPI,
    client: AsyncClient,
    anonymous_client: AsyncClient,
) -> None:
    reports_dir = Path(app.state.settings.reports_root)
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "sample.json").write_text(_report_text(), encoding="utf-8")
    (reports_dir / "invalid.json").write_text("{not json", encoding="utf-8")

    listing = await client.get("/api/v1/eval-reports")
    assert listing.status_code == 200
    items = listing.json()
    assert len(items) == 1
    assert items[0]["filename"] == "sample.json"
    assert items[0]["dataset_name"] == "console-sample"
    assert items[0]["passed"] == 1
    assert items[0]["total_tasks"] == 1

    detail = await client.get("/api/v1/eval-reports/sample.json")
    assert detail.status_code == 200
    assert detail.json()["metadata"]["run_id"] == "run-1"
    assert detail.json()["summary"]["passed"] == 1

    assert (await client.get("/api/v1/eval-reports/missing.json")).status_code == 404
    assert (await client.get("/api/v1/eval-reports/..%2Fsecret.json")).status_code == 404

    project = await client.post(
        "/api/v1/projects", json={"name": "Reports", "slug": "console-reports"}
    )
    project_id: str = project.json()["id"]
    key = (
        await client.post(
            f"/api/v1/projects/{project_id}/api-keys",
            json={"name": "reports-key", "role": "owner"},
        )
    ).json()["api_key"]
    headers = {"Authorization": f"Bearer {key}"}
    assert (await anonymous_client.get("/api/v1/eval-reports", headers=headers)).status_code == 403
    assert (
        await anonymous_client.get("/api/v1/eval-reports/sample.json", headers=headers)
    ).status_code == 403
    assert (await anonymous_client.get("/api/v1/eval-reports")).status_code == 401


async def test_console_page_is_served(client: AsyncClient) -> None:
    console = await client.get("/console/")
    assert console.status_code == 200
    assert "text/html" in console.headers["content-type"]
    assert "AgentGov Console" in console.text
    assert "app.js" in console.text

    root = await client.get("/", follow_redirects=False)
    assert root.status_code in {302, 307}
    assert root.headers["location"] == "/console/"
