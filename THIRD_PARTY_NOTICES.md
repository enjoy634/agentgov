# Third-party notices

AgentGov is distributed under the MIT License (see `LICENSE`). It depends on open-source packages
that are licensed separately. This file is informational; it does not change any dependency's
license. When redistributing source releases, container images, or binaries that bundle
dependencies, include the required copyright and license notices for each dependency.

Direct runtime dependencies (declared licenses read from installed package metadata on
2026-12-17; metadata has not been independently reconciled with every license file):

| Package | License |
|---|---|
| alembic | MIT |
| aiosqlite | MIT |
| asyncpg | Apache-2.0 |
| fastapi | MIT |
| opentelemetry-api | Apache-2.0 |
| opentelemetry-exporter-otlp-proto-http | Apache-2.0 |
| opentelemetry-sdk | Apache-2.0 |
| pydantic-settings | MIT |
| prometheus-client | Apache-2.0 AND BSD-2-Clause |
| sqlalchemy | MIT |
| sse-starlette | BSD-3-Clause |
| uvicorn | BSD-3-Clause |
| openhands-sdk (optional `agent` extra) | MIT — see note below |
| openhands-tools (optional `agent` extra) | MIT — see note below |
| openhands-workspace (optional `agent` extra) | MIT — see note below |
| openhands-agent-server (optional `agent` extra) | MIT — see note below |

Transitive runtime packages of note: `pydantic` (MIT), `starlette` (BSD-3-Clause), and
`litellm` (MIT, used via the OpenHands SDK).

Development tools (pytest, ruff, mypy, pre-commit, httpx, and others) are used under their own
licenses and are not part of the runtime distribution.

This table is an **engineering inventory, not a legal review**. A broader, generated inventory of
the resolved core and optional-`agent` dependency closures is in
[docs/legal-review-inventory.md](docs/legal-review-inventory.md); it flags entries with missing
license metadata or compound/custom/copyleft terms. Before redistributing a bundle that contains
these dependencies, a human must verify actual license files, include required notices, and check
service terms for real-model, OTLP, and Langfuse use. See
[docs/legal-review-checklist.md](docs/legal-review-checklist.md).

## OpenHands Software Agent SDK

The four OpenHands packages used by the optional `agent` extra are published from the same
upstream repository (<https://github.com/OpenHands/software-agent-sdk>). The repository and the
earlier project note identify it as MIT-licensed. The installed 1.69.0 distribution metadata for
these packages does not carry a license field, so this attribution is based on the upstream
repository and must be confirmed against the pinned source before redistribution.

The upstream MIT license text is:

```text
MIT License

Copyright (c) 2026 OpenHands contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Source: <https://github.com/OpenHands/software-agent-sdk/blob/main/LICENSE>
