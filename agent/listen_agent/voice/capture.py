# microphone capture: puts each 30 ms of sound into a box that keeps the newest 3 s (spec §4.1)
import logging
import threading
import time
from collections import deque
from collections.abc import Callable

from sounddevice import PortAudioError, RawInputStream

from listen_agent.core.bus import EventBus
from listen_agent.core.worker import Worker
from listen_agent.voice.microphone import open_microphone

log = logging.getLogger("voice")

BOX_CHUNKS = 100  # of 30 ms each: 3 s
CHECK_SECONDS = 2.0


class AudioCapture(Worker):
    name = "audio"
    wait_seconds = 0.0  # so the microphone opens at once; idle() then sets CHECK_SECONDS

    def __init__(
        self,
        bus: EventBus,
        open_stream: Callable[..., RawInputStream] = open_microphone,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(bus, clock)
        self.open_stream = open_stream
        self.stream: RawInputStream | None = None
        self.failing = False  # True while no microphone opens, so the log says it only once
        # the listener takes chunks out (S2-14); if it is stuck, new chunks push out the oldest
        self.sound: deque[bytes] = deque(maxlen=BOX_CHUNKS)

    def on_sound(self, data: object, frames: int, when: object, status: object) -> None:
        """PortAudio calls this in its own thread every 30 ms, so it must never wait or raise."""
        self.sound.append(bytes(data))  # a copy: PortAudio reuses its memory

    def run(self, stop: threading.Event) -> None:
        try:
            super().run(stop)
        finally:
            self.close()

    def idle(self) -> None:
        """Every 2 s (nothing is ever sent to this worker's inbox): is the microphone running?"""
        self.wait_seconds = CHECK_SECONDS
        try:
            if self.stream and self.stream.active:
                return
            if self.stream:
                log.warning("the microphone stopped; opening it again")
            self.close()
            self.stream = self.open_stream(self.on_sound)
        except PortAudioError as error:
            if not self.failing:
                log.warning("cannot open a microphone, trying every 2 s: %s", error)
            self.failing = True
        else:
            log.info("the microphone is open")
            self.failing = False

    def close(self) -> None:
        if self.stream:
            self.stream.close()
            self.stream = None
