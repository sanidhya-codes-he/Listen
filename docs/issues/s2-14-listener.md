# [S2-14] Listener state machine

| | |
|---|---|
| Stage | S2 voice agent in the terminal |
| Depends on | S2-10, S2-12, S2-13 |
| Labels | stage-2, agent |
| Spec | §4.2, §3.7 (busy-room fallback) |
| Status | todo |

## Goal
One worker turns wake words, hotkeys and audio into finished recordings for the transcriber, in all
three listening modes.

## Why
This is where the modes meet. A state machine makes every situation explicit, so "what happens if
the hotkey is released while transcribing?" has a written answer and a test.

## Scope
(updated 2026-12-22 after S2-09 merged (PR #96): the real names the listener uses, and what it must
listen for)

- the pieces S2-09 delivered (`voice/`): take chunks with `capture.sound.popleft()` (30 ms of
  `bytes`; `listen mic-check` in `voice/mic_check.py` is a working loop to copy: it counts
  chunks, skips the first `IGNORED_CHUNKS = 6` speech answers, and ends speech after
  `QUIET_CHUNKS = 23` quiet ones); `Vad.is_speech(chunk)`; `PreRoll.push(chunk)` for every chunk
  and `take()` when a recording starts; `Feedback.chime_playing` (`shell/feedback.py`): while it
  is set, drop the chunks. The listener also subscribes to `MicrophoneChanged` (a name, or `None`
  when no microphone can be used) and `MicrophoneMuted`: this is how it learns that the microphone
  died while the owner speaks (the question below), and that Listen hears only silence
- states: `Idle -> Capturing -> Transcribing -> Idle`, and `Awaiting yes/no` (up to 8 s, no wake
  word needed; "yes" runs, "no" or timeout cancels)
- triggers: wake word (only on VAD-speech chunks), hotkey pressed, speech in continuous mode
- end of capture: **0.7 s** of silence (setting), hotkey released, or 8 s maximum
- the 0.3 s pre-roll is prepended to every recording; the microphone is ignored while a chime plays
- continuous mode: standalone sentences only; busy-room fallback to wake-word mode when speech fills
  more than about 60% of the last minute
- every transition tested with fake events and the fake clock (no audio needed)

## Decisions (made 2026-12-15 with the owner, during S2-09)
- **One listener, two inboxes.** Events (key pressed, key released) come through the normal `inbox`;
  sound comes through `AudioCapture.sound`, a `deque(maxlen=100)` that keeps the newest 3 s. The
  listener looks in the sound box every 0.03 s (`wait_seconds = 0.03`, emptied in `idle()`), and
  empties it before it handles an event, so "key released" comes after the words spoken before it
- **After a freeze of 3 s or more, start fresh.** A full sound box means that the listener was stuck:
  it throws that sound away and logs one warning
- **A key pressed and released during such a freeze** plays the "not caught" chime, so the owner knows
  to say it again
- Still open: what happens to a command when the microphone dies while the owner speaks
- **Found in S2-09 (2026-12-18), for this issue:** a new `Vad` calls the first 6 chunks it sees speech,
  even in a quiet room. Chunks of exact zeros do not warm it up; 10 chunks of very faint noise (samples
  of 1 and -1) do. `listen mic-check` only ignores those 6 answers; the listener needs its own answer

## Out of scope
Matching and running (S2-16).

## Done when
- [ ] a transition table test covers every state and trigger (including odd orders)
- [ ] manual check of all three modes documented in the PR

## How to test
`cd agent; uv run pytest -k listener -v`

## Learning
State machines and transition tables; designing for "impossible" event orders.
