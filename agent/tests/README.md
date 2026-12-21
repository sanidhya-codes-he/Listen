# agent/tests/  - automated checks for the agent (Doc 02)

Mirrors listen_agent/: tests/intent/test_matcher.py tests listen_agent/intent/matcher.py, and so on.
Run with pytest.

`audio/speech.wav` is the owner saying "open Notepad" (1.5 s, 16 kHz mono), published on purpose for
the speech-detection test. Every other voice clip stays in `audio/clips/`, which git ignores.
