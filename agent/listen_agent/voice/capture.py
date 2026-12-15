# microphone capture: puts each 30 ms of sound into a box that keeps the newest 3 s (spec §4.1)
import time
from collections import deque
from collections.abc import Callable

from listen_agent.core.bus import EventBus
from listen_agent.core.worker import Worker

BOX_CHUNKS = 100  # of 30 ms each: 3 s


class AudioCapture(Worker):
    name = "audio"

    def __init__(self, bus: EventBus, clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__(bus, clock)
        # the listener takes chunks out (S2-14); if it is stuck, new chunks push out the oldest
        self.sound: deque[bytes] = deque(maxlen=BOX_CHUNKS)

    def on_sound(self, data: object, frames: int, when: object, status: object) -> None:
        """PortAudio calls this in its own thread every 30 ms, so it must never wait or raise."""
        self.sound.append(bytes(data))  # a copy: PortAudio reuses its memory
