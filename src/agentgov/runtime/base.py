from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

from agentgov.runtime.events import RuntimeEvent

EventCallback = Callable[[str, RuntimeEvent], Awaitable[None]]
StatusCallback = Callable[[str, str], Awaitable[None]]


@dataclass(frozen=True, slots=True)
class SessionRuntimeSpec:
    """Everything a runtime needs to create or resume a session."""

    session_id: str
    workspace_dir: str
    persistence_root: str


class RuntimeNotConfiguredError(RuntimeError):
    """The runtime cannot start because required model configuration is missing."""


class SessionBusyError(RuntimeError):
    """A message was sent while the session still has an active run."""


class UnknownSessionError(RuntimeError):
    """The runtime has not seen this session."""


class Runtime(Protocol):
    async def send_message(self, spec: SessionRuntimeSpec, text: str) -> None: ...

    async def stop(self, session_id: str) -> None: ...

    async def aclose(self) -> None: ...
