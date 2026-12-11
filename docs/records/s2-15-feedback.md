# Record: S2-15 Feedback: chimes, pop-ups and ducking

| | |
|---|---|
| Issue | #30  ·  PRs | #94 (opened 2026-12-08 09:36 UTC, merged 2026-12-10 19:19 UTC, merge commit `bc7100d`) |
| Opened / closed | issue opened 2026-10-29 11:25 UTC, closed 2026-12-10 19:19 UTC (by PR #94, "Closes #30") |
| Parties | the owner; the building assistant (main-dev); agents: github-ops, pr-explainer, pr-reviewer, learning-doc-writer |

All times are UTC, as the transcripts give them (the git log shows IST, UTC+5:30). Sources: *transcript* = the session files, with the window name in brackets; *file* = `docs/issues/s2-15-feedback.md`; *PR #94 body* = the final description. The review was never posted on GitHub, so its text comes from the pr-reviewer session.

## Summary
- A `Feedback` worker now turns seven events into four chimes (Windows' speech sounds), silent Windows pop-ups named "Listen", and ducking of other apps to 20% of their own level, with a restore file written first so a crash cannot leave them quiet.
- Key decisions: keep the 0.84 s "listening" chime (the owner pauses after "Hey Jarvis"); pop-ups never quote spoken words; `windows-toasts` is the one new dependency.
- CI failed once (no sound device on the runner), then review found three Important problems and one Minor; all fixed. 380 tests, ruff clean, CI green.
- Not wired in yet: nothing publishes the events and the agent does not start the worker (S2-16).

## Timeline

| When (UTC) | Who | What happened | Why | Outcome | Source |
|---|---|---|---|---|---|
| 2026-12-08 06:15 | owner | "lets start working on s2-15" | step 1 | main-dev reads the issue file and spec | transcript 2026-12-08T06:15 |
| 12-08 06:17 | main-dev | Explains S2-15 and asks five questions: event table, chime sounds, pop-up library, spoken words in pop-ups, what "20%" means | step 3 | owner answers at 08:33 | transcript 2026-12-08T06:17 |
| 12-08 08:33 | owner | "1. the list looks right 2. lets use windows chime sound option a 3. windows-toasts 4. go with b 5. a" | design is the owner's | main-dev measures chime lengths and sessions, finds the 0.84 s problem | transcript 2026-12-08T08:33, 08:34 |
| 12-08 08:43 | owner | "yes to both cells, 6 b, 7 as proposed" | settles the open cells and the sound mapping | design closed; test pop-ups follow | transcript 2026-12-08T08:43 |
| 12-08 08:44 | owner, github-ops | `c306cb3` pushed, then S2-15 started (branch `30-feedback`) | step 2 | branch on GitHub | transcript 2026-12-08T08:43, 08:44 [github-ops] |
| 12-08 08:45-08:50 | owner, main-dev | Test pop-ups did not show; first the owner was on Do Not Disturb, then main-dev found Windows' notifications off for the account (`ToastEnabled` 0); owner turned them on | check the sender name before choosing | "first one says Listen at the top" | transcript 2026-12-08T08:46-08:50 |
| 12-08 08:51 | main-dev | Step 3 decisions written into the issue file | record the design | commit `2debf65` | commit `2debf65` |
| 12-08 08:51-09:00 | main-dev | Moved the COM switch to `core/com.py`; wrote tests first, seen failing; events, `shell/feedback.py`, `shell/windows.py`; 15 deliberate breaks | TDD | 92 actions tests still pass; 370 tests pass, ruff clean; commit `a0753f9` | transcript 2026-12-08T08:54-09:01; commit `a0753f9` |
| 12-08 09:32 | owner | "i ran the manual check, everything passed" (every chime and pop-up in both modes, and the crash test) | the issue requires a manual crash test | commit `8bdca6e`; both done-when boxes ticked | transcript 2026-12-08T09:32; commit `8bdca6e` |
| 12-08 09:35-09:36 | owner, github-ops | Pushed; PR #94 opened ("run all the commands yourself for now") | step 4 | CI **failed**: 2 failed, 367 passed, 1 skipped | transcript 2026-12-08T09:36, 09:37 [github-ops] |
| 12-09 04:37-04:39 | owner, main-dev | Owner pastes the CI failure; main-dev adds a skip for "no sound device" and checks what the worker does without one | fix CI | commit `ba7fbd5`; 370 passed locally; the COM test still catches its bug | transcript 2026-12-09T04:37, 04:39 |
| 12-09 04:41-04:45 | owner, github-ops | Pushed `ba7fbd5` | step 4 | both `agent` runs green (33 s, 36 s) | transcript 2026-12-09T04:45 [github-ops] |
| 12-09 06:46-06:56 | owner, pr-explainer | Explained PR #94, then `core/paths.py` on request | step 5 | - | transcript 2026-12-09T06:47, 06:56 [pr-explainer] |
| 12-10 12:30-12:33 | pr-reviewer | Review round 1 on `ba7fbd5`: 370 passed; one own breakage; three failure probes; real mixer timed | step 6 | verdict "With fixes": 3 Important, 1 Minor | transcript 2026-12-10T12:33 [pr-reviewer] |
| 12-10 19:11-19:14 | owner, main-dev | "fix the review on PR 94"; all four findings fixed | step 7 | commit `455ca46`; 380 passed; 9 more breaks all caught | transcript 2026-12-10T19:11, 19:14; commit `455ca46` |
| 12-10 19:15-19:16 | owner, github-ops | Pushed `ba7fbd5..455ca46`, PR body replaced | step 7 | CI green (33 s, 59 s) | transcript 2026-12-10T19:15, 19:16 [github-ops] |
| 12-10 19:17-19:18 | pr-reviewer | Round 2: four breakages, mixer re-timed | verify the fixes | verdict "Ready to merge: Yes" | transcript 2026-12-10T19:18 [pr-reviewer] |
| 12-10 19:19-19:20 | owner, github-ops | "pr-reviewer says it's ready, merge PR 94" | step 8 | merged 19:19:30, issue #30 closed, branch deleted | transcript 2026-12-10T19:19, 19:20 [github-ops] |
| 12-10 19:22-19:27 | learning-doc-writer, main-dev | Section 15 of Doc 11 written, checked against the code and a real run, committed with two fixes | step 9 | commit `54b9d92` (not pushed when reported) | transcript 2026-12-10T19:24, 19:27 |

## Decisions

1. **Which event gives which chime and pop-up.** Proposed table with two open cells (not matched: pop-up? command failed: which chime, and in continuous mode?). Owner: "the list looks right", then "yes to both cells": not matched gives the "not caught" chime and no pop-up; a failed command gives chime plus pop-up, pop-up only in continuous mode. Continuous mode never ducks. Evidence: transcript 2026-12-08T06:17, 08:33, 08:43, 08:45.
2. **Chime sounds.** Options: (a) Windows' own speech sounds, (b) tones made by a script, (c) free sounds from the internet, each needing a licence record. The assistant recommended (a). Owner: option a. This replaced "sound files in `agent/sounds/`". Evidence: transcript 2026-12-08T06:17, 08:33; file.
3. **The long "listening" chime.** Because the microphone is ignored while a chime plays, 0.84 s would swallow the start of a sentence. Options: (a) use the 0.40 s sound for listening, (b) keep `Speech On` and pause after "Hey Jarvis", (c) keep it and do not ignore the microphone during it. The assistant recommended (a); the owner chose "6 b" (reason not recorded). Mapping: listening / done / question / not caught = On / Off / Disambiguation / Misrecognition. Evidence: transcript 2026-12-08T08:34, 08:43.
4. **Pop-up library.** `windows-toasts` (recent release, fewest packages) over `win11toast` (12 packages) and `winotify` (last release 2022). Owner chose `windows-toasts`. Pop-ups are silent so Windows' toast sound does not play over the chime, and are sent as "Listen". Evidence: transcript 2026-12-08T06:17, 08:33, 08:45, 08:50.
5. **No spoken words in pop-ups**, because Action Center keeps them. Owner: "go with b". Evidence: transcript 2026-12-08T06:17, 08:33; file.
6. **Ducking amount.** (a) 20% of each app's own level, or (b) 20 out of 100. Owner: "5. a". It always gets quieter and never louder. Evidence: transcript 2026-12-08T06:17, 08:33; file.
7. **Move the COM switch to `core/com.py`** (CODING_STANDARDS rule 2): the mixer needs the same per-thread switch, and modules share code only through `core/`. Decided by the assistant. Evidence: PR body; transcript 2026-12-08T09:01.
8. **Review fixes.** `try … finally` so the chime plays even if ducking or the pop-up fails; one `set_levels` pass instead of one `set_level` per app; the reviewer's optional start-up warm-up was skipped, because it would make creating the worker fail with no sound device. Decided by the assistant. Evidence: transcript 2026-12-10T19:14.

## Failures and corrections

| What failed | Exact error / symptom | Cause found | Fix | Source |
|---|---|---|---|---|
| Test pop-ups | the owner saw nothing; a probe failed with `AttributeError: 'WindowsToaster' object has no attribute 'get_toasts'` | Do Not Disturb, then notifications switched off for the whole account | owner switched them on; recorded as a known limit | transcript 2026-12-08T08:46-08:49 |
| Lint of the new mixer test | `E501 Line too long (102 > 100)` | long line | rewritten | transcript 2026-12-08T08:56 |
| Rewriting that line | `invalid-syntax: missing closing quote in string literal` | the Bash here-document turned `\n` into real line breaks (the S2-05 trap again) | file rewritten with the Write tool | transcript 2026-12-08T08:56 |
| Mixer test passed without its set-up | breaking the COM set-up did not fail the test | once one thread has used the audio sessions, later threads can skip their own set-up; the read ran first and hid the missing one on write | two fresh processes, one reading first and one writing first; both breaks then caught | transcript 2026-12-08T08:57-08:59; PR body |
| CI on PR #94 (run 48031100773) | `COMError -2147023728, 'Element not found.'` in `test_the_mixer_works_on_a_worker_thread[read]` and `[write]`; 2 failed, 367 passed, 1 skipped | the GitHub runner has no audio device; the test skipped only on "0 sessions" | skip on that error too (`ba7fbd5`), only the test changed | transcript 2026-12-08T09:37 [github-ops], 12-09T04:37-04:39 |
| Review fix edit | `String to replace not found in file` | not recorded | the edit was redone | transcript 2026-12-10T19:13 |
| Review findings | see Reviews | | fixed in `455ca46` | |
| Learning-doc draft | said the owner *thought* it was Do Not Disturb; used "him / he / his" | draft not matching the conversation and earlier sections' style | corrected before commit | transcript 2026-12-10T19:27 |

## Reviews

**Round 1** (pr-reviewer, 2026-12-10 12:33, on `ba7fbd5`; 370 passed, 0 skipped, ruff clean, CI green). Verdict "With fixes".

| # | Finding | What happened |
|---|---|---|
| 1 Important | If ducking or the pop-up failed, the chime never played (probed: `chimes played: []`) | Fixed: `try … finally` around `duck()` and a `pop_up()` helper; new tests. |
| 2 Important | Each `set_level` listed every session again: a duck took about 250 ms (515 ms first time); spec §4.6 gives feedback 50 ms | Fixed: `Mixer.set_levels`; round 2 measured 57-60 ms (178 ms first). The optional warm-up was not added. |
| 3 Important | "Never duck in continuous mode" had no test: ducking in both modes passed all 21 tests | Fixed: `test_continuous_mode_never_turns_other_apps_down`. |
| 4 Minor | A restore file with the wrong shape stopped every start with `TypeError` | Fixed: `(ValueError, TypeError, KeyError)` caught, file removed with a warning. |
| Declined | app names in pop-ups against S2-04's rule; restoring on shut-down (S2-16); no sound device at start with a leftover file; the 130 ms pop-up timing | Not changed. |

**Round 2** (pr-reviewer, 2026-12-10 19:18, on `455ca46`; 380 passed, no skips, ruff clean, CI green). Four breakages (duck in continuous mode, no `try/finally` around ducking, none in `pop_up`, only `ValueError` caught), all caught. Verdict "Ready to merge: Yes". It did not play the chimes or show real pop-ups.

## Exhibits

- PR #94 `[S2-15] Feedback: chimes, pop-ups and ducking`, merged 2026-12-10 19:19:30 UTC, merge commit `bc7100d`.
- Commits: `2debf65` (step 3 decisions), `a0753f9` (worker), `8bdca6e` (manual check), `ba7fbd5` (CI skip), `455ca46` (review fixes), `54b9d92` (Doc 11 section).
- CI: failed run 48031100773; final runs 48625983820 and 48626001370, both `agent` pass.
- Tests: 21 feedback tests at first; suite 370 -> 380. Breaks: 15 before the PR, 9 after the review, all caught.
- Measurements (owner's laptop): chimes 0.84 / 1.07 / 0.87 / 0.40 s; sessions listed in 52 ms on a worker; a pop-up 130 ms (531 ms first); a duck 250 -> about 47 ms (main-dev), 57-60 ms (pr-reviewer).
- Dependency: `windows-toasts` 1.4.0 (Apache-2.0, Windows only) with 5 `winrt` packages.
- Manual check: owner's statement "everything passed"; the output was not pasted.

## Left open

- Wiring is S2-16: nothing publishes the events and the agent does not start `Feedback`. S2-06 publishes `CommandExecuted` / `CommandFailed`; the listener (S2-10/S2-14) reads `chime_playing`.
- **Owner's call, asked and not answered in the transcripts I read:** may pop-ups name apps ("Close Google Chrome?"), when S2-04's rule counts app names as spoken words? It matters for S2-06.
- No sound device at start with a leftover restore file would stop the worker being created; with no device, each chime and duck reports a cryptic `COMError`.
- A duck is about 47-60 ms against the spec's 50 ms, and about 146-178 ms the first time.
- With Windows' notifications off, pop-ups are dropped without an error. One level per process.
- The manual check was not rerun after the review fixes.
- The file's table says "capture ended" does nothing in continuous mode; the PR body says levels are put back there too (the mode may have changed mid-capture). The two differ.
- When this record was written, the issue file still said "in progress" and `docs/roadmap.md` still showed S2-15 as "todo" (the step 9 roadmap commit had not been made). `54b9d92` was not yet pushed, and issue-refresher's step 10 had not run.
