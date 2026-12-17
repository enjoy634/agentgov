import asyncio

from agentgov.models import SessionStatus
from agentgov.runtime.base import EventCallback, SessionRuntimeSpec, StatusCallback
from agentgov.runtime.events import RuntimeEvent


class FakeRuntime:
    """Deterministic runtime for API tests and local demos without a model call."""

    def __init__(
        self,
        event_callback: EventCallback,
        status_callback: StatusCallback,
        *,
        delay_seconds: float = 0.0,
    ) -> None:
        self._event_callback = event_callback
        self._status_callback = status_callback
        self._running: set[str] = set()
        self._delay_seconds = delay_seconds

    async def send_message(self, spec: SessionRuntimeSpec, text: str) -> None:
        session_id = spec.session_id
        self._running.add(session_id)
        try:
            await self._status_callback(session_id, SessionStatus.RUNNING.value)
            await self._event_callback(
                session_id,
                RuntimeEvent(kind="message", source="user", payload={"text": text}),
            )
            if self._delay_seconds:
                await asyncio.sleep(self._delay_seconds)
            await self._event_callback(
                session_id,
                RuntimeEvent(
                    kind="message",
                    source="agent",
                    payload={"text": f"Fake response to: {text}"},
                ),
            )
            await self._status_callback(session_id, SessionStatus.FINISHED.value)
        finally:
            self._running.discard(session_id)

    async def stop(self, session_id: str) -> None:
        await self._status_callback(session_id, SessionStatus.STOPPED.value)

    async def resume(self, spec: SessionRuntimeSpec) -> None:
        session_id = spec.session_id
        await self._status_callback(session_id, SessionStatus.RUNNING.value)
        await self._event_callback(
            session_id,
            RuntimeEvent(
                kind="message",
                source="agent",
                payload={"text": "Approval granted; resuming."},
            ),
        )
        await self._status_callback(session_id, SessionStatus.FINISHED.value)

    async def reject_pending(self, spec: SessionRuntimeSpec, reason: str) -> None:
        session_id = spec.session_id
        await self._status_callback(session_id, SessionStatus.RUNNING.value)
        await self._event_callback(
            session_id,
            RuntimeEvent(
                kind="message",
                source="agent",
                payload={"text": f"Action rejected: {reason}"},
            ),
        )
        await self._status_callback(session_id, SessionStatus.FINISHED.value)

    async def aclose(self) -> None:
        return None
