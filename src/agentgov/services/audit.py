from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import AuditLog, new_id


def actor_label(api_key_id: str | None, *, is_admin: bool = False) -> str:
    if api_key_id:
        return api_key_id
    return "admin" if is_admin else "unknown"


async def record_audit(
    db: AsyncSession,
    *,
    project_id: str | None,
    actor: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Add an audit entry to the current transaction (caller commits)."""
    entry = AuditLog(
        id=new_id(),
        project_id=project_id,
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
    )
    db.add(entry)
    await db.flush()
    return entry
