# tests for press_keys: allowed keys only, and only into the app named in when_app, in front
import re

import pytest

from listen_agent.actions.registry import ActionError, load_primitives, run


@pytest.fixture(autouse=True)
def primitives():
    load_primitives()


def app(system, name):
    return system.apps.find(name)[0]


def test_presses_the_keys_into_the_app_in_front(system):
    system.front = app(system, "terminal")
    assert run("press_keys", system, keys="ctrl+shift+t", when_app="terminal") is None
    assert system.calls == [("press", frozenset({"ctrl", "shift"}), "t")]


@pytest.mark.parametrize("front", ["visual studio code", None], ids=["another app", "nothing"])
def test_nothing_is_pressed_when_the_app_is_not_in_front(system, front):
    # the owner (2026-12-06): Listen never brings an app forward to press keys into it
    system.front = front and app(system, front)
    with pytest.raises(ActionError, match="isn't in front"):
        run("press_keys", system, keys="ctrl+shift+t", when_app="terminal")
    assert system.calls == []


@pytest.mark.parametrize("keys", ["win+r", "alt+f4", "c"])
def test_refused_keys_are_never_pressed_even_into_the_right_app(system, keys):
    system.front = app(system, "terminal")
    with pytest.raises(ActionError, match=re.escape(keys)):
        run("press_keys", system, keys=keys, when_app="terminal")
    assert system.calls == []


def test_the_app_must_be_installed(system):
    with pytest.raises(ActionError, match="no installed app matches"):
        run("press_keys", system, keys="ctrl+t", when_app="nowhere")
