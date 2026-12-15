from pathlib import Path

from agentgov.runtime.base import SessionRuntimeSpec


def build_runtime_spec(
    session_id: str,
    workspace_dir: str | None,
    settings: object,
) -> SessionRuntimeSpec:
    workspace_root = Path(getattr(settings, "workspace_root", "./data/workspaces"))
    state_root = str(getattr(settings, "state_root", "./data/sessions"))
    workspace = workspace_dir or str((workspace_root / session_id).resolve())
    return SessionRuntimeSpec(
        session_id=session_id,
        workspace_dir=workspace,
        persistence_root=state_root,
    )
