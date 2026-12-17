import json
import logging
import sys
from typing import Any

from fastapi import FastAPI
from httpx import AsyncClient

from agentgov.observability.logging import JsonFormatter, RedactionFilter
from agentgov.runtime.events import RuntimeEvent
from agentgov.security.redaction import SecretRedactor

FAKE_OPENAI = "sk-" + "unit" * 8
FAKE_GITHUB = "ghp_" + "unit" * 8
FAKE_AGENTGOV = "ag_" + "unit" * 8
FAKE_LITERAL = "custom-known-secret-value"


def test_redactor_masks_common_secret_patterns_and_literals() -> None:
    redactor = SecretRedactor([FAKE_LITERAL])
    text = (
        f"openai={FAKE_OPENAI} github={FAKE_GITHUB} agentgov={FAKE_AGENTGOV} "
        f"Authorization: Bearer {'x' * 40} password=super-secret-pass "
        f"literal={FAKE_LITERAL}"
    )
    redacted = redactor.redact_text(text)
    for secret in (FAKE_OPENAI, FAKE_GITHUB, FAKE_AGENTGOV, FAKE_LITERAL):
        assert secret not in redacted
    assert "x" * 40 not in redacted
    assert "super-secret-pass" not in redacted
    assert "[REDACTED]" in redacted


def test_redactor_masks_private_key_block_and_jwt() -> None:
    pem = (
        "-----BEGIN "
        + "RSA PRIVATE KEY-----"
        + "\nvery-secret-key-material\n"
        + "-----END "
        + "RSA PRIVATE KEY-----"
    )
    jwt = "eyJ" + "a" * 20 + "." + "b" * 20 + "." + "c" * 20
    redacted = SecretRedactor().redact_text(f"{pem} token {jwt}")
    assert "very-secret-key-material" not in redacted
    assert "PRIVATE KEY" not in redacted
    assert jwt not in redacted


def test_redact_value_is_recursive() -> None:
    redactor = SecretRedactor([FAKE_LITERAL])
    payload: dict[str, Any] = {
        "text": f"Bearer {FAKE_OPENAI}",
        "nested": [{"credential": FAKE_LITERAL}],
        "count": 3,
    }
    redacted = redactor.redact_value(payload)
    rendered = json.dumps(redacted)
    assert FAKE_OPENAI not in rendered
    assert FAKE_LITERAL not in rendered
    assert redacted["count"] == 3


def test_redact_value_masks_mapping_keys() -> None:
    redactor = SecretRedactor([FAKE_LITERAL])
    payload = {f"header-{FAKE_OPENAI}": FAKE_LITERAL, "safe": "value"}
    redacted = redactor.redact_value(payload)
    assert all(FAKE_OPENAI not in str(key) for key in redacted)
    assert FAKE_LITERAL not in str(redacted)


def test_json_formatter_does_not_reintroduce_raw_exception_secret() -> None:
    redactor = SecretRedactor([FAKE_LITERAL])
    record = logging.LogRecord(
        "agentgov.test",
        logging.ERROR,
        __file__,
        20,
        "failed",
        None,
        None,
    )
    try:
        raise RuntimeError(f"auth {FAKE_OPENAI} literal {FAKE_LITERAL}")
    except RuntimeError:
        record.exc_info = sys.exc_info()

    assert RedactionFilter(redactor).filter(record) is True
    rendered = JsonFormatter(redactor).format(record)
    payload = json.loads(rendered)
    assert "exception" in payload
    assert FAKE_OPENAI not in rendered
    assert FAKE_LITERAL not in rendered


def test_logging_filter_redacts_message_args_extra_and_traceback() -> None:
    filter_instance = RedactionFilter(SecretRedactor([FAKE_LITERAL]))
    record = logging.LogRecord(
        "agentgov.test",
        logging.ERROR,
        __file__,
        10,
        "credential=%s literal=%s",
        (FAKE_OPENAI, FAKE_LITERAL),
        None,
    )
    record.details = {"nested": [FAKE_OPENAI]}
    try:
        raise RuntimeError(f"failed with {FAKE_OPENAI}")
    except RuntimeError:
        record.exc_info = sys.exc_info()

    assert filter_instance.filter(record) is True
    rendered = f"{record.getMessage()} {record.details} {record.exc_text}"
    assert FAKE_OPENAI not in rendered
    assert FAKE_LITERAL not in rendered


async def test_events_and_approvals_redact_secrets_in_storage(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    project = (
        await client.post("/api/v1/projects", json={"name": "Redaction", "slug": "redaction"})
    ).json()
    session = (
        await client.post(
            f"/api/v1/projects/{project['id']}/sessions",
            json={"title": "Redaction session"},
        )
    ).json()

    accepted = await client.post(
        f"/api/v1/projects/{project['id']}/sessions/{session['id']}/messages",
        json={"text": f"use {FAKE_OPENAI} and test-admin-key"},
    )
    assert accepted.status_code == 202
    events = (
        await client.get(f"/api/v1/projects/{project['id']}/sessions/{session['id']}/events")
    ).json()
    event_text = json.dumps(events)
    assert FAKE_OPENAI not in event_text
    assert "test-admin-key" not in event_text
    assert "[REDACTED]" in event_text

    await app.state.recorder.record_event(
        session["id"],
        RuntimeEvent(
            kind="approval_required",
            source="platform",
            payload={
                "actions": [
                    {
                        "action_id": "action-1",
                        "tool_name": "terminal",
                        "action": {"command": f"echo {FAKE_OPENAI}"},
                        "summary": f"echo {FAKE_OPENAI}",
                    }
                ],
                "reason": "Policy requires approval.",
            },
        ),
    )
    pending = (
        await client.get(f"/api/v1/projects/{project['id']}/approvals?status=pending")
    ).json()
    assert len(pending) == 1
    approval_text = json.dumps(pending[0])
    assert FAKE_OPENAI not in approval_text
    assert "[REDACTED]" in approval_text

    approved = await client.post(
        f"/api/v1/projects/{project['id']}/approvals/{pending[0]['id']}/approve",
        json={"reason": f"looks safe, key is {FAKE_OPENAI}"},
    )
    assert approved.status_code == 200, approved.text
    audit = (await client.get(f"/api/v1/projects/{project['id']}/audit-logs")).json()
    audit_text = json.dumps(audit)
    assert FAKE_OPENAI not in audit_text
    assert "[REDACTED]" in audit_text
