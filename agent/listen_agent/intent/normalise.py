# normaliser: a heard sentence -> the plain words the matcher compares (spec §3.3 step 1)
import re

WAKE_WORD = re.compile(r"^(?:hey )?jarvis\b ?")
# owner, 2026-12-07: whole words only, at the very start or end; in the middle they stay
FILLER_START = re.compile(r"^(?:please|can you|could you|would you|hey)\b ?")
FILLER_END = re.compile(r" ?\b(?:please|for me)$")
PUNCTUATION = re.compile(r"[^\w\s+']")  # + and ' stay: "ctrl+c", "let's"


def clean(text: str) -> str:
    """Lowercase, punctuation to spaces, one space between words."""
    return " ".join(PUNCTUATION.sub(" ", text.lower()).split())


def normalise(sentence: str) -> str:
    words = WAKE_WORD.sub("", clean(sentence))
    while True:  # "could you please ... for me please": one from each end per round
        shorter = FILLER_END.sub("", FILLER_START.sub("", words))
        if shorter == words:
            return words
        words = shorter
