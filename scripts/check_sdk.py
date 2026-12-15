"""Week 1 spike: verify the OpenHands Software Agent SDK imports and API surface."""

from __future__ import annotations

from importlib.metadata import version


def main() -> int:
    from openhands.sdk import LLM, Agent, Conversation, Tool

    print("openhands-sdk", version("openhands-sdk"))
    tool_names: list[str] = []
    try:
        from openhands.tools.file_editor import FileEditorTool
        from openhands.tools.task_tracker import TaskTrackerTool
        from openhands.tools.terminal import TerminalTool

        tool_names = [TerminalTool.name, FileEditorTool.name, TaskTrackerTool.name]
    except ImportError as exc:  # pragma: no cover - depends on installed SDK extras
        print("tool imports failed:", exc)

    print("core objects:", LLM.__name__, Agent.__name__, Conversation.__name__, Tool.__name__)
    print("tools:", tool_names)
    try:
        from openhands import agent_server
        from openhands.workspace import DockerWorkspace

        print(
            "sandbox packages:",
            version("openhands-workspace"),
            version("openhands-agent-server"),
            DockerWorkspace.__name__,
        )
        print("agent server module:", agent_server.__name__)
    except ImportError as exc:  # pragma: no cover - depends on installed SDK extras
        print("sandbox package imports failed:", exc)
        return 1
    return 0 if tool_names else 1


if __name__ == "__main__":
    raise SystemExit(main())
