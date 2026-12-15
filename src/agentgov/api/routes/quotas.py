from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.api.auth import ProjectOwner, ProjectViewer
from agentgov.api.deps import get_db
from agentgov.models import Project
from agentgov.schemas import ProjectQuotaRead, ProjectQuotaUpdate
from agentgov.services.audit import actor_label, record_audit

router = APIRouter(prefix="/projects/{project_id}/quota", tags=["quotas"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


def _quota_read(project: Project) -> ProjectQuotaRead:
    return ProjectQuotaRead(
        project_id=project.id,
        max_sessions=project.max_sessions,
        max_concurrent_sessions=project.max_concurrent_sessions,
        max_tokens=project.max_tokens,
        max_cost_usd=project.max_cost_usd,
    )


@router.get("", response_model=ProjectQuotaRead, summary="Get project quotas")
async def get_quota(
    project_id: str,
    db: DbSession,
    _access: ProjectViewer,
) -> ProjectQuotaRead:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return _quota_read(project)


@router.patch("", response_model=ProjectQuotaRead, summary="Update project quotas")
async def update_quota(
    project_id: str,
    payload: ProjectQuotaUpdate,
    db: DbSession,
    access: ProjectOwner,
) -> ProjectQuotaRead:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(project, field, value)
    await record_audit(
        db,
        project_id=project_id,
        actor=actor_label(access.api_key_id, is_admin=access.is_admin),
        action="quota.update",
        resource_type="quota",
        resource_id=project_id,
        details=updates,
    )
    await db.commit()
    await db.refresh(project)
    return _quota_read(project)
