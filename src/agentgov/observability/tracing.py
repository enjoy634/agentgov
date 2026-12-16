from __future__ import annotations

import base64
import json
import logging
import os
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from opentelemetry.context import Context
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)
from opentelemetry.trace import Span, Status, StatusCode, Tracer, set_span_in_context

from agentgov import __version__
from agentgov.config import Settings
from agentgov.runtime.events import RuntimeEvent

logger = logging.getLogger(__name__)


def _jsonable(value: Any) -> Any:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    return str(value)


class JsonlSpanExporter(SpanExporter):
    """Write finished spans as one JSON object per line without an external backend."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._lock, self._path.open("a", encoding="utf-8") as handle:
                for span in spans:
                    handle.write(
                        json.dumps(
                            self._record(span),
                            ensure_ascii=False,
                            default=str,
                        )
                        + "\n"
                    )
        except OSError:
            logger.exception("Failed to write spans to %s", self._path)
            return SpanExportResult.FAILURE
        return SpanExportResult.SUCCESS

    @staticmethod
    def _record(span: ReadableSpan) -> dict[str, Any]:
        context = span.context
        parent = span.parent
        start_ns = span.start_time if span.start_time is not None else 0
        end_ns = span.end_time if span.end_time is not None else start_ns
        return {
            "name": span.name,
            "trace_id": format(context.trace_id, "032x") if context else None,
            "span_id": format(context.span_id, "016x") if context else None,
            "parent_span_id": format(parent.span_id, "016x") if parent else None,
            "start_time": datetime.fromtimestamp(start_ns / 1e9, UTC).isoformat(),
            "end_time": datetime.fromtimestamp(end_ns / 1e9, UTC).isoformat(),
            "duration_ms": round((end_ns - start_ns) / 1e6, 3),
            "status": span.status.status_code.name,
            "attributes": {
                str(key): _jsonable(value) for key, value in (span.attributes or {}).items()
            },
            "events": [
                {
                    "name": event.name,
                    "timestamp": datetime.fromtimestamp(event.timestamp / 1e9, UTC).isoformat(),
                    "attributes": {
                        str(key): _jsonable(value)
                        for key, value in (event.attributes or {}).items()
                    },
                }
                for event in span.events
            ],
        }

    def shutdown(self) -> None:
        return None


class Tracing:
    def __init__(self, provider: TracerProvider) -> None:
        self._provider = provider
        self.tracer: Tracer = provider.get_tracer("agentgov")

    def shutdown(self) -> None:
        self._provider.shutdown()


_active_tracing: Tracing | None = None


@dataclass(frozen=True)
class OtlpExporterConfig:
    endpoint: str | None
    headers: dict[str, str] | None


def resolve_otlp_exporter_config() -> OtlpExporterConfig | None:
    """Prefer standard OTLP env vars, then optional Langfuse OTLP settings."""
    if os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT") or os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        # The exporter reads its endpoint/headers from standard OTEL env vars.
        return OtlpExporterConfig(endpoint=None, headers=None)

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")
    host = os.getenv("LANGFUSE_HOST") or os.getenv("LANGFUSE_BASE_URL")
    if public_key and secret_key and host:
        auth = base64.b64encode(f"{public_key}:{secret_key}".encode()).decode()
        return OtlpExporterConfig(
            endpoint=f"{host.rstrip('/')}/api/public/otel/v1/traces",
            headers={"Authorization": f"Basic {auth}"},
        )
    return None


def _build_exporter() -> SpanExporter | None:
    config = resolve_otlp_exporter_config()
    if config is None:
        return None
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

    if config.endpoint is None:
        return OTLPSpanExporter()
    return OTLPSpanExporter(endpoint=config.endpoint, headers=config.headers or {})


def configure_tracing(settings: Settings) -> Tracing | None:
    """Enable gateway tracing; falls back to a local JSONL sink without a backend."""
    global _active_tracing
    if not settings.tracing_enabled:
        _active_tracing = None
        return None

    provider = TracerProvider(
        resource=Resource.create({"service.name": "agentgov", "service.version": __version__})
    )
    exporter = _build_exporter()
    if exporter is not None:
        provider.add_span_processor(BatchSpanProcessor(exporter))
        logger.info("Tracing enabled with configured OTLP/Langfuse exporter")
    else:
        provider.add_span_processor(
            SimpleSpanProcessor(JsonlSpanExporter(Path(settings.trace_file)))
        )
        logger.info("Tracing enabled; writing spans to %s", settings.trace_file)
    tracing = Tracing(provider)
    _active_tracing = tracing
    return tracing


def get_active_tracing() -> Tracing | None:
    return _active_tracing


def get_active_tracer() -> Tracer | None:
    if _active_tracing is None:
        return None
    return _active_tracing.tracer


def clear_active_tracing() -> None:
    global _active_tracing
    _active_tracing = None


class SessionTracer:
    """Create low-cardinality spans from normalized runtime events and statuses."""

    def __init__(self, tracing: Tracing) -> None:
        self._tracer = tracing.tracer
        self._sessions: dict[str, Span] = {}
        self._tools: dict[tuple[str, str], Span] = {}
        self._approvals: dict[tuple[str, str], Span] = {}

    def on_event(self, session_id: str, event: RuntimeEvent) -> None:
        payload = event.payload
        session_context = self._session_context(session_id)
        if event.kind == "ActionEvent":
            action_id = str(payload.get("id") or event.sdk_event_id or "")
            if action_id:
                tool_span = self._tracer.start_span(
                    "agentgov.tool.call",
                    context=session_context,
                    attributes={
                        "agentgov.session.id": session_id,
                        "agentgov.tool.name": str(payload.get("tool_name") or "unknown"),
                        "agentgov.tool.call_id": action_id,
                    },
                )
                self._tools[(session_id, action_id)] = tool_span
            return

        if event.kind in {"ObservationEvent", "UserRejectObservation"}:
            action_id = str(payload.get("action_id") or "")
            pending_tool_span = self._tools.get((session_id, action_id))
            if pending_tool_span is None:
                return
            del self._tools[(session_id, action_id)]
            if event.kind == "UserRejectObservation":
                pending_tool_span.set_attribute("agentgov.tool.rejected", True)
                pending_tool_span.set_status(Status(StatusCode.ERROR, "rejected"))
            else:
                observation = payload.get("observation")
                is_error = isinstance(observation, dict) and bool(observation.get("is_error"))
                pending_tool_span.set_attribute("agentgov.tool.error", is_error)
                if is_error:
                    pending_tool_span.set_status(Status(StatusCode.ERROR, "tool error"))
            pending_tool_span.end()
            return

        if event.kind == "approval_required":
            approval_id = str(payload.get("approval_id") or "")
            if approval_id:
                actions = payload.get("actions")
                wait_span = self._tracer.start_span(
                    "agentgov.approval.wait",
                    context=session_context,
                    attributes={
                        "agentgov.session.id": session_id,
                        "agentgov.approval.id": approval_id,
                        "agentgov.actions.count": len(actions) if isinstance(actions, list) else 0,
                    },
                )
                self._approvals[(session_id, approval_id)] = wait_span
            return

        if event.kind == "approval_decided":
            approval_id = str(payload.get("approval_id") or "")
            decided_span = self._approvals.get((session_id, approval_id))
            if decided_span is not None:
                del self._approvals[(session_id, approval_id)]
                decision = str(payload.get("status") or "unknown")
                decided_span.set_attribute("agentgov.approval.decision", decision)
                if decision != "approved":
                    decided_span.set_status(Status(StatusCode.ERROR, decision))
                decided_span.end()
            return

        if event.kind == "policy_denied":
            actions = payload.get("actions")
            denial_span = self._tracer.start_span(
                "agentgov.policy.denial",
                context=session_context,
                attributes={
                    "agentgov.session.id": session_id,
                    "agentgov.actions.count": len(actions) if isinstance(actions, list) else 0,
                },
            )
            denial_span.end()

    def _session_context(self, session_id: str) -> Context | None:
        span = self._sessions.get(session_id)
        if span is None:
            return None
        return set_span_in_context(span)

    def on_status(
        self,
        session_id: str,
        status: str,
        *,
        project_id: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost_usd: float,
    ) -> None:
        if status == "running":
            previous = self._sessions.pop(session_id, None)
            if previous is not None:
                previous.end()
            self._sessions[session_id] = self._tracer.start_span(
                "agentgov.session.run",
                attributes={
                    "agentgov.session.id": session_id,
                    "agentgov.project.id": project_id,
                },
            )
            return

        span = self._sessions.pop(session_id, None)
        if span is not None:
            span.set_attribute("agentgov.session.status", status)
            if prompt_tokens:
                span.set_attribute("agentgov.usage.prompt_tokens", prompt_tokens)
            if completion_tokens:
                span.set_attribute("agentgov.usage.completion_tokens", completion_tokens)
            if cost_usd:
                span.set_attribute("agentgov.usage.cost_usd", cost_usd)
            if status in {"error", "stopped"}:
                span.set_status(Status(StatusCode.ERROR, status))
            span.end()
        if status in {"finished", "error", "stopped"}:
            self._close_children(session_id)

    def _close_children(self, session_id: str) -> None:
        for key in [key for key in self._tools if key[0] == session_id]:
            span = self._tools.pop(key)
            span.set_attribute("agentgov.tool.unfinished", True)
            span.end()
        for key in [key for key in self._approvals if key[0] == session_id]:
            span = self._approvals.pop(key)
            span.set_attribute("agentgov.approval.unfinished", True)
            span.end()

    def close_all(self) -> None:
        for span in self._sessions.values():
            span.set_attribute("agentgov.session.unfinished", True)
            span.end()
        self._sessions.clear()
        for span in self._tools.values():
            span.set_attribute("agentgov.tool.unfinished", True)
            span.end()
        self._tools.clear()
        for span in self._approvals.values():
            span.set_attribute("agentgov.approval.unfinished", True)
            span.end()
        self._approvals.clear()
