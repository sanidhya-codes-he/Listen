# [S2-10] Wake word ("Hey Jarvis")

| | |
|---|---|
| Stage | S2 voice agent in the terminal |
| Depends on | S2-09 |
| Labels | stage-2, agent |
| Spec | §4.2, §4.4 |
| Status | todo |

## Goal
Saying "Hey Jarvis" publishes `WakeWordDetected`, reliably, without false triggers from normal room
noise, and only spending CPU when VAD reports speech.

## Why
The default listening mode (§1.1). It must be both responsive and cheap enough to run all day.

## Scope
(updated 2026-12-22 after S2-09 merged (PR #96): where the sound comes from, who may read it, the
80 ms frame size, the real dependency facts, the chime flag, a manual command)

- `voice/wakeword.py`: a class, not a worker, used by the listener (S2-14), like `Vad` and
  `PreRoll`. Reason: the sound is one `deque` (`AudioCapture.sound`, 30 ms `bytes` chunks, 16 kHz,
  mono, `int16`) and only the **listener** takes chunks out of it; a second reader would steal
  chunks from the first. So S2-10 gives the listener `feed(chunk) -> bool` and the listener decides
  what to publish. `WakeWordDetected` is defined here in `core/events.py` (spec §4.3), next to
  `MicrophoneChanged`; whether the listener or the class publishes it is in "Open decisions"
- openWakeWord with the pre-trained "hey jarvis" model. Its frames must be **multiples of 80 ms**
  (its README: "for the best efficiency and latency"); our chunks are 30 ms, so the class collects
  chunks until it has 1,280 samples (80 ms = 2.67 chunks, so use 8 chunks = 240 ms, or keep a
  remainder). The model reads 16-bit 16 kHz PCM as an array, so `numpy` comes in here
  (`np.frombuffer(chunk, dtype=np.int16)`); S2-09 noted that uv then picks numpy 2.4.x, because
  2.5.x needs Python 3.12
- run only on VAD-speech chunks (`Vad.is_speech(chunk)`, `voice/vad.py`; strictness 1). A new `Vad`
  calls its first 6 chunks speech even in a quiet room (S2-09), so create one and keep it
- detection threshold as a setting (openWakeWord's default is 0.5; tune it on the owner's voice);
  a short cooldown so one phrase triggers once
- ignore the microphone while a chime plays (§4.2): `Feedback.chime_playing`, a
  `threading.Event` (`shell/feedback.py`, S2-15, merged). The listener checks it before it feeds a
  chunk; the class itself stays pure
- new dependency `openwakeword` **0.6.0** (PyPI, 2024-02-11, still the latest on 2026-12-22): on
  Windows it installs only `onnxruntime` (no tflite), plus `scipy`, `scikit-learn`, `requests`,
  `tqdm`: a heavy install, so say the size in the PR. S2-12's `faster-whisper` also needs
  `onnxruntime` (`>=1.14,<2`; openwakeword needs `>=1.10,<2`), so the two share one copy. The
  pre-trained models are **downloaded once** (`openwakeword.utils.download_models()`): do it from
  a command or at the first start, never in a test, so CI stays offline
- `listen wake-check [seconds]`, next to `mic-check` (`__main__.py`, import inside the branch as
  `mic-check` does, so other `listen` commands do not load the audio libraries): prints each
  detection with its score, and the CPU use. It is how the manual "Done when" items are run
- measure: detections in 20 tries; false triggers during 30 minutes of normal room sound

## Out of scope
Custom wake words; the listener state machine (S2-14).

## Done when
- [ ] at least 18 of 20 wake-ups detected on the owner's voice (manual, documented in the PR)
- [ ] no more than 1 false trigger in 30 minutes of room noise
- [ ] unit tests with a fake model object for threshold and cooldown logic

## How to test
```
cd agent
uv run pytest -k wake -v
uv run listen wake-check 60
```
plus the manual measurement above.

## Open decisions
- **Does the model see only the speech chunks, or all of them?** openWakeWord keeps its own
  running window of sound. If the listener feeds it only the chunks VAD calls speech, the model
  sees the audio before and after a gap glued together. Recommendation: when VAD first says
  speech, feed the `PreRoll` chunks first (0.3 s), keep feeding until 0.7 s of quiet, then clear
  the model's buffers (look for its reset method in 0.6.0; if there is none, create a new
  `Model`, and time it). Measure the CPU of that against feeding every chunk (S2-09 measured
  capture + VAD at 1.4 % of one core, so the budget is there) and keep the cheaper one that still
  gives 18 of 20.
- **Who publishes `WakeWordDetected`?** The listener is the only reader of the sound, so it is the
  natural publisher (the terminal shell and the log then see it). Recommendation: the listener
  publishes it; this issue defines the event and returns a score from `feed()`.

## Learning
Pre-trained models; precision versus recall (false triggers versus missed wake-ups); thresholds.
