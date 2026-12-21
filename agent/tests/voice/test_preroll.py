# tests for the pre-roll: the last 0.3 s of sound, kept so a recording does not lose its first word
from listen_agent.voice.preroll import PreRoll


def test_it_keeps_only_the_last_ten_chunks_oldest_first():
    preroll = PreRoll()
    for number in range(12):
        preroll.push(bytes([number]))
    assert preroll.take() == bytes(range(2, 12))  # 0 and 1 were pushed out


def test_taking_empties_it_so_the_next_recording_has_no_old_sound():
    preroll = PreRoll()
    preroll.push(b"old")
    preroll.take()
    preroll.push(b"new")
    assert preroll.take() == b"new"
