from __future__ import annotations

import os
import re
from collections.abc import Iterable, Mapping
from typing import Any
from urllib.parse import urlsplit

from agentgov.config import LlmSettings, Settings
from agentgov.runtime.events import RuntimeEvent

REDACTED = "[REDACTED]"


def _key_value_replacement(match: re.Match[str]) -> str:
    return f"{match.group(1)}{match.group(2)}{REDACTED}"


class SecretRedactor:
    """Mask common credential patterns and explicitly known secret values.

    Redaction is intentionally applied to persisted/displayed data (events, audit details,
    logs, error messages), not to the live command or tool arguments used by the runtime.
    """

    _PATTERNS: tuple[tuple[re.Pattern[str], Any], ...] = (
        (
            re.compile(
                r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----.*?"
                r"-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
                re.DOTALL,
            ),
            REDACTED,
        ),
        (
            re.compile(
                r"(?i)\b(?:authorization\s*[:=]\s*)?(?:bearer|basic)\s+"
                r"[A-Za-z0-9._~+/=-]{8,}"
            ),
            REDACTED,
        ),
        (
            re.compile(
                r"(?i)\b(api[_-]?key|access[_-]?token|refresh[_-]?token|"
                r"client[_-]?secret|secret|password|passwd|token)"
                r"\b(\s*[:=]\s*[\"']?)([^\s\"',;]{8,})"
            ),
            _key_value_replacement,
        ),
        (re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{20,}\b"), REDACTED),
        (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), REDACTED),
        (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), REDACTED),
        (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), REDACTED),
        (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"), REDACTED),
        (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), REDACTED),
        (
            re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
            REDACTED,
        ),
        (re.compile(r"\bag_[A-Za-z0-9_-]{20,}\b"), REDACTED),
    )

    def __init__(self, secret_values: Iterable[str] = ()) -> None:
        unique: list[str] = []
        for value in secret_values:
            if value and len(value) >= 6 and value not in unique:
                unique.append(value)
        self._secret_values = tuple(sorted(unique, key=len, reverse=True))

    def redact_text(self, value: str) -> str:
        if not value:
            return value
        text = value
        for pattern, replacement in self._PATTERNS:
            text = pattern.sub(replacement, text)
        for secret in self._secret_values:
            if secret in text:
                text = text.replace(secret, REDACTED)
        return text

    def redact_value(self, value: Any) -> Any:
        if isinstance(value, str):
            return self.redact_text(value)
        if isinstance(value, Mapping):
            return {
                self.redact_value(key) if isinstance(key, str) else key: self.redact_value(item)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [self.redact_value(item) for item in value]
        if isinstance(value, tuple):
            return tuple(self.redact_value(item) for item in value)
        return value

    def redact_event(self, event: RuntimeEvent) -> RuntimeEvent:
        return event.model_copy(update={"payload": self.redact_value(event.payload)})


def build_secret_redactor(settings: Settings) -> SecretRedactor:
    values: list[str] = []
    if settings.admin_api_key is not None:
        values.append(settings.admin_api_key.get_secret_value())
    if settings.metrics_token is not None:
        values.append(settings.metrics_token.get_secret_value())

    llm_settings = LlmSettings()
    if llm_settings.api_key is not None:
        values.append(llm_settings.api_key.get_secret_value())
    if llm_settings.base_url:
        parsed = urlsplit(llm_settings.base_url)
        if parsed.password:
            values.append(parsed.password)

    for name, value in os.environ.items():
        upper = name.upper()
        if (
            value
            and len(value) >= 12
            and (
                upper.endswith(("_API_KEY", "_SECRET", "_TOKEN", "_PASSWORD"))
                or upper in {"LLM_API_KEY", "AGENTGOV_ADMIN_API_KEY"}
            )
        ):
            values.append(value)
    return SecretRedactor(values)
