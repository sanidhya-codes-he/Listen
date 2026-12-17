# tests for the capture worker, with made-up sound: never the real microphone
import threading

import pytest
from sounddevice import PortAudioError

from listen_agent.core.bus import EventBus
from listen_agent.voice.capture import AudioCapture


class FakeStream:
    active = True
    closed = False

    def close(self):
        self.active, self.closed = False, True


class FakeMicrophone:
    """Opens like open_microphone. While `present` is False there is no microphone."""

    def __init__(self):
        self.present = True
        self.streams = []  # every stream it opened, oldest first

    def __call__(self, on_sound):
        if not self.present:
            raise PortAudioError("Error querying device -1")
        self.streams.append(FakeStream())
        return self.streams[-1]


@pytest.fixture
def microphone():
    return FakeMicrophone()


@pytest.fixture
def capture(microphone):
    return AudioCapture(EventBus(), microphone)


def hear(capture, data):
    """What PortAudio does every 30 ms: hand over its memory, the sample count, times and flags."""
    capture.on_sound(data, 480, None, None)


def test_the_sound_box_keeps_only_the_newest_3_seconds(capture):
    for number in range(102):
        hear(capture, bytes([number]))
    assert list(capture.sound) == [bytes([number]) for number in range(2, 102)]  # 0, 1 pushed out


def test_a_chunk_is_a_copy_because_portaudio_reuses_its_memory(capture):
    memory = bytearray(b"first")
    hear(capture, memory)
    memory[:] = b"later"  # the next 30 ms are written over the same memory
    hear(capture, memory)
    assert list(capture.sound) == [b"first", b"later"]


def test_the_microphone_opens_at_once_and_is_then_checked_every_2_seconds(capture, microphone):
    assert capture.wait_seconds == 0  # the first check does not wait
    capture.run_once()
    assert len(microphone.streams) == 1
    assert capture.wait_seconds == 2.0


def test_a_running_microphone_is_left_alone(capture, microphone):
    for _ in range(3):
        capture.idle()
    assert len(microphone.streams) == 1


def test_a_microphone_that_stopped_is_closed_and_opened_again(capture, microphone):
    capture.idle()
    microphone.streams[0].active = False
    capture.idle()
    first, second = microphone.streams
    assert first.closed
    assert capture.stream is second


def test_without_a_microphone_it_keeps_trying_but_logs_it_once(capture, microphone, caplog):
    microphone.present = False
    for _ in range(3):
        capture.idle()
    assert caplog.text.count("cannot open a microphone") == 1
    microphone.present = True
    capture.idle()
    assert capture.stream.active


def test_stopping_listen_closes_the_microphone(capture, microphone):
    capture.idle()
    stop = threading.Event()
    stop.set()
    capture.run(stop)
    assert microphone.streams[0].closed
