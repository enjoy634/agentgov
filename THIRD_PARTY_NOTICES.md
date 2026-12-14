# Third-party notices

AgentGov is distributed under the MIT License (see `LICENSE`). It depends on open-source packages
that are licensed separately. This file is informational; it does not change any dependency's
license. When redistributing source releases, container images, or binaries that bundle
dependencies, include the required copyright and license notices for each dependency.

Direct runtime dependencies (licenses checked from installed package metadata on 2026-12-14):

| Package | License |
|---|---|
| alembic | MIT |
| aiosqlite | MIT |
| asyncpg | Apache-2.0 |
| fastapi | MIT |
| pydantic | MIT |
| pydantic-settings | MIT |
| sqlalchemy | MIT |
| sse-starlette | BSD-3-Clause |
| uvicorn | BSD-3-Clause |
| openhands-sdk / openhands-tools (OpenHands Software Agent SDK) | MIT |
| litellm (used via the OpenHands SDK) | MIT |

Development tools (pytest, ruff, mypy, pre-commit, httpx, and others) are used under their own
licenses and are not part of the runtime distribution.

## OpenHands Software Agent SDK

The OpenHands Software Agent SDK is licensed under the MIT License:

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
