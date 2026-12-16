from __future__ import annotations

import hmac
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from agentgov.models import Role
from agentgov.repositories.api_keys import get_api_key_by_hash
from agentgov.security.tokens import hash_api_key


@dataclass(frozen=True, slots=True)
class Principal:
    """Authenticated caller, scoped to one project unless it is the admin key."""

    project_id: str | None
    role: Role | None
    api_key_id: str | None = None
    is_admin: bool = False


def _extract_token(authorization: str | None, x_api_key: str | None) -> str | None:
    if authorization:
        scheme, _, credentials = authorization.partition(" ")
        if scheme.lower() != "bearer" or not credentials.strip():
            return None
        return credentials.strip()
    if x_api_key:
        return x_api_key.strip() or None
    return None


def _unauthorized(detail: str = "Invalid or missing API key.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _admin_secret(request: Request) -> str | None:
    admin_key = request.app.state.settings.admin_api_key
    if admin_key is None:
        return None
    return str(admin_key.get_secret_value())


async def _lookup_key(request: Request, token: str) -> tuple[str, str, str] | None:
    async with request.app.state.session_factory() as db:
        key = await get_api_key_by_hash(db, key_hash=hash_api_key(token))
        if key is None or key.revoked_at is not None:
            return None
        return key.project_id, key.role, key.id


async def get_project_principal(
    request: Request,
    project_id: str,
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> Principal:
    token = _extract_token(authorization, x_api_key)
    if not token:
        raise _unauthorized()

    admin_secret = _admin_secret(request)
    if admin_secret is not None and hmac.compare_digest(token, admin_secret):
        return Principal(project_id=project_id, role=Role.OWNER, is_admin=True)

    found = await _lookup_key(request, token)
    if found is None:
        raise _unauthorized()
    key_project_id, role_value, key_id = found
    if key_project_id != project_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API key is not valid for this project.",
        )
    try:
        role = Role(role_value)
    except ValueError as exc:
        raise _unauthorized("API key has an invalid role.") from exc
    return Principal(project_id=key_project_id, role=role, api_key_id=key_id)


async def get_principal(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> Principal:
    """Authenticate either the admin key or a project API key."""
    token = _extract_token(authorization, x_api_key)
    if not token:
        raise _unauthorized()
    admin_secret = _admin_secret(request)
    if admin_secret is not None and hmac.compare_digest(token, admin_secret):
        return Principal(project_id=None, role=Role.OWNER, is_admin=True)
    found = await _lookup_key(request, token)
    if found is None:
        raise _unauthorized()
    key_project_id, role_value, key_id = found
    try:
        role = Role(role_value)
    except ValueError as exc:
        raise _unauthorized("API key has an invalid role.") from exc
    return Principal(project_id=key_project_id, role=role, api_key_id=key_id)


async def require_admin(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> Principal:
    token = _extract_token(authorization, x_api_key)
    if not token:
        raise _unauthorized()
    admin_secret = _admin_secret(request)
    if admin_secret is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin API key is not configured.",
        )
    if not hmac.compare_digest(token, admin_secret):
        found = await _lookup_key(request, token)
        if found is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin privileges required.",
            )
        raise _unauthorized()
    return Principal(project_id=None, role=Role.OWNER, is_admin=True)


def _check_role(principal: Principal, allowed: frozenset[Role], detail: str) -> Principal:
    if principal.role not in allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)
    return principal


async def require_project_viewer(
    principal: Annotated[Principal, Depends(get_project_principal)],
) -> Principal:
    return _check_role(
        principal,
        frozenset({Role.VIEWER, Role.MEMBER, Role.OWNER}),
        "Viewer role required.",
    )


async def require_project_member(
    principal: Annotated[Principal, Depends(get_project_principal)],
) -> Principal:
    return _check_role(
        principal,
        frozenset({Role.MEMBER, Role.OWNER}),
        "Member role required.",
    )


async def require_project_owner(
    principal: Annotated[Principal, Depends(get_project_principal)],
) -> Principal:
    return _check_role(principal, frozenset({Role.OWNER}), "Owner role required.")


ProjectViewer = Annotated[Principal, Depends(require_project_viewer)]
ProjectMember = Annotated[Principal, Depends(require_project_member)]
ProjectOwner = Annotated[Principal, Depends(require_project_owner)]
AdminPrincipal = Annotated[Principal, Depends(require_admin)]
