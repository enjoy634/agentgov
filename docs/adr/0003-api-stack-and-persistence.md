# 3. API stack and persistence

- Status: Accepted
- Date: 2026-12-14

## Context

We need a Python-first HTTP API with streaming events, asynchronous tool calls, durable session state,
and an easy local development path. Production deployments should use PostgreSQL; tests should not
require an external service.

## Decision

- **API:** FastAPI with Uvicorn; SSE for streaming (planned week 2).
- **ORM:** SQLAlchemy 2.x async; models portable across PostgreSQL and SQLite.
- **Persistence:** PostgreSQL in production and Docker Compose; SQLite in development/tests.
- **Migrations:** Alembic; production sets `AGENTGOV_AUTO_CREATE_TABLES=false` and runs `alembic upgrade head`.
- **Configuration:** `pydantic-settings` with the `AGENTGOV_` prefix and `.env` support.

## Consequences

- One language (plus minimal HTML/HTMX later) keeps the eight-week scope realistic.
- Portable column types avoid coupling the schema to PostgreSQL-only features; JSON columns and
  advisory locks will be introduced deliberately when needed.
- PostgreSQL-specific behavior (e.g., concurrency, partial indexes) must be verified in Compose or tests
  before relying on it.
