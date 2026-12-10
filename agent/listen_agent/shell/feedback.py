# feedback: chimes, pop-ups, and other apps turned down while you speak (spec §4.5, §3.7)
import json
import logging
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from listen_agent.core.bus import EventBus
from listen_agent.core.events import (
    CaptureEnded,
    CaptureStarted,
    CommandExecuted,
    CommandFailed,
    ConfirmationRequested,
    IntentNotMatched,
    ModeChanged,
)
from listen_agent.core.paths import DUCKING_FILE
from listen_agent.core.worker import Worker

log = logging.getLogger("shell")

DUCK_TO = 0.2  # each other app to 20% of its own level: always a clear drop (owner, 2026-12-08)


class Feedback(Worker):
    """Reacts to events with a chime (player.play), a pop-up (notifier.notify) and ducking
    (mixer.levels / mixer.set_levels: audio sessions as pid -> (process name, level 0-1)).
    Continuous mode is quiet: only "done" and "question" (§3.7)."""

    name = "feedback"

    def __init__(self, bus: EventBus, player: Any, notifier: Any, mixer: Any,
                 restore_file: Path = DUCKING_FILE, own_pid: int | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__(bus, clock)
        self.player, self.notifier, self.mixer = player, notifier, mixer
        self.restore_file = restore_file
        self.own_pid = os.getpid() if own_pid is None else own_pid  # the chimes play in ours
        self.continuous = False
        self.chime_playing = threading.Event()  # the listener ignores the microphone while set
        for event in (ModeChanged, CaptureStarted, CaptureEnded, CommandExecuted,
                      ConfirmationRequested, IntentNotMatched, CommandFailed):
            bus.subscribe(event, self.inbox)
        self.restore()  # a file left behind means Listen stopped while apps were turned down

    def handle(self, event: object) -> None:
        # the chime is Listen's only voice, so it plays even when ducking or the pop-up fails;
        # that error still reaches the worker loop, which reports it
        quiet = self.continuous
        match event:
            case ModeChanged():
                self.continuous = event.continuous
            case CaptureStarted() if not quiet:
                try:
                    self.duck()
                finally:
                    self.chime("listening")
            case CaptureEnded():
                self.restore()  # also in continuous mode: the mode may have changed mid-capture
            case CommandExecuted():
                self.pop_up("done", event.summary)
            case ConfirmationRequested():
                self.pop_up("question", event.question)
            case IntentNotMatched() if not quiet:
                self.chime("not_caught")
            case CommandFailed():
                self.pop_up(None if quiet else "not_caught", "Couldn't do that", event.reason)

    def pop_up(self, chime: str | None, *text: str) -> None:
        # the pop-up first: a chime blocks this thread for up to a second
        try:
            self.notifier.notify(*text)
        finally:
            if chime:
                self.chime(chime)

    def chime(self, name: str) -> None:
        self.chime_playing.set()
        try:
            self.player.play(name)
        finally:
            self.chime_playing.clear()

    def duck(self) -> None:
        if self.restore_file.exists():
            return  # already down: the file holds the real levels, never overwrite them
        others = [{"pid": pid, "name": name, "level": level}
                  for pid, (name, level) in self.mixer.levels().items() if pid != self.own_pid]
        # the levels go to disk before any changes, so a crash at any point can still undo it
        self.restore_file.parent.mkdir(parents=True, exist_ok=True)
        partial = self.restore_file.with_suffix(".tmp")
        partial.write_text(json.dumps(others), encoding="utf-8")
        partial.replace(self.restore_file)  # whole or absent, never half written
        self.mixer.set_levels({app["pid"]: app["level"] * DUCK_TO for app in others})

    def restore(self) -> None:
        try:
            saved = [(int(app["pid"]), app["name"], float(app["level"]))
                     for app in json.loads(self.restore_file.read_text(encoding="utf-8"))]
        except FileNotFoundError:
            return
        except (ValueError, TypeError, KeyError):  # cut off, or the wrong shape (hand-edited)
            log.warning("the ducking restore file can't be read; levels not restored")
            saved = []
        now = self.mixer.levels()
        # a pid reused by another program since the crash keeps its own level
        self.mixer.set_levels({pid: level for pid, name, level in saved
                               if now.get(pid, (None,))[0] == name})
        self.restore_file.unlink()
