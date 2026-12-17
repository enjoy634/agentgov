# AgentGov

[![CI](https://github.com/enjoy634/agentgov/actions/workflows/ci.yml/badge.svg)](https://github.com/enjoy634/agentgov/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/enjoy634/agentgov?include_prereleases&label=release)](https://github.com/enjoy634/agentgov/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**面向代码 Agent 的开源执行治理与评测平台。**

> 独立项目声明：AgentGov 与 OpenHands、DeepSeek、GitHub 不存在隶属或背书关系，
> 相关名称仅用于标识所使用的上游 SDK 与服务。

AgentGov 构建在 [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) 之上，
补齐团队让 Agent 接触真实仓库前所需要的平台能力：项目隔离、基于确定性策略的工具控制、人工审批、
配额、审计日志，以及可复现的评测对比。

> **当前状态：第 8 周完成，之后追加了一个发布后加固补丁。** AgentGov **v0.1.1（预发布）** 已作为
> GitHub Release 发布：[发布页](https://github.com/enjoy634/agentgov/releases/tag/v0.1.1) ·
> [发布说明](docs/releases/v0.1.1.md)。该补丁修复了 v0.1.0 发布后复审发现的脱敏与预算记账缺陷，
> 但项目仍**未达到生产加固或法律审查完成的标准**。请查看
> [法律/隐私人工审核清单](docs/legal-review-checklist.md) 与发布说明中的剩余限制。平台、评测证据、
> 复盘和简历要点均在本仓库中。

## 为什么做这个项目

- Agent 会执行 shell、改文件、访问网络。写在提示词里的约束只是建议，AgentGov 在执行路径里强制执行并留下审计记录。
- “Demo 能跑”不是证据。AgentGov 提供评测 Runner 与基线对比，让模型、提示词、策略的改动可以被度量。
- 基于宽松许可（MIT）的 Python Agent 运行时，而不是闭源 harness。

## 当前可用

- FastAPI 服务：`/healthz`、`/readyz`（含数据库检查）。
- `POST /api/v1/projects`、`GET /api/v1/projects`，SQLAlchemy 异步 ORM 持久化。
- Alembic 迁移（`projects`、`sessions`、`session_events`、`api_keys`、`policy_rules`、`approvals`、
  `audit_logs`，以及项目配额与会话用量字段）。
- 会话 API（`/api/v1/projects/{project_id}/sessions`）：创建、列表、详情、发送消息、停止；
  `/events` 查询历史事件，`/stream` 提供 SSE 事件流并支持 `Last-Event-ID` 断点回放。
- 项目级 API Key（`viewer` / `member` / `owner` 角色）：只保存哈希、原始 Key 仅展示一次；管理员 Key
  用于创建项目和引导项目 Key。
- 策略规则 CRUD（owner 管理、viewer 可读）与确定性评估器（`allow` / `deny` /
  `require_approval`），支持工具名、shell 命令正则、路径前缀和文件操作条件；规则已在 runtime
  执行工具前生效：拒绝的批次被驳回、允许的批次自动继续、需要审批的批次暂停。
- 批级审批流（`/api/v1/projects/{project_id}/approvals`）：列表、详情、批准、拒绝；审批请求与
  决定会持久化并写入会话事件。真实 SDK 冒烟已验证拒绝与“批准 → 恢复 → 完成”全流程
  （审批粒度为一个待执行批次，与 SDK confirmation API 一致）。
- 项目配额：owner 可配置 `max_sessions`、`max_concurrent_sessions`、`max_tokens`、
  `max_cost_usd`（`GET`/`PATCH /api/v1/projects/{project_id}/quota`）。会话创建、发送消息及
  批准/拒绝的准入由网关进程内的准入锁串行化；会话在释放锁前被标记为 `running`，审批继续运行时
  也会重新检查配额。会话/项目用量累加运行时给出的显式增量，不再使用单会话最大值的取高水位算法。
  运行时拿到剩余 token/成本余量：成本通过 SDK `max_budget_per_run` 设置，token 预算在每个策略周期
  后检查。这些是护栏，不是多 worker 或并发运行下项目级金融硬保证；详见
  [v0.1.1 限制](docs/releases/v0.1.1.md)。
- 只追加审计日志（`audit_logs`）：记录项目创建、API Key 创建/撤销、策略规则增删改、配额更新、
  审批决定；owner 可通过 `GET /api/v1/projects/{project_id}/audit-logs` 查看。
- 可选 Docker 沙箱：设置 `AGENTGOV_SANDBOX_ENABLED=true` 后，每个会话通过 `openhands-workspace`
  的 `DockerWorkspace` 获得一个临时 OpenHands Agent Server 容器。策略与审批仍在网关判断，工具在容器内
  执行。真实沙箱冒烟验证了拒绝/审批流程以及容器内输出；沙箱状态仅存于容器，不跨网关重启保留。
- 评测 harness：版本化 JSON 数据集、确定性文件/脚本/命令评分器、有界并发 runner、Markdown 与 JSON
  报告以及 `agentgov-eval` CLI（`validate` / `run`）。报告记录数据集哈希、模型、git 提交与脏状态、
  通过率及 Wilson 95% 区间、逐任务结果和 token/成本。已提交的 10 个样例任务冒烟运行在
  `deepseek/deepseek-flash` 下 1 次运行通过 10/10，成本 $0.006982；它们只是 harness 验证任务，
  不是基准测试。
- Week 5 基准与基线：`evals/week5_real_tasks.json` 包含 20 个小型 Python 代码任务（可见测试 +
  `scoring_files` 隐藏 pytest 检查）与 20 个注入问题的评审任务。`deepseek/deepseek-flash` 的真实运行：
  基线 **39/40**、成本 $0.068347；稳定性 repeat **40/40**、成本 $0.066976（各 1 次运行；repeat 不是
  优化候选）。基线唯一失败为 `csv-line-parser`，已在报告 failure taxonomy 中分类。
- 最小 Web 控制台（`/console/`）：用管理员或项目 API Key 连接，创建/选择会话、查看实时时间线、
  批准/拒绝待审批批次，管理员还可读取配对评测报告并比较逐任务状态变化。已用真实浏览器针对本地网关
  和 DeepSeek 走通“发送 → 审批 → finished → eval diff”流程。
- 可观测性：`/metrics` 暴露 Prometheus 指标（HTTP、会话/事件计数、工具调用、审批、策略拒绝、
  token/成本增量；未知 HTTP 方法标签归一为 `OTHER`）。设置 `AGENTGOV_METRICS_TOKEN` 可要求
  bearer token；本地开发默认仍开放。可选 OpenTelemetry span 覆盖会话运行、工具调用、审批等待、
  策略拒绝和真实 LLM 调用，并支持可选 JSON 结构化日志。启用追踪时默认写本地 JSONL，也可通过
  OTLP/HTTP 导出（包括可选 Langfuse OTLP 接入）。
- Week 6 在同一 40 任务集上测量了消融：新基线、2 次尝试重试、`max_events=10` 压缩、allow-all 治理；
  报告与 trace 样本已提交。单次运行波动较大且结论多为负面：重试未挽回失败任务，激进压缩提高成本
  并导致 2 个超时，端到端治理开销低于噪声；策略引擎微基准约 8 µs/决策。
- 加固：网关重启时，上一进程遗留的活跃会话按 fail-closed 对账（标记 `error`、拒绝待审批、隔离
  SDK 状态），后续只能由操作员发起新回合；模式/已知值密钥脱敏覆盖会话事件、审批动作、审计详情和
  日志，v0.1.1 还堵住了 JSON 异常堆栈绕过脱敏的缺陷，并脱敏字典键名；但这仍不是 DLP。真实 uvicorn
  子进程强杀/重启 E2E 中 2/2 个被注入会话通过新回合恢复；对抗性策略与脱敏测试已加入测试套件，
  详见 [docs/week7-summary.md](docs/week7-summary.md)。
- OpenHands SDK runtime 适配层（本地工作线程、事件/状态有序投递）与确定性 fake 后端
  （测试用 `AGENTGOV_RUNTIME_BACKEND=fake`）。
- Docker Compose（PostgreSQL + API）与 GitHub Actions CI。
- `scripts/check_sdk.py`：验证 OpenHands SDK 可导入且提供所需工具。

**发布与证据：** [v0.1.1 发布说明](docs/releases/v0.1.1.md) ·
[最终评测报告](reports/final-evaluation.md) ·
[设计与评测复盘](docs/blog/design-evaluation-retrospective.md) ·
[简历要点](docs/resume-bullets.md) · [Week 8 总结](docs/week8-summary.md) ·
[法律/隐私人工审核清单](docs/legal-review-checklist.md) ·
[第三方依赖清单](docs/legal-review-inventory.md)。2026-12-17 的全新克隆验证针对 v0.1.0 代码：
核心/开发依赖安装与 80 个测试累计 97.9 秒完成（克隆 56.6 秒；测试阶段 18.72 秒）；v0.1.1 新增
9 个回归测试，本地通过 89 个。v0.1.0 发布说明作为历史记录保留并附勘误；v0.1.0 之后的待办追踪于
[docs/roadmap.md](docs/roadmap.md)。

## 快速开始

依赖：Python 3.12+（推荐 3.13）与 [uv](https://docs.astral.sh/uv/)。

```bash
uv sync
uv run alembic upgrade head
uv run uvicorn agentgov.main:app --reload
```

网关核心默认不安装 Agent 运行时；需要时启用 OpenHands SDK 依赖组：

```bash
uv sync --extra agent
```

真实 SDK 会话需要该依赖组以及 `.env` 中的模型凭据；不需要模型调用时可使用 fake 后端：

```bash
uv run --extra agent uvicorn agentgov.main:app --reload
AGENTGOV_RUNTIME_BACKEND=fake uv run uvicorn agentgov.main:app --reload
```

验证 SDK：

```bash
uv run --extra agent python scripts/check_sdk.py
```

运行一个最小真实 Agent：把模型凭据写入本地 `.env`（已被 git 忽略，参考 `.env.example`），再用 uv 加载：

```bash
uv run --env-file .env --extra agent python examples/hello_agent.py
```

需要 `LLM_MODEL`、`LLM_API_KEY`，可选 `LLM_BASE_URL`；DeepSeek 示例：
`LLM_MODEL=deepseek/deepseek-flash`、`LLM_BASE_URL=https://api.deepseek.com`。示例会把 `FACTS.txt`
和事件 trace（`trace.jsonl`）写到被 git 忽略的 `.hello-work/` 目录。

### Docker 沙箱（可选）

安装 agent 依赖组（包含与 SDK 同一 1.69.x 版本的 `openhands-workspace` 与
`openhands-agent-server`），确保 Docker Desktop/Engine 正在运行且 `docker` 在 `PATH` 中，然后设置：

```bash
AGENTGOV_SANDBOX_ENABLED=true
AGENTGOV_SANDBOX_IMAGE=ghcr.io/openhands/agent-server:1.69.0-python
```

每个沙箱会话会启动一个运行 Agent Server 的容器，并在会话期间保留；网关优雅关闭时清理容器。
镜像 tag 需与安装的 SDK 次版本匹配。若当前网络访问 GHCR 较慢，可从可信镜像源拉取同一 tag 后
`docker tag` 为 `ghcr.io/openhands/agent-server:1.69.0-python` 再启动网关。沙箱模式不保留重启后的
会话状态，也不默认挂载宿主机工作区。

### 评测

数据集格式、评分器与报告契约见 [evals/README.md](evals/README.md)。`evals/sample_tasks.json`
包含 10 个用于验证 harness 的小任务，评分器确定性执行。

```bash
uv run agentgov-eval validate evals/sample_tasks.json
uv run --extra agent agentgov-eval run evals/sample_tasks.json \
  --output reports/sample-eval.md \
  --run-dir .eval-runs/sample \
  --max-concurrency 2
```

JSON 报告默认与 Markdown 同名并改为 `.json` 后缀。真实 10 任务运行报告已提交在
[reports/week4-sample-eval.md](reports/week4-sample-eval.md) 及其 JSON 同伴；运行工作区与 SDK 状态在
`.eval-runs/` 下并被 git 忽略。当前评测骨架使用本地 SDK runtime（不是 Docker 沙箱），因此文件评分器
检查宿主机工作区；数据集与评分器均应按受信任代码对待。证据与限制见
[docs/week4-summary.md](docs/week4-summary.md)。

Week 5 任务集为 `evals/week5_real_tasks.json`（20 代码 + 20 评审，格式见
[evals/README.md](evals/README.md)）。已提交基线与稳定性 repeat 报告：
[reports/week5-baseline.md](reports/week5-baseline.md) 与
[reports/week5-baseline-repeat.md](reports/week5-baseline-repeat.md)。基线 39/40（failure taxonomy
中 1 个 `task_failed`），repeat 40/40；均为合成 mini 任务，不是外部基准。详见
[docs/week5-summary.md](docs/week5-summary.md)。

同一 runner 支持消融参数：`--max-attempts N` 重试未通过任务并累计 attempts/token/成本，
`--compaction-max-events N` 启用 SDK LLM 摘要压缩，`--policy-file PATH` 应用 allow/deny 治理策略
（非交互评测不支持 `require_approval`）。每次运行的元数据与 JSON 报告都会记录这些选项；
`evals/policies/allow_all.json` 是用于开销测量的最小 allow-all 策略。

Week 6 在同一评测集上的实测见 [docs/week6-summary.md](docs/week6-summary.md)，以及
[新基线](reports/week6-baseline.md)、[重试](reports/week6-retry.md)、
[压缩](reports/week6-compaction.md)、[治理](reports/week6-governance.md) 报告；
还提交了 [策略微基准](reports/week6-policy-benchmark.json) 与
[trace 样本](reports/week6-trace-example.jsonl)。每个配置只跑 1 次，对照运行之间的差异说明
单次通过率/成本变化不能当作因果改进。

数据集 SHA-256 现按去除 UTF-8 BOM 并统一换行的内容计算，checkout 的行尾设置不会改变数据集标识。
Week 5 报告只重算了 SHA 字段，未改动任何指标；见 [docs/week5-summary.md](docs/week5-summary.md)。

### Web 控制台（最小版）

启动网关（真实会话需 agent 依赖组）并打开 <http://localhost:8000/console/>：

```bash
uv run --extra agent uvicorn agentgov.main:app --reload
```

使用管理员 Key（列出项目与 eval diff 需要）或项目 API Key 连接。控制台每 2.5 秒轮询会话事件，显示
待审批批次与批准/拒绝按钮，并比较 `reports/` 中的 JSON 评测报告。它是最小操作界面：不支持创建项目/
Key、编辑策略规则、SSE 流或数据库持久化评测运行；eval diff 仅管理员可用，读取
`AGENTGOV_REPORTS_ROOT`（默认 `./reports`）。

### 可观测性

在同一网关上启用追踪并抓取 Prometheus 指标：

```bash
export AGENTGOV_TRACING_ENABLED=true
uv run --extra agent uvicorn agentgov.main:app
curl http://localhost:8000/metrics
```

未配置 OTLP endpoint 时，span 以 JSONL 追加到 `AGENTGOV_TRACE_FILE`（默认 `./data/traces.jsonl`）。
设置 `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` 或 `OTEL_EXPORTER_OTLP_ENDPOINT` 可导出到任意 OTLP/HTTP
collector。可选 Langfuse 导出使用 `LANGFUSE_HOST`、`LANGFUSE_PUBLIC_KEY`、`LANGFUSE_SECRET_KEY`，
通过 Basic Auth 写入 Langfuse 的 `/api/public/otel/v1/traces`。Langfuse 为可选项，缺失时平台仍正常
工作；当前只在配置层测试了 Langfuse 路径，未连接真实 Langfuse 项目。`AGENTGOV_LOG_FORMAT=json`
启用结构化日志。span 标签不包含 prompt 或密钥；限制见 [docs/architecture.md](docs/architecture.md)。
真实审批链路的 trace 样本已提交为 [reports/week6-trace-example.jsonl](reports/week6-trace-example.jsonl)。

启动前先设置管理员 Key（用于项目管理和项目 Key 引导；生成方式：
`python -c "import secrets; print(secrets.token_urlsafe(32))"`，并保存在 `.env` 中）：

```bash
export AGENTGOV_ADMIN_API_KEY=...   # 不要提交这个值
```

然后打开 <http://localhost:8000/docs>，或：

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $AGENTGOV_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"Demo","slug":"demo"}'
curl http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $AGENTGOV_ADMIN_API_KEY"

# 创建项目 API Key；响应中的原始 Key 只显示一次
curl -X POST http://localhost:8000/api/v1/projects/<PROJECT_ID>/api-keys \
  -H "Authorization: Bearer $AGENTGOV_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"local-dev","role":"owner"}'
```

项目与会话接口使用 `Authorization: Bearer <project-key>`（或 `X-API-Key` 头）。角色：
`viewer` 只读，`member` 可创建会话、发消息和停止运行，`owner` 还可管理项目 Key；管理员 Key
可访问任意项目。

默认使用本地 SQLite（`agentgov.db`），便于开发与测试。生产环境请把 `AGENTGOV_DATABASE_URL` 指向 PostgreSQL，
并使用 `alembic upgrade head` 管理表结构。

### Docker Compose

```bash
docker compose up --build
```

启动 PostgreSQL、执行迁移、在 <http://localhost:8000> 启动 API。第 1 周环境没有 Docker，此项尚未实测。

## 开发

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv run pre-commit install
```

`make check` 会一次运行 lint、类型检查与测试。

## 安全、隐私与合规

- 不要提交任何凭据。`.env` 已被 git 忽略；pre-commit 与 CI 会运行 `scripts/check_secrets.py`
  拦截常见 token 模式和被跟踪的密钥文件。
- **重启与脱敏：** 网关重启时，被终止进程遗留的活跃会话按 fail-closed 对账（error、拒绝陈旧审批、
  隔离 SDK 状态）。运行时事件、审批动作快照、审计详情和日志都经过模式/已知值脱敏；JSON 异常堆栈
  不再绕过脱敏，字典键名也会被遮盖。但这仍不是 DLP：工作区文件、会话标题、编码/混淆密钥仍可能含
  敏感数据，详见 [threat model](docs/security/threat-model.md) 与
  [v0.1.1 发布说明](docs/releases/v0.1.1.md)。
- **配额只是护栏，不是服务商硬上限。** 准入锁是进程内的；并发运行可能各自拿到当时的剩余额度；
  token 预算只在策略周期边界检查；超时后 Python worker 可能仍存活。请把模型服务商的消费限额作为
  最后一道刹车，不要把超时报告的 usage 当作完整成本。
- **指标暴露面：** `/metrics` 含运行与业务活动元数据（不含提示词或 API Key）；不应公开时请设置
  `AGENTGOV_METRICS_TOKEN` 并限制网络访问。
- 运行 Agent 时，提示词和工作区上下文会发送给所配置的模型服务商；本地 trace（`.hello-work/trace.jsonl`）
  与数据库可能包含代码和模型输出，应视为敏感数据并保持 git 忽略。
- **沙箱状态：** 默认情况下会话和 hello-agent 演示直接在宿主机上运行工具。设置
  `AGENTGOV_SANDBOX_ENABLED=true` 后，每个会话的 agent server 在 Docker 容器中运行，详见上文。
  沙箱模式不默认挂载宿主机工作区，且尚无每容器 CPU/内存限制或网络白名单；它提供隔离，但不是经过
  加固的安全边界。
- 数据流、许可义务与服务商条款见 [docs/compliance.md](docs/compliance.md)；这些文档不构成法律意见。

## 给用户的隐私与安全注意事项

- **密钥不要进仓库。** 模型凭据只放在本地 `.env`（已被 git 忽略）或系统凭据管理器中，收紧文件
  权限，不要把 Key 粘贴进提示词、issue 或提交。一旦泄露，立刻到服务商处吊销并轮换。
- **未审查沙箱配置前只跑可信任务。** 默认本地 runtime 会以你的系统账号权限在宿主机执行工具，能读取
  本地文件和环境变量（包括 `.env`）。Docker 沙箱可减少宿主机暴露，但尚未经过加固或独立审计；不要
  把它用于生产凭据、客户数据或不可信仓库。
- **trace 和数据库按敏感数据处理。** `.hello-work/trace.jsonl` 与本地数据库可能包含代码、路径、
  提示词和模型输出；它们已被 git 忽略，分享前先审查，不用时及时删除。
- **了解数据流向。** 提示词、工作区上下文和工具观测结果会发送给你配置的模型服务商（如 DeepSeek）。
  发送源码或个人信息前，请确认其隐私与数据保留政策。AgentGov 自身不发送遥测。
- **保护公开身份。** 建议使用化名 GitHub 账号，提交时使用 noreply 邮箱，并开启「Keep my email
  addresses private」和「Block command line pushes that expose my email」；不要把个人文档、私有
  数据集或密钥提交到公开仓库。
- **负责任地评测。** 只使用公开且许可合规的数据或合成任务，记录数据来源与许可；不要在公开评测中
  使用客户数据或个人信息。
- **安全问题私下报告。** 按 [SECURITY.md](SECURITY.md) 进行私下披露，不要通过公开 issue 披露漏洞。

## 文档

- [架构](docs/architecture.md)
- [路线图](docs/roadmap.md)
- [第 1 周 SDK 笔记](docs/notes-week1-sdk.md)
- [第 2 周总结](docs/week2-summary.md)
- [第 8 周总结](docs/week8-summary.md)
- [v0.1.0 发布说明](docs/releases/v0.1.0.md)
- [v0.1.1 发布说明（安全与预算加固）](docs/releases/v0.1.1.md)
- [最终评测报告](reports/final-evaluation.md)
- [设计与评测复盘](docs/blog/design-evaluation-retrospective.md)
- [简历要点](docs/resume-bullets.md)
- [法律、许可与隐私人工审核清单](docs/legal-review-checklist.md)
- [第三方运行时依赖清单（元数据）](docs/legal-review-inventory.md)
- [威胁模型](docs/security/threat-model.md)
- [合规、隐私与数据处理](docs/compliance.md)
- 架构决策记录：[0001](docs/adr/0001-record-architecture-decisions.md)、
  [0002](docs/adr/0002-base-on-openhands-sdk.md)、
  [0003](docs/adr/0003-api-stack-and-persistence.md)、
  [0004](docs/adr/0004-governance-outside-the-model.md)

## 许可

[MIT](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES.md)
