# [S2-09] Audio capture, VAD and microphone following

| | |
|---|---|
| Stage | S2 voice agent in the terminal |
| Depends on | S2-08 (done, #69) |
| Labels | stage-2, agent |
| Spec | §4.1 (audio thread), §4.2 (pre-roll), §4.4 (microphone), §9.1 (no microphone) |
| Status | in progress |

## Goal
A steady stream of 30 ms audio chunks from the Windows default microphone, plus a VAD that marks each
chunk speech or not speech and a 0.3 s pre-roll buffer, that keeps working when the default
microphone changes or is unplugged.

## Why
Everything voice-related stands on this. VAD (voice activity detection) is the cheap first gate:
the expensive wake word and Whisper only run when it says "speech" (spec §2, lightweight by gating).

## Scope
(updated 2026-11-04 before starting: VAD chosen, with the chunk-size and torch facts; who owns the 2 s
microphone check; bounded queue; real names and events; a way to run it by hand; a fixture question)

- `voice/__init__.py` (the folder has only a README; setuptools needs the file) and
  `voice/capture.py`: `AudioCapture(Worker)` (name `audio`): a `sounddevice.RawInputStream`, 16 kHz,
  mono, `int16`, `blocksize=480` (30 ms), whose callback only appends the chunk to the **sound box**,
  `AudioCapture.sound` (a second inbox of the listener, S2-14; see Decisions 2026-12-15). Raw bytes
  mean no numpy is needed. Audio does **not** go through the event bus: 33 chunks a second to every
  subscriber is not what the bus is for.
  - the sound box is **bounded**: `deque(maxlen=100)` (3 s). If the listener stalls, each new chunk
    pushes out the oldest; the listener notices the full box and logs the warning, not capture
  - the callback never raises or blocks; PortAudio status flags (overflow) are counted and logged
    at most once a minute
  - the PortAudio calls sit in `voice/microphone.py` (`open_microphone`,
    `default_microphone`), given to `AudioCapture` as parameters, with fakes in tests, like `FakeClock`; CI never touches a real microphone
- `voice/vad.py`: `Vad.is_speech(chunk: bytes) -> bool` over **`webrtcvad-wheels`** (see Decisions);
  `voice/preroll.py`: a ring buffer holding the last **10 chunks (0.3 s)**
  (`collections.deque(maxlen=10)`) with `push(chunk)` and `take() -> bytes`. Both are pure classes
  used by the listener (S2-14); capture itself stays "nothing else" (§4.1).
- **microphone following lives in the capture worker's `idle()`**, every 2 s (`wait_seconds`: nothing
  is ever sent to this worker's inbox, so no clock is needed), not in S2-16's housekeeping worker
  (see Decisions). It (a) reopens a dead stream
  (`stream.active` false, or the open fails: no microphone -> wait and retry every 2 s, §9.1) and
  (b) checks whether the default input changed; on a change it closes the stream, refreshes the
  device list, reopens and publishes `MicrophoneChanged(name: str | None)` (`None` = no
  microphone). No pop-up here: the owner wants microphone messages to come from a small bot
  that is always on screen (a new issue, to be discussed; see Decisions 2026-12-11).
  - `MicrophoneChanged` is defined in `core/events.py` here (S2-16 lists "the remaining events",
    this one is no longer among them)
  - **spike first, result written in the PR:** how to notice a change without breaking the open
    stream. `sounddevice` has no public "refresh the device list"; the known way is its private
    `sd._terminate()` then `sd._initialize()` (both exist in 0.5.6), which closes every open
    stream, so doing it every 2 s would cut the audio every 2 s. Order of preference: (1) a cheap
    check that does not touch PortAudio, and only on a change terminate + initialize + reopen;
    (2) if none works, reopen only when the stream dies. Also record which host API opens 16 kHz
    cleanly (the default MME resamples; WASAPI shared mode may refuse 16 kHz unless `auto_convert`
    is set).
- `listen mic-check [seconds]` (a small subcommand in `__main__.py`): runs capture + VAD + the 2 s
  check in the terminal, prints a line when speech starts or stops and when the microphone
  changes, and prints the CPU use at the end. It is how the manual "Done when" items are run; the
  real listener comes in S2-14.
- **no audio is ever written to disk** (§5.2): a test runs capture against the fake source with an
  empty temp directory as the working directory and asserts no file appears. Audio bytes are never
  logged either.
- new dependencies: `sounddevice` 0.5.6 and `webrtcvad-wheels` 2.0.14.post1 (`uv add`)
- tests with a fake audio source (silence and sine chunks built with `array`/`math`), never the
  real microphone in CI; files go in `agent/tests/voice/`

## Out of scope
Wake word (S2-10), recording test clips (S2-11), the listener state machine (S2-14), the
microphone pop-up (the on-screen bot, a new issue). Command-file reload stays in S2-16's housekeeping worker.

## Done when
- [x] VAD marks a short recorded **speech** fixture as speech and silence as silence (see the
      question on the fixture); pre-roll size and order, drop-oldest and the retries are
      tested with a fake microphone
- [x] unplugging the headset: the stream recovers when plugged back in; changing the Windows
      default microphone switches to it within a few seconds with one `MicrophoneChanged`
      (manual, with `listen mic-check`, noted in the PR; the pop-up itself is the on-screen bot's
      issue). Done 2026-12-18 by switching the laptop's microphone off and on in Windows' settings;
      a change of the default is tested with the fake only (no second microphone, see Decisions)
- [x] CPU use of capture + VAD measured over 60 s with `time.process_time()` (no extra library) and
      recorded in the PR (target: a few percent of one core). 1.4 % on 2026-12-18
- [x] the spike result (how a default-microphone change is noticed) is written in the PR
- [x] the no-file-written test passes; `uv run ruff check .` and the full `uv run pytest` pass

## How to test
```
cd agent
uv run pytest -k "audio or vad" -v
uv run listen mic-check 30
```

## Decisions (made 2026-11-04)
- **VAD: `webrtcvad-wheels` first.** The original `webrtcvad` on PyPI is the 2017 release (2.0.10),
  source only, so it needs a C compiler on Windows; `webrtcvad-wheels` 2.0.14.post1 (PyPI, 2026-10)
  ships `cp311 win_amd64` wheels with the same API. It accepts 10, 20 or 30 ms frames at 16 kHz,
  exactly our chunk. Silero does not fit as the file assumed: the `silero-vad` package **requires
  `torch`** (the "onnxruntime comes anyway" idea only holds when running its ONNX file with our own
  wrapper), and its model takes **512 samples (32 ms)** per call at 16 kHz (`utils_vad.py`), so
  30 ms chunks would need re-chunking. Switch only if webrtcvad is too wrong on the owner's voice
  and room; `Vad` is one small class, so the swap stays local. Still measured: aggressiveness 0 to 3
  on the owner's voice, the choice recorded in the PR.
- **The 2 s microphone check moves from housekeeping to the capture worker.** Re-initialising
  PortAudio from a second thread while the capture thread opens or closes a stream is a race, and
  the reopen has to happen in the thread that owns the stream anyway. Spec §4.1 and §4.4 name the
  housekeeping thread: update those lines when this merges.
- **VAD and the pre-roll are not run inside capture**: §4.1 says the audio thread does nothing else
  and the Listener thread does VAD. This issue delivers them as pure classes and proves them with
  `mic-check`.
- **No numpy here**: raw 16-bit bytes need none. (numpy 2.5.x needs Python 3.12 and the agent is on
  3.11, so uv will pick 2.4.x when S2-10 or S2-12 bring it in.)

## Decisions (made 2026-12-11, step 3 with the owner)
- **The speech fixture is the owner's own voice, committed publicly** in `agent/tests/audio/`
  (not `clips/`, which stays git-ignored), so CI runs the speech test too. Chosen over a
  public-domain recording, Windows text-to-speech, and keeping it on the laptop with the test
  skipped on CI, knowing that anyone can download it and that it stays in git history even if
  deleted later. 1 to 2 s, 16 kHz mono 16-bit WAV, a neutral sentence with nothing personal in it.
  Recorded once with a script outside the repository; Listen itself still never writes audio (§5.2)
- **No microphone pop-up in this issue.** Found while checking names: spec §4.4 asks for "Now listening
  on: ..." and §9.1 for a pop-up when there is no microphone, and the merged S2-15 does not handle
  `MicrophoneChanged`. The owner wants these to come from a **small bot image that is always on
  screen, in a corner**, instead of a Windows pop-up: a new issue, to be discussed before it is
  written. This issue only publishes `MicrophoneChanged`
- **Versions re-checked** (2026-12-11): `sounddevice` 0.5.6 (2026-08-17, has a `win_amd64` wheel)
  and `webrtcvad-wheels` 2.0.14.post1 (2026-10-02, MIT, `cp311 win_amd64`) are still the latest
- **No real microphone switch is tested** (2026-12-12): the owner has no second microphone and will
  use the laptop's own. Following the Windows default is still built, and tested with the fake
  backend only; that PortAudio picks the new default after a restart is an assumption
- **VAD strictness 1** (of 0 to 3), measured on the owner's voice (2026-12-12): at normal volume all
  four find the speech. At a tenth of the volume (like across the room) 2 drops a chunk and 3 finds
  almost nothing; at 3 % only 0 and 1 still find it. On a steady hiss 1, 2 and 3 are alike (0 to 4
  of 200 chunks wrong). A missed word is a lost command, a false alarm only costs a little CPU. A new
  detector at 0 or 1 calls its first 6 chunks (0.18 s) speech even when quiet, once per start. Not
  measured: music, television, typing

## Decisions (made 2026-12-15, design session with the owner)
- **Sound has its own box; it does not share the listener's inbox.** Tried both on the real `Worker`
  (2026-12-12). One shared, bounded inbox that drops its oldest entry can drop a key press, and
  `EventBus.publish` waits forever on a full one. With two, a key press is never thrown away. The
  price: the listener looks in the sound box every 0.03 s, so a chunk waits 15 ms (median, 46 ms at
  worst) instead of 0.2 ms
- **`MicrophoneChanged` is published only for a real change**: another microphone is in use (its name),
  none can be used, missing or it won't open (`None`, once, not every 2 s), or one can be used again
  (its name). The same microphone opened again after its stream died is only a line in the log
- **A muted microphone is announced** (`MicrophoneMuted`, 2026-12-18). Found by the owner in the first
  `listen mic-check`: the microphone opened and sent 33 chunks a second, but the loudest sample in 6 s
  was 1, because Windows' mute was on. A muted microphone sends silence, so Listen cannot tell it from
  a quiet room by the sound. Every 2 s capture also asks Windows if the microphone is muted (6 ms):
  muted at the start is announced, unmuted at the start is not, and every change after that is. Listen
  never changes the mute itself: it is the owner's choice

## Manual check (2026-12-18, the owner's laptop, `listen mic-check 60`)
The microphone was off at the start: "cannot use a microphone" once, `none`, then its name when it
was allowed again. It was muted in Windows: "muted", then "unmuted" when the owner unmuted it. Five
stretches of speech started and stopped where the owner spoke. CPU: **1.4 % of one core over 60 s**.

## Spike result (2026-12-12, the owner's laptop)
- **Noticing a change:** Windows gives the id of its default microphone in about 1 ms (pycaw), without
  touching PortAudio. (Its name takes 25 ms, because pycaw reads all 87 properties, so it is looked up
  once per microphone; measured 2026-12-17.) Ask every 2 s; only on a change restart PortAudio and reopen (183 ms)
- **A stream can die while the default stays the same** (seen once, at the moment something changed in
  Windows' sound settings): `stream.active` went false and Windows still named the same microphone. So
  both checks are needed, not only "did the default change"
- **Bluetooth headphones connecting or disconnecting** cost up to half the chunks for about 4 s; the
  stream stayed active and recovered by itself. Fewer chunks is not a reason to reopen
- **Host API:** MME (PortAudio's default) opens 16 kHz cleanly, 30 ms chunks, no flags. WASAPI refuses
  16 kHz without `auto_convert`, and then its latency is 60 ms instead of 30 ms
- **Not tested yet:** a real change of the default. The laptop had one working microphone during the
  test (the headset's own never became active), so this is checked with `listen mic-check`

## Learning
Sampling and chunks; ring buffers; bounded queues; gating cheap-to-expensive; detecting device
changes; why one thread owns a native library.
