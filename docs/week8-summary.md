# Week 8 summary — final evaluation and v0.1.0 release

Date: 2026-12-17 (Asia/Shanghai).

> **Post-release note:** a later review found concrete redaction and budget defects in the v0.1.0
> code, so the original "80 tests / complete" statements below are historical. The
> [v0.1.1 release notes](releases/v0.1.1.md) record the fixes, 89 passing tests, and the remaining
> limits; the legal/privacy review is still open in the
> [checklist](legal-review-checklist.md).

Week 8 closes the eight-week plan. The scope was narrowed with the user to a repository-internal
technical retrospective (instead of an externally published blog) and **no external blog, demo
video, PyPI package, or Docker image publication**. The release is a **pre-release** on GitHub.

## Delivered

- [Final evaluation report](../reports/final-evaluation.md): a consolidated, honest account of the
  Week 5/6 measurements, the negative compaction/retry results, the policy-engine microbenchmark,
  the security/recovery validation, and the limitations. No new model runs were performed for it.
- [Technical retrospective](blog/design-evaluation-retrospective.md): design decisions and lessons
  from building the platform, including why recovery is fail-closed, why the policy engine is
  explicitly syntactic, how evaluation-identity issues were found, and what the evidence does not
  support.
- [v0.1.0 release notes](releases/v0.1.0.md): features, measured highlights, quick start, known
  limitations, and documentation links. The GitHub release page uses these notes; it is marked as a
  pre-release and has no binary attachments beyond GitHub's automatic source archives.
- [Resume bullets](resume-bullets.md): English and Chinese bullets with measured numbers and an
  explicit "do not claim" list.
- README, architecture, roadmap, and documentation index updated for the v0.1.0 pre-release.

## Pre-release audit

- Secret scan passed over tracked and untracked non-ignored files (153 files at the time of audit).
- `.env` is git-ignored and was never tracked in repository history; no secret-bearing tracked files
  were found. Commit author emails use the GitHub noreply address.
- A privacy scan found no Windows user paths or email addresses in tracked files. Four Week 6 report
  Markdown files contain the local project path `D:\agent_project` in command/test output; it does
  not contain a username, email, credential, or user data.
- No new external-service account, no paid package, and no new API key were added for this release.

## Release operations

- Version: `0.1.0` (already set in `pyproject.toml` and `src/agentgov/__init__.py`).
- Annotated tag: `v0.1.0`.
- GitHub Release: **pre-release**, created from the tag with the committed release notes.
  Expected page: <https://github.com/enjoy634/agentgov/releases/tag/v0.1.0>.
- No PyPI upload, Docker registry push, external blog, or video publication.

## Fresh-clone verification

On 2026-12-17 a fresh `--depth 1` clone of the repository was installed with `uv sync --frozen`
(core/dev dependencies) and the test suite was run:

- clone: 56.6 s;
- clone + dependency install: 65.8 s cumulative;
- clone + install + tests: 97.9 s cumulative; 80 tests passed (pytest reported 18.72 s for the test
  phase).
- The verification used no model credentials and did not run real LLM sessions; real sessions and
  evaluation runs additionally require the `agent` extra and `.env`.

## Final evidence snapshot

- 80 pytest tests pass; CI covers unit, API/integration, policy adversarial, redaction, recovery,
  real HTTP E2E, and fault-injection tests.
- Real-uvicorn hard-kill/restart E2E: 2/2 active sessions reconciled fail-closed and recovered via
  fresh turns (single small scenario; not a reliability estimate).
- 40-task evaluation baseline/repeat: 39/40 at $0.068347 and 40/40 at $0.066976
  (`deepseek/deepseek-flash`; synthetic suite). Week 6 ablations and negative results are fully
  documented in [week6-summary.md](week6-summary.md) and the final report.

## Remaining limitations

- No demo video was produced; automated E2E tests, the committed trace sample, and the console are
  the demo artifacts.
- No publishable Python package or Docker image was produced; the repo remains source-first.
- Technical limitations unchanged from Week 6/7: synthetic/single-run evaluation, syntactic policy
  engine, lack of approval re-validation, redaction not being DLP, fail-closed context loss, and
  unverified Docker Compose/live Langfuse export. See the [threat model](security/threat-model.md)
  and the [roadmap](roadmap.md).
