# speech detection: the cheap first gate, so the wake word and Whisper only run on speech (spec §2)
import webrtcvad

SAMPLE_RATE = 16000
# 0 lets the most through, 3 the least. Measured on the owner's voice (2026-12-12): 2 and 3 miss
# parts of a quiet voice, and are no better at ignoring a steady hiss
STRICTNESS = 1


class Vad:
    def __init__(self) -> None:
        self._vad = webrtcvad.Vad(STRICTNESS)

    def is_speech(self, chunk: bytes) -> bool:
        """`chunk` is 30 ms of 16-bit mono sound (960 bytes)."""
        return self._vad.is_speech(chunk, SAMPLE_RATE)
