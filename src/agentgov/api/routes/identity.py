from typing import Annotated

from fastapi import APIRouter, Depends

from agentgov.api.auth import Principal, get_principal
from agentgov.schemas import PrincipalRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=PrincipalRead, summary="Describe the authenticated caller")
async def me(principal: Annotated[Principal, Depends(get_principal)]) -> PrincipalRead:
    return PrincipalRead(
        is_admin=principal.is_admin,
        project_id=principal.project_id,
        role=principal.role.value if principal.role is not None else None,
        api_key_id=principal.api_key_id,
    )
