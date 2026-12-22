# [S2-12] Transcriber and model benchmark

| | |
|---|---|
| Stage | S2 voice agent in the terminal |
| Depends on | S2-09, S2-11 |
| Labels | stage-2, agent |
| Spec | §4.4, §4.6 (500 ms STT budget), §9.4 (benchmark) |
| Status | todo |

## Goal
A recording becomes text with a hearing confidence in about 500 ms or less, using the smallest
Whisper model that is accurate enough on the owner's voice.

## Why
Speech-to-text is the slowest step of the 1.5 s budget and the biggest source of misheard commands.
The model choice must be measured, not guessed.

## Scope
(updated 2026-12-22 after S2-09 merged (PR #96): the audio format that arrives, the package facts, a
test-name clash, who owns the silence wait)

- transcriber worker: faster-whisper, `int8`, English model; one recording at a time; heartbeat
  before and after each transcription (§4.1); publishes `Transcribed(text, confidence, ms)`
  - the recording arrives as `bytes`: 16 kHz, mono, 16-bit, the pre-roll first (`PreRoll.take()`,
    S2-09) then the chunks the listener kept. Check in the installed version of faster-whisper
    what `transcribe()` accepts (a path, or the waveform as a float32 array); if it is an array,
    convert with `np.frombuffer(..., dtype=np.int16).astype(np.float32) / 32768`. No file is
    written for it (§5.2)
  - new dependency `faster-whisper` **1.2.1** (PyPI, 2025-10-31, Python >=3.9): it brings
    `ctranslate2`, `av`, `tokenizers`, `huggingface-hub` and `onnxruntime` (shared with S2-10's
    `openwakeword`). The model is **downloaded on the first run**: do it from the benchmark or a
    first-start step, never in a test; the model load time belongs in the start-up timing (S2-16)
- confidence derived from Whisper's segment probabilities (document the formula)
- benchmark command: `tiny.en` vs `base.en` on the 20 clips (or live): word accuracy and STT time
  (median and worst); silence wait tested at 0.5 to 0.9 s. The silence wait is the **listener's**
  rule (S2-14; 0.7 s is `QUIET_CHUNKS = 23` in `voice/mic_check.py` for now), so this issue
  measures it and reports the best value; S2-14 makes it a setting. `tests/audio/speech.wav` (the
  owner's "open Notepad", 1.53 s, committed) may serve as one extra clip that runs on CI too
- speech tests use a pytest marker, `-m speech`, not `-k speech`: S2-09's VAD and `mic-check`
  tests already have `speech` in their names (S2-11 registers the marker)
- record the result and the chosen model in the PR and in Doc 11; model name becomes a setting
- model fails to load -> pop-up naming the problem; stop at start-up (§9.1)

## Out of scope
Cloud speech-to-text (not built in v1).

## Done when
- [ ] speech tests pass on the laptop: expected words and the 500 ms budget (median)
- [ ] benchmark table committed to the PR description
- [ ] logs contain timings only, never the text (unless debug is on)

## How to test
```
cd agent
uv run pytest -k transcriber -v
uv run pytest -m speech -v
uv run listen benchmark
```

## Open decisions
- Benchmark as a `listen benchmark` subcommand or a script in `agent/tools/`?

## Learning
Model size versus accuracy versus latency; quantisation (`int8`); medians versus averages.
