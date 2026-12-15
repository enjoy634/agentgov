from typing import Any

from pydantic import BaseModel, ConfigDict


class RuntimeEvent(BaseModel):
    """An event produced by a runtime, ready to be stored and streamed."""

    model_config = ConfigDict(extra="forbid")

    kind: str
    source: str | None = None
    payload: dict[str, Any]
    sdk_event_id: str | None = None


def from_sdk_event(event: Any) -> RuntimeEvent:
    """Normalize an OpenHands SDK event without coupling the public API to its schema."""
    return RuntimeEvent(
        kind=event.kind,
        source=event.source,
        payload=event.model_dump(mode="json"),
        sdk_event_id=event.id,
    )
