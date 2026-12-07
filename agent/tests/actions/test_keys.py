# tests for the key gate: every key combination passes it, in command files and before pressing
import pytest

from listen_agent.actions.keys import check_keys
from listen_agent.actions.registry import ActionError


@pytest.mark.parametrize(("keys", "modifiers", "key"), [
    ("ctrl+shift+t", {"ctrl", "shift"}, "t"),  # Terminal / Chrome: new tab
    ("alt+shift+d", {"alt", "shift"}, "d"),
    ("ctrl+tab", {"ctrl"}, "tab"),
    ("Ctrl + W", {"ctrl"}, "w"),  # spelling in a command file: case and spaces don't matter
    ("f5", set(), "f5"),  # a named key needs no modifier: it types nothing
    ("shift+pagedown", {"shift"}, "pagedown"),
])
def test_allowed_combinations(keys, modifiers, key):
    assert check_keys(keys) == (frozenset(modifiers), key)


@pytest.mark.parametrize(("keys", "reason"), [
    # allow list: only ctrl, alt and shift, then exactly one known key; no Windows key at all
    ("win+r", "'win' is not an allowed key"),  # the Run box: start any program
    ("win+x", "'win' is not an allowed key"),
    ("win+l", "'win' is not an allowed key"),
    ("ctrl+alt+del", "'del' is not an allowed key"),
    ("ctrl+hello", "'hello' is not an allowed key"),  # free text
    ("ctrl+t+w", "'t' is not an allowed key"),  # one key only, after the modifiers
    ("ctrl+ctrl+t", "'ctrl' appears twice"),
    ("", "'' is not an allowed key"),
    ("ctrl+", "'' is not an allowed key"),
    # no typing: a letter or digit needs ctrl or alt
    ("c", "would type text"),
    ("shift+c", "would type text"),
    ("7", "would type text"),
    # block list: critical combinations made only of allowed keys, also with modifiers added
    ("ctrl+alt+delete", "is blocked"),
    ("ctrl+shift+esc", "is blocked"),  # Task Manager
    ("alt+tab", "is blocked"),  # switches app: the next keys land somewhere else
    ("alt+shift+tab", "is blocked"),
    ("alt+f4", "is blocked"),  # closes the app without close_app's confirmation
    ("ctrl+alt+f4", "is blocked"),
    ("ctrl+esc", "is blocked"),  # opens Start, like the win key (review of PR 91)
    ("alt+esc", "is blocked"),  # sends the window to the back, like alt+tab (review of PR 91)
])
def test_refused_combinations_say_why(keys, reason):
    with pytest.raises(ActionError, match=reason):
        check_keys(keys)
