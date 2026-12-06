# set_mute: mute, or unmute; returns (level, muted) before, for undo
from listen_agent.actions.registry import primitive

UNMUTE_LEVEL = 10  # unmuting at level 0 would still be silent


@primitive("set_mute", params={"muted": bool})
def set_mute(system, muted):
    before = level, _ = system.volume()
    system.set_volume(level if muted or level else UNMUTE_LEVEL, muted=muted)
    return before
