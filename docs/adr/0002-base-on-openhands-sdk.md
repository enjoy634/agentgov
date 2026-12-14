# 2. Build on the OpenHands Software Agent SDK

- Status: Accepted
- Date: 2026-12-14
- Supersedes: none

## Context

The project's differentiating value is governance and evaluation, not a new agent loop or sandbox.
We need a Python runtime that already provides agents, tools, MCP support, workspaces, and a
server/client API, with a permissive license and active maintenance.

Alternatives considered (as of December 2026):

| Option | Why not the primary base |
|---|---|
| OpenHands full platform | A large product surface (frontend, automation, run history); too much to understand and integrate in eight weeks |
| OpenManus | Small and readable, but less mature runtime and platform primitives; tends to produce a "modified demo" story |
| AgentScope | Strong general framework with a rich runtime; our governance/evaluation increment is less distinct there |
| Building from scratch | Re-implements solved runtime/sandbox/event plumbing and weakens the platform-engineering story |

## Decision

Use the [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) (MIT license)
as the agent execution runtime. Wrap it behind an internal adapter so API changes are contained and
the platform can be tested with mocks.

## Consequences

- We gain an actively maintained agent loop, tools, MCP, events, and Docker/Kubernetes workspaces.
- We inherit the SDK's API churn and must pin versions and keep an adapter boundary.
- Our contribution is clearly stated as a platform layer on top of the SDK, with attribution and MIT compliance.
- If the SDK becomes unsuitable, the adapter can be replaced with another runtime.
