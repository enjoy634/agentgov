from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import CursorResult, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import Approval, ApprovalStatus, new_id


async def create_approval(
    db: AsyncSession,
    *,
    project_id: str,
    session_id: str,
    actions: list[dict[str, Any]],
    reason: str | None = None,
) -> Approval:
    approval = Approval(
        id=new_id(),
        project_id=project_id,
        session_id=session_id,
        status=ApprovalStatus.PENDING.value,
        actions=actions,
        reason=reason,
    )
    db.add(approval)
    await db.flush()
    return approval


async def get_approval(
    db: AsyncSession,
    *,
    project_id: str,
    approval_id: str,
) -> Approval | None:
    result = await db.execute(
        select(Approval).where(Approval.project_id == project_id, Approval.id == approval_id)
    )
    return result.scalar_one_or_none()


async def list_approvals(
    db: AsyncSession,
    *,
    project_id: str,
    session_id: str | None = None,
    status: str | None = None,
) -> list[Approval]:
    statement = select(Approval).where(Approval.project_id == project_id)
    if session_id is not None:
        statement = statement.where(Approval.session_id == session_id)
    if status is not None:
        statement = statement.where(Approval.status == status)
    result = await db.scalars(statement.order_by(Approval.created_at.desc(), Approval.id))
    return list(result.all())


async def claim_decision(
    db: AsyncSession,
    *,
    project_id: str,
    approval_id: str,
    new_status: str,
    decided_by: str,
) -> Approval | None:
    """Atomically move a pending approval to a decided state.

    Returns the updated row, or ``None`` when the approval was already decided (or
    does not exist in this project).
    """
    statement = (
        update(Approval)
        .where(
            Approval.id == approval_id,
            Approval.project_id == project_id,
            Approval.status == ApprovalStatus.PENDING.value,
        )
        .values(
            status=new_status,
            decided_at=datetime.now(UTC),
            decided_by=decided_by,
        )
    )
    result = cast(CursorResult[Any], await db.execute(statement))
    if result.rowcount != 1:
        return None
    await db.flush()
    return await get_approval(db, project_id=project_id, approval_id=approval_id)
