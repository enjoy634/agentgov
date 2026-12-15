from fastapi import APIRouter

from agentgov.api.routes import projects, sessions

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(projects.router)
api_router.include_router(sessions.router)
