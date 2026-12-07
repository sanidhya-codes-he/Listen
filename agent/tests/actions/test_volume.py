# tests for the volume primitives, against FakeSystem's pretend speakers
import logging

import pytest

from listen_agent.actions.registry import load_primitives, run


@pytest.fixture(autouse=True)
def primitives():
    load_primitives()


def speakers(system, level, muted=False):
    system.level, system.muted = level, muted
    return system


@pytest.mark.parametrize(("level", "louder", "quieter"), [
    # the owner's table (2026-12-06): above 80 the step is halved, both ways; stops at 0 and 100
    (50, 60, 40), (80, 90, 70), (81, 86, 76), (85, 90, 80), (95, 100, 90), (100, 100, 95),
    (5, 15, 0), (0, 10, 0),
])
def test_change_volume_steps(system, level, louder, quieter):
    run("change_volume", speakers(system, level), step=10)
    assert system.level == louder
    run("change_volume", speakers(system, level), step=-10)
    assert system.level == quieter


def test_louder_unmutes_and_quieter_does_not(system):
    run("change_volume", speakers(system, 40, muted=True), step=10)
    assert (system.level, system.muted) == (50, False)
    run("change_volume", speakers(system, 40, muted=True), step=-10)
    assert (system.level, system.muted) == (30, True)


def test_set_volume_sets_the_level_and_unmutes(system):
    run("set_volume", speakers(system, 70, muted=True), level=40)
    assert system.calls == [("set_volume", 40, False)]


@pytest.mark.parametrize("level", [101, 500, -1])
def test_set_volume_out_of_range_changes_nothing_and_logs_no_number(system, caplog, level):
    # the owner: skip it silently; the log says why, without the number (it was spoken)
    caplog.set_level(logging.INFO)  # the agent logs from INFO up (setup_logging)
    run("set_volume", speakers(system, 70), level=level)
    assert system.calls == []
    assert [r.getMessage() for r in caplog.records] == ["volume out of range, skipped"]


@pytest.mark.parametrize(("level", "muted", "after"), [
    (70, True, (70, False)),  # unmute keeps the level
    (0, True, (10, False)),  # ...unless it is 0: then 10, so something is heard
    (70, False, (70, False)),  # "unmute" never mutes (toggle_mute did)
])
def test_unmute(system, level, muted, after):
    run("set_mute", speakers(system, level, muted), muted=False)
    assert (system.level, system.muted) == after


@pytest.mark.parametrize("muted", [False, True])
def test_mute_keeps_the_level(system, muted):
    run("set_mute", speakers(system, 70, muted), muted=True)
    assert (system.level, system.muted) == (70, True)


@pytest.mark.parametrize(("action", "params"), [
    ("set_volume", {"level": 40}), ("set_volume", {"level": 500}),
    # unmute, not mute: the speakers start muted, and "before" must differ from "after"
    ("change_volume", {"step": 10}), ("set_mute", {"muted": False}),
])
def test_every_volume_primitive_returns_the_state_before_it(system, action, params):
    # S2-06 undoes a volume command by setting this back exactly
    assert run(action, speakers(system, 70, muted=True), **params) == (70, True)
