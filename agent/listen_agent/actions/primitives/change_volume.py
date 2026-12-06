# change_volume: up or down by a step; returns (level, muted) before, for undo
from listen_agent.actions.registry import primitive

FINE_ABOVE = 80  # the owner: above this level the step is halved, so loud gets louder gently


@primitive("change_volume", params={"step": int})
def change_volume(system, step):
    before = level, muted = system.volume()
    if level > FINE_ABOVE:
        step = int(step / 2)  # toward 0 both ways: 10 -> 5, -10 -> -5
    # "louder" unmutes, "quieter" leaves a muted volume muted (owner, 2026-12-06)
    system.set_volume(min(100, max(0, level + step)), muted=muted and step < 0)
    return before
