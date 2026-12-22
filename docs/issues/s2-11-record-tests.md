# [S2-11] `listen record-tests`: the owner's voice clips

| | |
|---|---|
| Stage | S2 voice agent in the terminal |
| Depends on | S2-09 |
| Labels | stage-2, agent |
| Spec | §9.3 (speech tests), §5.2 (the one exception to "no audio") |
| Status | todo |

## Goal
About 20 short recordings of the owner saying real commands, stored only on the laptop, used by the
speech tests and the benchmark.

## Why
Speech tests must use the owner's real voice and accent, but the repo is public and audio must never
be synced. This is the single deliberate exception to "no audio is ever saved".

## Scope
(updated 2026-12-22 after S2-09 merged (PR #96): record through the capture worker, the folder that
already exists, a muted microphone, and a marker instead of `-k speech`)

- `listen record-tests`: shows a sentence, records it (press Enter to start/stop), saves
  `agent/tests/audio/clips/NN.wav` + an `expected.yaml` with the sentence
  - **record through `AudioCapture`** (`voice/capture.py`), as `listen mic-check` does
    (`voice/mic_check.py`): run the worker in a thread and take chunks out of `capture.sound`
    (30 ms of 16 kHz mono `int16` bytes). Do not open a second stream: `open_microphone` restarts
    PortAudio, which closes every open stream. For the same reason `record-tests` runs with the
    agent stopped (say so when it starts)
  - write each clip with the standard `wave` module, 16 kHz, mono, 16-bit, the same as
    `tests/audio/speech.wav`; no numpy is needed. This is the one place audio is written; capture
    itself must still write nothing (S2-09's no-file test must stay true)
  - **subscribe to `MicrophoneMuted` and `MicrophoneChanged`**, as `mic_check` does: a muted
    microphone sends only silence (found by the owner in S2-09), so refuse to record and say why,
    instead of saving twenty empty clips. Also warn when a clip's loudest sample is below a small
    number (quiet or muted), so the owner records it again
- `agent/tests/audio/` already exists and **holds `speech.wav`**, the owner's voice saying "open
  Notepad" (S2-09, committed publicly on purpose). Only `clips/` is git-ignored (`.gitignore`). The
  `git check-ignore` test asserts that `clips/` is ignored **and** that `speech.wav` is not
- **a pytest marker, not `-k speech`:** S2-09's tests already have `speech` in their names
  (`test_talking_is_speech_...`, `speech starts` in `test_mic_check.py`) and run on CI, so
  `-k speech` would mix them in. Register `speech` under `[tool.pytest.ini_options]` in
  `pyproject.toml` (there are no markers yet) and select with `-m speech`. Speech tests that need
  `clips/` are **skipped** when the folder is empty (as on GitHub)

## Out of scope
The benchmark itself (S2-12).

## Done when
- [ ] 20 clips recorded by the owner; `git status` shows nothing new
- [ ] on CI the speech tests show as skipped, not failed

## How to test
```
cd agent
uv run listen record-tests
uv run pytest -m speech -v
```

## Learning
WAV files; pytest skip markers; the difference between test data and private data.
