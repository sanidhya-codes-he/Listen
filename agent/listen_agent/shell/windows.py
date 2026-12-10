# windows: the real chime player, notifier and mixer behind feedback (tests use fakes instead)
import os
import winsound
from pathlib import Path
from typing import Any

from listen_agent.core.com import com_thread

MEDIA = Path(os.environ.get("SystemRoot", "C:/Windows")) / "Media"
# Windows' own speech sounds: nothing to ship or license (owner, 2026-12-08)
SOUNDS = {"listening": "Speech On", "done": "Speech Off",
          "question": "Speech Disambiguation", "not_caught": "Speech Misrecognition"}


class ChimePlayer:
    def play(self, chime: str) -> None:
        """Plays to the end before returning, so feedback knows when the chime is over."""
        # NODEFAULT: a missing file raises instead of playing Windows' default beep
        winsound.PlaySound(str(MEDIA / f"{SOUNDS[chime]}.wav"),
                           winsound.SND_FILENAME | winsound.SND_NODEFAULT)


def toast(title: str, body: str = "") -> Any:
    from windows_toasts import Toast, ToastAudio  # Windows only: tests with fakes never load it

    # silent: Windows' own notification sound would play over the chime
    return Toast([title, body] if body else [title], audio=ToastAudio(silent=True))


class Notifier:
    def notify(self, title: str, body: str = "") -> None:
        from windows_toasts import WindowsToaster

        # sent as "Listen", which Windows shows at the top (tested on the owner's laptop,
        # 2026-12-08); dropped without an error when Windows' notifications are switched off
        WindowsToaster("Listen").show_toast(toast(title, body))


class Mixer:
    """Other apps' audio sessions, as pid -> (process name, level from 0 to 1)."""

    def levels(self) -> dict[int, tuple[str | None, float]]:
        with com_thread():
            return _read_sessions()

    def set_levels(self, levels: dict[int, float]) -> None:
        """pid -> new level, all in one pass: listing the sessions costs about 45 ms each time."""
        with com_thread():
            _write_sessions(levels)


def _sessions() -> list:
    from pycaw.pycaw import AudioUtilities  # Windows only

    return AudioUtilities.GetAllSessions()


# each in its own function, so pycaw's objects are released before COM is switched off (S2-05)
def _read_sessions() -> dict[int, tuple[str | None, float]]:
    import psutil  # pycaw's own dependency, which names a session's process

    found: dict[int, tuple[str | None, float]] = {}
    for session in _sessions():
        # shortcut: one level per process; a process with two sessions is read by its first
        # and both get one level back. Upgrade if an app with two sessions sounds wrong
        if not session.ProcessId or session.ProcessId in found:
            continue  # 0 is Windows' system sounds, not an app
        try:
            name = session.Process.name()
        except psutil.Error:
            name = None  # the process ended while we looked
        found[session.ProcessId] = (name, session.SimpleAudioVolume.GetMasterVolume())
    return found


def _write_sessions(levels: dict[int, float]) -> None:
    for session in _sessions():
        if session.ProcessId in levels:  # a pid that has gone is simply not found
            level = levels[session.ProcessId]
            session.SimpleAudioVolume.SetMasterVolume(min(1.0, max(0.0, level)), None)
