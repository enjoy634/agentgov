import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from agentgov import __version__, models  # noqa: F401  (import registers ORM models)
from agentgov.api.router import api_router
from agentgov.api.routes import health
from agentgov.config import Settings, get_settings
from agentgov.db import Base, create_database
from agentgov.models import PolicyRule
from agentgov.repositories.policy_rules import list_policy_rules
from agentgov.runtime import FakeRuntime, LocalSdkRuntime
from agentgov.runtime.base import Runtime
from agentgov.services.events import SessionEventHub, SessionEventRecorder

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application; tests pass an isolated ``Settings``."""
    resolved = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine, session_factory = create_database(resolved.database_url)
        app.state.engine = engine
        app.state.session_factory = session_factory
        app.state.settings = resolved
        if resolved.auto_create_tables:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
        hub = SessionEventHub()
        recorder = SessionEventRecorder(session_factory, hub)
        app.state.hub = hub
        app.state.recorder = recorder
        runtime: Runtime
        if resolved.runtime_backend == "fake":
            runtime = FakeRuntime(recorder.record_event, recorder.record_status)
        else:

            async def load_policy_rules(session_id: str) -> Sequence[PolicyRule]:
                async with session_factory() as policy_db:
                    session = await policy_db.get(models.Session, session_id)
                    if session is None:
                        return []
                    return await list_policy_rules(policy_db, project_id=session.project_id)

            runtime = LocalSdkRuntime(
                recorder.record_event,
                recorder.record_status,
                policy_provider=load_policy_rules,
                sandbox_image=(resolved.sandbox_image if resolved.sandbox_enabled else None),
                condensation_max_events=resolved.context_compaction_max_events,
            )
        app.state.runtime = runtime
        logger.info("AgentGov started (environment=%s)", resolved.environment)
        try:
            yield
        finally:
            await runtime.aclose()
            await engine.dispose()

    app = FastAPI(
        title=resolved.app_name,
        description="Execution governance and evaluation platform for coding agents.",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = resolved
    if resolved.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=resolved.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(health.router)
    app.include_router(api_router)

    web_dir = Path(__file__).resolve().parents[2] / "web"
    if web_dir.is_dir():
        app.mount("/console", StaticFiles(directory=web_dir, html=True), name="console")

    @app.get("/", include_in_schema=False, response_model=None)
    async def root() -> dict[str, str] | RedirectResponse:
        if web_dir.is_dir():
            return RedirectResponse(url="/console/")
        return {"name": resolved.app_name, "version": __version__, "docs": "/docs"}

    return app


app = create_app()
