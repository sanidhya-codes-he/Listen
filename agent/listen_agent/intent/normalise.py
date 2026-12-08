# normaliser: a heard sentence -> the plain words the matcher compares (spec §3.3 step 1)
import re

WAKE_WORD = re.compile(r"^(?:hey )?jarvis\b ?")
# owner, 2026-12-07: whole words only, at the very start or end; in the middle they stay
FILLER_START = re.compile(r"^(?:please|can you|could you|would you|hey)\b ?")
FILLER_END = re.compile(r" ?\b(?:please|for me)$")
PUNCTUATION = re.compile(r"[^\w\s+']")  # + and ' stay: "ctrl+c", "let's"


def clean(text: str) -> str:
    """Lowercase, punctuation to spaces, one space between words."""
    # a curly apostrophe (as speech-to-text may write it) is the plain one: "let’s" -> "let's"
    return " ".join(PUNCTUATION.sub(" ", text.lower().replace("\u2019", "'")).split())


def normalise(sentence: str, keep_end: bool = False) -> str:
    """keep_end leaves the end filler on, for a search: "is coffee bad for me" (owner,
    2026-12-08)."""
    words = WAKE_WORD.sub("", clean(sentence))
    while True:  # "could you please ... for me please": one from each end per round
        shorter = FILLER_START.sub("", words)
        shorter = shorter if keep_end else FILLER_END.sub("", shorter)
        if shorter == words:
            return words
        words = shorter
