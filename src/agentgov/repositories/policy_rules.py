from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import PolicyRule, new_id


async def create_policy_rule(
    db: AsyncSession,
    *,
    project_id: str,
    name: str,
    tool: str,
    effect: str,
    priority: int,
    conditions: dict[str, Any],
    enabled: bool,
) -> PolicyRule:
    rule = PolicyRule(
        id=new_id(),
        project_id=project_id,
        name=name,
        tool=tool,
        effect=effect,
        priority=priority,
        conditions=conditions,
        enabled=enabled,
    )
    db.add(rule)
    await db.flush()
    return rule


async def list_policy_rules(db: AsyncSession, *, project_id: str) -> list[PolicyRule]:
    result = await db.scalars(
        select(PolicyRule)
        .where(PolicyRule.project_id == project_id)
        .order_by(PolicyRule.priority.desc(), PolicyRule.id)
    )
    return list(result.all())


async def get_policy_rule(
    db: AsyncSession,
    *,
    project_id: str,
    rule_id: str,
) -> PolicyRule | None:
    result = await db.execute(
        select(PolicyRule).where(PolicyRule.project_id == project_id, PolicyRule.id == rule_id)
    )
    return result.scalar_one_or_none()
