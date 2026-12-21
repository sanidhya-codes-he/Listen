# tests for the capture worker, with made-up sound: never the real microphone
import logging
import queue
import threading

import pytest
from sounddevice import CallbackFlags

from listen_agent.core.bus import EventBus
from listen_agent.core.events import MicrophoneChanged, MicrophoneMuted
from listen_agent.voice.capture import AudioCapture


@pytest.fixture
def capture(windows, clock):
    return AudioCapture(
        EventBus(), windows.open_microphone, windows.default_microphone, windows.microphone_muted,
        clock,
    )


@pytest.fixture
def announced(capture):
    """Call it for the names announced so far (None: no microphone)."""
    inbox = queue.Queue()
    capture.bus.subscribe(MicrophoneChanged, inbox)
    return lambda: [event.name for event in inbox.queue]


@pytest.fixture
def mutes(capture):
    """Call it for the mute changes announced so far."""
    inbox = queue.Queue()
    capture.bus.subscribe(MicrophoneMuted, inbox)
    return lambda: [event.muted for event in inbox.queue]


OK, LOST = CallbackFlags(), CallbackFlags(2)  # 2: "input overflow", sound was lost


def hear(capture, data, status=OK):
    """What PortAudio does every 30 ms: hand over its memory, the sample count, times and flags."""
    capture.on_sound(data, 480, None, status)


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


def test_the_microphone_opens_at_once_and_is_then_checked_every_2_seconds(capture, windows):
    assert capture.wait_seconds == 0  # the first check does not wait
    capture.run_once()
    assert len(windows.streams) == 1
    assert capture.wait_seconds == 2.0


def test_a_running_microphone_is_left_alone(capture, windows):
    for _ in range(3):
        capture.idle()
    assert len(windows.streams) == 1


def test_a_microphone_that_stopped_is_closed_and_opened_again(capture, windows):
    capture.idle()
    windows.streams[0].active = False
    capture.idle()
    first, second = windows.streams
    assert first.closed
    assert capture.stream is second


def test_without_a_microphone_it_keeps_trying_but_logs_it_once(capture, windows, caplog):
    windows.default = None
    for _ in range(3):
        capture.idle()
    assert caplog.text.count("cannot use a microphone") == 1
    windows.default = windows.LAPTOP
    capture.idle()
    assert capture.stream.active


def test_stopping_listen_closes_the_microphone(capture, windows):
    capture.idle()
    stop = threading.Event()
    stop.set()
    capture.run(stop)
    assert windows.streams[0].closed


def test_another_default_microphone_is_opened_and_announced_once(capture, windows, announced):
    capture.idle()
    windows.default = windows.HEADSET
    for _ in range(3):
        capture.idle()
    laptop, headset = windows.streams
    assert laptop.closed
    assert capture.stream is headset
    assert announced() == ["Headset"]


def test_the_same_microphone_is_not_announced_at_the_start_or_when_opened_again(
    capture, windows, announced
):
    capture.idle()
    windows.streams[0].active = False
    capture.idle()
    assert len(windows.streams) == 2
    assert announced() == []


def test_no_microphone_is_announced_once_and_so_is_its_return(capture, windows, announced):
    capture.idle()
    windows.default = None
    for _ in range(3):
        capture.idle()
    assert announced() == [None]
    assert windows.streams[0].closed
    windows.default = windows.LAPTOP
    capture.idle()
    assert announced() == [None, "Laptop microphone"]


def test_an_oserror_from_windows_also_counts_as_no_microphone(capture, windows, announced):
    # pycaw's first call, CoCreateInstance, raises OSError and not COMError (S2-05, PR 96 review)
    capture.idle()
    windows.default, windows.missing = None, OSError(22, "CoInitialize has not been called")
    for _ in range(3):
        capture.idle()
    assert announced() == [None]
    assert windows.streams[0].closed


def test_a_microphone_that_will_not_open_counts_as_none(capture, windows, announced):
    windows.opens = False
    for _ in range(3):
        capture.idle()
    assert announced() == [None]  # also at the start: Listen can't hear, the owner must know


def test_portaudio_problems_are_logged_at_once_then_at_most_once_a_minute(capture, clock, caplog):
    def problems_logged():
        """The number in each log line about PortAudio's problems."""
        return [record.args[0] for record in caplog.records if "PortAudio" in record.msg]

    capture.idle()
    assert problems_logged() == []  # nothing went wrong yet
    for status in (LOST, OK, LOST, LOST):
        hear(capture, bytes(960), status)
    capture.idle()
    assert problems_logged() == [3]
    hear(capture, bytes(960), LOST)
    clock.advance(58)
    capture.idle()
    assert len(problems_logged()) == 1  # less than a minute later: it waits
    clock.advance(2)
    capture.idle()
    assert problems_logged() == [3, 1]


def test_sound_is_never_written_to_disk_or_to_the_log(capture, tmp_path, caplog):
    # the working folder is tmp_path (conftest): a file written with a relative name lands here
    caplog.set_level(logging.DEBUG)  # every log line, not only warnings
    spoken = b"\x7fWORDS\x01" * 120  # 960 bytes no log line would contain by chance
    stop = threading.Event()
    capture.idle()
    for _ in range(200):
        hear(capture, spoken, LOST)
    capture.idle()
    stop.set()
    capture.run(stop)
    assert list(tmp_path.iterdir()) == []
    assert b"WORDS" not in caplog.text.encode() and "WORDS" not in caplog.text


def test_muted_at_the_start_is_announced_and_so_is_each_change(capture, windows, mutes):
    windows.muted = True
    capture.idle()
    capture.idle()
    assert mutes() == [True]  # once, not every 2 s
    windows.muted = False
    capture.idle()
    windows.muted = True
    capture.idle()
    assert mutes() == [True, False, True]
    assert len(windows.streams) == 1  # the mute is not a reason to open it again


def test_an_unmuted_microphone_at_the_start_is_no_news(capture, mutes):
    capture.idle()
    assert mutes() == []
