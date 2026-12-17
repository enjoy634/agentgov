from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, status

from agentgov.api.auth import Principal, ProjectMember, ProjectViewer
from agentgov.models import ApprovalStatus, Project, Session, SessionStatus
from agentgov.repositories import approvals as repo
from agentgov.repositories.quotas import remaining_usage_budgets
from agentgov.runtime.base import RuntimeNotConfiguredError, SessionBusyError
from agentgov.runtime.events import RuntimeEvent
from agentgov.schemas import ApprovalDecisionRequest, ApprovalRead
from agentgov.services.audit import actor_label, record_audit
from agentgov.services.quotas import QuotaExceededError, enforce_run_start
from agentgov.services.sessions import build_runtime_spec

router = APIRouter(prefix="/projects/{project_id}/approvals", tags=["approvals"])


@router.get("", response_model=list[ApprovalRead], summary="List approvals")
async def list_approvals(
    project_id: str,
    request: Request,
    _access: ProjectViewer,
    session_id: Annotated[str | None, Query()] = None,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
) -> list[ApprovalRead]:
    async with request.app.state.session_factory() as db:
        approvals = await repo.list_approvals(
            db,
            project_id=project_id,
            session_id=session_id,
            status=status_filter,
        )
        return [ApprovalRead.model_validate(approval) for approval in approvals]


@router.get("/{approval_id}", response_model=ApprovalRead, summary="Get an approval")
async def get_approval(
    project_id: str,
    approval_id: str,
    request: Request,
    _access: ProjectViewer,
) -> ApprovalRead:
    async with request.app.state.session_factory() as db:
        approval = await repo.get_approval(db, project_id=project_id, approval_id=approval_id)
        if approval is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found.")
        return ApprovalRead.model_validate(approval)


async def _decide(
    request: Request,
    project_id: str,
    approval_id: str,
    principal: Principal,
    decision: ApprovalStatus,
    reason: str | None,
) -> ApprovalRead:
    actor = actor_label(principal.api_key_id, is_admin=principal.is_admin)
    runtime_reason = reason or (
        "Rejected by operator" if decision is ApprovalStatus.REJECTED else None
    )
    async with request.app.state.admission_lock, request.app.state.session_factory() as db:
        approval = await repo.get_approval(db, project_id=project_id, approval_id=approval_id)
        if approval is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found.")
        if approval.status != ApprovalStatus.PENDING.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Approval has already been decided.",
            )
        session = await db.get(Session, approval.session_id)
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
        project = await db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
        try:
            await enforce_run_start(db, project=project, session=session)
        except QuotaExceededError as exc:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)
            ) from exc
        token_budget, cost_budget = await remaining_usage_budgets(db, project=project)
        spec = build_runtime_spec(
            session.id,
            session.workspace_dir,
            request.app.state.settings,
            max_run_tokens=token_budget,
            max_run_cost_usd=cost_budget,
        )
        updated = await repo.claim_decision(
            db,
            project_id=project_id,
            approval_id=approval_id,
            new_status=decision.value,
            decided_by=actor,
        )
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Approval has already been decided.",
            )
        await record_audit(
            db,
            project_id=project_id,
            actor=actor,
            action=f"approval.{decision.value}",
            resource_type="approval",
            resource_id=approval_id,
            details={
                "session_id": approval.session_id,
                "status": decision.value,
                "reason": runtime_reason,
            },
        )
        await db.commit()
        await db.refresh(updated)
        result = ApprovalRead.model_validate(updated)
        session_id = session.id

    await request.app.state.recorder.record_event(
        session_id,
        RuntimeEvent(
            kind="approval_decided",
            source="platform",
            payload={
                "approval_id": approval_id,
                "status": decision.value,
                "reason": runtime_reason or "",
                "decided_by": actor,
            },
        ),
    )
    try:
        if decision is ApprovalStatus.APPROVED:
            await request.app.state.runtime.resume(spec)
        else:
            await request.app.state.runtime.reject_pending(
                spec, runtime_reason or "Rejected by operator"
            )
    except SessionBusyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except RuntimeNotConfiguredError as exc:
        await request.app.state.recorder.record_event(
            session_id,
            RuntimeEvent(
                kind="runtime_error",
                source="environment",
                payload={"type": type(exc).__name__, "message": str(exc)},
            ),
        )
        await request.app.state.recorder.record_status(session_id, SessionStatus.ERROR.value)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return result


@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalRead,
    summary="Approve a pending batch",
)
async def approve_pending(
    project_id: str,
    approval_id: str,
    request: Request,
    _access: ProjectMember,
    payload: ApprovalDecisionRequest | None = None,
) -> ApprovalRead:
    return await _decide(
        request,
        project_id,
        approval_id,
        _access,
        ApprovalStatus.APPROVED,
        payload.reason if payload else None,
    )


@router.post(
    "/{approval_id}/reject",
    response_model=ApprovalRead,
    summary="Reject a pending batch",
)
async def reject_pending(
    project_id: str,
    approval_id: str,
    request: Request,
    _access: ProjectMember,
    payload: ApprovalDecisionRequest | None = None,
) -> ApprovalRead:
    return await _decide(
        request,
        project_id,
        approval_id,
        _access,
        ApprovalStatus.REJECTED,
        payload.reason if payload else None,
    )
