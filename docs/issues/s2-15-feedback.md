# [S2-15] Feedback: chimes, pop-ups and ducking

| | |
|---|---|
| Stage | S2 voice agent in the terminal |
| Depends on | S2-08 |
| Labels | stage-2, agent |
| Spec | §4.5, §3.7 (quiet continuous mode), §9.1 (pop-ups) |
| Status | in progress |

## Goal
The owner always knows what Listen is doing without looking at the terminal: four chimes, Windows
notifications, and other apps turned down while speaking.

## Why
Listen has no spoken replies (§1.2), so sound and pop-ups are its only voice. Ducking makes the
microphone hear the owner instead of the music.

## Scope
- four chimes via `winsound` (listening, done, question, not caught); sound files in `agent/sounds/`
- Windows notifications (bottom right; kept in Action Center)
- ducking: other apps' audio sessions (not master, not Listen's own) to 20% from capture start until
  transcription starts; original levels written to a **restore file first**; restored on the next
  start after a crash; never in continuous mode
- continuous mode is quiet: only "done" (and "question" for confirm commands)
- sets the "chime playing" flag the listener uses to ignore the microphone
- injected `player`, `notifier`, `mixer` with fakes in tests

## Out of scope
The tray icon (S6-01).

## Done when
- [x] tests check which chime and pop-up each event produces, in each mode, with fakes
- [x] crash test: kill the agent while ducked; next start restores the levels (manual, in the PR;
      done 2026-12-08 by the owner: every chime and pop-up in both modes, and the crash test)

## How to test
`cd agent; uv run pytest -k "feedback or ducking" -v`

## Decisions (made 2026-12-08, step 3 with the owner)
- **Which event gives what.** The events S2-15 reacts to don't exist yet, so it defines them (names
  from spec §4.3) and later issues publish them: `CaptureStarted`, `CaptureEnded` (transcription
  starts), `CommandExecuted`, `ConfirmationRequested`, `IntentNotMatched`, `CommandFailed`, and
  `ModeChanged` for the mode

  | Event | wake word / push-to-talk | continuous |
  |---|---|---|
  | capture started | "listening" chime, duck | nothing |
  | capture ended | restore the levels | nothing |
  | command done | "done" chime, pop-up | "done" chime, pop-up |
  | command asks first | "question" chime, pop-up with the question | same |
  | not matched | "not caught" chime, no pop-up (§9.1 names only the chime) | nothing |
  | command failed | "not caught" chime, pop-up "Couldn't ..." | pop-up only |

- **Chimes are Windows' own speech sounds** in `C:\Windows\Media` (nothing to ship, no licence
  question; replaces "sound files in `agent/sounds/`"): listening `Speech On` (0.84 s), done
  `Speech Off` (1.07 s), question `Speech Disambiguation` (0.87 s), not caught `Speech
  Misrecognition` (0.40 s). The microphone is ignored while a chime plays (§4.2), so the owner
  pauses after "Hey Jarvis" (chosen over a shorter listening sound, or hearing the mic during it)
- **Notifications: `windows-toasts`** 1.4.0 (2026-11-23, Apache-2.0, 5 small `winrt` packages;
  `win11toast` brings 12 incl. OCR and speech, `winotify`'s last release was 2022). Sent under the
  name "Listen" (`WindowsToaster("Listen")`): tested on the owner's laptop, it shows "Listen" at the
  top and stays in Action Center. Every pop-up is silent (Windows' own toast sound would play over
  the chime). Showing one takes about 130 ms, on the feedback worker's thread
- **Pop-ups never quote spoken words** ("Searched Google", not the query): Action Center keeps them
- **Ducking: each other app to 20% of its own level** (50 -> 10, 10 -> 2): always a clear drop,
  never louder
- **Measured first**: pycaw lists the audio sessions in 52 ms on a worker thread (Chrome, Spotify,
  Terminal, herdr, a Windows task host). Listen's own chimes are in Python's session, which is
  never ducked
- **Known limit**: with Windows' notifications switched off (Settings, System, Notifications; it
  was off on the owner's laptop until this test), pop-ups are dropped and Windows doesn't tell
  Listen; the chimes still play

## Learning
Crash-safe state (write the undo information before changing anything); audio sessions on Windows.
