# pre-roll: the last 0.3 s of sound, so a recording does not lose its first word (spec §4.2)
from collections import deque

CHUNKS = 10  # of 30 ms each


class PreRoll:
    def __init__(self) -> None:
        self._chunks: deque[bytes] = deque(maxlen=CHUNKS)

    def push(self, chunk: bytes) -> None:
        self._chunks.append(chunk)

    def take(self) -> bytes:
        """The kept sound, oldest first. Empties it, so the next recording has no old sound."""
        sound = b"".join(self._chunks)
        self._chunks.clear()
        return sound
