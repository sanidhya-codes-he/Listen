# set_volume: the master volume to a level from 0 to 100; returns (level, muted) before, for undo
import logging

from listen_agent.actions.registry import primitive

log = logging.getLogger("actions")


@primitive("set_volume", params={"level": int})
def set_volume(system, level):
    before = system.volume()
    if 0 <= level <= 100:
        system.set_volume(level, muted=False)  # the owner: a level is meant to be heard
    else:
        log.info("volume out of range, skipped")  # the owner: skip silently; not the number: spoken
    return before
