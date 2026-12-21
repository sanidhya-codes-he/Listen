# fakes shared by the voice tests: Windows and PortAudio, so no test touches a real microphone
import pytest
from comtypes import COMError
from sounddevice import PortAudioError


@pytest.fixture(autouse=True)
def empty_working_folder(tmp_path, monkeypatch):
    """Every voice test runs in its own empty folder: a file written by mistake never lands in
    the repository (one did: agent/sound.raw, from a deliberately broken capture.py, 2026-12-18)."""
    monkeypatch.chdir(tmp_path)


class FakeStream:
    active = True
    closed = False

    def close(self):
        self.active, self.closed = False, True


class FakeWindows:
    """Stands in for the two functions in microphone.py."""

    LAPTOP, HEADSET = ("id-1", "Laptop microphone"), ("id-2", "Headset")

    def __init__(self):
        self.default = self.LAPTOP  # None: there is no microphone
        self.opens = True
        self.muted = False
        # what it raises while `default` is None
        self.missing = COMError(-2147023728, "Element not found.", (None,) * 5)
        self.streams = []  # every stream it opened, oldest first

    def default_microphone(self):
        if self.default is None:
            raise self.missing
        return self.default

    def microphone_muted(self):
        self.default_microphone()  # no microphone: the same error
        return self.muted

    def open_microphone(self, on_sound):
        if not self.opens:
            raise PortAudioError("Error opening RawInputStream")
        self.streams.append(FakeStream())
        return self.streams[-1]


@pytest.fixture
def windows():
    return FakeWindows()
