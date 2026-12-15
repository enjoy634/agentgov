"""Smoke-check that DockerWorkspace can start an Agent Server and run a command."""

from __future__ import annotations

import os


def main() -> int:
    from openhands.workspace import DockerWorkspace

    image = os.environ.get(
        "AGENTGOV_SANDBOX_IMAGE",
        "ghcr.io/openhands/agent-server:1.69.0-python",
    )
    print("sandbox image:", image)
    with DockerWorkspace(
        server_image=image,
        detach_logs=False,
        health_check_timeout=180.0,
    ) as workspace:
        result = workspace.execute_command(
            "echo AGENTGOV_SANDBOX_OK; id; pwd",
            timeout=30.0,
        )
        print("exit code:", result.exit_code)
        print("stdout:", result.stdout.strip())
        if result.stderr.strip():
            print("stderr:", result.stderr.strip())
        return 0 if result.exit_code == 0 and "AGENTGOV_SANDBOX_OK" in result.stdout else 1


if __name__ == "__main__":
    raise SystemExit(main())
