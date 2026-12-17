# Third-party runtime inventory (manual-review aid)

Generated 2026-12-17 from installed distribution metadata in the project
environment. It covers the dependency closure of `project.dependencies` and
`project.optional-dependencies.agent`; it excludes the dev dependency group.

**This is not a legal opinion or a verified attribution file.** The license column is
what the package metadata declares (License-Expression, then License, then License
classifiers). It is not reconciled with each package's license files, notices, or
source repository. `NOASSERTION` and flagged entries need human review. Reproduce with:

```powershell
uv run --no-sync python scripts/third_party_inventory.py --output docs/legal-review-inventory.md
```

- Core runtime closure: **37** packages.
- Optional `agent` extra closure: **170** packages.
- Union: **172** packages.

| Package | Version | Scope | Declared license (metadata) | Review flags |
|---|---|---|---|---|
| `agent-client-protocol` | 1.0.0 | transitive (agent extra) | NOASSERTION | no license metadata |
| `aiofiles` | 25.1.0 | transitive (agent extra) | Apache-2.0 | — |
| `aiohappyeyeballs` | 2.7.1 | transitive (agent extra) | PSF-2.0 | — |
| `aiohttp` | 3.14.5 | transitive (agent extra) | Apache-2.0 AND MIT | compound/choice of license |
| `aiosignal` | 1.4.0 | transitive (agent extra) | Apache 2.0 | — |
| `aiosqlite` | 0.22.1 | direct core runtime | MIT License | — |
| `alembic` | 1.20.1 | direct core runtime | MIT | — |
| `annotated-doc` | 0.0.7 | transitive (agent extra) | MIT | — |
| `annotated-types` | 0.8.0 | transitive (agent extra) | MIT | — |
| `anthropic` | 0.125.0 | transitive (agent extra) | MIT | — |
| `anyio` | 4.16.0 | transitive (agent extra) | MIT | — |
| `asyncpg` | 0.32.0 | direct core runtime | Apache-2.0 | — |
| `attrs` | 26.1.0 | transitive (agent extra) | MIT | — |
| `authlib` | 1.9.11 | transitive (agent extra) | BSD-3-Clause | — |
| `beautifulsoup4` | 4.15.0 | transitive (agent extra) | MIT License | — |
| `binaryornot` | 0.6.0 | transitive (agent extra) | MIT | — |
| `blake3` | 1.0.12 | transitive (agent extra) | CC0-1.0 OR Apache-2.0 | compound/choice of license |
| `boto3` | 1.44.23 | transitive (agent extra) | Apache-2.0 | — |
| `botocore` | 1.44.23 | transitive (agent extra) | Apache-2.0 | — |
| `browser-use` | 0.11.13 | transitive (agent extra) | MIT License | — |
| `browser-use-sdk` | 3.15.0 | transitive (agent extra) | MIT | — |
| `bubus` | 1.5.6 | transitive (agent extra) | MIT License | — |
| `cachetools` | 8.0.5 | transitive (agent extra) | MIT | — |
| `cdp-use` | 1.4.5 | transitive (agent extra) | MIT | — |
| `certifi` | 2026.11.20 | transitive (agent extra) | MPL-2.0 | copyleft/weak-copyleft terms |
| `cffi` | 2.1.1 | transitive (agent extra) | MIT-0 | — |
| `charset-normalizer` | 3.5.3 | transitive (agent extra) | MIT | — |
| `click` | 8.5.1 | transitive (agent extra) | BSD-3-Clause | — |
| `cloudpickle` | 3.1.3 | transitive (agent extra) | BSD-3-Clause | — |
| `colorama` | 0.4.6 | transitive (agent extra) | BSD License | — |
| `cryptography` | 51.0.1 | transitive (agent extra) | Apache-2.0 OR BSD-3-Clause | compound/choice of license |
| `deprecation` | 2.1.0 | transitive (agent extra) | Apache 2 | — |
| `distro` | 1.9.0 | transitive (agent extra) | Apache License, Version 2.0 | — |
| `docker` | 7.2.0 | transitive (agent extra) | Apache-2.0 | — |
| `docstring-parser` | 0.18.0 | transitive (agent extra) | MIT | — |
| `fakeredis` | 2.41.0 | transitive (agent extra) | BSD-3-Clause | — |
| `fastapi` | 0.168.0 | direct core runtime | MIT | — |
| `fastmcp` | 4.2.9 | transitive (agent extra) | Apache-2.0 | — |
| `fastmcp-slim` | 4.2.9 | transitive (agent extra) | Apache-2.0 | — |
| `fastuuid` | 0.14.0 | transitive (agent extra) | BSD License | — |
| `filelock` | 4.5.3 | transitive (agent extra) | MIT | — |
| `frozenlist` | 1.8.0 | transitive (agent extra) | Apache-2.0 | — |
| `fsspec` | 2026.9.0 | transitive (agent extra) | BSD-3-Clause | — |
| `func-timeout` | 4.3.5 | transitive (agent extra) | LGPLv2 | copyleft/weak-copyleft terms |
| `google-api-core` | 2.46.1 | transitive (agent extra) | Apache 2.0 | — |
| `google-api-python-client` | 2.204.1 | transitive (agent extra) | Apache 2.0 | — |
| `google-auth` | 2.63.5 | transitive (agent extra) | Apache 2.0 | — |
| `google-auth-httplib2` | 0.4.4 | transitive (agent extra) | Apache 2.0 | — |
| `google-auth-oauthlib` | 1.5.0 | transitive (agent extra) | Apache 2.0 | — |
| `google-genai` | 1.75.0 | transitive (agent extra) | Apache-2.0 | — |
| `googleapis-common-protos` | 1.76.0 | transitive (agent extra) | Apache-2.0 | — |
| `groq` | 1.7.0 | transitive (agent extra) | Apache-2.0 | — |
| `grpcio` | 1.86.0 | transitive (agent extra) | Apache-2.0 | — |
| `h11` | 0.16.0 | transitive (agent extra) | MIT | — |
| `hf-xet` | 1.8.2 | transitive (agent extra) | Apache-2.0 | — |
| `httpcore` | 1.0.9 | transitive (agent extra) | BSD-3-Clause | — |
| `httpcore2` | 2.18.1 | transitive (agent extra) | BSD-3-Clause | — |
| `httplib2` | 0.32.1 | transitive (agent extra) | MIT | — |
| `httpx` | 0.29.0 | transitive (agent extra) | BSD-3-Clause | — |
| `httpx2` | 2.18.1 | transitive (agent extra) | BSD-3-Clause | — |
| `huggingface-hub` | 1.33.0 | transitive (agent extra) | Apache-2.0 | — |
| `idna` | 3.22 | transitive (agent extra) | BSD-3-Clause | — |
| `importlib-metadata` | 8.9.0 | transitive (agent extra) | Apache-2.0 | — |
| `inquirerpy` | 0.3.4 | transitive (agent extra) | MIT | — |
| `jinja2` | 3.1.6 | transitive (agent extra) | BSD License | — |
| `jiter` | 0.19.0 | transitive (agent extra) | MIT | — |
| `jmespath` | 1.1.0 | transitive (agent extra) | MIT | — |
| `joserfc` | 1.8.0 | transitive (agent extra) | BSD-3-Clause | — |
| `json-repair` | 0.64.10 | transitive (agent extra) | MIT | — |
| `jsonschema` | 4.26.0 | transitive (agent extra) | MIT | — |
| `jsonschema-specifications` | 2025.9.1 | transitive (agent extra) | MIT | — |
| `libtmux` | 0.70.0 | transitive (agent extra) | MIT | — |
| `litellm` | 1.108.31 | transitive (agent extra) | MIT | — |
| `lmnr` | 0.7.67 | transitive (agent extra) | Apache-2.0 | — |
| `lmnr-claude-code-proxy` | 0.2.1 | transitive (agent extra) | LicenseRef-Proprietary | custom/proprietary license reference |
| `lxml` | 6.2.1 | transitive (agent extra) | BSD-3-Clause | — |
| `mako` | 1.4.3 | transitive (agent extra) | MIT | — |
| `markdown-it-py` | 4.3.0 | transitive (agent extra) | MIT License | — |
| `markdownify` | 1.2.4 | transitive (agent extra) | MIT License | — |
| `markupsafe` | 3.0.4 | transitive (agent extra) | BSD-3-Clause | — |
| `mcp` | 2.3.0 | transitive (agent extra) | MIT | — |
| `mcp-types` | 2.3.0 | transitive (agent extra) | MIT | — |
| `mdurl` | 0.1.2 | transitive (agent extra) | MIT License | — |
| `multidict` | 7.2.1 | transitive (agent extra) | Apache-2.0 | — |
| `oauthlib` | 4.0.1 | transitive (agent extra) | BSD-3-Clause | — |
| `ollama` | 0.6.5 | transitive (agent extra) | MIT | — |
| `openai` | 2.54.0 | transitive (agent extra) | Apache-2.0 | — |
| `openhands-agent-server` | 1.69.0 | direct agent extra | NOASSERTION | no license metadata |
| `openhands-sdk` | 1.69.0 | direct agent extra | NOASSERTION | no license metadata |
| `openhands-tools` | 1.69.0 | direct agent extra | NOASSERTION | no license metadata |
| `openhands-workspace` | 1.69.0 | direct agent extra | NOASSERTION | no license metadata |
| `opentelemetry-api` | 1.46.1 | direct core runtime | Apache-2.0 | — |
| `opentelemetry-exporter-http-transport` | 0.67b1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-exporter-otlp-common` | 0.67b1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-exporter-otlp-proto-common` | 1.46.1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-exporter-otlp-proto-grpc` | 1.46.1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-exporter-otlp-proto-http` | 1.46.1 | direct core runtime | Apache-2.0 | — |
| `opentelemetry-instrumentation` | 0.67b1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-instrumentation-threading` | 0.67b1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-proto` | 1.46.1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-sdk` | 1.46.1 | direct core runtime | Apache-2.0 | — |
| `opentelemetry-semantic-conventions` | 0.67b1 | transitive (agent extra) | Apache-2.0 | — |
| `opentelemetry-semantic-conventions-ai` | 0.4.13 | transitive (agent extra) | Apache-2.0 | — |
| `orjson` | 3.13.0 | transitive (agent extra) | MPL-2.0 AND (Apache-2.0 OR MIT) | copyleft/weak-copyleft terms, compound/choice of license |
| `packaging` | 26.4 | transitive (agent extra) | Apache-2.0 OR BSD-2-Clause | compound/choice of license |
| `pfzy` | 0.3.4 | transitive (agent extra) | MIT | — |
| `pillow` | 13.0.0 | transitive (agent extra) | MIT-CMU | — |
| `platformdirs` | 4.14.10 | transitive (agent extra) | MIT | — |
| `portalocker` | 2.10.1 | transitive (agent extra) | BSD-3-Clause | — |
| `posthog` | 8.17.0 | transitive (agent extra) | MIT | — |
| `prometheus-client` | 0.27.0 | direct core runtime | Apache-2.0 AND BSD-2-Clause | compound/choice of license |
| `prompt-toolkit` | 3.0.53 | transitive (agent extra) | BSD License | — |
| `propcache` | 0.5.4 | transitive (agent extra) | Apache-2.0 | — |
| `proto-plus` | 1.29.0 | transitive (agent extra) | Apache 2.0 | — |
| `protobuf` | 7.37.0 | transitive (agent extra) | BSD-3-Clause | — |
| `psutil` | 7.2.2 | transitive (agent extra) | BSD-3-Clause | — |
| `pyasn1` | 0.6.5 | transitive (agent extra) | BSD-2-Clause | — |
| `pyasn1-modules` | 0.4.2 | transitive (agent extra) | BSD | — |
| `pycparser` | 3.12 | transitive (agent extra) | BSD-3-Clause | — |
| `pydantic` | 2.14.4 | transitive (agent extra) | MIT | — |
| `pydantic-core` | 2.50.5 | transitive (agent extra) | MIT | — |
| `pydantic-settings` | 2.16.4 | direct core runtime | MIT | — |
| `pygments` | 2.21.0 | transitive (agent extra) | BSD-2-Clause | — |
| `pyjwt` | 2.15.1 | transitive (agent extra) | MIT | — |
| `pyotp` | 2.12.5 | transitive (agent extra) | MIT | — |
| `pyparsing` | 3.3.3 | transitive (agent extra) | MIT | — |
| `pypdf` | 7.3.1 | transitive (agent extra) | BSD-3-Clause | — |
| `python-dateutil` | 2.9.0.post0 | transitive (agent extra) | Dual License | compound/choice of license |
| `python-docx` | 1.2.0 | transitive (agent extra) | MIT | — |
| `python-dotenv` | 1.2.4 | transitive (agent extra) | BSD-3-Clause | — |
| `python-frontmatter` | 1.3.0 | transitive (agent extra) | MIT | — |
| `python-json-logger` | 4.2.0 | transitive (agent extra) | BSD-2-Clause | — |
| `python-multipart` | 0.0.34 | transitive (agent extra) | Apache-2.0 | — |
| `pywin32` | 312 | transitive (agent extra) | PSF | — |
| `pyyaml` | 6.0.4 | transitive (agent extra) | MIT | — |
| `redis` | 8.2.0 | transitive (agent extra) | MIT | — |
| `referencing` | 0.37.0 | transitive (agent extra) | MIT | — |
| `regex` | 2026.12.10 | transitive (agent extra) | Apache-2.0 AND CNRI-Python | compound/choice of license |
| `reportlab` | 5.1.3 | transitive (agent extra) | BSD license (see license.txt for details), Copyright (c) 2000-2025, ReportLab Inc. | — |
| `requests` | 2.34.2 | transitive (agent extra) | Apache-2.0 | — |
| `requests-oauthlib` | 2.0.0 | transitive (agent extra) | ISC | — |
| `rich` | 15.0.0 | transitive (agent extra) | MIT | — |
| `rpds-py` | 2026.9.1 | transitive (agent extra) | MIT | — |
| `s3transfer` | 0.19.3 | transitive (agent extra) | Apache License 2.0 | — |
| `screeninfo` | 0.8.1 | transitive (agent extra) | MIT | — |
| `six` | 1.17.0 | transitive (agent extra) | MIT | — |
| `sniffio` | 1.3.1 | transitive (agent extra) | MIT OR Apache-2.0 | compound/choice of license |
| `sortedcontainers` | 2.4.0 | transitive (agent extra) | Apache 2.0 | — |
| `soupsieve` | 4.1.5 | transitive (agent extra) | MIT | — |
| `sqlalchemy` | 2.1.10 | direct core runtime | MIT | — |
| `sse-starlette` | 3.8.0 | direct core runtime | BSD-3-Clause | — |
| `starlette` | 1.10.0 | transitive (agent extra) | BSD-3-Clause | — |
| `tenacity` | 9.1.4 | transitive (agent extra) | Apache 2.0 | — |
| `tiktoken` | 0.14.0 | transitive (agent extra) | MIT License | — |
| `tokenizers` | 0.23.3 | transitive (agent extra) | Apache Software License | — |
| `tom-swe` | 1.0.3 | transitive (agent extra) | MIT | — |
| `tqdm` | 4.70.1 | transitive (agent extra) | MPL-2.0 AND MIT | copyleft/weak-copyleft terms, compound/choice of license |
| `tree-sitter` | 0.27.0 | transitive (agent extra) | MIT License | — |
| `tree-sitter-bash` | 0.25.1 | transitive (agent extra) | MIT | — |
| `truststore` | 0.10.5 | transitive (agent extra) | MIT | — |
| `typing-extensions` | 4.16.0 | transitive (agent extra) | PSF-2.0 | — |
| `typing-inspection` | 0.4.5 | transitive (agent extra) | MIT | — |
| `uritemplate` | 4.2.0 | transitive (agent extra) | BSD 3-Clause OR Apache-2.0 | compound/choice of license |
| `urllib3` | 2.8.0 | transitive (agent extra) | MIT | — |
| `uuid7` | 0.1.0 | transitive (agent extra) | MIT license | — |
| `uvicorn` | 0.56.0 | direct core runtime | BSD-3-Clause | — |
| `wcwidth` | 0.9.6 | transitive (agent extra) | MIT License | — |
| `websockets` | 16.1.1 | transitive (agent extra) | BSD-3-Clause | — |
| `wrapt` | 1.17.3 | transitive (agent extra) | BSD | — |
| `wsproto` | 1.3.2 | transitive (agent extra) | MIT | — |
| `yarl` | 1.25.1 | transitive (agent extra) | Apache-2.0 | — |
| `zipp` | 4.1.2 | transitive (agent extra) | MIT | — |

## Entries requiring particular attention

These are flags, not conclusions that a license is incompatible with your use. Review the
actual package source, license files, and the way it is used or distributed.

- `agent-client-protocol` 1.0.0: no license metadata.
- `aiohttp` 3.14.5: compound/choice of license.
- `blake3` 1.0.12: compound/choice of license.
- `certifi` 2026.11.20: copyleft/weak-copyleft terms.
- `cryptography` 51.0.1: compound/choice of license.
- `func-timeout` 4.3.5: copyleft/weak-copyleft terms.
- `lmnr-claude-code-proxy` 0.2.1: custom/proprietary license reference.
- `openhands-agent-server` 1.69.0: no license metadata.
- `openhands-sdk` 1.69.0: no license metadata.
- `openhands-tools` 1.69.0: no license metadata.
- `openhands-workspace` 1.69.0: no license metadata.
- `orjson` 3.13.0: copyleft/weak-copyleft terms; compound/choice of license.
- `packaging` 26.4: compound/choice of license.
- `prometheus-client` 0.27.0: compound/choice of license.
- `python-dateutil` 2.9.0.post0: compound/choice of license.
- `regex` 2026.12.10: compound/choice of license.
- `sniffio` 1.3.1: compound/choice of license.
- `tqdm` 4.70.1: copyleft/weak-copyleft terms; compound/choice of license.
- `uritemplate` 4.2.0: compound/choice of license.

Notes:

- The four `openhands-*` packages are published from the OpenHands software-agent-sdk
  repository. Their installed 1.69.0 metadata does not declare a license field; the
  project's THIRD_PARTY_NOTICES records the upstream MIT license, which should be
  confirmed against the source at the pinned version before redistribution.
- Some packages listed in the closure may be optional at runtime depending on which
  model providers, tools, or extras are actually used. The inventory is deliberately
  broader than a minimal code path rather than a list of proven-used packages.
- License metadata can be incomplete or ambiguous. This file must not be represented as
  a completed legal review or used as the sole basis for redistribution decisions.
