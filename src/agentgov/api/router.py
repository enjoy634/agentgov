from fastapi import APIRouter

from agentgov.api.routes import projects

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(projects.router)
