# tests for speech detection, on a real recording: the owner saying "open Notepad"
import wave
from array import array
from pathlib import Path

import pytest

from listen_agent.voice.vad import Vad

CLIP = Path(__file__).parents[1] / "audio" / "speech.wav"
SAMPLES = 480  # 30 ms at 16 kHz
TALKING, QUIET_AFTER = slice(12, 41), slice(47, 51)  # in chunks, from the clip's loudness


def heard(volume=1.0):
    """What a new Vad says about each 30 ms chunk of the clip, played at this volume."""
    with wave.open(str(CLIP)) as clip:
        recorded = array("h", clip.readframes(clip.getnframes()))
    sound = array("h", (int(sample * volume) for sample in recorded))
    vad = Vad()
    return [vad.is_speech(sound[i:i + SAMPLES].tobytes()) for i in range(0, len(sound), SAMPLES)]


@pytest.mark.parametrize("volume", [1.0, 0.1])  # 0.1: like speaking from across the room
def test_talking_is_speech_and_the_quiet_after_it_is_not(volume):
    marks = heard(volume)
    assert all(marks[TALKING])
    assert not any(marks[QUIET_AFTER])


def test_silence_is_not_speech():
    vad = Vad()
    assert not any(vad.is_speech(bytes(2 * SAMPLES)) for _ in range(50))
