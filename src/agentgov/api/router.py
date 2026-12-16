from fastapi import APIRouter

from agentgov.api.routes import (
    api_keys,
    approvals,
    audit_logs,
    eval_reports,
    identity,
    policy_rules,
    projects,
    quotas,
    sessions,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(projects.router)
api_router.include_router(sessions.router)
api_router.include_router(api_keys.router)
api_router.include_router(policy_rules.router)
api_router.include_router(approvals.router)
api_router.include_router(quotas.router)
api_router.include_router(audit_logs.router)
api_router.include_router(identity.router)
api_router.include_router(eval_reports.router)
