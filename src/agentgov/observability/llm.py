from __future__ import annotations

from typing import Any

from opentelemetry.trace import Status, StatusCode

from agentgov.observability.tracing import get_active_tracer


def build_traced_llm_class(base: Any) -> Any:
    """Return an LLM subclass that records one span per completion call.

    Used only by the SDK runtime when tracing is enabled; the base class is imported
    lazily so the core package has no OpenHands import requirement.
    """

    class TracedLLM(base):  # type: ignore[misc]
        async def agenerate(self, *args: Any, **kwargs: Any) -> Any:
            tracer = get_active_tracer()
            if tracer is None:
                return await super().agenerate(*args, **kwargs)
            with tracer.start_as_current_span(
                "agentgov.llm.call",
                attributes={"gen_ai.request.model": str(getattr(self, "model", ""))},
            ) as span:
                try:
                    return await super().agenerate(*args, **kwargs)
                except Exception as exc:
                    # Do not copy provider exception text into traces: it can contain
                    # request details or credentials. Logs remain redacted separately.
                    span.set_attribute("error.type", type(exc).__name__)
                    span.set_status(Status(StatusCode.ERROR))
                    raise

        def completion(self, *args: Any, **kwargs: Any) -> Any:
            tracer = get_active_tracer()
            if tracer is None:
                return super().completion(*args, **kwargs)
            with tracer.start_as_current_span(
                "agentgov.llm.call",
                attributes={"gen_ai.request.model": str(getattr(self, "model", ""))},
            ) as span:
                try:
                    return super().completion(*args, **kwargs)
                except Exception as exc:
                    span.set_attribute("error.type", type(exc).__name__)
                    span.set_status(Status(StatusCode.ERROR))
                    raise

    return TracedLLM
