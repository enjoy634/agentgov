from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import Project, Session
from agentgov.repositories.quotas import (
    aggregate_usage,
    count_active_sessions,
    count_sessions,
)


class QuotaExceededError(RuntimeError):
    """Raised when a project quota would be exceeded."""


async def enforce_session_creation(db: AsyncSession, *, project: Project) -> None:
    if project.max_sessions is None:
        return
    if await count_sessions(db, project_id=project.id) >= project.max_sessions:
        raise QuotaExceededError(f"Project session quota exceeded (max {project.max_sessions}).")


async def enforce_run_start(db: AsyncSession, *, project: Project, session: Session) -> None:
    if project.max_concurrent_sessions is not None:
        active = await count_active_sessions(
            db, project_id=project.id, exclude_session_id=session.id
        )
        if active >= project.max_concurrent_sessions:
            raise QuotaExceededError(
                f"Project concurrency quota exceeded "
                f"(max {project.max_concurrent_sessions} concurrent sessions)."
            )
    total_tokens, total_cost = await aggregate_usage(db, project_id=project.id)
    if project.max_tokens is not None and total_tokens >= project.max_tokens:
        raise QuotaExceededError(f"Project token quota exceeded (max {project.max_tokens}).")
    if project.max_cost_usd is not None and total_cost >= project.max_cost_usd:
        raise QuotaExceededError(f"Project cost quota exceeded (max ${project.max_cost_usd}).")
