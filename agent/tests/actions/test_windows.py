# tests for the real Windows layer: why a launch failed (CI runs on Windows too)
import subprocess
import sys

import pytest

from listen_agent.actions import windows
from listen_agent.actions.registry import ActionError, AppNotInstalledError


@pytest.mark.parametrize("gone", [
    "Gone.lnk", r"shell:AppsFolder\Listen.NoSuchApp_8wekyb3d8bbwe!App"], ids=["shortcut", "store"])
def test_launching_an_app_that_is_gone_says_it_is_not_installed(tmp_path, gone):
    # real ShellExecuteExW, code 2; Windows' own error box is off, or this would wait for a click
    target = tmp_path / gone if gone.endswith(".lnk") else gone
    with pytest.raises(AppNotInstalledError, match="isn't installed any more"):
        windows.WindowsSystem(apps=None).launch(target)


@pytest.mark.parametrize(("code", "message"), [
    (2, "the app isn't installed any more"), (3, "the app isn't installed any more"),
    (5, "Windows blocked the app"), (1260, "Windows blocked the app"),
    (1223, "starting the app was cancelled"), (8, "the app could not be started")])
def test_each_windows_error_code_says_why(code, message):
    # 5, 1260 and 1223 can't be caused safely in a test: the mapping is checked on its own
    error = windows.launch_error(code)
    assert isinstance(error, ActionError)
    assert str(error) == message
    assert isinstance(error, AppNotInstalledError) == (code in (2, 3))  # only "gone" rebuilds


def test_the_volume_works_on_a_worker_thread():
    # S2-16 runs actions off the main thread, after the main thread loaded pycaw: COM is then not
    # set up on the worker (measured 2026-12-01). A fresh process, so no earlier test sets it up.
    # Writes back the level it read, so the speakers don't change
    probe = (
        "import threading\n"
        "from pycaw.pycaw import AudioUtilities\n"
        "from listen_agent.actions.windows import WindowsSystem\n"
        "system = WindowsSystem(None)\n"
        "try:\n"
        "    before = system.volume()\n"
        "except Exception as error:\n"
        "    print('no speakers', repr(error))\n"
        "    raise SystemExit\n"
        "result = []\n"
        "def work():\n"
        "    try:\n"
        "        system.set_volume(*system.volume())\n"
        "        result.append(system.volume() == before)\n"
        "    except Exception as error:\n"
        "        result.append(repr(error))\n"
        "worker = threading.Thread(target=work)\n"
        "worker.start()\n"
        "worker.join()\n"
        "print(result)\n"
    )
    out = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=60)
    if out.stdout.startswith("no speakers"):
        pytest.skip(out.stdout)  # a machine with no sound device (CI may have none)
    assert out.stdout.strip() == "[True]", out.stdout + out.stderr


class RecordingSpeakers:
    def __init__(self):
        self.calls = []

    def SetMasterVolumeLevelScalar(self, level, context):  # noqa: N802 (pycaw's names)
        self.calls.append(("level", level))

    def SetMute(self, muted, context):  # noqa: N802
        self.calls.append(("mute", muted))


@pytest.mark.parametrize(("muted", "order"), [
    (True, [("mute", True), ("level", 1.0)]),  # muting: silent first, then the new level
    (False, [("level", 1.0), ("mute", False)]),  # unmuting: the new level first, then sound
])
def test_the_speakers_are_never_loud_for_a_moment(monkeypatch, muted, order):
    # S2-06 undoes "volume 20" said while muted at 100 with set_volume(100, True) (review of PR 91).
    # Replaces the private _speakers (rule 3): real speakers can't show the order of two calls
    speakers = RecordingSpeakers()
    monkeypatch.setattr(windows, "_speakers", lambda: speakers)
    windows.WindowsSystem(apps=None).set_volume(100, muted)
    assert speakers.calls == order
