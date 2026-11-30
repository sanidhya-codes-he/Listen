# Record: S2-20 Store apps in the app index

| | |
|---|---|
| Issue | #82  ·  PRs | #86 (opened 2026-11-14, merged 2026-11-30 17:36 UTC, merge commit `50c3e24`) |
| Opened / closed | issue opened 2026-11-06 06:00 UTC, closed 2026-11-30 17:36 UTC |
| Parties | the owner; the building assistant (main-dev); agents: github-ops, pr-explainer, pr-reviewer, learning-doc-writer |

All times are UTC, as the transcripts give them (the git log shows IST, UTC+5:30). Sources: *transcript* = the session files, with the window name in brackets; *file* = `docs/issues/s2-20-store-apps.md`; *PR #86 body* = the final description.

## Summary
- "Open Notepad" and "open Calculator" now work: the 53 store apps (AppUserModelIDs containing `!`) are read from `shell:AppsFolder` into the app index, each with a new `app_id`, and launched as `shell:AppsFolder\<app_id>`.
- A damaged `.lnk` (empty, or not starting with `4C 00 00 00`) is left out of the index with a warning naming the file.
- A failed launch now says why, from Windows' error code: gone (2, 3), blocked (5, 1260), cancelled (1223). Only "gone" is meant to trigger a rebuild (S2-16 does that).
- The first review found three real problems (the manual check not done but ticked, the wrong "Photos", a worker-thread COM crash). All were fixed; the second review passed. 194 tests, ruff clean, CI green.

## Timeline

| When (UTC) | Who | What happened | Why | Outcome | Source |
|---|---|---|---|---|---|
| 2026-11-06 06:00 | owner | Issue #82 opened | store apps have no Start Menu shortcut, found in S2-03's manual run (PR #79) | issue file written, later refreshed on 11-07 with timings | `gh issue view 82`; file "Why", "Scope" |
| 11-12 07:53-08:07 | owner, github-ops | Branch `82-store-apps` created with `gh issue develop 82 --checkout --name 82-store-apps` | start of work | branch on GitHub | transcript 2026-11-12T08:07 [github-ops] |
| 11-12 08:03-08:11 | main-dev, owner | Teaching step: what an AppUserModelID is; the owner answers the check question | the owner needs it before designing | owner answered "8wekyb3d8bbwe" (publisher code) and the Paint launch string; both marked correct | transcript 2026-11-12T08:11 [main-dev] |
| 11-12 08:11 | main-dev | Step 3 opens with four questions: which apps to add, how `launch_app` knows what to start, damaged shortcuts, speed | design is the owner's | owner replies with his own question: what if an indexed app is uninstalled? | transcript 08:11, 08:11 owner reply |
| 11-12 08:12-08:19 | main-dev, owner | Uninstalled-app gap explained (the index is a snapshot); options A live with it, B rebuild on failure, C rebuild often. Owner: "we refresh when we press the refresh button or when the app launch is failed" | close the gap | recorded as option B, rebuild schedule belongs to S2-16 | transcript 08:12, 08:17, 08:19 |
| 11-12 10:36-10:43 | owner, main-dev | Owner answers Q0-Q3 (see Decisions); the assistant raises one problem with "remove it" in Q5 and recommends B | Q5: what to do if the app is still there after a rebuild | owner asks whether Windows can say an app was blocked | transcript 10:36, 10:43, 10:49 |
| 11-12 10:49 | main-dev | Ran a launch of a missing shortcut and a made-up store id on the laptop: both give code 2 | find out what Windows says | option C (read the error code) proposed | transcript 10:49 |
| 11-12 11:43 | owner | "no rebuild, it says cancelled. go with C" | answer to the 1223 check question and Q5 | step 3 closed | transcript 11:43 |
| 11-12 11:44 | main-dev | Step 3 decisions written into the issue file and one line into S2-16's file | record the design | commit `c42c7f0` | commit `c42c7f0`; transcript 11:44 |
| 11-12 11:44 | main-dev | Checked the worker thread by reading the folder on a worker | the issue asked for it | "works ... with no extra COM setup: 178 items, 53 ... in 2.0 s". Later shown wrong, see Failures | transcript 11:45 |
| 11-12 11:45-11:50 | main-dev | Tests written first for the index and the launch side; each seen to fail for the right reason, then the code | TDD | 190 passed; three `E501` ruff errors fixed | transcript 11:46-11:50 |
| 11-12 11:47-11:49 | main-dev | Broke each new rule on purpose (header check, length check, `!` filter, shortcut-wins, store path, error code, no-UI flag); a test caught each | prove the tests can fail | removing `SEE_MASK_FLAG_NO_UI` made a test wait on Windows' error box until the 30 s timeout | transcript 11:47, 11:49, 11:51 |
| 11-12 11:47 | main-dev | Probed a good header with a bad body | the issue asked whether the real reader raises | it does not; it returns `""` (kept as a limitation) | transcript 11:47; review 1 item 5 |
| 11-12 11:50 | main-dev | Ran the real index, launched Notepad and Calculator, timed rebuilds | done-when box 1 | 173 apps, 53 store apps; no process id for either app | transcript 11:50 |
| 11-12 11:51 | main-dev | Committed the work with all done-when boxes ticked, including the manual check | - | commit `79b3e4f` | commit `79b3e4f` |
| 11-13 04:24-04:27 | github-ops | Push (`75a6165..79b3e4f`); PR body file written, 190 passed, ruff clean | step 4 | body contained a `TODO(owner)` for the manual check | transcript 2026-11-13T04:25, 04:27 [github-ops] |
| 11-13 04:31 | owner, main-dev | Owner asked for a manual-check script to run himself. Script put in `%TEMP%` | PR body needs real output | script printed 4 parts (index, launch, worker thread, damaged file); rebuild 4.23 s | transcript 2026-11-13T04:31, 04:32 [main-dev] |
| 11-14 09:33 | owner | "raise the PR without testing manually" | reason not recorded | github-ops replaced the `TODO` with "not done yet" and warned that the issue file's box 1 was still ticked | transcript 2026-11-14T09:33, 09:34 [github-ops] |
| 11-14 09:34 | owner | PR #86 opened; CI `agent` green on both runs | step 4 | - | PR #86 `createdAt`; transcript 09:36 |
| 11-14 16:04 | pr-explainer | Explained PR #86 | step 5 | - | transcript 2026-11-14T16:04 |
| 11-23 18:17-18:40 | pr-explainer, owner | Explained again; asked whether a shortcut or the store app wins on a name clash. Answer: the shortcut (it is added first) | owner reading before review | owner said "done reading" | transcript 2026-11-23T18:17, 18:40 |
| 11-23 18:45-19:00 | pr-reviewer | Review request typed three times (18:45, 18:49, 18:52); review produced at 19:00 | reason for the repeats not recorded | verdict **No**; see Reviews | transcript 2026-11-23T18:52-19:00 [pr-reviewer] |
| 11-23 19:51 | owner | Review 1 posted on PR #86 as a comment | - | - | PR #86 review |
| 11-23 19:53 | owner | "i want you to priortise the windows version instead of shortcut" | the owner's rule for a name clash | store apps now go in first | transcript 2026-11-23T19:53 [main-dev] |
| 11-23 19:53-19:58 | main-dev | Reproduced the worker-thread crash, wrote new tests first, then the fixes; broke each fix on purpose | review findings 1-6 | commit `387edc1`; 194 passed | transcript 19:53-19:58; commit `387edc1` |
| 11-23 20:14-20:15 | main-dev, github-ops | Pushed `387edc1`. Owner asked the assistant to run the manual check. Script had been cleared from `%TEMP%`, so it was recreated and run; box 1 ticked again | review finding 1 | commit `5c3b72f`; CI green on `387edc1` | transcript 20:14, 20:15, 20:27, 20:28 |
| 11-24 09:13-09:16 | owner, main-dev | Owner asked where he was in the pipeline | - | told: step 7, PR body still said "not done yet" | transcript 2026-11-24T09:16 |
| 11-30 09:25-09:28 | pr-reviewer | Checked the fixes at `5c3b72f` | step 7 | code fixes all pass; PR description still wrong | transcript 2026-11-30T09:28 [pr-reviewer] |
| 11-30 17:06-17:16 | main-dev, github-ops | New PR description written, then `gh pr edit 86 --body-file` run | the description contradicted the branch | body replaced | transcript 17:07, 17:16 |
| 11-30 17:16-17:18 | pr-reviewer | Third check, posted as one joined review | - | verdict **Ready: Yes**; one cosmetic issue-file line left | PR #86 review 2 |
| 11-30 17:18-17:36 | github-ops, owner | github-ops checked CI and mergeability, and asked whether pr-reviewer's verdict said "Ready". Owner ran the merge | step 8 | merged 17:36:35, issue #82 closed 17:36:37 | transcript 17:18, 17:36; PR #86 `mergedAt` |
| 11-30 17:38-17:42 | github-ops | Flowchart redrawn; roadmap shows S2-20 "done (#86)"; pushed | step 9 | commit `3627e8c` | commit `3627e8c`; transcript 17:38-17:42 |
| 11-30 17:43-17:58 | learning-doc-writer, main-dev | Learning-doc section written, checked and committed (not yet pushed when the transcript ends) | step 9 | commit `4d87e7f` | transcript 17:47, 17:58 |

## Decisions

**1. Which AppsFolder items go in the index**
- Options: all 179 items; only store apps (ids containing `!`, 53 of 179).
- Decided by: the assistant proposed, the owner's answer (11-12 10:36) accepted it for the file.
- Reason: the other 126 items already reach the index through their Start Menu shortcuts, so only store apps avoid duplicates.
- Evidence: transcript 10:43; file "Decisions (made 2026-11-12)".

**2. How the path to open follows the kind of app**
- Options: `shortcut = Path("shell:...")`, or a new optional `app_id` field.
- Decided: `app_id`, from the 11-07 file decision. The owner on 11-12: "depending upon the type of app the path to open the app is chosen".
- Reason: a `Path` that is not a file path is a trap for the next reader (file, decisions of 11-07).
- Evidence: file; transcript 10:36.

**3. Reading the folder**
- Options: pywin32 or `Get-StartApps`. Decided 11-07: pywin32, already a dependency; 1.3-1.6 s warm against 3.0 s.
- Evidence: file "Decisions (made 2026-11-07)". The measuring happened before this record's transcript window.

**4. Damaged shortcut**
- The owner: "the app is just excluded from the app_index and a warning is flagged". The test is the first bytes `4C 00 00 00` or an empty file.
- Evidence: transcript 10:36, 10:43.

**5. Slower rebuild (1.3-3.5 s)**
- Accepted, no caching. The owner's reply of 10:36 did not mention it; the assistant's table at 10:43 listed it as settled and the owner did not object. Evidence: transcript 10:43.

**6. An uninstalled app**
- Options: A live with it; B rebuild on failure; the Q5 variants "retry then remove" and "keep and rebuild each time"; C read Windows' error code.
- Decided: B first (08:17-08:19), then C once the owner saw that Windows gives codes: 2 or 3 gone (rebuild once), 5 or 1260 blocked, 1223 cancelled, no rebuild. The owner: "no rebuild, it says cancelled. go with C".
- Reason: C rebuilds only when it can help and every message stays true. The assistant showed "remove it" would later say "no installed app matches" for an app that is installed.
- Evidence: transcript 08:19, 10:43, 10:49, 11:43.

**7. `SEE_MASK_FLAG_NO_UI`**
- Proposed by the assistant, added: Listen speaks the error, Windows shows no box. Evidence: transcript 10:49; file.

**8. Windows' own version wins a name (review, 11-23)**
- The owner asked which "Photos" wins and stated: "i want you to priortise the windows version instead of shortcut". Result: a store app beats a shortcut; among store apps an id starting `Microsoft.Windows` wins, then the first Windows lists.
- This went further than the reviewer's suggestion ("first wins"). Evidence: transcript 2026-11-23T19:53, 19:58; review 1 item 2; file "Decisions (made 2026-11-24)".

**9. Where COM is set up**
- Decided in review: `pythoncom.CoInitialize()` / `CoUninitialize()` around both readers inside `rebuild()`, which also fixes S2-03's `read_targets`. The reviewer offered the alternative of leaving it to S2-16 with one scope line. Evidence: review 1 item 3; commit `387edc1`.

**10. Raise the PR before the manual check**
- The owner chose to open the PR first ("raise the PR without testing manually"); reason not recorded. The check was done on 11-23 by the assistant, at the owner's request.

## Failures and corrections

| What failed | Exact error / sign | Cause | Fix |
|---|---|---|---|
| Ruff after the first build | `E501 Line too long (102 > 100)` in `registry.py:13`, and two more in `test_app_index.py` (11-12 11:50) | long docstring and comment lines | shortened; one more `E501` appeared on the re-run (101 > 100) and was shortened. Clean at 11:50:41 |
| Null bytes in the new test file | not an error message; the assistant found `\x00` characters (11:45) | its own string escaping | several shell attempts failed to fix them (backslashes collapsed in heredocs), then the Edit tool was used (11:46) |
| A PowerShell check after the no-UI-flag break | `Exit code 1` (11:49:48), no further text | not recorded | a later full run passed |
| Worker-thread claim in step 3 | the assistant said the reader "works from a worker thread with no extra COM setup" (11:45) | the test imported pywin32 on the worker itself, so COM was set up by luck | reviewer found `com_error(-2147221008, 'CoInitialize has not been called.')` from a plain thread; main-dev wrote: "The reviewer was right and I was wrong in step 3". `rebuild()` now sets up COM; the new test runs in a fresh process and fails without the fix |
| Done-when box 1 ticked before the check | box ticked in `79b3e4f`; the PR body said "not done yet" | the check was not run (owner chose to open the PR first) | box unticked in `387edc1`, check run 11-23, ticked in `5c3b72f` |
| Wrong "Photos" | `find("photos").app_id` was the OneDrive id | the reader returned a dict; the second "Photos" overwrote the first | reader returns (name, id) pairs; Windows' own sorted first; first kept |
| Fake reader failed the wrong way | test failed on a `KeyError` from the fake, not as the real reader (returns `""`) | fake raised on unknown files | fake now returns `""`; the test now fails with `'Broken' not in [...]` |
| Ruff in the fix round | `E501 Line too long (103 > 100)` in `app_index.py:95` (11-23 19:56) | the sort line | split; 194 passed |
| Manual-check script gone | `ls: cannot access '.../Temp/s2_20_manual.py': No such file or directory` (11-23 20:14) | cleared from `%TEMP%` | recreated and run |
| One probe dropped from the script | `read_store_apps()` alone on a worker did not crash in the script | the script's main thread had already used COM, the reviewer's had not | probe dropped; the fresh-process test covers it |
| github-ops edit tool | `Error: No such tool available: Edit` (11-14 09:33) | that window has no Edit tool | the body file was edited with Bash |
| PR description out of date | "Manual check: not done yet", "shortcut wins", "190 passed" | not updated after the fixes | rewritten and applied with `gh pr edit 86 --body-file` (11-30 17:16) |
| API call from the main window | `Unable to connect to API: Self-signed certificate detected (SELF_SIGNED_CERT_IN_CHAIN)` (11-30 09:03) | not about the work; reason not recorded | owner repeated the request at 09:04 and it ran |

## Reviews

**Review 1: pr-reviewer, at `79b3e4f`, posted 2026-11-23 19:51.** 190 passed, ruff clean; six deliberate breakages all caught. Verdict: Ready? **No**.

| # | Finding | What happened |
|---|---|---|
| 1 Critical | box 1 ticked, manual check not done | unticked, check run, re-ticked (`5c3b72f`) |
| 2 Important | two "Photos", the wrong one wins | fixed, plus the owner's store-over-shortcut rule (`387edc1`) |
| 3 Important | crash from a worker thread (`CoInitialize has not been called`) | fixed in `rebuild()`, new test (`387edc1`) |
| 4 Minor | fake reader fails the opposite way to Windows | fake returns `""` |
| 5 Minor | good header, bad body not caught | no code change; listed as a limitation |
| 6 Minor | spec §3.4 out of date | updated |

**Review 2: pr-reviewer, at `5c3b72f`, posted 2026-11-30 17:17.** 194 passed, ruff clean; six fixes each broken on purpose and caught; `read_store_apps()` took 1.48 s for 180 items. All six earlier findings fixed. Open: one cosmetic line, the issue file's scope still says "a shortcut app with the same name still wins" (`docs/issues/s2-20-store-apps.md`, scope line 8). Verdict: Ready? **Yes**. An earlier round at 09:28 had found the PR description stale (carried over to the 17:16 check); the owner fixed it.

## Exhibits
- Commits: `c42c7f0` step 3 decisions (11-12 17:14 IST); `79b3e4f` the work; `387edc1` review fixes; `5c3b72f` manual check; merge `50c3e24`; roadmap `3627e8c`; learning doc `4d87e7f` (per transcript, unpushed at the time).
- `79b3e4f`: 9 files, +156 -23 (`app_index.py`, `windows.py`, `registry.py`, `launch_app.py`, tests, issue file). `387edc1`: 4 files, +98 -22.
- CI: `agent` green on every push; runs 43365436286 and 43581210809 (11-14), 45257489104 and 45257507638 (shown by `gh pr checks 86`).
- Tests: 190 passed after the first build, 194 after the review fixes; `ruff check` clean.
- Manual check (11-23 20:15, owner's laptop): index of 173 apps, 53 store apps; "notepad", "calculator", "photos" found by store id (Photos is `Microsoft.Windows.Photos_8wekyb3d8bbwe!App`); Notepad and Calculator opened, `launch()` returned `None` for both; rebuild 1.2-2.0 s on the main thread, 1.7-3.4 s on a worker, 7.0 s once after a cold start; a damaged `.lnk` gave `damaged shortcut skipped: Broken Tool.lnk`.
- Error code 2 measured on real Windows for both a missing shortcut and a made-up store id (transcript 10:49).

## Left open
- Focus and close still refuse a store app (its window belongs to another program); follow-up if needed.
- S2-16 must rebuild once on `AppNotInstalledError`. Until it is wired, an uninstalled app is found and fails with "the app isn't installed any more".
- A good header with a damaged body is still indexed as an app with no target.
- Codes 5, 1260 and 1223 could not be caused safely; only the code-to-message mapping is tested.
- The rebuild takes up to 3.4 s (7 s cold): fine on the housekeeping worker, not on the voice path.
- `rebuild()` would raise on a thread already set up for multi-threaded COM (reviewer's "declined to judge"; nothing does this today).
- Stale line in the issue file: scope line 8 lacks "(changed in the review of PR #86)", and its `Status` still reads "in progress" at the time of writing.
- Gap in the evidence: the step 3 teaching before 08:03 and the 11-07 timing measurements are not in the transcript window; they come from the issue file.
