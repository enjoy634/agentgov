import base64
import json
import logging
from pathlib import Path
from typing import Any

from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from agentgov.config import Settings
from agentgov.main import create_app
from agentgov.observability.logging import JsonFormatter
from agentgov.observability.tracing import resolve_otlp_exporter_config
from agentgov.runtime.events import RuntimeEvent


async def _create_project(client: AsyncClient, slug: str) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/projects",
        json={"name": slug.title(), "slug": slug},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def _create_session(client: AsyncClient, project_id: str) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={"title": "Observability session"},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_metrics_endpoint_exposes_governance_counters(client: AsyncClient) -> None:
    project = await _create_project(client, "metrics-demo")
    session = await _create_session(client, project["id"])
    accepted = await client.post(
        f"/api/v1/projects/{project['id']}/sessions/{session['id']}/messages",
        json={"text": "hello metrics"},
    )
    assert accepted.status_code == 202
    fetched = await client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}")
    assert fetched.json()["status"] == "finished"

    metrics = await client.get("/metrics")
    assert metrics.status_code == 200
    assert metrics.headers["content-type"].startswith("text/plain")
    text = metrics.text
    assert "agentgov_http_requests_total" in text
    assert 'agentgov_session_status_changes_total{status="finished"}' in text
    assert 'agentgov_session_events_total{kind="message"}' in text


async def test_metrics_token_and_method_label_normalization(tmp_path: Path) -> None:
    settings = Settings(
        environment="test",
        database_url=f"sqlite+aiosqlite:///{tmp_path.as_posix()}/metrics.db",
        auto_create_tables=True,
        runtime_backend="fake",
        workspace_root=str(tmp_path / "workspaces"),
        state_root=str(tmp_path / "state"),
        reports_root=str(tmp_path / "reports"),
        admin_api_key="test-admin-key",
        metrics_token="metrics-test-token",
    )
    app: FastAPI = create_app(settings)
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as anonymous:
            assert (await anonymous.get("/metrics")).status_code == 401
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
            headers={"Authorization": "Bearer test-admin-key"},
        ) as client:
            unknown_method = await client.request("FOOBAR", "/api/v1/projects")
            assert unknown_method.status_code == 405
            metrics = await client.get(
                "/metrics", headers={"Authorization": "Bearer metrics-test-token"}
            )
            assert metrics.status_code == 200
            assert 'method="OTHER"' in metrics.text
            assert 'method="FOOBAR"' not in metrics.text


async def test_tracing_writes_session_tool_and_approval_spans(tmp_path: Path) -> None:
    trace_file = tmp_path / "traces.jsonl"
    settings = Settings(
        environment="test",
        database_url=f"sqlite+aiosqlite:///{tmp_path.as_posix()}/trace.db",
        auto_create_tables=True,
        runtime_backend="fake",
        workspace_root=str(tmp_path / "workspaces"),
        state_root=str(tmp_path / "state"),
        reports_root=str(tmp_path / "reports"),
        admin_api_key="test-admin-key",
        tracing_enabled=True,
        trace_file=str(trace_file),
    )
    app: FastAPI = create_app(settings)
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
            headers={"Authorization": "Bearer test-admin-key"},
        ) as client:
            project = await _create_project(client, "trace-demo")
            session = await _create_session(client, project["id"])
            accepted = await client.post(
                f"/api/v1/projects/{project['id']}/sessions/{session['id']}/messages",
                json={"text": "hello traces"},
            )
            assert accepted.status_code == 202
            await client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}")

            await app.state.recorder.record_event(
                session["id"],
                RuntimeEvent(
                    kind="ActionEvent",
                    source="agent",
                    payload={"id": "action-1", "tool_name": "terminal"},
                ),
            )
            await app.state.recorder.record_event(
                session["id"],
                RuntimeEvent(
                    kind="ObservationEvent",
                    source="environment",
                    payload={
                        "action_id": "action-1",
                        "observation": {"is_error": False},
                    },
                ),
            )
            await app.state.recorder.record_event(
                session["id"],
                RuntimeEvent(
                    kind="approval_required",
                    source="platform",
                    payload={
                        "actions": [{"tool": "terminal", "action": "echo hi"}],
                        "reason": "test approval",
                    },
                ),
            )
            events = (
                await client.get(
                    f"/api/v1/projects/{project['id']}/sessions/{session['id']}/events"
                )
            ).json()
            approval_id = next(
                event["payload"]["approval_id"]
                for event in events
                if event["kind"] == "approval_required"
            )
            await app.state.recorder.record_event(
                session["id"],
                RuntimeEvent(
                    kind="approval_decided",
                    source="platform",
                    payload={"approval_id": approval_id, "status": "approved"},
                ),
            )

    records = [
        json.loads(line)
        for line in trace_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    names = {record["name"] for record in records}
    assert "agentgov.session.run" in names
    assert "agentgov.tool.call" in names
    assert "agentgov.approval.wait" in names
    tool_records = [record for record in records if record["name"] == "agentgov.tool.call"]
    assert tool_records[0]["attributes"]["agentgov.tool.name"] == "terminal"
    assert tool_records[0]["parent_span_id"] is None


def test_resolve_langfuse_otlp_configuration(monkeypatch: Any) -> None:
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", raising=False)
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    monkeypatch.setenv("LANGFUSE_HOST", "https://langfuse.example/")
    config = resolve_otlp_exporter_config()
    assert config is not None
    assert config.endpoint == "https://langfuse.example/api/public/otel/v1/traces"
    expected_auth = base64.b64encode(b"pk:sk").decode()
    assert config.headers == {"Authorization": f"Basic {expected_auth}"}

    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://collector:4318")
    standard = resolve_otlp_exporter_config()
    assert standard is not None
    assert standard.endpoint is None
    assert standard.headers is None


def test_json_log_formatter_includes_extra_fields() -> None:
    record = logging.LogRecord(
        name="agentgov.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="session %s finished",
        args=("abc",),
        exc_info=None,
    )
    record.session_id = "abc"
    payload = json.loads(JsonFormatter().format(record))
    assert payload["level"] == "INFO"
    assert payload["message"] == "session abc finished"
    assert payload["session_id"] == "abc"
    assert "timestamp" in payload
