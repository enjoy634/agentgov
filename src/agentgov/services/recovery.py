from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from agentgov.models import Approval, ApprovalStatus, Session, SessionStatus
from agentgov.observability.metrics import (
    RECONCILED_SESSIONS_TOTAL,
    STALE_APPROVALS_REJECTED_TOTAL,
)
from agentgov.repositories import approvals as approvals_repo
from agentgov.runtime.events import RuntimeEvent
from agentgov.services.audit import record_audit
from agentgov.services.events import SessionEventRecorder

logger = logging.getLogger(__name__)

RESTART_REASON = (
    "Gateway restarted while the session was active; interrupted work was not replayed "
    "and pending approvals were rejected."
)


@dataclass(frozen=True, slots=True)
class RecoverySummary:
    interrupted_sessions: int = 0
    rejected_approvals: int = 0


def _quarantine_state(state_root: str, session_id: str) -> Path | None:
    source = Path(state_root) / session_id
    if not source.exists():
        return None
    target_root = Path(state_root) / "interrupted"
    target_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = target_root / f"{session_id}-{stamp}-{uuid.uuid4().hex[:6]}"
    source.replace(target)
    return target


async def reconcile_interrupted_sessions(
    session_factory: async_sessionmaker[AsyncSession],
    recorder: SessionEventRecorder,
    *,
    state_root: str,
) -> RecoverySummary:
    """Fail closed after a gateway restart.

    A gateway's runtime instances are in-process, so any session left in ``running`` or
    ``waiting_for_confirmation`` at startup is an orphan from a previous process. Pending
    approvals are rejected (they are not replayed), the SDK state directory is quarantined
    so a later turn does not resume a half-written history, and the session is marked
    ``error`` with an explanatory event. Operators can start a fresh turn on the session.
    """
    active_statuses = (
        SessionStatus.RUNNING.value,
        SessionStatus.WAITING_FOR_CONFIRMATION.value,
    )
    async with session_factory() as db:
        sessions = list(
            await db.scalars(select(Session).where(Session.status.in_(active_statuses)))
        )
        session_ids = [session.id for session in sessions]
        approvals: list[Approval] = []
        if session_ids:
            approvals = list(
                await db.scalars(
                    select(Approval).where(
                        Approval.session_id.in_(session_ids),
                        Approval.status == ApprovalStatus.PENDING.value,
                    )
                )
            )
    if not sessions:
        return RecoverySummary()

    rejected: list[tuple[str, str]] = []
    for approval in approvals:
        async with session_factory() as db:
            updated = await approvals_repo.claim_decision(
                db,
                project_id=approval.project_id,
                approval_id=approval.id,
                new_status=ApprovalStatus.REJECTED.value,
                decided_by="system:restart",
            )
            if updated is None:
                continue
            await record_audit(
                db,
                project_id=approval.project_id,
                actor="system:restart",
                action="approval.rejected",
                resource_type="approval",
                resource_id=approval.id,
                details={
                    "session_id": approval.session_id,
                    "status": ApprovalStatus.REJECTED.value,
                    "reason": RESTART_REASON,
                    "source": "gateway_restart",
                },
            )
            await db.commit()
            rejected.append((approval.session_id, approval.id))

    for session in sessions:
        try:
            _quarantine_state(state_root, session.id)
        except OSError:
            logger.exception(
                "Could not quarantine SDK state for interrupted session %s; "
                "it will remain on disk but will not be replayed.",
                session.id,
            )

        for approval_session_id, approval_id in rejected:
            if approval_session_id != session.id:
                continue
            await recorder.record_event(
                session.id,
                RuntimeEvent(
                    kind="approval_decided",
                    source="platform",
                    payload={
                        "approval_id": approval_id,
                        "status": ApprovalStatus.REJECTED.value,
                        "reason": RESTART_REASON,
                        "decided_by": "system:restart",
                    },
                ),
            )
        await recorder.record_event(
            session.id,
            RuntimeEvent(
                kind="runtime_error",
                source="environment",
                payload={"type": "GatewayRestart", "message": RESTART_REASON},
            ),
        )
        await recorder.record_status(session.id, SessionStatus.ERROR.value)

    RECONCILED_SESSIONS_TOTAL.inc(len(sessions))
    STALE_APPROVALS_REJECTED_TOTAL.inc(len(rejected))
    logger.warning(
        "Reconciled %d interrupted session(s) and rejected %d stale approval(s) after restart",
        len(sessions),
        len(rejected),
    )
    return RecoverySummary(
        interrupted_sessions=len(sessions),
        rejected_approvals=len(rejected),
    )
