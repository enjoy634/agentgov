from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from agentgov.security.redaction import SecretRedactor

_STANDARD_RECORD_KEYS = frozenset(
    {
        "args",
        "asctime",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "message",
        "module",
        "msecs",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "thread",
        "threadName",
        "taskName",
    }
)


class JsonFormatter(logging.Formatter):
    """Small structured log formatter; keeps exception text and extra fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _STANDARD_RECORD_KEYS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


class RedactionFilter(logging.Filter):
    """Mask secrets in messages, extra fields, arguments, and formatted tracebacks."""

    def __init__(self, redactor: SecretRedactor) -> None:
        super().__init__()
        self._redactor = redactor

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._redactor.redact_text(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(self._redactor.redact_value(value) for value in record.args)
        elif isinstance(record.args, dict):
            record.args = self._redactor.redact_value(record.args)
        for key, value in list(record.__dict__.items()):
            if key in _STANDARD_RECORD_KEYS or key in {"msg", "args", "exc_text"}:
                continue
            if isinstance(value, str):
                record.__dict__[key] = self._redactor.redact_text(value)
            elif isinstance(value, (list, dict, tuple)):
                record.__dict__[key] = self._redactor.redact_value(value)
        if record.exc_info:
            formatter = logging.Formatter()
            record.exc_text = self._redactor.redact_text(formatter.formatException(record.exc_info))
        elif isinstance(record.exc_text, str):
            record.exc_text = self._redactor.redact_text(record.exc_text)
        return True


def install_redaction_filter(redactor: SecretRedactor) -> None:
    """Attach a redaction filter to all currently configured logging handlers."""
    filter_instance = RedactionFilter(redactor)
    handlers: set[logging.Handler] = set(logging.getLogger().handlers)
    for logger in logging.getLogger().manager.loggerDict.values():
        if isinstance(logger, logging.Logger):
            handlers.update(logger.handlers)
    if logging.lastResort is not None:
        handlers.add(logging.lastResort)
    for handler in handlers:
        handler.filters = [
            item for item in handler.filters if not isinstance(item, RedactionFilter)
        ]
        handler.addFilter(filter_instance)


def configure_logging(log_level: str, log_format: str) -> None:
    """Apply the JSON formatter when requested; text mode leaves handlers untouched."""
    if log_format != "json":
        return
    root = logging.getLogger()
    root.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    if not root.handlers:
        root.addHandler(logging.StreamHandler())
    formatter = JsonFormatter()
    for handler in root.handlers:
        handler.setFormatter(formatter)
