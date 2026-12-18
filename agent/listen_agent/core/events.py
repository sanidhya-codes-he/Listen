# events: frozen dataclasses that travel on the bus; each records when it was made (UTC)
from dataclasses import dataclass, field
from datetime import UTC, datetime


def _now() -> datetime:
    return datetime.now(UTC)


# kw_only: created_at goes last and by name, so subclasses can have required positional fields
@dataclass(frozen=True, kw_only=True)
class Event:
    created_at: datetime = field(default_factory=_now)


@dataclass(frozen=True)
class ModuleError(Event):
    """A worker caught an error; it keeps running."""

    module: str
    error: str


# S2-15 defines the events feedback reacts to (names from spec §4.3); later issues publish them.
# Text fields are shown in pop-ups, which Action Center keeps: they never quote spoken words.


@dataclass(frozen=True)
class ModeChanged(Event):
    continuous: bool


@dataclass(frozen=True)
class CaptureStarted(Event):
    """The listener started recording a command."""


@dataclass(frozen=True)
class CaptureEnded(Event):
    """Recording stopped; transcription starts."""


@dataclass(frozen=True)
class IntentNotMatched(Event):
    """What was heard matched no command."""


@dataclass(frozen=True)
class ConfirmationRequested(Event):
    question: str  # "Close Google Chrome?"


@dataclass(frozen=True)
class CommandExecuted(Event):
    summary: str  # "Searched Google", never the query


@dataclass(frozen=True)
class CommandFailed(Event):
    reason: str  # an ActionError's message, which never quotes spoken words (S2-04)


@dataclass(frozen=True)
class MicrophoneChanged(Event):
    name: str | None  # what Windows calls the microphone now in use; None: there is none


@dataclass(frozen=True)
class MicrophoneMuted(Event):
    muted: bool  # True: Windows mutes the microphone, so Listen hears only silence
