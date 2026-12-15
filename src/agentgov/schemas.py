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
