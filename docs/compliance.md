# Compliance, privacy, and data handling

Status: working notes for a personal open-source project (December 2026). **This is not legal
advice.** Review with qualified counsel before commercial or enterprise deployment.

## License and attribution

- AgentGov's own code is released under the MIT License (`LICENSE`). Contributions are inbound =
  outbound (see `CONTRIBUTING.md`).
- The runtime is built on the OpenHands Software Agent SDK (MIT, Copyright (c) 2026 OpenHands
  contributors). AgentGov calls the SDK as a dependency; we do not vendor or modify its source.
- Direct dependency licenses are listed in `THIRD_PARTY_NOTICES.md`; every dependency remains under
  its own license. When redistributing wheels, container images, or binaries that bundle
  dependencies, keep the required copyright and license notices.
- Prefer MIT, Apache-2.0, BSD, and similarly permissive licenses for new dependencies. Do not paste
  code from AGPL, source-available, or unlicensed projects into this repository without reviewing the
  license obligations first. Record license/provenance decisions in the PR or an ADR.
- AgentGov is an independent project. It is not affiliated with or endorsed by OpenHands, DeepSeek,
  or GitHub; those names are used only to identify the upstream projects and services we use.
- "AgentGov" is a working name. Similar community projects exist, and this project claims no
  trademark rights. Do a name and trademark check before any commercial launch.

## Data flows

| Data | Where it goes | Notes |
|---|---|---|
| Prompts, tool observations, selected workspace context | Configured model provider (e.g. DeepSeek) | Sent on every agent/LLM call; the provider's terms and data-retention policy apply |
| Repository code, docs, commit metadata | GitHub | The public repository is visible to everyone; do not commit private data |
| Local API key | `.env` on this machine | Plain text locally, git-ignored, loaded only into the process environment |
| Session traces (`.hello-work/trace.jsonl`), SQLite database | Local machine | May contain code snippets, paths, and model output; treat as sensitive and keep git-ignored |
| Evaluation datasets/tasks | Local / repository if public | Use public permissively licensed repos or synthetic tasks; record provenance |

AgentGov itself adds no analytics or telemetry. Optional Langfuse/OpenTelemetry export (planned) is
self-hosted or opt-in, and payload capture should be off by default.

## Secret handling

- Never commit `.env`, API keys, tokens, or private keys. `.env.example` contains placeholders only.
- On shared machines, restrict `.env` file permissions to your account (for example with `icacls`
  on Windows) or store the key in the OS credential manager.
- The tracked-file scanner (`scripts/check_secrets.py`) runs in pre-commit and CI and blocks common
  token patterns and tracked secret-bearing files.
- Project API keys are 256-bit random tokens. Only a SHA-256 hash and a short display prefix are
  stored; the raw key is returned once at creation. The admin bootstrap key comes from
  `AGENTGOV_ADMIN_API_KEY` and is compared with a constant-time comparison. Revoked keys are
  rejected immediately; rotate a key if it was ever exposed.
- Traces and logs are treated as sensitive: they can contain workspace content and model output.
  Review before sharing; do not publish traces from private repositories.
- Week 7 adds automatic redaction for common credential patterns and known configured secrets in
  stored session events, approval action snapshots, audit details, and logs. v0.1.1 fixes a JSON
  exception-traceback bypass and masks mapping keys, but this is still not DLP: workspace files,
  session titles, and encoded/obfuscated secrets remain outside that filter.
- If a key is ever exposed (committed, pasted into a chat, shown in a log, or screenshotted), revoke
  and rotate it at the provider immediately. Removing it from a later commit is not sufficient.
- Commit history was rewritten to remove a personal email and display name; commits now use a
  pseudonymous author identity and the GitHub noreply email. History rewriting does not remove
  copies already cloned, forked, or cached by a hosting provider; rotate secrets rather than relying
  on history edits.

## Current security limitations (important)

- By default, sessions and `examples/hello_agent.py` run tools **directly on the host** with the
  current user's privileges. Optional Docker sandbox mode (`AGENTGOV_SANDBOX_ENABLED=true`) runs the
  Agent Server in a per-session container with the `openhands` user and no host workspace mount by
  default.
- Sandbox sessions are container-local and not restart-persistent. The sandbox has no per-container
  CPU/memory limits or network allowlist yet, relies on Docker Desktop/WSL2 on this host, and has
  not been independently audited. It is containment, not a hardened boundary.
- In-flight sessions are reconciled fail-closed after a gateway restart: pending approvals are
  rejected and SDK conversation state is quarantined, so interrupted work is not replayed. The
  operator must start a fresh turn, which does not include the interrupted conversation context.
- The terminal tool can read files and environment variables accessible to the execution user. In
  local mode that includes `.env`; in sandbox mode the model configuration/credentials are passed to
  the in-container Agent Server. The model provider sees prompts and tool observations either way.
- Until sandboxing and secret injection/isolation are hardened and reviewed, run only trusted
  prompts and non-sensitive repositories. Never point the demo at production credentials or
  customer data.
- The platform is not yet suitable for multi-tenant or regulated workloads.
- Quota and timeout controls are guardrails, not a project-wide hard financial limit: the admission
  lock is process-local, concurrent runs can each receive the remaining headroom, token checks occur
  at policy-cycle boundaries, and a timed-out worker thread can outlive the timeout. Set provider-side
  spending limits; treat reported usage on timed-out tasks as a lower bound. `/metrics` exposes
  operational metadata and is open by default unless `AGENTGOV_METRICS_TOKEN` is configured.
- Licensing/service-term review is not automated. Updated direct third-party notices and a generated
  dependency inventory are starting points only; complete the open items in
  [docs/legal-review-checklist.md](legal-review-checklist.md) before commercial redistribution,
  customer data, or production deployment.

## Model provider terms and content

- DeepSeek API access uses your own key and is subject to DeepSeek's terms of service and data
  policies. Do not resell or share API access.
- Check the provider's data-retention and training policies before sending source code or personal
  data. Choose a provider (or a local model) that matches the sensitivity of your data.
- Model outputs may be subject to the provider's terms. Keep generated traces/outputs separate from
  MIT-licensed source, and review them before redistributing.
- Evaluation numbers must come from real runs and be reproducible; do not fabricate metrics.

## Checklist for users

Before running AgentGov with real code or data:

- [ ] Store model credentials only in a local `.env` or OS credential store; restrict permissions
  and never commit or paste them.
- [ ] Confirm that sending the workspace content to your chosen model provider is allowed by its
  terms and data policy, and by any agreements covering that code.
- [ ] Review the sandbox limitations (or use the default host runtime only with trusted tasks) and
  do not treat the current Docker sandbox as a hardened security boundary until it is reviewed.
- [ ] Keep traces, local databases, and logs out of version control; review and delete them when no
  longer needed.
- [ ] Use public, synthetic, or properly licensed evaluation data; never include customer or
  personal data in public runs.
- [ ] Use a pseudonymous GitHub identity if desired, commit with a noreply address, and enable
  GitHub's email-privacy and push-blocking settings.
- [ ] Revoke and rotate any credential that was committed, logged, screenshotted, or pasted into a
  chat; history rewriting alone is not sufficient.
- [ ] Report vulnerabilities privately as described in `SECURITY.md`.

## Other third-party terms

- **GitHub**: use is subject to GitHub's Terms of Service; public repositories and standard Actions
  runners are subject to GitHub's usage policies.
- **Docker Desktop**: free for personal use and small businesses under Docker's subscription terms;
  larger companies may need a paid subscription. WSL2, Docker Engine, and other container runtimes
  are alternatives.
- **Evaluation datasets**: before including a task set, verify the dataset license and the licenses
  of the repositories involved. Keep attribution and do not redistribute data you do not have
  rights to.

## Responsible disclosure

Please report vulnerabilities privately as described in `SECURITY.md`.
