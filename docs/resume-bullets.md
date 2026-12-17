# Resume bullets — AgentGov v0.1.1

> Updated after the v0.1.1 hardening patch. The original v0.1.0 claims about log redaction and
> quota enforcement were too broad; see [v0.1.1 release notes](releases/v0.1.1.md) and the
> [open legal review checklist](legal-review-checklist.md). Do not present this as production-ready.

Use these with the qualifications below. Numbers come from committed reports on a synthetic 40-task
suite, one model, and single runs per configuration; they are not an external benchmark or a
production reliability claim. Evidence: [final evaluation report](../reports/final-evaluation.md),
[Week 6 summary](week6-summary.md), [Week 7 summary](week7-summary.md), and
[v0.1.0 release notes](releases/v0.1.0.md), and [v0.1.1 release notes](releases/v0.1.1.md).

## English

- Built **AgentGov**, an MIT-licensed execution-governance and evaluation platform for coding
  agents on the OpenHands SDK (FastAPI, async SQLAlchemy/Alembic, project RBAC, deterministic policy
  engine, atomic batch approvals, quotas, audit logs, and optional per-session Docker sandbox).
- Designed a reproducible **40-task evaluation suite** (20 code tasks with hidden pytest checks and
  20 seeded review tasks) with deterministic scorers, failure taxonomy, Wilson intervals, and
  token/cost accounting; measured **39/40** on `deepseek/deepseek-flash` at **$0.068347** and a
  repeat **40/40** at **$0.066976**.
- Ran **retry, context-compaction, and governance ablations** on the same suite: found aggressive
  compaction (`max_events=10`) raised cost by **40.9%** and caused two timeouts, retry did not
  recover its one failed task, and end-to-end governance overhead sat within run noise; measured
  the deterministic policy engine at **8.009 µs per decision** (mean).
- Hardened the gateway with **startup fail-closed reconciliation** (stale sessions errored, pending
  approvals rejected, SDK state quarantined) and **secret redaction** in stored events, approvals,
  audit details, and logs; added Prometheus/OpenTelemetry/JSON logs and **89 tests**, including a
  real-uvicorn **hard-kill/restart E2E** that recovered **2/2** injected sessions via fresh turns.
- Post-release hardening after a security review: fixed a **JSON exception-traceback redaction
  bypass** and mapping-key leakage, serialized quota admission (including approval continuation),
  switched to **additive usage accounting**, and added per-run SDK cost budgets plus token-budget
  checkpoints. Documented the remaining process-local/concurrency/timeout limits.
- Delivered a minimal operator console with live event polling, approval controls, and an
  admin-only **evaluation diff** view; exercised the complete approval flow in a real browser against
  a local gateway.

## 中文

- 独立设计并实现 **AgentGov**（MIT）：面向 coding agents 的执行治理与评测平台，基于 OpenHands
  SDK，包含 FastAPI 网关、异步 SQLAlchemy/Alembic、项目级 RBAC、确定性策略引擎、原子化批审批、
  配额、审计日志与可选 Docker 沙箱。
- 设计可复现的 **40 任务评测集**（20 个带隐藏 pytest 的代码任务 + 20 个注入问题评审任务），包含
  确定性评分器、失败分类、Wilson 区间与 token/成本统计；在 `deepseek/deepseek-flash` 上实测
  **39/40（$0.068347）**，repeat **40/40（$0.066976）**。
- 在同一评测集上完成 **重试、上下文压缩与治理开销消融**：发现激进压缩（`max_events=10`）使成本
  上升 **40.9%** 并产生 2 个超时；重试未挽回其唯一失败任务；端到端治理开销低于运行波动；策略引擎
  规则评估均值 **8.009 µs/次**。
- 完成网关加固：**启动 fail-closed 重启对账**（遗留会话标错、拒绝待审批、隔离 SDK 状态）以及
  **事件/审批/审计/日志脱敏**；加入 Prometheus/OpenTelemetry/JSON 日志与 **89 个测试**，包括真实
  uvicorn **强杀/重启 E2E**，2/2 个注入会话经新回合恢复。
- 发布后依据安全复审加固：修复 **JSON 异常堆栈绕过脱敏** 与字典键名泄露；将配额准入（含审批继续
  运行）串行化；改为**增量用量记账**；新增按运行传递的 SDK 成本预算与 token 预算检查点，并记录
  仍存在的进程内锁、并发超卖与超时限制。
- 交付最小控制台：事件轮询时间线、审批操作与管理员专属的**评测 diff**视图；在真实浏览器中针对
  本地网关走通完整审批流程。

## Do not claim

- That retry or compaction improved the pass rate on this suite; measured results were negative or
  inconclusive.
- That the 40 synthetic tasks are an external benchmark or representative of SWE-bench/repository
  work.
- Production/sandbox security maturity; the threat model lists unimplemented controls, and the
  sandbox is not a hardened boundary.
- That quotas are a project-wide hard financial brake, that timeouts guarantee the worker stops,
  or that licensing/legal review is complete; the canonical limits are in the v0.1.1 release notes.
- 100% recovery or reliability; the 2/2 recovery result is one small fault-injection scenario.
