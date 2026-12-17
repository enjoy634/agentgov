# Building AgentGov: what we learned measuring agent governance

*Repository-internal technical retrospective, 2026-12-17. This is not an externally published blog
post.*

> **Post-release correction:** a subsequent review found that v0.1.0's original log formatter could
> bypass exception redaction, mapping keys were not masked, and its quota/usage implementation had
> gaps. [v0.1.1 release notes](../releases/v0.1.1.md) record the technical fixes and the limits that
> remain. The evidence numbers below are unchanged; the security/budget conclusions in this
> retrospective should be read with that correction.

## The premise

Coding agents can run shell commands, edit files, and reach the network. Telling them to be careful
in a system prompt is a suggestion, not a control. AgentGov was built around a simple premise:
governance belongs in the execution path, and claims about agent quality should be measured rather
than asserted.

The result is an MIT-licensed gateway and evaluation harness on top of the OpenHands Software Agent
SDK. It combines project-scoped policy enforcement, batch approvals, quotas, audit logs, an optional
Docker workspace, a minimal console, observability, and a reproducible evaluation runner.

## What we built

- **Policy outside the model.** Tool calls are evaluated in the gateway before execution. A rule
  can match tool name, shell-command regex, path prefix, and file operation; outcomes are `allow`,
  `deny`, or `require_approval`. Precedence favors priority, more specific tools and conditions,
  stricter effects, then rule id. A denial rejects the whole pending batch.
- **Approvals as a first-class object.** A pending batch becomes an approval record. Decisions are
  atomic (`409` on a second decision), audited, and emitted as session events. The exact pending
  batch is what was approved; actions are not approved one at a time.
- **Budgets and evidence.** Per-project quotas (sessions, concurrency, tokens, cost), session usage
  counters, and an append-only audit log. The gateway stores normalized session events for replay
  and UI use.
- **An evaluation harness, not a one-off script.** Versioned JSON tasks, setup files, hidden
  `scoring_files` written after the agent finishes, deterministic scorers (file checks, JSON
  equality, command exit codes, Python output, final-message content), per-task failure categories,
  bounded concurrency, timeouts, Wilson intervals, and Markdown/JSON reports. A 40-task suite tests
  20 small code tasks with hidden pytest checks and 20 seeded code-review tasks.
- **A minimal operator console.** `/console/` connects with an admin or project API key, shows a
  polling timeline, surfaces pending approvals, and (for admins) compares evaluation reports as a
  per-task diff.
- **Observability and operational hardening.** Prometheus metrics, OpenTelemetry spans for
  sessions/tools/approvals/LLM calls, JSONL or OTLP trace export (optional Langfuse), structured
  JSON logs, fail-closed restart reconciliation, and secret redaction.

## Design decisions and trade-offs

### Batch approvals are simple, but not sufficient forever

The SDK confirmation API binds a pending action batch. Making the platform approval unit match that
batch gave atomic, auditable decisions without pretending to offer per-action control. The
trade-off is visible in the threat model: a human approves a batch, and an already-approved batch is
not re-evaluated if policies change before it resumes. Per-action approvals and re-validation remain
future work.

### Fail-closed beats an unreliable resume

Local conversations use SDK persistence, so an intuitive design was to continue an in-flight
conversation after a gateway restart. The Week 7 manual experiment showed the risk: resuming a
waiting approval after restart produced malformed tool-call history inside the SDK, even though the
pending action had executed. Rather than shipping a recovery path that can silently corrupt a
conversation, startup reconciliation now marks any session left active as `error`, rejects pending
approvals, emits an explicit `GatewayRestart` event, and quarantines the SDK state directory. A new
turn starts from clean conversation state; workspace files and the database event history stay.

This is deliberately less convenient. It is also easier to explain, audit, and test. A process-kill
E2E test now hard-kills a real uvicorn subprocess while two sessions are running (using the
deterministic fake runtime with an artificial delay), restarts it, and verifies both are reconciled
and both complete a fresh turn (2/2). That is recovery of session usability after a fault, not
replay of interrupted work.

### Negative results are results

The Week 6 ablations were designed to answer whether retry and compaction measurably help. On the
same 40-task suite with DeepSeek Flash:

- a fresh baseline passed 38/40 at $0.087610;
- two-attempt retry passed 39/40, but the only retried task failed both attempts—the pass delta came
  from first-attempt variation on a different task;
- aggressive compaction (`max_events=10`) triggered 71 condensation events across 29 tasks, produced
  two timeouts, and cost 40.9% more than the fresh baseline; and
- an allow-all governance run sat inside the no-policy Week 5 cost/latency band, so end-to-end
  policy overhead was not detectable above run noise.

The deterministic policy engine's rule evaluation measured about 8 µs per decision—useful, but only
one component of overhead. These results are more useful than a cherry-picked "optimization": they
say which knobs are worth tuning and which claims need more repeats. The main methodological lesson
was that a single run on 40 mostly small tasks has large variance; fresh baselines and repeats can
differ by more than a candidate does.

### Evaluation identity needs care

A surprising amount of trust depends on small reproducibility details. The Week 6 reports initially
had a different dataset SHA-256 from the Week 5 reports even though the JSON content was identical:
one working tree used CRLF and the other LF. Hashing raw bytes made line endings part of the dataset
identity. Hashing now strips a UTF-8 BOM and normalizes newlines; the old Week 5 hashes were rehashed
with no metric changes and the errata is recorded in [the Week 5 summary](../week5-summary.md).

The wider lesson: evaluation code is product code. Hidden tests, protected scoring files, failure
categories, dataset identity, and attempt accounting are all part of the evidence claim.

### Observability with a small payload

The gateway creates spans for session runs, tool calls, approval waits, policy denials, and LLM
calls. Tool and approval spans are parented to session spans; LLM spans run on the SDK worker thread
and are currently separate roots. LLM error spans record only the exception type, not provider
message text. `/metrics` is unauthenticated and process-local; that is documented rather than
hidden, and restricting it is deployment work.

The alternative—capturing prompt content in traces by default—would make demos easier and privacy
worse. The chosen split is operational metadata by default, with the model provider still receiving
the prompt as part of normal agent execution.

### Secret redaction is a filter, not a guarantee

Runtime events, approval action snapshots, audit details, and logs go through a redactor that
combines common credential patterns with known configured secrets. The design intentionally leaves
the live tool arguments untouched so execution semantics do not change. It is not DLP: workspace
files, session titles, encoded secrets, and uncovered provider formats can still contain sensitive
data. The honest posture is to say what is controlled, run the secret scanner in CI, and keep `.env`
out of the repository. The v0.1.0 review also showed why "a filter exists" is not enough: the JSON
formatter re-formatted raw exception objects and dictionary keys escaped recursive masking. v0.1.1
fixes both and adds regression tests; the filter is still not DLP.

### The policy engine is syntactic

Adversarial tests cover case changes, command chaining, newlines, path traversal, Windows path
case-folding, precedence conflicts, malformed conditions, and cross-project approval access. They
also document a limitation: an anchored rule such as `^curl` can miss leading whitespace or
`echo ok && curl`. The engine matches Python regex against a raw command string and compares
normalized lexical paths; it does not parse a shell or resolve symlinks. Strong policies need
unanchored/flagged patterns and a default-deny posture. This is why the threat model calls the
policy engine a deterministic control point, not a sandbox.

## What the evidence supports

- The governance loop works in practice: a real browser flow approved a gated terminal action and
  reached `finished`; the same flow is covered by HTTP and SDK tests.
- The evaluation pipeline can produce reproducible reports with traceable dataset hashes, hidden
  test files, and usage accounting.
- The real-uvicorn fault-injection test recovered 2 of 2 sessions after a hard kill under the
  fail-closed definition; the pending-approval reconciliation path is covered by automated tests.
- 80 tests pass in CI, including HTTP E2E, policy adversarial, redaction, and restart checks.
- A fresh clone installed dependencies and ran the 80-test suite in under two minutes in the
  verification run; see the [final evaluation report](../../reports/final-evaluation.md) for the
  exact timing and caveats.

## What is still missing

The project is deliberately honest about its limits:

- the 40-task benchmark is synthetic, small, single-file; it is not a repository-scale or
  external benchmark, and only one model was measured;
- each configuration was run once; a multi-run variance study and confidence intervals over runs
  are still needed;
- compaction needs a threshold sweep and long-context tasks, and retry needs smarter failure-class
  gating;
- approval re-evaluation, per-action approvals, symlink-aware path policy, and shell-semantic
  policy remain open;
- the console polls, reports are file-based, the Docker sandbox is not a hardened boundary, and
  Docker Compose and live Langfuse export are unverified;
- the repository currently uses automated E2E tests and a trace sample as its demo, not a video.

## Closing

AgentGov's most useful result is not a headline pass rate; it is the habit of making governance and
evaluation claims inspectable. The quick starts, raw reports, threat model, and weekly summaries are
all in this repository. The next version should spend its effort on multi-run evidence, stronger
policy semantics, and narrower failure modes—not on making the numbers look better than they are.

Links: [final evaluation report](../../reports/final-evaluation.md),
[Week 6 summary](../week6-summary.md), [Week 7 summary](../week7-summary.md),
[threat model](../security/threat-model.md), and [v0.1.0 release notes](../releases/v0.1.0.md).
