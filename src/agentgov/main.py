import asyncio
import hmac
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from agentgov import __version__, models  # noqa: F401  (import registers ORM models)
from agentgov.api.router import api_router
from agentgov.api.routes import health
from agentgov.config import Settings, get_settings
from agentgov.db import Base, create_database
from agentgov.models import PolicyRule
from agentgov.observability.logging import configure_logging, install_redaction_filter
from agentgov.observability.metrics import observe_http_request, render_metrics
from agentgov.observability.tracing import (
    SessionTracer,
    clear_active_tracing,
    configure_tracing,
)
from agentgov.repositories.policy_rules import list_policy_rules
from agentgov.runtime import FakeRuntime, LocalSdkRuntime
from agentgov.runtime.base import Runtime
from agentgov.security.redaction import build_secret_redactor
from agentgov.services.audit import configure_audit_redactor
from agentgov.services.events import SessionEventHub, SessionEventRecorder
from agentgov.services.recovery import reconcile_interrupted_sessions

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application; tests pass an isolated ``Settings``."""
    resolved = settings or get_settings()
    redactor = build_secret_redactor(resolved)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine, session_factory = create_database(resolved.database_url)
        app.state.engine = engine
        app.state.session_factory = session_factory
        app.state.settings = resolved
        app.state.admission_lock = asyncio.Lock()
        if resolved.auto_create_tables:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
        hub = SessionEventHub()
        configure_audit_redactor(redactor)
        tracing = configure_tracing(resolved)
        session_tracer = SessionTracer(tracing) if tracing is not None else None
        recorder = SessionEventRecorder(session_factory, hub, session_tracer, redactor)
        app.state.hub = hub
        app.state.recorder = recorder
        app.state.tracing = tracing
        runtime: Runtime
        if resolved.runtime_backend == "fake":
            runtime = FakeRuntime(
                recorder.record_event,
                recorder.record_status,
                delay_seconds=resolved.fake_runtime_delay_seconds,
            )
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
        app.state.recovery = await reconcile_interrupted_sessions(
            session_factory,
            recorder,
            state_root=resolved.state_root,
        )
        logger.info("AgentGov started (environment=%s)", resolved.environment)
        try:
            yield
        finally:
            await runtime.aclose()
            if session_tracer is not None:
                session_tracer.close_all()
            if tracing is not None:
                tracing.shutdown()
                clear_active_tracing()
            await engine.dispose()

    app = FastAPI(
        title=resolved.app_name,
        description="Execution governance and evaluation platform for coding agents.",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = resolved
    configure_logging(resolved.log_level, resolved.log_format, redactor)
    install_redaction_filter(redactor)
    if resolved.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=resolved.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.middleware("http")
    async def metrics_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            route = request.scope.get("route")
            route_path = str(getattr(route, "path", None) or "unmatched")
            observe_http_request(
                request.method,
                route_path,
                str(status_code),
                time.perf_counter() - started,
            )

    app.include_router(health.router)
    app.include_router(api_router)

    @app.get("/metrics", include_in_schema=False)
    async def prometheus_metrics(request: Request) -> Response:
        metrics_token = resolved.metrics_token
        if metrics_token is not None:
            supplied = request.headers.get("x-metrics-token", "")
            authorization = request.headers.get("authorization", "")
            if authorization.lower().startswith("bearer "):
                supplied = authorization[7:].strip()
            if not hmac.compare_digest(supplied, metrics_token.get_secret_value()):
                return Response(
                    content="Unauthorized\n",
                    status_code=401,
                    media_type="text/plain",
                    headers={"WWW-Authenticate": "Bearer"},
                )
        return Response(content=render_metrics(), media_type="text/plain; version=0.0.4")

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
