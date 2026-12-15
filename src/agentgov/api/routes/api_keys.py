from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.api.auth import ProjectOwner
from agentgov.api.deps import get_db
from agentgov.models import Project
from agentgov.repositories import api_keys as repo
from agentgov.schemas import ApiKeyCreate, ApiKeyCreated, ApiKeyRead
from agentgov.security.tokens import generate_api_key
from agentgov.services.audit import actor_label, record_audit

router = APIRouter(prefix="/projects/{project_id}/api-keys", tags=["api-keys"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post(
    "",
    response_model=ApiKeyCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project API key (raw key is shown once)",
)
async def create_api_key(
    project_id: str,
    payload: ApiKeyCreate,
    db: DbSession,
    _access: ProjectOwner,
) -> ApiKeyCreated:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    raw_key = generate_api_key()
    key = await repo.create_api_key(
        db,
        project_id=project_id,
        name=payload.name,
        role=payload.role.value,
        raw_key=raw_key,
    )
    await record_audit(
        db,
        project_id=project_id,
        actor=actor_label(_access.api_key_id, is_admin=_access.is_admin),
        action="api_key.create",
        resource_type="api_key",
        resource_id=key.id,
        details={"name": key.name, "role": key.role, "key_prefix": key.key_prefix},
    )
    await db.commit()
    await db.refresh(key)
    return ApiKeyCreated(
        id=key.id,
        project_id=key.project_id,
        name=key.name,
        key_prefix=key.key_prefix,
        role=key.role,
        created_at=key.created_at,
        revoked_at=key.revoked_at,
        api_key=raw_key,
    )


@router.get("", response_model=list[ApiKeyRead], summary="List project API keys")
async def list_api_keys(
    project_id: str,
    db: DbSession,
    _access: ProjectOwner,
) -> list[ApiKeyRead]:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    keys = await repo.list_api_keys(db, project_id=project_id)
    return [ApiKeyRead.model_validate(key) for key in keys]


@router.delete(
    "/{key_id}",
    response_model=ApiKeyRead,
    summary="Revoke a project API key",
)
async def revoke_api_key(
    project_id: str,
    key_id: str,
    db: DbSession,
    _access: ProjectOwner,
) -> ApiKeyRead:
    key = await repo.get_api_key(db, project_id=project_id, key_id=key_id)
    if key is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found.")
    await repo.revoke_api_key(db, key=key)
    await record_audit(
        db,
        project_id=project_id,
        actor=actor_label(_access.api_key_id, is_admin=_access.is_admin),
        action="api_key.revoke",
        resource_type="api_key",
        resource_id=key.id,
        details={"name": key.name, "role": key.role, "key_prefix": key.key_prefix},
    )
    await db.commit()
    await db.refresh(key)
    return ApiKeyRead.model_validate(key)
