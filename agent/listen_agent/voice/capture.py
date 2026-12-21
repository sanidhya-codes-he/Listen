# microphone capture: puts each 30 ms of sound into a box that keeps the newest 3 s (spec §4.1)
import logging
import threading
import time
from collections import deque
from collections.abc import Callable

from comtypes import COMError
from sounddevice import PortAudioError, RawInputStream

from listen_agent.core.bus import EventBus
from listen_agent.core.events import MicrophoneChanged, MicrophoneMuted
from listen_agent.core.worker import Worker
from listen_agent.voice.microphone import default_microphone, microphone_muted, open_microphone

log = logging.getLogger("voice")

BOX_CHUNKS = 100  # of 30 ms each: 3 s
CHECK_SECONDS = 2.0
PROBLEMS_EVERY = 60.0  # seconds: at most one log line about PortAudio's problems
NOT_OPENED_YET = ("", "")


class AudioCapture(Worker):
    name = "audio"
    wait_seconds = 0.0  # so the microphone opens at once; idle() then sets CHECK_SECONDS

    def __init__(
        self,
        bus: EventBus,
        open_microphone: Callable[..., RawInputStream] = open_microphone,
        default_microphone: Callable[[], tuple[str, str]] = default_microphone,
        microphone_muted: Callable[[], bool] = microphone_muted,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(bus, clock)
        self.open_microphone = open_microphone
        self.default_microphone = default_microphone
        self.microphone_muted = microphone_muted
        self.muted: bool | None = None  # None: not known yet
        self.stream: RawInputStream | None = None
        # the (id, name) of the one in use; None: none can be used
        self.microphone: tuple[str, str] | None = NOT_OPENED_YET
        # the listener takes chunks out (S2-14); if it is stuck, new chunks push out the oldest
        self.sound: deque[bytes] = deque(maxlen=BOX_CHUNKS)
        # chunks PortAudio flagged; only its thread adds, only this one reads, so no lock
        self.problems = 0
        self.problems_logged, self.logged_at = 0, -PROBLEMS_EVERY

    def on_sound(self, data: object, frames: int, when: object, status: object) -> None:
        """PortAudio calls this in its own thread every 30 ms, so it must never wait or raise."""
        self.sound.append(bytes(data))  # a copy: PortAudio reuses its memory
        if status:
            self.problems += 1

    def run(self, stop: threading.Event) -> None:
        try:
            super().run(stop)
        finally:
            self.close()

    def idle(self) -> None:
        """Every 2 s (nothing is ever sent to this worker's inbox): is the right one running?"""
        self.wait_seconds = CHECK_SECONDS
        self.log_problems()
        try:
            # asked before opening: if it changes in between, the next check sees the difference
            default = self.default_microphone()
            if not (self.stream and self.stream.active and default == self.microphone):
                self.open(default)
            muted = self.microphone_muted()
        # pycaw raises COMError, or OSError from its first call; PortAudio raises its own. Not every
        # Exception: a real bug would then look like "cannot use a microphone"
        except (COMError, OSError, PortAudioError) as error:
            self.close()
            if self.microphone is not None:
                log.warning("cannot use a microphone, trying every 2 s: %s", error)
            self.now_using(None)
        else:
            self.now_muted(muted)

    def open(self, default: tuple[str, str]) -> None:
        if self.stream:
            log.warning("the microphone stopped, or Windows uses another one; opening it again")
        self.close()
        self.stream = self.open_microphone(self.on_sound)
        log.info("the microphone is open: %s", default[1])
        self.now_using(default)

    def log_problems(self) -> None:
        new = self.problems - self.problems_logged
        if new and self.clock() - self.logged_at >= PROBLEMS_EVERY:
            log.warning("PortAudio reported a problem with %d chunks of sound (lost or late)", new)
            self.problems_logged += new
            self.logged_at = self.clock()

    def now_using(self, microphone: tuple[str, str] | None) -> None:
        before, self.microphone = self.microphone, microphone
        # at the start, finding a microphone is no news; finding none is
        normal_start = before == NOT_OPENED_YET and microphone is not None
        if microphone != before and not normal_start:
            self.bus.publish(MicrophoneChanged(microphone[1] if microphone else None))

    def now_muted(self, muted: bool) -> None:
        before, self.muted = self.muted, muted
        # at the start, a working microphone is no news; a muted one is
        if muted != before and (muted or before is not None):
            if muted:
                log.warning("Windows mutes the microphone: Listen hears only silence")
            else:
                log.info("the microphone is no longer muted")
            self.bus.publish(MicrophoneMuted(muted))

    def close(self) -> None:
        if self.stream:
            self.stream.close()
            self.stream = None
