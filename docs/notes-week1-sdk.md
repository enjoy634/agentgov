# Week 1 SDK notes

Source: OpenHands Software Agent SDK README and `examples/01_standalone_sdk/` (December 2026).
These notes record what the runtime already provides so AgentGov builds the missing platform layer
instead of duplicating it.

## Core loop

- `LLM(model=..., api_key=..., base_url=...)`
- `Agent(llm=..., tools=[...], mcp_config=...)`
- `Conversation(agent=..., workspace=..., callbacks=..., persistence_dir=..., conversation_id=...)`
- `conversation.send_message(...)` then `conversation.run()`.

## What the SDK already offers (verified by reading examples; runtime behavior to be verified in week 2)

- **Tools:** `TerminalTool`, `FileEditorTool`, `TaskTrackerTool`, presets such as `get_default_agent`.
- **MCP:** `MCPServer` configs can be attached to an agent (`examples/.../07_mcp_integration.py`).
- **Events/callbacks:** events are passed to callbacks and can be converted to LLM messages;
  `LLMConvertibleEvent` drives message collection (`10_persistence.py`).
- **State:** `conversation.state.execution_status` (e.g. `FINISHED`, `WAITING_FOR_CONFIRMATION`),
  `ConversationState.get_unmatched_actions(events)` for pending actions.
- **Confirmation mode:** `conversation.set_confirmation_policy(AlwaysConfirm()/NeverConfirm())`,
  `conversation.reject_pending_actions(reason)`, optional `LLMSecurityAnalyzer`.
- **Persistence:** a conversation can be reconstructed from `persistence_dir` + `conversation_id`.
- **Workspaces:** local directory or ephemeral Docker/Kubernetes workspace via Agent Server.
- **Batteries to inspect in weeks 2–3:** hooks (examples 33, 51), context condenser (14), LLM routing (19),
  observability (27), subagents (25, 41, 42), decision model (60), defense in depth (47).

## Implications for AgentGov

1. **Do not fork the agent loop.** Integrate through `Agent`/`Conversation`, events, callbacks, and the
   confirmation API, behind an internal runtime adapter.
2. **Policy must bind to concrete actions.** The native confirmation flow presents pending actions; our
   gateway needs to map them to approval requests, enforce deny/allow rules, and ensure the exact action
   approved is the one executed. Verify action granularity (per call vs. batch) in week 2.
3. **Persistence is reusable but not sufficient.** Use the SDK persistence directory for conversation
   replay and keep platform metadata (projects, sessions, budgets, approvals, audit) in our database.
4. **Missing platform features we must build:** API keys/RBAC, project isolation, declarative policy
   engine with audit, quotas, evaluation runner/scorers/reports, CI regression gate, multi-model
   comparison, console.
5. **Evaluation can reuse normalized events** (tool calls, token usage, costs) as metric inputs.

## Open questions for week 2

- Is there a per-tool hook that can veto an action before execution, or is confirmation mode the only
  interception point? If the latter, how do batch pending actions map to our policy decisions?
- How does Agent Server expose sessions/events over REST/WebSocket, and can we subscribe from the gateway?
- How are concurrent conversations isolated with local workspaces vs. Docker workspaces?
- Which events carry token usage/cost so quotas can be enforced per session and project?
