import re
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from agentgov.models import PolicyEffect, Role


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(
        min_length=1,
        max_length=140,
        pattern=r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$",
    )
    description: str | None = Field(default=None, max_length=2000)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: str | None
    created_at: datetime


class SessionCreate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)


class SessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: str | None
    status: str
    workspace_dir: str | None
    sdk_conversation_id: str | None
    created_at: datetime
    updated_at: datetime
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float


class SessionEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    sequence: int
    kind: str
    source: str | None
    sdk_event_id: str | None
    payload: dict[str, Any]
    created_at: datetime


class MessageCreate(BaseModel):
    text: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=20000),
    ]


class SessionActionResponse(BaseModel):
    session_id: str
    accepted: bool = True


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    role: Role = Role.VIEWER


class ApiKeyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    key_prefix: str
    role: str
    created_at: datetime
    revoked_at: datetime | None


class ApiKeyCreated(ApiKeyRead):
    api_key: str


class PolicyConditions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command_regex: str | None = None
    path_prefix: str | None = None
    file_operation: str | None = None

    @field_validator("command_regex")
    @classmethod
    def validate_command_regex(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                re.compile(value)
            except re.error as exc:
                raise ValueError(f"invalid command_regex: {exc}") from exc
        return value


class PolicyRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    tool: str = Field(default="*", min_length=1, max_length=64)
    effect: PolicyEffect
    priority: int = Field(default=0, ge=-1000, le=1000)
    conditions: PolicyConditions = Field(default_factory=PolicyConditions)
    enabled: bool = True


class PolicyRuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    tool: str | None = Field(default=None, min_length=1, max_length=64)
    effect: PolicyEffect | None = None
    priority: int | None = Field(default=None, ge=-1000, le=1000)
    conditions: PolicyConditions | None = None
    enabled: bool | None = None


class PolicyRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    tool: str
    effect: str
    priority: int
    conditions: dict[str, Any]
    enabled: bool
    created_at: datetime
    updated_at: datetime


class ApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    session_id: str
    status: str
    actions: list[dict[str, Any]]
    reason: str | None
    created_at: datetime
    decided_at: datetime | None
    decided_by: str | None


class ApprovalDecisionRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class ProjectQuotaRead(BaseModel):
    project_id: str
    max_sessions: int | None
    max_concurrent_sessions: int | None
    max_tokens: int | None
    max_cost_usd: float | None


class ProjectQuotaUpdate(BaseModel):
    max_sessions: int | None = Field(default=None, ge=0)
    max_concurrent_sessions: int | None = Field(default=None, ge=0)
    max_tokens: int | None = Field(default=None, ge=0)
    max_cost_usd: float | None = Field(default=None, ge=0)


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str | None
    actor: str
    action: str
    resource_type: str
    resource_id: str | None
    details: dict[str, Any]
    created_at: datetime


class PrincipalRead(BaseModel):
    is_admin: bool
    project_id: str | None
    role: str | None
    api_key_id: str | None


class EvalReportListItem(BaseModel):
    filename: str
    dataset_name: str
    dataset_version: str
    run_id: str
    model: str | None
    backend: str
    started_at: datetime
    passed: int
    total_tasks: int
    pass_rate: float
    cost_usd: float
