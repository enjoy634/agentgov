from __future__ import annotations

from prometheus_client import Counter, Histogram, generate_latest

from agentgov.runtime.events import RuntimeEvent

HTTP_REQUESTS_TOTAL = Counter(
    "agentgov_http_requests_total",
    "HTTP requests handled by the gateway.",
    ["method", "route", "status"],
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "agentgov_http_request_duration_seconds",
    "HTTP request duration in seconds.",
    ["method", "route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)
SESSION_STATUS_CHANGES_TOTAL = Counter(
    "agentgov_session_status_changes_total",
    "Session status transitions recorded.",
    ["status"],
)
SESSION_EVENTS_TOTAL = Counter(
    "agentgov_session_events_total",
    "Session events recorded.",
    ["kind"],
)
TOOL_CALLS_TOTAL = Counter(
    "agentgov_tool_calls_total",
    "Tool actions emitted by agents.",
    ["tool"],
)
APPROVAL_REQUESTS_TOTAL = Counter(
    "agentgov_approval_requests_total",
    "Approval requests recorded.",
)
APPROVAL_DECISIONS_TOTAL = Counter(
    "agentgov_approval_decisions_total",
    "Approval decisions recorded.",
    ["decision"],
)
POLICY_DENIALS_TOTAL = Counter(
    "agentgov_policy_denials_total",
    "Policy denials recorded.",
)
RECONCILED_SESSIONS_TOTAL = Counter(
    "agentgov_reconciled_sessions_total",
    "Stale active sessions marked interrupted during gateway startup.",
)
STALE_APPROVALS_REJECTED_TOTAL = Counter(
    "agentgov_stale_approvals_rejected_total",
    "Pending approvals rejected fail-closed during gateway startup.",
)
PROMPT_TOKENS_TOTAL = Counter(
    "agentgov_llm_prompt_tokens_total",
    "Prompt tokens reported by runtime usage events.",
)
COMPLETION_TOKENS_TOTAL = Counter(
    "agentgov_llm_completion_tokens_total",
    "Completion tokens reported by runtime usage events.",
)
LLM_COST_TOTAL = Counter(
    "agentgov_llm_cost_usd_total",
    "Model cost in USD reported by runtime usage events.",
)


def observe_http_request(
    method: str,
    route: str,
    status: str,
    duration_seconds: float,
) -> None:
    normalized_method = method.upper()
    if normalized_method not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
        normalized_method = "OTHER"
    HTTP_REQUESTS_TOTAL.labels(method=normalized_method, route=route, status=status).inc()
    HTTP_REQUEST_DURATION_SECONDS.labels(method=normalized_method, route=route).observe(
        max(0.0, duration_seconds)
    )


def record_session_status(status: str) -> None:
    SESSION_STATUS_CHANGES_TOTAL.labels(status=status).inc()


def record_runtime_event(event: RuntimeEvent) -> None:
    SESSION_EVENTS_TOTAL.labels(kind=event.kind).inc()
    if event.kind == "ActionEvent":
        tool = event.payload.get("tool_name")
        TOOL_CALLS_TOTAL.labels(tool=str(tool) if tool else "unknown").inc()
    elif event.kind == "approval_required":
        APPROVAL_REQUESTS_TOTAL.inc()
    elif event.kind == "approval_decided":
        decision = event.payload.get("status")
        APPROVAL_DECISIONS_TOTAL.labels(decision=str(decision) if decision else "unknown").inc()
    elif event.kind == "policy_denied":
        POLICY_DENIALS_TOTAL.inc()


def record_usage_delta(prompt_tokens: int, completion_tokens: int, cost_usd: float) -> None:
    if prompt_tokens > 0:
        PROMPT_TOKENS_TOTAL.inc(prompt_tokens)
    if completion_tokens > 0:
        COMPLETION_TOKENS_TOTAL.inc(completion_tokens)
    if cost_usd > 0:
        LLM_COST_TOTAL.inc(cost_usd)


def render_metrics() -> bytes:
    return generate_latest()
