from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
ADMIN_KEY = "e2e-admin-key"
ADMIN = {"Authorization": f"Bearer {ADMIN_KEY}"}


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _terminate(process: subprocess.Popen[bytes], *, hard: bool = False) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            capture_output=True,
            check=False,
        )
    else:
        with suppress(ProcessLookupError):
            os.killpg(
                os.getpgid(process.pid),
                signal.SIGKILL if hard else signal.SIGTERM,
            )
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                capture_output=True,
                check=False,
            )
        else:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        process.wait(timeout=10)


@contextmanager
def _running_gateway(
    tmp_path: Path,
    *,
    delay_seconds: float,
) -> Iterator[tuple[str, subprocess.Popen[bytes]]]:
    """Start a real uvicorn subprocess with an isolated database and directories."""
    port = _free_port()
    env = os.environ.copy()
    env.update(
        {
            "AGENTGOV_ENVIRONMENT": "test",
            "AGENTGOV_DATABASE_URL": f"sqlite+aiosqlite:///{(tmp_path / 'e2e.db').as_posix()}",
            "AGENTGOV_AUTO_CREATE_TABLES": "true",
            "AGENTGOV_RUNTIME_BACKEND": "fake",
            "AGENTGOV_FAKE_RUNTIME_DELAY_SECONDS": str(delay_seconds),
            "AGENTGOV_WORKSPACE_ROOT": (tmp_path / "workspaces").as_posix(),
            "AGENTGOV_STATE_ROOT": (tmp_path / "state").as_posix(),
            "AGENTGOV_REPORTS_ROOT": (tmp_path / "reports").as_posix(),
            "AGENTGOV_ADMIN_API_KEY": ADMIN_KEY,
            "AGENTGOV_TRACING_ENABLED": "false",
            "AGENTGOV_LOG_FORMAT": "text",
            "PYTHONUNBUFFERED": "1",
            "PYTHONPATH": os.pathsep.join(
                item for item in (str(REPO_ROOT / "src"), env.get("PYTHONPATH", "")) if item
            ),
        }
    )
    log_path = tmp_path / f"uvicorn-{port}.log"
    popen_kwargs: dict[str, Any] = {}
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    with log_path.open("wb") as log_handle:
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "agentgov.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "warning",
                "--no-access-log",
            ],
            cwd=REPO_ROOT,
            env=env,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            **popen_kwargs,
        )
        base_url = f"http://127.0.0.1:{port}"
        ready = False
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    break
                try:
                    response = httpx.get(f"{base_url}/healthz", timeout=0.5)
                    if response.status_code == 200:
                        ready = True
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.1)
            if not ready:
                log_handle.flush()
                log_tail = log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
                raise AssertionError(f"gateway did not become ready; log tail:\n{log_tail}")
            yield base_url, process
        finally:
            _terminate(process)


def _create_project(client: httpx.Client, slug: str) -> dict[str, Any]:
    response = client.post(
        "/api/v1/projects",
        json={"name": slug.title(), "slug": slug},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def _create_session(client: httpx.Client, project_id: str, title: str) -> dict[str, Any]:
    response = client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={"title": title},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def _wait_for_status(
    client: httpx.Client,
    project_id: str,
    session_id: str,
    statuses: set[str],
    *,
    timeout: float = 20,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last: dict[str, Any] = {}
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")
        assert response.status_code == 200, response.text
        last = response.json()
        if last["status"] in statuses:
            return last
        time.sleep(0.05)
    raise AssertionError(f"session did not reach {statuses}; last status={last}")


def test_http_gateway_end_to_end_session_and_metrics(tmp_path: Path) -> None:
    with (
        _running_gateway(tmp_path, delay_seconds=0.0) as (base_url, _process),
        httpx.Client(base_url=base_url, headers=ADMIN, timeout=30) as client,
    ):
        project = _create_project(client, "e2e-flow")
        session = _create_session(client, project["id"], "HTTP end-to-end")

        accepted = client.post(
            f"/api/v1/projects/{project['id']}/sessions/{session['id']}/messages",
            json={"text": "hello e2e"},
        )
        assert accepted.status_code == 202, accepted.text
        finished = _wait_for_status(client, project["id"], session["id"], {"finished"})
        assert finished["title"] == "HTTP end-to-end"

        events = client.get(
            f"/api/v1/projects/{project['id']}/sessions/{session['id']}/events"
        ).json()
        assert [event["kind"] for event in events] == [
            "session_status",
            "message",
            "message",
            "session_status",
        ]
        assert events[-1]["payload"] == {"status": "finished"}

        metrics = client.get("/metrics")
        assert metrics.status_code == 200
        assert "agentgov_http_requests_total" in metrics.text
        assert 'agentgov_session_events_total{kind="message"}' in metrics.text

        console = client.get("/console/")
        assert console.status_code == 200
        assert "AgentGov Console" in console.text


def test_kill_and_restart_gateway_recovers_with_a_fresh_turn(tmp_path: Path) -> None:
    def _send_in_background(base_url: str, project_id: str, session_id: str, text: str) -> None:
        with suppress(httpx.HTTPError):
            httpx.post(
                f"{base_url}/api/v1/projects/{project_id}/sessions/{session_id}/messages",
                headers=ADMIN,
                json={"text": text},
                timeout=30,
            )

    with _running_gateway(tmp_path, delay_seconds=10.0) as (base_url, process):  # noqa: SIM117
        with httpx.Client(base_url=base_url, headers=ADMIN, timeout=30) as client:
            project = _create_project(client, "e2e-fault")
            sessions = [
                _create_session(client, project["id"], "Fault injection 1"),
                _create_session(client, project["id"], "Fault injection 2"),
            ]
            threads = [
                threading.Thread(
                    target=_send_in_background,
                    args=(base_url, project["id"], session["id"], "hold this session open"),
                    daemon=True,
                )
                for session in sessions
            ]
            for thread in threads:
                thread.start()
            for session in sessions:
                running = _wait_for_status(client, project["id"], session["id"], {"running"})
                assert running["status"] == "running"
        # Hard-kill the real server while both runs are active.
        _terminate(process, hard=True)
        for thread in threads:
            thread.join(timeout=5)

    with (
        _running_gateway(tmp_path, delay_seconds=0.0) as (base_url, _process),
        httpx.Client(base_url=base_url, headers=ADMIN, timeout=30) as client,
    ):
        recovered = 0
        attempted = len(sessions)
        for session in sessions:
            after = client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}").json()
            assert after["status"] == "error"
            events = client.get(
                f"/api/v1/projects/{project['id']}/sessions/{session['id']}/events"
            ).json()
            assert any(
                event["kind"] == "runtime_error"
                and event["payload"].get("type") == "GatewayRestart"
                for event in events
            )

            # A new turn starts from the quarantined SDK state and completes.
            follow_up = client.post(
                f"/api/v1/projects/{project['id']}/sessions/{session['id']}/messages",
                json={"text": "fresh turn after restart"},
            )
            assert follow_up.status_code == 202, follow_up.text
            final = _wait_for_status(client, project["id"], session["id"], {"finished"})
            assert final["status"] == "finished"
            recovered += 1
        assert recovered == attempted
