from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import Project, Session, SessionStatus

_ACTIVE_STATUSES = (
    SessionStatus.RUNNING.value,
    SessionStatus.WAITING_FOR_CONFIRMATION.value,
)


async def count_sessions(db: AsyncSession, *, project_id: str) -> int:
    value = await db.scalar(
        select(func.count()).select_from(Session).where(Session.project_id == project_id)
    )
    return int(value or 0)


async def count_active_sessions(
    db: AsyncSession,
    *,
    project_id: str,
    exclude_session_id: str | None = None,
) -> int:
    statement = (
        select(func.count())
        .select_from(Session)
        .where(
            Session.project_id == project_id,
            Session.status.in_(_ACTIVE_STATUSES),
        )
    )
    if exclude_session_id is not None:
        statement = statement.where(Session.id != exclude_session_id)
    value = await db.scalar(statement)
    return int(value or 0)


async def aggregate_usage(db: AsyncSession, *, project_id: str) -> tuple[int, float]:
    result = await db.execute(
        select(
            func.coalesce(func.sum(Session.prompt_tokens + Session.completion_tokens), 0),
            func.coalesce(func.sum(Session.cost_usd), 0.0),
        ).where(Session.project_id == project_id)
    )
    row = result.one()
    return int(row[0] or 0), float(row[1] or 0.0)


async def remaining_usage_budgets(
    db: AsyncSession, *, project: Project
) -> tuple[int | None, float | None]:
    """Return token and cost headroom under the project's configured quotas."""
    max_tokens = project.max_tokens
    max_cost = project.max_cost_usd
    total_tokens, total_cost = await aggregate_usage(db, project_id=project.id)
    token_budget = None if max_tokens is None else max(0, int(max_tokens) - total_tokens)
    cost_budget = None if max_cost is None else max(0.0, float(max_cost) - total_cost)
    return token_budget, cost_budget
