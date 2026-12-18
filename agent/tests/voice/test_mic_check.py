# tests for "listen mic-check", on the owner's recording instead of a live microphone
import wave
from pathlib import Path

import pytest

from listen_agent.core.bus import EventBus
from listen_agent.voice.capture import AudioCapture
from listen_agent.voice.mic_check import mic_check

CLIP = Path(__file__).parents[1] / "audio" / "speech.wav"


@pytest.fixture(autouse=True)
def quick_checks(monkeypatch):
    monkeypatch.setattr("listen_agent.voice.capture.CHECK_SECONDS", 0.05)  # stops in 0.05 s, not 2


def checked(windows, sound):
    """The lines mic-check prints for this sound."""
    capture = AudioCapture(
        EventBus(), windows.open_microphone, windows.default_microphone, windows.microphone_muted
    )
    capture.sound.extend(sound)
    lines = []
    assert mic_check(0.3, lines.append, capture) == 0
    return lines


def test_it_prints_when_speech_starts_and_when_the_quiet_after_it_is_long_enough(windows):
    with wave.open(str(CLIP)) as clip:
        recorded = clip.readframes(clip.getnframes())
    chunks = [recorded[i:i + 960] for i in range(0, len(recorded), 960)]
    lines = checked(windows, chunks + [bytes(960)] * 30)  # then 0.9 s of silence
    # the clip: "open Notepad" from chunk 11 to 46, so 0.33 s to 1.41 s
    assert lines[1:3] == ["  0.33 s  speech starts", "  1.41 s  speech stops"]
    assert lines[3].startswith("CPU: ")
    assert len(lines) == 4


def test_a_short_quiet_is_not_the_end_of_speech(windows):
    talk = (b"\x00\x40\x00\xc0" * 240)  # a loud square wave: speech to the detector
    lines = checked(windows, [bytes(960)] * 10 + [talk] * 10 + [bytes(960)] * 20 + [talk] * 10)
    assert [line for line in lines if " s  speech" in line] == ["  0.30 s  speech starts"]


def test_it_prints_that_there_is_no_microphone(windows):
    windows.default = None
    lines = checked(windows, [])
    assert lines[1] == "  0.00 s  microphone: none"
    assert lines[2].startswith("CPU: ")


def test_it_prints_that_windows_mutes_the_microphone(windows):
    windows.muted = True
    lines = checked(windows, [])
    assert lines[1] == "  0.00 s  microphone muted: Listen hears only silence"
