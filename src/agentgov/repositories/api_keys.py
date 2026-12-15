from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agentgov.models import ApiKey, new_id
from agentgov.security.tokens import api_key_prefix, hash_api_key


async def create_api_key(
    db: AsyncSession,
    *,
    project_id: str,
    name: str,
    role: str,
    raw_key: str,
) -> ApiKey:
    key = ApiKey(
        id=new_id(),
        project_id=project_id,
        name=name,
        key_prefix=api_key_prefix(raw_key),
        key_hash=hash_api_key(raw_key),
        role=role,
    )
    db.add(key)
    await db.flush()
    return key


async def list_api_keys(db: AsyncSession, *, project_id: str) -> list[ApiKey]:
    result = await db.scalars(
        select(ApiKey)
        .where(ApiKey.project_id == project_id)
        .order_by(ApiKey.created_at.desc(), ApiKey.id)
    )
    return list(result.all())


async def get_api_key(db: AsyncSession, *, project_id: str, key_id: str) -> ApiKey | None:
    result = await db.execute(
        select(ApiKey).where(ApiKey.id == key_id, ApiKey.project_id == project_id)
    )
    return result.scalar_one_or_none()


async def get_api_key_by_hash(db: AsyncSession, *, key_hash: str) -> ApiKey | None:
    result = await db.execute(select(ApiKey).where(ApiKey.key_hash == key_hash))
    return result.scalar_one_or_none()


async def revoke_api_key(db: AsyncSession, *, key: ApiKey) -> ApiKey:
    if key.revoked_at is None:
        key.revoked_at = datetime.now(UTC)
        await db.flush()
    return key
