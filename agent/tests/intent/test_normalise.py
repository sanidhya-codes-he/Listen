# tests for the normaliser: a heard sentence -> the plain words the matcher compares
import pytest

from listen_agent.intent.normalise import normalise

CASES = {
    "Open Chrome.": "open chrome",
    "  volume   40 % ": "volume 40",
    "forty-five": "forty five",
    "let's do DSA!": "let's do dsa",
    "google c++ tutorial": "google c++ tutorial",  # + and ' stay (spec §3.3)
    # wake word: only at the start (owner, 2026-12-07)
    "Hey Jarvis, open chrome": "open chrome",
    "jarvis open chrome": "open chrome",
    "play the jarvis theme": "play the jarvis theme",
    # filler: whole words at the very start or end, repeated (owner, 2026-12-07)
    "please open chrome": "open chrome",
    "could you please open chrome for me please": "open chrome",
    "can you hey open chrome": "open chrome",
    "would you open chrome": "open chrome",
    "hey open chrome": "open chrome",
    "open chrome, for me": "open chrome",
    "play hey jude": "play hey jude",  # in the middle it stays
    "pleasant music": "pleasant music",  # "please" only as a whole word
    "hey jarvis please": "",
    "": "",
}


@pytest.mark.parametrize("heard, words", CASES.items(), ids=CASES.keys())
def test_normalise(heard, words):
    assert normalise(heard) == words
