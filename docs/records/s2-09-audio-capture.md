# Record: S2-09 Audio capture, VAD and microphone following

| | |
|---|---|
| Issue | #24  ·  PRs | #96 (opened 2026-12-18 09:49 UTC, merged 2026-12-21 18:25 UTC, merge commit `edb0d3a`) |
| Opened / closed | issue opened 2026-10-29 11:25 UTC, closed 2026-12-21 18:25 UTC (by PR #96, "Closes #24") |
| Parties | the owner; the building assistant (main-dev); agents: github-ops, pr-explainer, pr-reviewer, learning-doc-writer, issue-refresher |

All times are UTC, as the transcripts give them (the git log shows IST, UTC+5:30). Sources: *transcript* = the session files, with the window name in brackets; *file* = `docs/issues/s2-09-audio-capture.md`; *PR #96 body* = the final description; *PR #96 comment* = the fix comment posted on 2026-12-21. The two reviews were never posted as GitHub reviews, so their text comes from the pr-reviewer session.

## Summary
- Listen can now open the Windows default microphone (16 kHz, mono, 30 ms chunks) into a "sound box" that keeps the newest 3 s, check it every 2 s, follow a change of the default microphone, and announce real changes (`MicrophoneChanged`) and a Windows mute (`MicrophoneMuted`).
- Also new: a speech detector (`Vad`, strictness 1, measured on the owner's voice), a 0.3 s `PreRoll`, and `listen mic-check`. CPU: 1.4 % of one core over 60 s.
- Key decisions: the owner's own voice is the public speech fixture; no pop-up for microphone messages (a future on-screen bot); sound gets its own box next to the listener's event inbox.
- One review round: one Important finding (`OSError` not caught, so Listen could go deaf without a sign) and two Minor, all fixed. 406 passed, 2 skipped, ruff clean, CI green.
- Not wired in yet: nothing takes chunks out of the sound box (S2-14) and the agent does not start the worker (S2-16).

## Timeline

| When (UTC) | Who | What happened | Why | Outcome | Source |
|---|---|---|---|---|---|
| 2026-11-04 | main-dev | Issue file refreshed before starting: VAD chosen (`webrtcvad-wheels`; `silero-vad` needs `torch` and 32 ms chunks), the 2 s microphone check moved from housekeeping into the capture worker | find the facts before the build | decisions in the file | file "Decisions (made 2026-11-04)" |
| 12-11 17:35 | owner, github-ops | "start S2-09 (#24)"; the branch `24-audio-capture` was created | step 2 | branch on GitHub | transcript 2026-12-11T17:35 [github-ops] |
| 12-11 17:47-17:49 | owner, main-dev | Owner: "1. my own voice 2. the microphone pop up should be from a small bot image that is always present on my screen"; decisions committed | step 3 | commit `b435046` | transcript 2026-12-11T17:47; commit `b435046` |
| 12-11 17:51-12-12 06:26 | main-dev, owner | Spike on the owner's laptop: Windows names its default microphone in about 1 ms; a stream can die while the default stays the same; Bluetooth headphones cost up to half the chunks for about 4 s; MME opens 16 kHz cleanly | the issue asks for a spike | spike result written in the issue file | transcript 2026-12-11T17:51, 2026-12-12T06:27; file "Spike result" |
| 12-12 06:27 | main-dev | Piece 1: the pre-roll buffer, test first (red: `No module named 'listen_agent.voice.preroll'`) | TDD | commit `45994df`; 382 tests pass | transcript 2026-12-12T06:27; commit `45994df` |
| 12-12 07:20-07:22 | owner, main-dev | Owner: the fixture "says "open notepad" and its fine to commit it publicaly"; "i dont have another microphone, its okay we can skip this test or move forward with assumptions" | clip and switching decisions | clip committed | transcript 2026-12-12T07:20, 07:22 |
| 12-12 07:22 | main-dev | Piece 2: speech detector; strictness 0-3 measured on the owner's clip at full and at a tenth of the volume | choose by measurement | strictness 1; 385 tests; commit `a5dfd99` | transcript 2026-12-12T07:22; commit `a5dfd99` |
| 12-13 16:36-16:37 | owner, main-dev | Owner's answer to a quick check: "3, and i'd notice when speaking quietly from across the room". Piece 3: `MicrophoneChanged`. Piece 4 begins; the assistant finds that "drop the oldest" would also drop a key press, if sound and events share one inbox | check "what else is in here?" | two options put to the owner | transcript 2026-12-13T16:36, 16:37; commit `cc38b62` |
| 12-13 17:04-17:34 | owner, main-dev | Owner asks what is shared (17:04) and proposes "the listener the same but their inboxes different"; assistant lays out the design and two questions (a key press during a freeze; when to announce a change) | design | owner: "yes to both" (17:33) | transcript 2026-12-13T17:04, 17:14, 17:34 |
| 12-15 09:16-09:18 | owner, main-dev | "yes to both" again; decisions written into the S2-09 and S2-14 issue files; the sound box built | step 3 / build | commits `cb62642`, `ae52970` | transcript 2026-12-15T09:16, 09:18 |
| 12-17 12:13-12:16 | owner, main-dev | "build part 2": open the microphone at once, check it every 2 s, open again | build | commit `56bfdaa` | transcript 2026-12-17T12:13, 12:16 |
| 12-17 16:20-16:25 | owner, main-dev | "build part 3": follow Windows' default microphone, announce real changes; 900 failing Windows questions in a row, no crash | build | commit `1b0f8d3` | transcript 2026-12-17T16:20-16:24 |
| 12-18 06:15-06:18 | owner, main-dev | "build part 4": log PortAudio's flags at most once a minute; a test that sound never reaches the disk or log | build | commit `9d531fd` | transcript 2026-12-18T06:15, 06:18 |
| 12-18 06:20-06:55 | owner, main-dev | Owner asks what a chunk is, what flags mean and how the log is written; then "build part 5": `listen mic-check` | the owner is learning | commit `97406bb` | transcript 2026-12-18T06:20, 06:50, 06:55 |
| 12-18 07:09-07:10 | owner, main-dev | Owner: "i think i detected an error": after switching the microphone back on, no input arrived. Cause: Windows' mute was on (level 64 %, loudest sample 1) | a muted microphone looks like a quiet room | assistant asks if Listen should announce mute | transcript 2026-12-18T07:09, 07:10 |
| 12-18 09:22-09:26 | owner, main-dev | "yes, build part 6": `MicrophoneMuted`; the spec sentence the assistant wrote was wrong and the unpushed commit was corrected | build | commit `23398e0` | transcript 2026-12-18T09:22, 09:25, 09:26 |
| 12-18 09:33-09:34 | owner | Owner reruns `mic-check 60` and pastes the output (muted, unmuted at 7.98 s, five stretches of speech, CPU 1.4 %); the PR body written | manual check | commit `97e4fd9` | transcript 2026-12-18T09:33, 09:34 |
| 12-18 09:35-09:38 | owner, github-ops, main-dev | github-ops stops before the push: `agent/sound.raw` (4,912 bytes) is in commit `9d531fd`; owner orders it removed and the cause found | the repository is public | commit `1e9cf60` | transcript 2026-12-18T09:36, 09:37, 09:38 |
| 12-18 09:46-09:55 | owner, github-ops | Push, PR #96 opened; CI green but the PR was `CONFLICTING` with `main` (`agent/uv.lock`, after Dependabot #95); fixed with a merge, not a rebase | step 4 | merge commit `aada3a1`; `MERGEABLE` and `CLEAN` | transcript 2026-12-18T09:46-09:55 [github-ops] |
| 12-18 09:57-11:09 | pr-explainer, pr-reviewer | PR #96 explained; a note on `idle()` catching only two error types was passed to pr-reviewer | step 5 | the gap becomes review finding 1 | transcript 2026-12-18T09:58, 11:08, 11:09 |
| 12-21 17:42-17:47 | owner, pr-reviewer | "review PR 96"; review round 1 on `aada3a1`; then an "ELI5" version at the owner's request | step 6 | verdict "With fixes": 1 Important, 2 Minor | transcript 2026-12-21T17:44, 17:47 [pr-reviewer] |
| 12-21 17:53-17:59 | owner, main-dev | "fix the review on PR 96"; review read from the pr-reviewer session; three fixes, one commit each; a fix comment written | step 7 | commits `e916d02`, `05619c4`, `e576fe9`; 406 passed, 2 skipped | transcript 2026-12-21T17:53-17:59 |
| 12-21 17:59-18:01 | owner, github-ops | Push `aada3a1..e576fe9` and the fix comment posted on PR #96 | step 7 | CI green (27 s, 35 s) | transcript 2026-12-21T17:59, 18:00, 18:01 [github-ops] |
| 12-21 18:01-18:04 | pr-reviewer | Round 2: two breakages caught; import time measured in one session | verify | verdict "Ready to merge: Yes" | transcript 2026-12-21T18:04 [pr-reviewer] |
| 12-21 18:23-18:25 | owner, github-ops | "merge PR 96" | step 8 | merged 18:25:12, issue #24 closed, branch deleted | transcript 2026-12-21T18:23, 18:25 [github-ops] |
| 12-22 04:18-04:25 | learning-doc-writer, main-dev | Doc 11 section written, then checked (four problems fixed before the commit) and committed | step 9 | commit `2f3787b` | transcript 2026-12-22T04:21, 04:25 |
| 12-22 04:23-04:25 | issue-refresher | "refresh after PR 96": edited S2-10, S2-11, S2-12, S2-14, S2-16, no commit | step 10 | 5 issue files modified, not committed | transcript 2026-12-22T04:23, 04:25 |

## Decisions

1. **Speech detector.** Options in the 11-04 file: `webrtcvad` (source only, needs a C compiler), `webrtcvad-wheels` (a Windows wheel, 10/20/30 ms frames), `silero-vad` (needs `torch`, takes 32 ms). Chosen by the assistant: `webrtcvad-wheels`. Reason: it fits the 30 ms chunk with no re-chunking. Evidence: file.
2. **Strictness 1** (of 0-3). Measured on the owner's voice: at a tenth of the volume 2 drops a chunk and 3 finds almost nothing; a missed word is a lost command, a false alarm only costs CPU. Chosen by the assistant from the measurement; the owner's check answer ("3, and i'd notice when speaking quietly from across the room") agreed on the risk. Evidence: transcript 2026-12-12T07:22, 2026-12-13T16:36; file.
3. **The speech fixture is the owner's own voice, public.** Options: a public-domain recording, Windows text-to-speech, or a private clip with the test skipped on CI. Owner: "1. my own voice", then "its fine to commit it publicaly" after hearing it ("open notepad"). Reason given: CI can run the speech test. Cost stated: anyone can download it and it stays in git history. Evidence: transcript 2026-12-11T17:47, 2026-12-12T07:20; file.
4. **No microphone pop-up in this issue.** The owner wants these messages from "a small bot image that is always present on my screen"; a new issue. Spec §4.4 and §9.1 were changed to say so in the review fixes. Evidence: transcript 2026-12-11T17:47; commit `e576fe9`.
5. **No real microphone switch tested.** Owner: "i dont have another microphone, its okay we can skip this test or move forward with assumptions". Switching is still built and tested with a fake. Evidence: transcript 2026-12-12T07:20; file.
6. **The 2 s check lives in the capture worker's `idle()`**, not in housekeeping, because restarting PortAudio from a second thread races with the thread that owns the stream. Decided by the assistant on 11-04; spec §4.1 and §4.4 updated. Evidence: file.
7. **Sound has its own box (a `deque(maxlen=100)`), next to the listener's event inbox.** Options: (A) one shared inbox that drops the newest sound (the assistant's recommendation), (B) two inboxes. The assistant showed that "drop the oldest" in a shared inbox would drop a hotkey press (simulated), and that a full inbox makes `EventBus.publish` wait forever. The owner proposed the two-inbox design in the 12-13 discussion and said "yes to both" on 12-13 and 12-15. Price: a chunk waits about 15 ms (46 ms at worst). Evidence: transcript 2026-12-13T16:37, 17:14, 17:34, 2026-12-15T09:16; file.
8. **After a freeze of 3 s or more the listener starts fresh; a key press during the freeze plays the "not caught" chime.** Recommended by the assistant, accepted with "yes to both". The listener's part is S2-14's. Evidence: transcript 2026-12-13T17:34; file.
9. **Only real changes are announced** (another microphone, none, usable again; the same microphone reopened is only a log line). Accepted with "yes to both". Evidence: transcript 2026-12-13T17:34, 2026-12-15T09:16; file.
10. **A muted microphone is announced (`MicrophoneMuted`), and Listen never changes the mute.** The assistant asked; the owner answered "yes, build part 6". Evidence: transcript 2026-12-18T07:10, 09:22; file.
11. **Merge `main` into the branch, not a rebase**, to fix the `uv.lock` conflict (no force push). Recommended by github-ops; owner: "run it". Evidence: transcript 2026-12-18T09:50, 09:54 [github-ops].
12. **Leave `sound.raw` in history of `9d531fd`.** The assistant offered to rewrite the branch before the push; the owner's order was to remove the file and make the tests clean up. The transcript does not show a choice about history. Evidence: transcript 2026-12-18T09:37, 09:38.

## Failures and corrections

| What failed | Exact error / symptom | Cause found | Fix | Source |
|---|---|---|---|---|
| Tests before code | `No module named 'listen_agent.voice.preroll'`; part 2: `AudioCapture` could not accept a microphone and called the fake as a clock | the red step of TDD | code written | transcript 2026-12-12T06:27, 2026-12-17T12:14 |
| Lint | `E501 Line too long (101 > 100)` in `tests\voice\test_microphone.py:1` | long comment line | shortened | transcript 2026-12-17T16:22 |
| Part 3 | "My guess was wrong: COM is not the cause" | an early guess about the Windows question; the reason for the guess is not recorded | the id (1-2 ms) and the name (25 ms; pycaw reads 87 properties) were measured; the name is looked up once per microphone | transcript 2026-12-17T16:23; PR body |
| Weak tests in the break round | 38 breaks; four first passed: old stream kept open when a check fails, log line before a minute passed, a `debug` line holding the sound, the first check waiting 2 s | tests too weak | tests strengthened, all 38 caught | PR body |
| Silent microphone | after switching the microphone on, no input; `mic-check` printed only the name | Windows' mute was on: 33 chunks a second, loudest sample 1; all earlier checks asked only "does sound arrive?" | `MicrophoneMuted` (part 6) | transcript 2026-12-18T07:09, 07:10 |
| Wrong spec sentence | assistant's sentence said `MicrophoneMuted` was for another microphone | wrong wording | rewritten and the unpushed commit corrected | transcript 2026-12-18T09:25 |
| `agent/sound.raw` committed | 4,912 bytes, `00 01 02 ...`, in `9d531fd` | a deliberately broken `capture.py` (used to prove the disk test) ran every capture test with the working folder `agent/`; then `git add agent` added the file | `1e9cf60`: file removed, every voice test runs in its own empty folder (an autouse fixture); memory note: stage files by name | transcript 2026-12-18T09:36-09:38 |
| PR conflict | `mergeable` `CONFLICTING` on `agent/uv.lock` | Dependabot #95 (ruff bump) and this branch both changed the lock | merge `origin/main`, take `main`'s lock, `uv lock`; ruff stays 0.17.7 | transcript 2026-12-18T09:50-09:55 [github-ops] |
| Reading the review | `UnicodeEncodeError: 'charmap' codec can't encode character '★'` | Windows code page | printed another way | transcript 2026-12-21T17:54 |
| Review fix run | `E501 Line too long (104 > 100)` in `tests\voice\conftest.py:31`; later `I001 Import block is un-sorted` in `test_keys.py`, `test_press_keys.py`, `test_primitives.py` | long line; import order in files from earlier issues | the line and the check were handled in the same session (the transcript lines are cut) | transcript 2026-12-21T17:55, 17:58 |
| Round 2 timing | one `-X importtime` run showed about 920 ms, against 507-588 ms in round 1 | the laptop was about twice as slow that day | alternating runs in one session: median 911 ms against 1,835 ms, a saving of about 0.9 s | transcript 2026-12-21T18:04 [pr-reviewer] |

## Reviews

**Round 1** (pr-reviewer, 2026-12-21 17:44, on `aada3a1`; 405 passed, 1 skipped, ruff clean, CI green; not posted on GitHub). Three own breakages (ignore a default change, announce "unmuted" at the start, keep the old stream open) all caught. Verdict "With fixes".

| # | Finding | What happened |
|---|---|---|
| 1 Important | `capture.py:72`: `idle()` catches only `COMError` and `PortAudioError`; pycaw's first call raises `OSError`. Probe: no `MicrophoneChanged`, a full traceback every 2 s (43,200 a day) | Fixed in `e916d02`: `OSError` also counts as no microphone; not every `Exception`, so a real bug still shows. Test `test_an_oserror_from_windows_also_counts_as_no_microphone`. |
| 2 Minor | `__main__.py:10`: every `listen` command loaded PortAudio and pycaw (260-280 ms of the import) | Fixed in `05619c4`: `mic_check` imported inside the `mic-check` branch; a test checks `sounddevice` and `pycaw` stay unloaded. `listen commands check`: about 2.3 s to 1.4 s (author). |
| 3 Minor | Spec §4.4 and §9.1 still promised a pop-up | Fixed in `e576fe9`: they now name the on-screen bot. |
| Declined | a real switch of the default microphone; after sleep; pycaw objects after COM is off (900 failing calls in the PR); the public voice fixture; private `sd._terminate()`/`sd._initialize()`; a PortAudio hang | Not changed. |

**Round 2** (pr-reviewer, 2026-12-21 18:04, on `e576fe9`; 408 passed, 0 skipped, ruff clean, CI green). Breakage 1 (`OSError` removed) and breakage 2 (import moved back) caught. First-round probe rerun: `OSError` now gives one `MicrophoneChanged(None)` and one log line without a traceback; `ValueError` still reaches the worker loop. Verdict "Ready to merge: Yes".

## Exhibits

- PR #96 `[S2-09] Audio capture, VAD and microphone following`, merged 2026-12-21 18:25:12 UTC, merge commit `edb0d3a`.
- Commits (17 on the branch): `b435046`, `45994df`, `a5dfd99`, `cc38b62`, `cb62642`, `ae52970`, `56bfdaa`, `1b0f8d3`, `9d531fd`, `97406bb`, `23398e0`, `97e4fd9`, `1e9cf60`, `aada3a1` (merge), `e916d02`, `05619c4`, `e576fe9`; then `2f3787b` (Doc 11 section) on `main`.
- CI: final runs 50864152963 and 50864164683, both `agent` pass (35 s, 27 s). Fix comment: PR #96, comment 7921654788.
- Tests: 382 -> 385 during pieces 1-2; 404 passed, 2 skipped at the PR; 406 passed, 2 skipped after the review (the two skipped need an app that plays sound). 38 deliberate breaks, all caught in the end.
- Measurements (owner's laptop): Windows names the default microphone in 1-2 ms (the name 25 ms); restart and reopen 183 ms; first sound 0.4 s after start; sound back 1.1 s after a stopped stream; a simulated default switch reopened in 0.2 s; CPU 1.4 % of one core over 60 s.
- Manual check, 2026-12-18 `listen mic-check 60`: `microphone: none`, then the microphone's name; `microphone muted` at 0.00 s, `microphone unmuted` at 7.98 s; speech stretches at 11.43-12.75 s, 14.28-14.43, 15.42-15.57, 17.58-18.36, 29.28-29.76 s.
- New dependencies: `sounddevice` 0.5.6, `webrtcvad-wheels` 2.0.14.post1, with `cffi` and `pycparser`. Test fixture `tests/audio/speech.wav` (the owner saying "open Notepad", 1.53 s).

## Left open

- `agent/sound.raw` (test bytes only, no microphone sound) remains in the history of commit `9d531fd`, which is now in `main`.
- A real change of the default microphone was never tested; that PortAudio opens the new default after a restart is an assumption. After sleep: not tested. A level near 0 % is not "muted" and is not announced.
- A new `Vad` calls its first 6 chunks speech even in a quiet room; S2-14 needs its own answer (written in its issue file). Music, television and typing were not measured against the detector.
- `open_microphone` uses two private `sounddevice` functions; `uv.lock` pins the version.
- Nothing takes chunks out of the sound box (S2-14), the agent does not start the worker (S2-16), and nothing shows the announcements (the on-screen bot, a new issue).
- When this record was written, `docs/roadmap.md` still showed S2-09 as "todo" (step 9 not done), and issue-refresher's edits to five dependent issue files were uncommitted.
- Not in the transcripts I read: the owner's answer to the final check question of pr-explainer's explanation of PR #96.
