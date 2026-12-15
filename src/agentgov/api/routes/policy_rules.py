from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.api.auth import ProjectOwner, ProjectViewer
from agentgov.api.deps import get_db
from agentgov.models import Project
from agentgov.repositories import policy_rules as repo
from agentgov.schemas import PolicyRuleCreate, PolicyRuleRead, PolicyRuleUpdate
from agentgov.services.audit import actor_label, record_audit

router = APIRouter(prefix="/projects/{project_id}/policy-rules", tags=["policy"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post(
    "",
    response_model=PolicyRuleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a policy rule",
)
async def create_policy_rule(
    project_id: str,
    payload: PolicyRuleCreate,
    db: DbSession,
    _access: ProjectOwner,
) -> PolicyRuleRead:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    try:
        rule = await repo.create_policy_rule(
            db,
            project_id=project_id,
            name=payload.name,
            tool=payload.tool,
            effect=payload.effect.value,
            priority=payload.priority,
            conditions=payload.conditions.model_dump(exclude_none=True),
            enabled=payload.enabled,
        )
        await record_audit(
            db,
            project_id=project_id,
            actor=actor_label(_access.api_key_id, is_admin=_access.is_admin),
            action="policy_rule.create",
            resource_type="policy_rule",
            resource_id=rule.id,
            details={
                "name": rule.name,
                "tool": rule.tool,
                "effect": rule.effect,
                "priority": rule.priority,
                "conditions": rule.conditions,
            },
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Policy rule name '{payload.name}' already exists.",
        ) from exc
    await db.refresh(rule)
    return PolicyRuleRead.model_validate(rule)


@router.get(
    "",
    response_model=list[PolicyRuleRead],
    summary="List policy rules",
)
async def list_policy_rules(
    project_id: str,
    db: DbSession,
    _access: ProjectViewer,
) -> list[PolicyRuleRead]:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    rules = await repo.list_policy_rules(db, project_id=project_id)
    return [PolicyRuleRead.model_validate(rule) for rule in rules]


@router.patch(
    "/{rule_id}",
    response_model=PolicyRuleRead,
    summary="Update a policy rule",
)
async def update_policy_rule(
    project_id: str,
    rule_id: str,
    payload: PolicyRuleUpdate,
    db: DbSession,
    _access: ProjectOwner,
) -> PolicyRuleRead:
    rule = await repo.get_policy_rule(db, project_id=project_id, rule_id=rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy rule not found.")
    if payload.name is not None:
        rule.name = payload.name
    if payload.tool is not None:
        rule.tool = payload.tool
    if payload.effect is not None:
        rule.effect = payload.effect.value
    if payload.priority is not None:
        rule.priority = payload.priority
    if payload.conditions is not None:
        rule.conditions = payload.conditions.model_dump(exclude_none=True)
    if payload.enabled is not None:
        rule.enabled = payload.enabled
    try:
        await record_audit(
            db,
            project_id=project_id,
            actor=actor_label(_access.api_key_id, is_admin=_access.is_admin),
            action="policy_rule.update",
            resource_type="policy_rule",
            resource_id=rule.id,
            details=payload.model_dump(exclude_unset=True, mode="json"),
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Policy rule name already exists.",
        ) from exc
    await db.refresh(rule)
    return PolicyRuleRead.model_validate(rule)


@router.delete(
    "/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a policy rule",
)
async def delete_policy_rule(
    project_id: str,
    rule_id: str,
    db: DbSession,
    _access: ProjectOwner,
) -> Response:
    rule = await repo.get_policy_rule(db, project_id=project_id, rule_id=rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy rule not found.")
    await db.delete(rule)
    await record_audit(
        db,
        project_id=project_id,
        actor=actor_label(_access.api_key_id, is_admin=_access.is_admin),
        action="policy_rule.delete",
        resource_type="policy_rule",
        resource_id=rule_id,
        details={"name": rule.name},
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
