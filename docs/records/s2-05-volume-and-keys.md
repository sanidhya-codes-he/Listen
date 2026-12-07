# Record: S2-05 Volume and key primitives

| | |
|---|---|
| Issue | #20  ·  PRs | #91 (opened 2026-12-06 08:53 UTC, merged 2026-12-07 07:12 UTC, merge commit `ef562fe`) |
| Opened / closed | issue opened 2026-10-29 11:24 UTC, closed 2026-12-07 07:12 UTC (by PR #91, "Closes #20") |
| Parties | the owner; the building assistant (main-dev); agents: github-ops, pr-explainer, pr-reviewer, issue-refresher, learning-doc-writer |

All times are UTC, as the transcripts give them (the git log shows IST, UTC+5:30). Sources: *transcript* = the session files, with the window name in brackets; *file* = `docs/issues/s2-05-volume-and-keys.md`; *PR #91 body* = the final description. The first review was never posted on GitHub, so its text comes from the pr-reviewer session.

## Summary
- Listen can now set, raise, lower, mute and unmute the master volume (pycaw) and press keys (`SendInput`). Each volume primitive returns the state before it, `(level, muted)`, for S2-06's undo.
- **One key gate** (`actions/keys.py`): an allow list (what a key string may be made of; no `win` key; a bare letter is refused as typing) plus a block list (`ctrl+alt+delete`, `ctrl+esc`, `alt+tab`, `alt+esc`, `alt+f4`). It runs when command files load, on `params.keys`, `undo.keys` and routine steps, and again before pressing.
- Keys are pressed only while the `when_app` app is in front. Listen never switches apps. `focus_first` was removed. `toggle_mute` became `set_mute`. Four Chrome tab commands were added.
- Review round 1 found two important problems (`ctrl+esc` and `alt+esc` passed the gate; muting could play loud for a moment). Both fixed, round 2 passed. 256 tests, ruff clean, CI green.

## Timeline

| When (UTC) | Who | What happened | Why | Outcome | Source |
|---|---|---|---|---|---|
| 2026-10-29 06:07 | main-dev | Issue file `s2-05-volume-and-keys.md` written; issue #20 opened 11:24 | stage 2 plan | issue file with Goal, Scope, Done when | transcript 2026-10-29T06:07; `gh issue view 20` |
| 11-07 06:18 | issue-refresher | Issue file refreshed after S2-04 (pycaw, registry, privacy rule) | step 10 | pushed in `e1fd080` | transcript 2026-11-07T06:18, 07:09 [github-ops] |
| 11-12 07:26-07:37 | issue-refresher | Refreshed again after S2-01: one list of refused keys must cover `undo.keys` and routine steps, and be called from `CommandFiles` | S2-01's schema only made `when_app` mandatory | owner told it to do "what's right"; issue #20 body updated from the file | transcript 2026-11-12T07:37 [issue-refresher], 07:43 [github-ops] |
| 11-30 18:32 | owner, main-dev | Owner: "lets start working on s2-05" and asks to raise the PR first | - | main-dev corrects the order: the PR is step 4, branch is step 2 | transcript 2026-11-30T18:32, 18:34 |
| 11-30 18:49-18:55 | owner, github-ops | Issue #20 body already matched the file; branch `20-volume-and-keys` created and linked | step 2 | branch on GitHub | transcript 2026-11-30T18:49, 18:55 [github-ops] |
| 11-30 18:57-18:59 | main-dev | Two probes: which app owns each window, and pycaw on a worker thread | measure before asking the owner | Terminal's window gives `Microsoft.WindowsTerminal_8wekyb3d8bbwe!App`, the id in the app index; pycaw on a worker fails (see Failures) | transcript 2026-11-30T18:59 |
| 11-30 18:59 | main-dev | Six design questions: range, "louder" while muted, refused keys, no typing, app not in front, the `Terminal` name | step 3 | owner answers on 12-01 | transcript 2026-11-30T18:59 |
| 12-01 06:37 | owner | Answers 1-3 (silent skip, unmute too, a block list and an allow list); says 4 and 6 are not understood; asks for the plan and the thinking before code | design is the owner's | main-dev teaches allow list vs block list, asks the "louder at 95" follow-up | transcript 2026-12-01T06:37, 06:38 |
| 12-01 08:10-08:13 | owner, main-dev | Owner asks to open all agent windows in herdr; they did not show; placed each in its own tab | tooling, not S2-05 | six agents in the Listen workspace | transcript 2026-12-01T08:10, 08:13 |
| 12-01 08:40 | owner | Rule A: act on Chrome if it is in front, on Command Prompt if that is in front, "if none are open then dont excecute the command at all". Rule B: both lists; "louder" at 95 goes to 100; above 80 the step is 5, below it 10 | design | main-dev checks that Command Prompt opens inside Terminal on this laptop and asks five more questions | transcript 2026-12-01T08:40, 08:41 |
| 12-02 18:20 | owner | Chrome commands in `browser.yaml` "in this PR only"; `Terminal` name yes; volume steps "exactly correct"; "quieter" must not unmute but "volume 40" must; "unmute can unmute and it sets the volume to 10" | design | main-dev asks (a) or (b) for unmute and lists the Chrome commands | transcript 2026-12-02T18:20, 18:21 |
| 12-06 07:49 | owner | "b, the volume stays, sets 10 only at 0" | closes step 3 | main-dev takes "mute only mutes" and the Chrome list as proposed, since unchanged | transcript 2026-12-06T07:49 |
| 12-06 07:51 | main-dev | Step 3 decisions written into the issue file | record the design | commit `46d52ae` | commit `46d52ae` |
| 12-06 07:51-08:05 | main-dev | Built test-first in 7 steps: key gate (24 tests), volume (22), `press_keys`, real Windows calls, key check at load, command files, docs. Then 17 deliberate breaks | TDD | 251 tests passed, ruff clean, 19 commands no problems; the break round missed one (see Failures) | transcript 2026-12-06T07:52-08:04; commit `a908e31` |
| 12-06 08:10 | owner | Asks to resolve the `focus_first` conflict and wants exact steps for the manual checks "like u are teaching something to a todller" | main-dev had left `focus_first` to S2-06 | main-dev writes a manual-check script (git-ignored) and explains the conflict | transcript 2026-12-06T08:10, 08:12 |
| 12-06 08:43 | owner | "a, remove focus_first"; pastes his manual-check output | decision | commit `232a902`: removed from schema, `Command`, spec §3.1; a test that a file with it is refused | transcript 2026-12-06T08:43; commit `232a902` |
| 12-06 08:44-08:49 | main-dev, owner | main-dev points out the keys run only shows Terminal and a "nothing pressed" run; owner: "i ran the manual check for chrome separately everything passed" | the Chrome round was missing from the pasted output | last done-when box ticked, commit `4d81290` | transcript 2026-12-06T08:44, 08:49; commit `4d81290` |
| 12-06 08:51-08:53 | owner, github-ops | Pushed (`e721055..4d81290`), PR #91 opened with the body file | step 4 | CI `agent` green | transcript 2026-12-06T08:52, 08:55 [github-ops] |
| 12-06 08:57 | pr-explainer | Explained PR #91; at 16:37 re-taught the key gate step by step | step 5 | owner: "understood the PR now lets review it" (17:17) | transcript 2026-12-06T08:58, 16:37, 17:17 [pr-explainer] |
| 12-06 17:17-17:23 | pr-reviewer | Review round 1 in a throwaway worktree: 252 passed; one deliberate break; key-gate probes | step 6 | verdict "With fixes": 2 Important, 3 Minor (see Reviews) | transcript 2026-12-06T17:23 [pr-reviewer] |
| 12-07 03:54-03:57 | owner, main-dev | "fix the review on PR 91"; review not found on GitHub, read from the pr-reviewer session; both fixes made test-first | step 7 | commit `26fd9fc`, 256 tests, ruff clean | transcript 2026-12-07T03:54-03:57; commit `26fd9fc` |
| 12-07 07:07-07:08 | owner, github-ops | Owner: "doo all the actions yourself"; push `4d81290..26fd9fc`, PR body replaced from the body file | step 7 | both `agent` runs green (30 s, 39 s) | transcript 2026-12-07T07:07, 07:08 [github-ops] |
| 12-07 07:08-07:10 | pr-reviewer | Round 2: three deliberate breaks, all caught | verify the fixes | verdict "Ready to merge: yes" | transcript 2026-12-07T07:10 [pr-reviewer] |
| 12-07 07:11-07:12 | owner, github-ops | First "merge PR 91" interrupted, repeated; `gh pr merge 91 --merge --delete-branch` run | step 8 | PR merged 07:12:26, issue closed, branch deleted | transcript 2026-12-07T07:11, 07:12, 07:12:47; `gh pr view 91` |
| 12-07 07:18-07:21 | github-ops, owner | Step 9 roadmap update: the command checker failed three times with no verdict; owner ran the commands himself | step 9 | commit `df60d37` "Roadmap: S2-05 done (PR #91)" | transcript 2026-12-07T07:18, 07:19, 07:21 [github-ops] |
| 12-07 07:29-07:42 | learning-doc-writer, main-dev | Section 13 of Doc 11 written, then checked against the merged code and committed | step 9 | commit `7b90a54` on `main` (not pushed when reported) | transcript 2026-12-07T07:29, 07:42 |

## Decisions

1. **What an out-of-range level does.** Options: refuse it, or treat it as 100. The assistant recommended refusing. The owner decided: "if its outside the range just dont change the volume at all, silently skip it". The assistant added a log line without the number, because the number was spoken ("rule 1"). Evidence: transcript 2026-12-01T06:37, 06:38; PR body.
2. **"Louder" while muted, and other changes while muted.** The owner first said unmute too (12-01). The assistant then asked about "quieter" and "volume 40"; the owner answered on 12-02: "quieter shouldnt unmute but "volume 40" should unmute". Evidence: transcript 2026-12-01T06:37, 2026-12-02T18:20.
3. **Block list and allow list.** The assistant recommended refusing the Windows key plus four combinations, and allowing a fixed set of keys. The owner proposed "a block list and an allow list, block list should contain any critical commands" and on 12-01 accepted "the pipeline you suggested". Reason given by the assistant: an allow list fails by refusing a harmless key, a block list fails by letting a dangerous one through. Evidence: transcript 2026-12-01T06:37, 06:38, 08:40.
4. **Keys go only into the app in front.** Options: (a) refuse, (b) bring the app forward first. The assistant recommended (a), with (b) only when the command says `focus_first: true`. The owner's rule A: act on the app in front, nothing if neither is open. Evidence: transcript 2026-11-30T18:59, 2026-12-01T08:40.
5. **Volume steps.** The owner: "above 80 ... by 5 units whereas at lower volumes by 10", and "louder at 95" goes to 100. After the assistant's table, the owner: "the volume steps are exactly correct". The command files keep `step: 10` / `-10`; the primitive halves the step above 80. Evidence: transcript 2026-12-01T08:40, 2026-12-02T18:20.
6. **`toggle_mute` replaced by `set_mute`.** The assistant pointed out that "unmute" with `toggle_mute` could mute, and recommended `set_mute` (it also changes spec §3.5, "your call"). The owner's reply on 12-02 did not name the rename, only "unmute can unmute and it sets the volume to 10"; the assistant went ahead with `set_mute`. Then the owner chose (b): "the volume stays, sets 10 only at 0". Evidence: transcript 2026-12-02T18:20, 2026-12-06T07:49.
7. **Chrome commands in this PR.** The assistant first recommended leaving them to S2-02. The owner: "yes add browser.yaml, dont make it in a separate PR". "Close tab" does not ask first because its undo reopens the tab (assistant's recommendation, taken because the owner did not change it). Evidence: transcript 2026-12-01T08:41, 2026-12-02T18:20, 2026-12-06T07:49.
8. **`terminal.yaml` says `Terminal`.** Windows' name for the app; `Windows Terminal` matched nothing in the app index. The owner answered "yes". Evidence: transcript 2026-12-02T18:20; PR body.
9. **Remove `focus_first`.** Options in the 12-06 08:12 message; the owner chose "a, remove focus_first". Reason: nothing used it and it contradicted "never switch apps". Evidence: transcript 2026-12-06T08:43; commit `232a902`.
10. **pycaw, Windows-only, imported inside `WindowsSystem`.** Set by the issue file's scope; the assistant added it as a Windows-only dependency after checking that CI runs on Windows. Brings comtypes 1.5.0 and psutil 7.2.2. Evidence: file; transcript 2026-12-06T07:54; PR body.
11. **Pull `launch()`'s COM set-up into a shared `_com()` helper** (CODING_STANDARDS rule 2): the volume needs the same per-thread set-up, and two copies would drift. Decided by the assistant, explained in the PR body. Evidence: PR body.
12. **Review fixes.** Block `ctrl+esc` (covers `ctrl+shift+esc`) and `alt+esc`; mute before the level changes. Recorded "by the owner's rule 'the block list holds the critical ones'". `alt+space` and `ctrl+alt+arrow` "stay allowed (owner, 2026-12-07)"; the transcripts I read do not show the message where the owner said so. Evidence: file, "Decisions (made 2026-12-07)"; transcript 2026-12-07T03:57.

## Failures and corrections

| What failed | Exact error / symptom | Cause found | Fix | Source |
|---|---|---|---|---|
| Window app-id probe | `AttributeError: module 'ctypes.wintypes' has no attribute 'UINT32'` | wrong type name in the throwaway script | script corrected and rerun (the exact change is not in the transcript) | transcript 2026-11-30T18:57 |
| pycaw on a worker thread | `CoInitialize has not been called` (main thread worked, 47 ms; worker with COM set up worked, 44 ms) | COM must be set up per thread, the same trap as S2-20 | every volume call switches COM on and off, via the shared `_com()` | transcript 2026-11-30T18:59; PR body |
| Out-of-range volume test | red for the wrong reason | the test only watched warnings, but "skipped" is an info line | test fixed, not the code | transcript 2026-12-06T07:52-07:53, 08:05 |
| `press_keys` refusal test | `match="win+r"` could not match | `+` is a regex "one or more" | `re.escape` | transcript 2026-12-06T07:53, 08:05 |
| New library test cases | 66 passed when 3 new cases should have failed | the Bash here-document turned `\\` into `\`, so the search text never matched and nothing was added | cases added with the Edit tool; then 3 failed for the right reason | transcript 2026-12-06T07:56-07:57 |
| Commit of the new files | exit code 128, `pathspec 'agent/listen_agent/actions/keys.py' did not match any file(s) known to git` | the new files were not staged yet | staged tracked changes and new files, then committed | transcript 2026-12-06T08:05 |
| `ruff check` | four errors (two were long lines in `windows.py`; the other two are not named in the transcript, and `test_library.py` was edited) | line length | lines shortened | transcript 2026-12-06T07:58-07:59 |
| Deliberate-break round | 16 of 17 breaks caught; `set_mute` returning the state *after* was missed | the test muted volume that was already muted, so before and after were equal | the test now unmutes; all 17 caught | transcript 2026-12-06T08:03, 08:05; PR body |
| Manual-check output | the pasted keys run had Terminal and a "nothing pressed" run, no Chrome round | the Chrome check was run separately | owner reran Chrome alone ("everything passed"); the box was ticked after | transcript 2026-12-06T08:44, 08:49 |
| Review round 1, one breakage | applied through a here-document, so it never took effect and a pass "means nothing" | wrong here-document | redone with a script file; then the worker test failed with `CoInitialize has not been called` | transcript 2026-12-06T17:21 [pr-reviewer] |
| pr-reviewer wait | `Blocked: sleep 60 followed by: cat ...` | foreground sleep not allowed | waited with a background run | transcript 2026-12-06T17:19 [pr-reviewer] |
| Review not on GitHub | "Nothing is posted on PR 91 on GitHub yet" | review was only in the pr-reviewer tab | main-dev read it from that agent's session file | transcript 2026-12-07T03:54-03:55 |
| Review findings 1 and 2 | see Reviews | | fixed in `26fd9fc` | |
| github-ops step 9 | the command checker "failed twice with no verdict", then a third time; nothing ran | the checker itself was down | owner typed the commands; roadmap committed | transcript 2026-12-07T07:18, 07:19, 07:21 |

## Reviews

**Round 1** (pr-reviewer, 2026-12-06 17:23, on `4d81290`; 252 passed locally, CI 251 passed + 1 skipped; not posted on GitHub). Verdict "With fixes".

| # | Finding | What happened |
|---|---|---|
| 1 Important | `ctrl+esc` (Start menu) and `alt+esc` (window sent to the back) pass `check_keys` | Fixed in `26fd9fc`. `{"ctrl","esc"}` replaces `{"ctrl","shift","esc"}` in the block list; `{"alt","esc"}` added; two test cases. Spec §3.5 and the issue updated. |
| 2 Important | The comment "the level first: no loud moment" is true only when unmuting; muting while raising the level plays loud for a moment, and S2-06's undo `set_volume(100, True)` would do that | Fixed in `26fd9fc`: mute first, level second; unmute sets the level first. New test records the order of speaker calls. |
| 3 Minor | Non-US layouts: `ctrl+alt+e` can type `€` (AltGr) | Written into the PR's limitations. |
| 4 Minor | `alt+space` and `ctrl+alt+arrow` are allowed | Left for the owner; issue file says they stay allowed. |
| 5 Minor | Chrome web apps (PWAs) count as "Chrome in front"; "close tab" closes their window | Written into the PR's limitations. |
| Declined | no sound device on a worker thread; edits to S2-02 and S2-06 issue files; no automated test for `in_front` and `press`; rounding under 1% | Not changed. |

**Round 2** (pr-reviewer, 2026-12-07 07:10, on `26fd9fc`; 256 passed, ruff clean, 19 commands no problems; CI green). Three deliberate breaks (old write order; `alt+esc` removed; `ctrl+esc` narrowed), each caught. Verdict: "Ready to merge: Yes". It did not play sound to hear the new mute order: that rests on the call-order test.

## Exhibits

- PR #91 `[S2-05] Volume and key primitives`, merged 2026-12-07 07:12:26 UTC, merge commit `ef562fe`. Commit `a908e31` alone changes 25 files (559 insertions, 28 deletions, `git show --stat`); github-ops also counted 25 changed files for the first push.
- Commits: `46d52ae` (step 3 decisions), `a908e31` (code, tests, YAML, docs), `232a902` (remove `focus_first`), `4d81290` (manual check done), `26fd9fc` (review fixes), `df60d37` (roadmap), `7b90a54` (Doc 11 section).
- CI: final commit runs 47769312511 and 47769321045, both `agent` pass (39 s, 30 s). CI skips one test (the real-speaker test; no sound device).
- Test counts: 251 (first build) -> 252 (`focus_first` test) -> 256 (review fixes). Key gate tests 24 at first, volume tests 22.
- Manual check, owner's laptop, 2026-12-06: Terminal in front -> `pressed ctrl+shift+t into Terminal`; neither in front -> `nothing pressed (neither Terminal nor Chrome was in front)`; Chrome passed (owner's statement; output not pasted); 11 volume steps on the real speakers all as expected, volume put back to 32; a copy of `commands/` with `keys: "win+r"` gave `terminal.yaml:25: command 'test_run_box': keys 'win+r': 'win' is not an allowed key`, exit code 1.
- Measurements: pycaw read about 50 ms; Command Prompt opens inside Terminal on the owner's laptop.

## Left open

- `{number}` -> `level` for `set_volume` is S2-02's to wire (note in S2-02's file).
- S2-06 uses `system.set_volume(level, muted)` for undo; `press_keys` takes `when_app`.
- Calculator and other apps inside `ApplicationFrameHost` can't be recognised as "in front", so `press_keys` refuses them.
- `SendInput` cannot press into an administrator app, and Windows does not report it; keys are lost without an error.
- With no sound device the volume primitives raise pycaw's error as it is; whether the error object outlives `CoUninitialize()` was not tested.
- Non-US layouts: `ctrl+alt+letter` can type one character. Chrome PWAs count as Chrome. `alt+space` and `ctrl+alt+arrow` stay allowed.
- The sound of the new mute order was not checked by ear; the manual check was not rerun after the review fixes.
- Reason not recorded: why PR #91's review was not posted to GitHub.
