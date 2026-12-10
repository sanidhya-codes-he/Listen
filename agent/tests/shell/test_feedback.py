# tests for feedback: which chime and pop-up each event gives, in each mode, and crash-safe ducking
import json

import pytest

from listen_agent.core.bus import EventBus
from listen_agent.core.events import (
    CaptureEnded,
    CaptureStarted,
    CommandExecuted,
    CommandFailed,
    ConfirmationRequested,
    IntentNotMatched,
    ModeChanged,
)
from listen_agent.shell.feedback import Feedback

OWN_PID = 100


class FakePlayer:
    def __init__(self):
        self.played = []
        self.flag_while_playing = []
        self.feedback = None  # set by the fixture: the flag is read during play()

    def play(self, chime):
        self.played.append(chime)
        self.flag_while_playing.append(self.feedback.chime_playing.is_set())


class FakeNotifier:
    def __init__(self):
        self.shown = []

    def notify(self, title, body=""):
        self.shown.append((title, body))


class FakeMixer:
    """Audio sessions: pid -> (process name, level). It also records whether the restore file
    existed at each set_levels call, to prove the file is written first. There is no one-pid
    set_level: each real call lists every session again (about 45 ms), so a duck sets them all at
    once (review of PR 94)."""

    def __init__(self, sessions, restore_file):
        self.sessions = dict(sessions)
        self.restore_file = restore_file
        self.file_when_set = []

    def levels(self):
        return dict(self.sessions)

    def set_levels(self, levels):
        self.file_when_set.append(self.restore_file.exists())
        for pid, level in levels.items():
            if pid in self.sessions:
                self.sessions[pid] = (self.sessions[pid][0], level)


SESSIONS = {OWN_PID: ("python.exe", 1.0), 7: ("Spotify.exe", 0.5), 9: ("chrome.exe", 0.1)}


@pytest.fixture
def parts(tmp_path):
    restore_file = tmp_path / "ducking.json"
    player, notifier = FakePlayer(), FakeNotifier()
    mixer = FakeMixer(SESSIONS, restore_file)
    return player, notifier, mixer, restore_file


def make(parts):
    player, notifier, mixer, restore_file = parts
    feedback = Feedback(EventBus(), player, notifier, mixer, restore_file, own_pid=OWN_PID)
    player.feedback = feedback
    return feedback


DONE, FAILED = CommandExecuted("Opened Google Chrome"), CommandFailed("that app is not running")
QUESTION = ConfirmationRequested("Close Google Chrome?")

# (event, continuous) -> (chimes, pop-ups); the owner's table, 2026-12-08
TABLE = {
    (CaptureStarted(), False): (["listening"], []),
    (CaptureStarted(), True): ([], []),
    (CaptureEnded(), False): ([], []),
    (DONE, False): (["done"], [("Opened Google Chrome", "")]),
    (DONE, True): (["done"], [("Opened Google Chrome", "")]),
    (QUESTION, False): (["question"], [("Close Google Chrome?", "")]),
    (QUESTION, True): (["question"], [("Close Google Chrome?", "")]),
    (IntentNotMatched(), False): (["not_caught"], []),
    (IntentNotMatched(), True): ([], []),
    (FAILED, False): (["not_caught"], [("Couldn't do that", "that app is not running")]),
    (FAILED, True): ([], [("Couldn't do that", "that app is not running")]),
}


@pytest.mark.parametrize("heard, expected", TABLE.items(),
                         ids=[f"{type(e).__name__}-{'continuous' if c else 'wake word'}"
                              for e, c in TABLE])
def test_each_event_gives_its_chime_and_pop_up(parts, heard, expected):
    event, continuous = heard
    feedback = make(parts)
    feedback.handle(ModeChanged(continuous=continuous))
    feedback.handle(event)
    player, notifier, _, _ = parts
    assert (player.played, notifier.shown) == expected


def test_the_microphone_flag_is_set_only_while_a_chime_plays(parts):
    feedback = make(parts)
    feedback.handle(DONE)
    assert parts[0].flag_while_playing == [True]
    assert not feedback.chime_playing.is_set()


def test_the_flag_is_cleared_even_when_the_chime_fails(parts):
    feedback = make(parts)
    parts[0].play = lambda chime: 1 / 0
    with pytest.raises(ZeroDivisionError):
        feedback.handle(DONE)
    assert not feedback.chime_playing.is_set()


def test_capture_turns_other_apps_down_to_a_fifth_of_their_level(parts):
    feedback = make(parts)
    feedback.handle(CaptureStarted())
    mixer = parts[2]
    assert mixer.sessions == {OWN_PID: ("python.exe", 1.0), 7: ("Spotify.exe", 0.1),
                              9: ("chrome.exe", pytest.approx(0.02))}


def test_the_restore_file_is_written_before_any_level_changes(parts):
    feedback = make(parts)
    feedback.handle(CaptureStarted())
    _, _, mixer, restore_file = parts
    assert mixer.file_when_set == [True]
    assert json.loads(restore_file.read_text(encoding="utf-8")) == [
        {"pid": 7, "name": "Spotify.exe", "level": 0.5},
        {"pid": 9, "name": "chrome.exe", "level": 0.1}]


def test_continuous_mode_never_turns_other_apps_down(parts):
    feedback = make(parts)
    feedback.handle(ModeChanged(continuous=True))
    feedback.handle(CaptureStarted())
    _, _, mixer, restore_file = parts
    assert mixer.sessions == SESSIONS
    assert not restore_file.exists()


def broken(*args):
    raise OSError("broken")


def test_the_listening_chime_plays_even_when_turning_apps_down_fails(parts):
    # the chime is Listen's only voice: the owner waits for it after "Hey Jarvis"
    feedback = make(parts)
    parts[2].levels = broken
    with pytest.raises(OSError):  # still reported, as a ModuleError by the worker loop
        feedback.handle(CaptureStarted())
    assert parts[0].played == ["listening"]


@pytest.mark.parametrize("event, chime", [(DONE, "done"), (QUESTION, "question"),
                                          (FAILED, "not_caught")])
def test_the_chime_plays_even_when_the_pop_up_fails(parts, event, chime):
    feedback = make(parts)
    parts[1].notify = broken
    with pytest.raises(OSError):
        feedback.handle(event)
    assert parts[0].played == [chime]


def test_capture_end_restores_the_levels_and_removes_the_file(parts):
    feedback = make(parts)
    feedback.handle(CaptureStarted())
    feedback.handle(CaptureEnded())
    _, _, mixer, restore_file = parts
    assert mixer.sessions == SESSIONS
    assert not restore_file.exists()


def test_a_second_capture_start_never_saves_the_lowered_levels(parts):
    feedback = make(parts)
    feedback.handle(CaptureStarted())
    feedback.handle(CaptureStarted())
    feedback.handle(CaptureEnded())
    assert parts[2].sessions == SESSIONS


def test_switching_to_continuous_while_down_still_restores(parts):
    feedback = make(parts)
    feedback.handle(CaptureStarted())
    feedback.handle(ModeChanged(continuous=True))
    feedback.handle(CaptureEnded())
    assert parts[2].sessions == SESSIONS


def test_after_a_crash_the_next_start_restores_the_saved_levels(parts):
    make(parts).handle(CaptureStarted())  # ducked, then the agent "crashed": no CaptureEnded
    _, _, mixer, restore_file = parts
    assert mixer.sessions != SESSIONS
    make(parts)  # the next start
    assert mixer.sessions == SESSIONS
    assert not restore_file.exists()


def test_a_restore_skips_a_pid_now_used_by_another_program(parts):
    _, _, mixer, restore_file = parts
    restore_file.write_text(json.dumps([{"pid": 7, "name": "Spotify.exe", "level": 0.5},
                                        {"pid": 9, "name": "chrome.exe", "level": 0.9}]),
                            encoding="utf-8")
    mixer.sessions = {7: ("notepad.exe", 0.3), 9: ("chrome.exe", 0.02)}
    make(parts)
    assert mixer.sessions == {7: ("notepad.exe", 0.3), 9: ("chrome.exe", 0.9)}


@pytest.mark.parametrize("content", [
    '[{"pid": 7, "na',  # cut off mid-write
    '5', '{"pid": 7}', '[[7, "Spotify.exe", 0.5]]',  # the wrong shape (hand-edited, a new format)
    '[{"pid": 7, "name": "Spotify.exe"}]', '[{"pid": 7, "name": "Spotify.exe", "level": "loud"}]',
])
def test_an_unreadable_restore_file_is_removed_without_stopping_the_start(parts, caplog, content):
    _, _, mixer, restore_file = parts
    restore_file.write_text(content, encoding="utf-8")
    make(parts)
    assert not restore_file.exists()
    assert "levels not restored" in caplog.text
    assert mixer.sessions == SESSIONS
