# Legal, licensing, and privacy review checklist (open items)

Status: **for human review — not completed, not legal advice.**

AgentGov v0.1.1 is a technical hardening patch. The engineering changes below reduce specific
risks, but they do not replace legal or privacy review. Please have the appropriate human (or
counsel) confirm the following before using AgentGov with customer code, personal data, or a
commercial redistribution/bundle.

## 1. Open-source licenses and attribution

- [ ] Confirm the license of each OpenHands package pinned for the optional `agent` extra:
  `openhands-sdk`, `openhands-tools`, `openhands-workspace`, and `openhands-agent-server` (1.69.0).
  Their installed metadata has no license field. [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)
  records the upstream repository's MIT license, which has not been independently verified for
  every package in the pinned release.
- [ ] Review the generated [third-party runtime inventory](legal-review-inventory.md), which lists
  the dependency closures from package metadata. Pay particular attention to:
  - `func-timeout` — metadata declares LGPLv2;
  - `lmnr-claude-code-proxy` — metadata declares `LicenseRef-Proprietary`;
  - `agent-client-protocol` — no license metadata;
  - MPL-licensed packages such as `certifi`, `orjson`, and `tqdm`;
  - packages with compound/dual-license expressions.
  Determine whether each package is actually required, used, or redistributed by the deployment,
  and what notices/source-availability obligations apply. The inventory is not a compatibility
  conclusion.
- [ ] If you publish a wheel, container image, or other artifact that bundles dependencies, include
  the full required copyright and license texts (and any source-offer or notice requirements) for
  every bundled package. The current GitHub release is source-only; GitHub's automatic source
  archives contain AgentGov source, not a pre-bundled dependency environment.
- [ ] Confirm the copyright holder/notice wording for AgentGov's own MIT license and that
  [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) includes every license text you are required
  to reproduce.
- [ ] Re-check this inventory after changing dependency versions or extras.

## 2. Service terms and data protection

- [ ] If you enable the real SDK, choose an LLM provider and confirm its terms: DeepSeek's API
  terms, privacy/retention practices, processing locations, model training/use policies, and any
  account-specific terms. AgentGov sends prompts, workspace context, and tool observations to that
  provider.
- [ ] If you enable OTLP/Langfuse, confirm the destination's terms, data residency, retention, and
  whether prompt/tool data can be exported. Tracing is off by default; keep it off for sensitive
  data until reviewed.
- [ ] If you process customer or personal data, decide with legal/privacy counsel whether you need
  a data processing agreement, notices/consent, a cross-border transfer assessment, a DPIA, or
  local-law compliance. AgentGov is not a compliance certification and has not been independently
  audited.
- [ ] Confirm GitHub repository/release terms for your public or private distribution.

## 3. Datasets, evaluators, and code execution

- [ ] Confirm the provenance and license of every task dataset and scorer you use. The committed
  40-task evaluation set is presented as project-authored/synthetic; do not assume an external
  dataset has no third-party rights.
- [ ] Treat scorers and shell-based evaluation tasks as executable code. Only run datasets and
  reports you trust in an environment whose files, credentials, and network exposure you accept.
- [ ] Decide how generated outputs, reports, and trace logs may be used or published, and whether
  provider terms impose restrictions.

## 4. Name and endorsements

- [ ] Check trademark/branding clearance for commercial launch; the project is independent and
  names OpenHands, DeepSeek, and GitHub only to identify the upstream SDK/services.
- [ ] Do not imply endorsement by upstream projects or providers.

## 5. Security/privacy engineering review before production

- [ ] Review the default host-execution risk: the local SDK can read the workspace, environment
  variables, and `.env` with your OS-user permissions. Run only trusted tasks; Docker mode is not
  a hardened boundary and is not independently audited.
- [ ] Review the remaining quota and timeout limitations in the
  [v0.1.1 release notes](releases/v0.1.1.md) and the
  [threat model](security/threat-model.md). A single-process admission lock and per-run budgets
  are not a substitute for provider-side spend limits and process isolation.
- [ ] Decide retention/deletion for SQLite/PostgreSQL data, SDK session state, trace files, and
  provider-side logs.

This checklist is an engineering hand-off. It is not legal advice and does not certify any
license, data flow, or deployment as compliant.
