"""Minimal OpenHands SDK hello-world used in Week 1.

Install the runtime extra and provide model credentials:

    uv sync --extra agent
    set LLM_MODEL=...        (and LLM_API_KEY; optionally LLM_BASE_URL)
    uv run --extra agent python examples/hello_agent.py

Most providers compatible with the OpenAI API work via model/base_url/api_key.
Adapted from the SDK's examples/01_standalone_sdk/01_hello_world.py.
"""

import os
from pathlib import Path

from openhands.sdk import LLM, Agent, Conversation, Event, Tool
from openhands.tools.file_editor import FileEditorTool
from openhands.tools.task_tracker import TaskTrackerTool
from openhands.tools.terminal import TerminalTool


def main() -> None:
    api_key = os.getenv("LLM_API_KEY")
    model = os.getenv("LLM_MODEL")
    if not api_key or not model:
        raise SystemExit(
            "Set LLM_MODEL and LLM_API_KEY (optionally LLM_BASE_URL) before running this example."
        )

    workspace = Path(".hello-work").resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    trace_path = workspace / "trace.jsonl"
    trace_path.write_text("", encoding="utf-8")

    def record_event(event: Event) -> None:
        with trace_path.open("a", encoding="utf-8") as handle:
            handle.write(event.model_dump_json() + "\n")

    llm = LLM(
        model=model,
        api_key=api_key,
        base_url=os.getenv("LLM_BASE_URL") or None,
    )
    agent = Agent(
        llm=llm,
        tools=[
            Tool(name=TerminalTool.name),
            Tool(name=FileEditorTool.name),
            Tool(name=TaskTrackerTool.name),
        ],
    )
    conversation = Conversation(
        agent=agent,
        workspace=str(workspace),
        callbacks=[record_event],
    )
    conversation.send_message("Write 3 facts about this workspace into FACTS.txt.")
    conversation.run()
    print("Conversation finished.")
    print(f"Trace: {trace_path}")
    print(f"Accumulated cost: {llm.metrics.accumulated_cost}")


if __name__ == "__main__":
    main()
