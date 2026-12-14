# Security Policy

AgentGov executes agent-generated tool calls in sandboxed workspaces. Security issues are taken
seriously.

## Reporting a vulnerability

Please do not open a public issue for vulnerabilities. Once the GitHub repository is created, use
GitHub's private vulnerability reporting (Security → Advisories → Report a vulnerability) with:

- affected version or commit;
- reproduction steps or a proof of concept;
- impact assessment (e.g., policy bypass, sandbox escape, secret disclosure).

We will acknowledge reports as soon as possible and coordinate disclosure after a fix is available.

## In scope

- Policy or approval bypasses.
- Sandbox escape or host filesystem access.
- Cross-project authorization failures.
- Secret leakage through APIs, events, logs, or workspace files.

## Not yet in scope

- Findings that require a compromised model provider or host.
- Missing hardening features that are documented as planned in the threat model.
