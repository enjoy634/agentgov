from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import AuditLog


async def list_audit_logs(
    db: AsyncSession,
    *,
    project_id: str,
    limit: int = 100,
    offset: int = 0,
) -> list[AuditLog]:
    result = await db.scalars(
        select(AuditLog)
        .where(AuditLog.project_id == project_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id)
        .limit(limit)
        .offset(offset)
    )
    return list(result.all())
