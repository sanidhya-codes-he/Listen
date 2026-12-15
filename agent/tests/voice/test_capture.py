# tests for the capture worker, with made-up sound: never the real microphone
from listen_agent.core.bus import EventBus
from listen_agent.voice.capture import AudioCapture


def hear(capture, data):
    """What PortAudio does every 30 ms: hand over its memory, the sample count, times and flags."""
    capture.on_sound(data, 480, None, None)


def test_the_sound_box_keeps_only_the_newest_3_seconds():
    capture = AudioCapture(EventBus())
    for number in range(102):
        hear(capture, bytes([number]))
    assert list(capture.sound) == [bytes([number]) for number in range(2, 102)]  # 0, 1 pushed out


def test_a_chunk_is_a_copy_because_portaudio_reuses_its_memory():
    capture = AudioCapture(EventBus())
    memory = bytearray(b"first")
    hear(capture, memory)
    memory[:] = b"later"  # the next 30 ms are written over the same memory
    hear(capture, memory)
    assert list(capture.sound) == [b"first", b"later"]
