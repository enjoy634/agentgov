# AgentGov

[![CI](https://github.com/enjoy634/agentgov/actions/workflows/ci.yml/badge.svg)](https://github.com/enjoy634/agentgov/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**面向代码 Agent 的开源执行治理与评测平台。**

> 独立项目声明：AgentGov 与 OpenHands、DeepSeek、GitHub 不存在隶属或背书关系，
> 相关名称仅用于标识所使用的上游 SDK 与服务。

AgentGov 构建在 [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) 之上，
补齐团队让 Agent 接触真实仓库前所需要的平台能力：项目隔离、基于确定性策略的工具控制、人工审批、
配额、审计日志，以及可复现的评测对比。

> **当前状态：第 1 周脚手架。** 接口刻意保持很小，按周迭代；详见 [docs/roadmap.md](docs/roadmap.md)。
> 本文档不声称任何尚未实现的能力。

## 为什么做这个项目

- Agent 会执行 shell、改文件、访问网络。写在提示词里的约束只是建议，AgentGov 在执行路径里强制执行并留下审计记录。
- “Demo 能跑”不是证据。AgentGov 提供评测 Runner 与基线对比，让模型、提示词、策略的改动可以被度量。
- 基于宽松许可（MIT）的 Python Agent 运行时，而不是闭源 harness。

## 当前可用

- FastAPI 服务：`/healthz`、`/readyz`（含数据库检查）。
- `POST /api/v1/projects`、`GET /api/v1/projects`，SQLAlchemy 异步 ORM 持久化。
- Alembic 迁移（`projects` 表）。
- Docker Compose（PostgreSQL + API）与 GitHub Actions CI。
- `scripts/check_sdk.py`：验证 OpenHands SDK 可导入且提供所需工具。

计划中（见 [docs/roadmap.md](docs/roadmap.md)）：会话与 SSE 事件流、策略引擎与审批网关、API Key / RBAC、
配额与审计、评测 Runner、可观测性、Web 控制台。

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

打开 <http://localhost:8000/docs>，或：

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d '{"name":"Demo","slug":"demo"}'
curl http://localhost:8000/api/v1/projects
```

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
- 运行 Agent 时，提示词和工作区上下文会发送给所配置的模型服务商；本地 trace（`.hello-work/trace.jsonl`）
  与数据库可能包含代码和模型输出，应视为敏感数据并保持 git 忽略。
- **当前限制：** 本地 hello-agent 演示直接在宿主机上运行工具，尚无沙箱（第 3 周计划中）。目前只应
  用于可信任务和非敏感仓库。
- 数据流、许可义务与服务商条款见 [docs/compliance.md](docs/compliance.md)；这些文档不构成法律意见。

## 文档

- [架构](docs/architecture.md)
- [路线图](docs/roadmap.md)
- [第 1 周 SDK 笔记](docs/notes-week1-sdk.md)
- [威胁模型](docs/security/threat-model.md)
- [合规、隐私与数据处理](docs/compliance.md)
- 架构决策记录：[0001](docs/adr/0001-record-architecture-decisions.md)、
  [0002](docs/adr/0002-base-on-openhands-sdk.md)、
  [0003](docs/adr/0003-api-stack-and-persistence.md)、
  [0004](docs/adr/0004-governance-outside-the-model.md)

## 许可

[MIT](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES.md)
