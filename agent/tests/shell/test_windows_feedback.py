# tests for the real chime player, notifier and mixer behind feedback (Windows only)
import subprocess
import sys

import pytest

from listen_agent.shell.windows import MEDIA, SOUNDS, toast


def test_each_chime_is_one_of_windows_speech_sounds():
    # the owner's choice, 2026-12-08
    assert SOUNDS == {"listening": "Speech On", "done": "Speech Off",
                      "question": "Speech Disambiguation", "not_caught": "Speech Misrecognition"}
    missing = [name for name in SOUNDS.values() if not (MEDIA / f"{name}.wav").exists()]
    if len(missing) == len(SOUNDS):
        pytest.skip(f"no Windows speech sounds in {MEDIA} (a server image, like CI's)")
    assert missing == []


def test_pop_ups_are_silent_so_only_the_chime_is_heard():
    shown = toast("Couldn't do that", "that app is not running")
    assert shown.text_fields == ["Couldn't do that", "that app is not running"]
    assert shown.audio.silent
    assert toast("Opened Google Chrome").text_fields == ["Opened Google Chrome"]


@pytest.mark.parametrize("first", ["read", "write"])
def test_the_mixer_works_on_a_worker_thread(first):
    # feedback runs on its own thread, where COM is not set up (as in S2-05). A fresh process, so
    # no earlier test sets it up; pycaw is loaded on the main thread first, because loading it
    # switches COM on in the loading thread only. Once one thread has used the sessions, Windows
    # lets later threads in the process do so without COM (measured), so each of reading and
    # writing goes first in a process of its own. Writes back each level it read: no app changes
    probe = (
        "import sys\n"
        "import threading\n"
        "from pycaw.pycaw import AudioUtilities\n"
        "from listen_agent.shell.windows import Mixer\n"
        "mixer, seen = Mixer(), []\n"
        "def on_a_new_thread(work):\n"
        "    def run():\n"
        "        try:\n"
        "            seen.append(work())\n"
        "        except Exception as error:\n"
        "            seen.append(repr(error))\n"
        "    thread = threading.Thread(target=run)\n"
        "    thread.start()\n"
        "    thread.join()\n"
        "    return seen[-1]\n"
        "if sys.argv[1] == 'write':\n"  # pid -1 is no process: nothing changes
        "    on_a_new_thread(lambda: mixer.set_levels({-1: 0.5}))\n"
        "before = on_a_new_thread(mixer.levels)\n"
        "on_a_new_thread(lambda: mixer.set_levels({pid: level\n"
        "                                          for pid, (name, level) in before.items()}))\n"
        "after = on_a_new_thread(mixer.levels)\n"
        "errors = [item for item in seen if isinstance(item, str)]\n"
        "same = all(abs(after.get(pid, (name, level))[1] - level) < 0.01\n"
        "           for pid, (name, level) in before.items()) if not errors else errors\n"
        "print(len(before) if isinstance(before, dict) else -1, same)\n"
    )
    out = subprocess.run([sys.executable, "-c", probe, first], capture_output=True, text=True,
                         timeout=60)
    if out.stdout.startswith("0 "):
        pytest.skip("no app is playing sound here (CI has no audio sessions)")
    # COMError 0x80070490 "Element not found": Windows has no speaker to ask (CI's runner)
    if "-2147023728" in out.stdout:
        pytest.skip("no sound device here (CI has none)")
    assert out.stdout.strip().endswith(" True"), out.stdout + out.stderr
