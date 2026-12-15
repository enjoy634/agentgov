from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.api.auth import AdminPrincipal
from agentgov.api.deps import get_db
from agentgov.models import Project
from agentgov.schemas import ProjectCreate, ProjectRead
from agentgov.services.audit import actor_label, record_audit

router = APIRouter(prefix="/projects", tags=["projects"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post(
    "",
    response_model=ProjectRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
)
async def create_project(
    payload: ProjectCreate,
    db: DbSession,
    admin: AdminPrincipal,
) -> ProjectRead:
    project = Project(name=payload.name, slug=payload.slug, description=payload.description)
    db.add(project)
    try:
        await db.flush()
        await record_audit(
            db,
            project_id=project.id,
            actor=actor_label(admin.api_key_id, is_admin=admin.is_admin),
            action="project.create",
            resource_type="project",
            resource_id=project.id,
            details={"slug": project.slug, "name": project.name},
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Project slug '{payload.slug}' already exists.",
        ) from exc
    await db.refresh(project)
    return ProjectRead.model_validate(project)


@router.get("", response_model=list[ProjectRead], summary="List projects")
async def list_projects(db: DbSession, _admin: AdminPrincipal) -> list[ProjectRead]:
    result = await db.scalars(select(Project).order_by(Project.created_at.desc()))
    return [ProjectRead.model_validate(project) for project in result]
