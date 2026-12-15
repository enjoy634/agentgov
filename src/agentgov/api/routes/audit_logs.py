from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.api.auth import ProjectOwner
from agentgov.api.deps import get_db
from agentgov.models import Project
from agentgov.repositories import audit_logs as repo
from agentgov.schemas import AuditLogRead

router = APIRouter(prefix="/projects/{project_id}/audit-logs", tags=["audit"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("", response_model=list[AuditLogRead], summary="List project audit logs")
async def list_audit_logs(
    project_id: str,
    db: DbSession,
    _access: ProjectOwner,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AuditLogRead]:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    rows = await repo.list_audit_logs(
        db,
        project_id=project_id,
        limit=limit,
        offset=offset,
    )
    return [AuditLogRead.model_validate(row) for row in rows]
