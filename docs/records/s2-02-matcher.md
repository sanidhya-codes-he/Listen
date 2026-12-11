# Record: S2-02 Normaliser and matcher

| | |
|---|---|
| Issue | #17  ·  PRs | #92 (opened 2026-12-07 17:09 UTC, merged 2026-12-08 06:05 UTC, merge commit `b94ce3b`) |
| Opened / closed | issue opened 2026-10-29 11:24 UTC, closed 2026-12-08 06:05 UTC (by PR #92, "Closes #17") |
| Parties | the owner; the building assistant (main-dev); agents: github-ops, pr-explainer, pr-reviewer, learning-doc-writer |

All times are UTC, as the transcripts give them (the git log shows IST, UTC+5:30). Sources: *transcript* = the session files, with the window name in brackets; *file* = `docs/issues/s2-02-matcher.md`; *PR #92 body* = the final description. The review was never posted on GitHub, so its text comes from the pr-reviewer session.

## Summary
- Listen can now turn a heard sentence into one command: `normalise.py` cleans it (lowercase, punctuation, wake word, polite filler), `matcher.py` is a pure function that picks the most specific matching command and fills its slots, or returns a clear "not matched".
- `listen commands try "<sentence>" [--app "<app>"]` prints the decision and runs nothing. The command-file check now also refuses three pattern mistakes (no literal word, a slot twice, a `params` slot the pattern lacks).
- Key decisions: `{number}` reaches `level` through the command file's `params`; fillers only at the ends; a pattern with no literal word is refused; "open youtube" opens the website.
- One review round: two Important findings (`when_app` alias never matched; end filler cut out of searches) and one Minor (curly apostrophe), all fixed. 345 tests, ruff clean, CI green.

## Timeline

| When (UTC) | Who | What happened | Why | Outcome | Source |
|---|---|---|---|---|---|
| 2026-11-12 07:26-07:37 | issue-refresher | S2-02's file refreshed after S2-01 (real library types, three promises handed over by S2-01's review, `commands try`) | step 10 | issue #17 body updated at 07:43 | transcript 2026-11-12T07:27 [issue-refresher], 07:43 [github-ops] |
| 12-07 07:44 | main-dev, owner | Roadmap lists S2-02 as ready; owner: "lets start with s2-02" | step 1 | main-dev reads the issue file, spec §3.2-3.3 and the five command files | transcript 2026-12-07T07:44, 07:45 |
| 12-07 07:46 | main-dev | Explains S2-02 and asks six design questions: how `{number}` reaches `level`, wake word, filler words, number words, a slot-only pattern, "open youtube" (website or app) | step 3 | owner answers at 08:13 | transcript 2026-12-07T07:46 |
| 12-07 07:46-07:47 | owner, github-ops | github-ops asked to commit the S2-05 record to `main` (done as `c17dffd`) and to start S2-02; the branch `17-matcher` was cut from `main` after that commit | the S2-05 record is a `main` doc, not S2-02 work | `main` pushed to `c17dffd`; branch linked to #17 | transcript 2026-12-07T07:46, 07:47 [github-ops]; transcript 17:08 [github-ops] |
| 12-07 08:13 | owner | Answers: "1. how does a having a different name affect out decision", accepts 2, 4 and 6, asks for the filler list, "5. didnt understand this as well" | design is the owner's | main-dev re-explains 1, 3 and 5 | transcript 2026-12-07T08:13, 08:14 |
| 12-07 16:50 | owner | "1. a 3. list seems right only 5. yes refuse it, when a new pattern must be added, i will manually check it" | closes step 3 | decisions written into the issue file, commit `90816ba` | transcript 2026-12-07T16:50, 16:51; commit `90816ba` |
| 12-07 16:53-16:59 | main-dev | Built test-first: 18 normaliser cases, the matcher table, three broken-entry rows; each seen to fail first. Then `normalise.py`, library checks, `matcher.py`, `commands try`, spec and README | TDD | 335 passed, then 337 after the tens row; lint fixed (see Failures) | transcript 2026-12-07T16:53-16:59 |
| 12-07 16:57-16:58 | main-dev | Timed matching on the real app index (174 apps): an unknown name took 9.5 ms, over the 5 ms budget; the cause was `AppIndex.find`'s fuzzy comparison; added difflib's cheap upper bounds | done-when: under 5 ms | worst case 1.6 ms, same scores | transcript 2026-12-07T16:57, 16:58; file "Measured while building" |
| 12-07 16:58-16:59 | main-dev | 10 deliberate breaks of the matcher | prove the tests can fail | 9 caught; the miss (no round tens word like "twenty") got the row "volume twenty"; then caught | transcript 2026-12-07T16:58, 16:59 |
| 12-07 17:00 | main-dev | Committed the code (`c9628ed`) and wrote the PR body file | step 3 end | all four done-when boxes ticked | commit `c9628ed`; transcript 2026-12-07T17:00 |
| 12-07 17:08-17:09 | owner, github-ops | Push `c17dffd..c9628ed`; PR #92 opened | step 4 | CI `agent` green on both runs (22 s, 30 s) | transcript 2026-12-07T17:08, 17:36 [github-ops]; PR #92 `createdAt` |
| 12-07 17:37 | pr-explainer | Explained PR #92; asked a check question (with Chrome in front, which "new tab" is chosen and what decides it) | step 5 | owner's answer not seen in the transcripts | transcript 2026-12-07T17:37, 19:02 [pr-explainer] |
| 12-07 19:02-19:13 | pr-reviewer | Review round 1 on `c9628ed` in a throwaway worktree: 337 passed, four own breakages | step 6 | verdict "With fixes": 2 Important, 1 Minor (see Reviews) | transcript 2026-12-07T19:13 [pr-reviewer] |
| 12-08 05:30-05:33 | owner, main-dev | "fix the review on PR 92"; review read from the pr-reviewer session; fixes 1 and 3 made test-first; finding 2 needs the owner | step 7 | main-dev stops for a decision on the end filler | transcript 2026-12-08T05:30-05:33 |
| 12-08 05:43 | owner | "only for search keep the end fillers and for other remove the end fillers" | decision on finding 2 | rule applied to any command with `url_from: search`; breaking it either way fails 2 and 3 tests | transcript 2026-12-08T05:43, 05:44 |
| 12-08 05:45 | main-dev | Review fixes committed | step 7 | commit `c0cf276`; 345 passed, ruff clean | commit `c0cf276`; transcript 2026-12-08T05:45 |
| 12-08 05:58-06:00 | owner, github-ops | "run all the commands yourself": push `c9628ed..c0cf276`, PR body replaced | step 7 | CI green on the new commit (28 s, 32 s) | transcript 2026-12-08T05:58, 06:00 [github-ops] |
| 12-08 05:59-06:02 | pr-reviewer | Owner: "keep an eye on PR, if u see any update, review it instanty"; the fix commit was already there; round 2 with three breakages, real-index probes | step 7 | verdict "Ready to merge: Yes" | transcript 2026-12-08T05:59, 06:02 [pr-reviewer] |
| 12-08 06:04-06:05 | owner, github-ops | "pr-reviewer says it's ready, merge PR 92"; `gh pr merge 92 --merge --delete-branch` | step 8 | merged 06:05:03, issue #17 closed, branch deleted | transcript 2026-12-08T06:04, 06:05 [github-ops]; `gh pr list` |
| 12-08 06:06 | github-ops | Step 9: flowchart redrawn (60 boxes, 79 arrows); S2-07 joins the ready list | step 9 | commit `ca39880` "Roadmap: S2-02 done (PR #92)", pushed | transcript 2026-12-08T06:06 [github-ops] |
| 12-08 06:06-06:12 | learning-doc-writer, main-dev | Section 14 of Doc 11 written, then checked against the code and conversation and committed | step 9 | commit `c306cb3` (on `main`, one commit ahead of GitHub when reported) | transcript 2026-12-08T06:09, 06:12 |

## Decisions

1. **How `{number}` reaches `set_volume`'s `level`.** Options: (a) the command file says it, `params: {level: "{number}"}`; (b) rename `set_volume`'s parameter to `number`; (c) a hidden rename table in the matcher. The assistant recommended (a) as the connection should be visible in the file where the owner looks. The owner chose "a". Evidence: transcript 2026-12-07T07:46, 08:14, 16:50.
2. **Wake word.** "hey jarvis" or "jarvis" removed only at the start of the sentence. Owner: "Accept". Evidence: transcript 2026-12-07T08:13.
3. **Filler words.** Start: `please`, `can you`, `could you`, `would you`, `hey`. End: `please`, `for me`. Whole words only, repeated until none is left, never in the middle ("play hey jude"). The spec had four of these; the assistant added "would you" and "hey". The owner asked to see the list ("is there a list - if there is show me") and answered "list seems right only". Evidence: transcript 2026-12-07T08:13, 08:14, 16:50.
4. **Number words.** Digits, or words from zero to one hundred. Owner: "Accept". Evidence: transcript 2026-12-07T08:13.
5. **A pattern with no literal word is refused at load**, with the warning "a pattern needs at least one word". Reason given: `"{query}"` alone would match every sentence and send it to a search ("my password is ..."). Owner: "yes refuse it, when a new pattern must be added, i will manually check it". Evidence: transcript 2026-12-07T08:14, 16:50; file.
6. **"open youtube" opens the website.** Both `open {target}` and `open {app}` fit; ties go to file order and `browser.yaml` comes before `core.yaml`. The spec's "a target name opens its `home` URL" line for `{app}` is deleted. Owner: "delete from spec and Accept what you saying". Evidence: transcript 2026-12-07T07:46, 08:13.
7. **The app in front is a parameter of the matcher** (`--app` in `commands try`); a `when_app` command whose app is not in front is not a candidate. The assistant called this "already decided, not a question" (from S2-05 and the spec). Evidence: transcript 2026-12-07T07:46; file.
8. **Speed-up of `AppIndex.find`** with `real_quick_ratio` and `quick_ratio`, after the 9.5 ms measurement. Decided by the assistant, no owner question recorded; the scores are the same. Evidence: transcript 2026-12-07T16:57, 16:58; file.
9. **A search keeps the end filler** (review finding 2). Options from the reviewer: drop end fillers everywhere, or match first without removing them and remove them only if nothing matched. The owner chose a third rule: "only for search keep the end fillers and for other remove the end fillers". A search means a command with `url_from: search`. Known cost, written in the issue: "search cats on youtube for me" searches Google for "cats on youtube for me". Evidence: transcript 2026-12-08T05:43, 05:44; file "Decisions (made 2026-12-08)".
10. **`when_app` goes through the app index** (finding 1), like `press_keys`. Fixed by the assistant; the transcripts show no owner question. Evidence: transcript 2026-12-08T05:33; commit `c0cf276`.

## Failures and corrections

| What failed | Exact error / symptom | Cause found | Fix | Source |
|---|---|---|---|---|
| Tests before code | modules did not exist | TDD's red step | normaliser, then matcher written | transcript 2026-12-07T16:54 |
| First matcher run | most tests failed; the speed test had a bug unpacking the table | `core.yaml` did not map `{number}` to `level` yet; the test's own bug | YAML mapping added, timing test fixed; 146 passed | transcript 2026-12-07T16:56 |
| `ruff check` | `E501 Line too long (103 > 100)` in `__main__.py:23`, another 101 > 100 in `library.py:235` (335 tests passed) | long lines | wrapped | transcript 2026-12-07T16:57 |
| Speed with the real app index | unknown name took 9.5 ms, budget 5 ms | `AppIndex.find`'s fuzzy comparison | cheap upper bounds skip names that cannot reach 0.8; worst case 1.6 ms | transcript 2026-12-07T16:57-16:58 |
| Deliberate-break round | 9 of 10 caught; one missed | no row used a round tens word | row "volume twenty" added; all 10 caught | transcript 2026-12-07T16:59; PR body |
| pr-explainer script | `ModuleNotFoundError: No module named 'normalise'` | script run from the wrong folder | not recorded in the one-line transcript | transcript 2026-12-07T17:37 [pr-explainer] |
| Reading the review | `UnicodeEncodeError: 'charmap' codec can't encode character '→'` | Windows code page printing an arrow | printed again by another command | transcript 2026-12-08T05:31 |
| Curly-apostrophe fix | the here-document turned `"’"` into the raw character; a later Edit said `No changes to make: old_string and new_string are exactly the same` | Bash here-document handling (the S2-05 trap again) | the escape written back visibly | transcript 2026-12-08T05:32, 05:33 |
| pr-reviewer's first watch | `Exit code 8`, the CI checks were still "pending" | the command returned non-zero while CI ran; the head was already `c0cf276` | reviewed the new head straight away | transcript 2026-12-08T05:59 [pr-reviewer] |
| pr-reviewer breakage 3 | applied twice with no effect, so the passes "meant nothing" | the search string was quoted wrongly | built from `chr(92)`; third try applied and was caught | transcript 2026-12-08T06:01, 06:02 [pr-reviewer] |
| Learning-doc draft | errors found by main-dev before commit: a false example ("volume 45 now" does fit the pattern), a missing `slots: none` line, "49" sentences instead of 54, review date 7 Dec instead of 8 Dec, four tidied owner quotes, `--app` printed as "-app" | draft not checked against the code | all corrected in `c306cb3` | transcript 2026-12-08T06:12 |

## Reviews

**Round 1** (pr-reviewer, 2026-12-07 19:13, on `c9628ed`; 337 passed, ruff clean, `listen commands check` 19 commands no problems, CI green; not posted on GitHub). Verdict "With fixes". Four breakages of its own were all caught (`when_app` filter removed, app-index filter too strict, the pattern check removed, filler removal one round only).

| # | Finding | What happened |
|---|---|---|
| 1 Important | `matcher.py:46`: a `when_app` written as an alias (`chrome`) was compared as exact text, so `commands check` said "no problems" and the command never ran | Fixed in `c0cf276`: `when_app` and the app in front both go through the app index. `--app chrome` works too. Two tests failing with the old comparison. |
| 2 Important | `normalise.py:7`: "for me" and "please" at the end were cut out of search queries ("search is coffee bad for me" searched "is coffee bad") | Owner's call: a search keeps the end filler, every other command loses it (decision 9). 4 table rows and a normaliser test. |
| 3 Minor | `normalise.py:8`: a curly apostrophe became a space ("let’s do dsa" matched nothing) | Fixed: read as a plain one. One normaliser row. |
| Declined | "volume forty percent" does not match ("40%" does); real-index timing not repeated; "not matched" logging is S2-16's; "open google.com" not matched | Not changed. |

**Round 2** (pr-reviewer, 2026-12-08 06:02, on `c0cf276`; 345 passed (337 + 8), ruff clean, CI green). Three breakages (old `when_app` compare, search loses its end filler, no curly-apostrophe replacement), all caught. Real index on the owner's laptop: "new tab" picks `chrome_new_tab` with `--app` "Google Chrome" or "chrome", `terminal_new_tab` with Terminal in front, nothing with Notepad or nothing in front; 0.99 ms and 1.02 ms per sentence. Verdict "Ready to merge: Yes". New note, declined: the app in front is now looked up fuzzily; what the live agent passes is S2-16's to decide.

## Exhibits

- PR #92 `[S2-02] Normaliser and matcher`, merged 2026-12-08 06:05:03 UTC, merge commit `b94ce3b`.
- Commits: `90816ba` (step 3 decisions), `c9628ed` (normaliser, matcher, `commands try`), `c0cf276` (review fixes), `ca39880` (roadmap), `c306cb3` (Doc 11 section). Also `c17dffd` (the S2-05 record, which the branch was cut after).
- CI: final commit runs 47998542013 and 47998549525, both `agent` pass (28 s, 32 s).
- Tests: 335 -> 337 (tens row and others) -> 345 after the review. The sentence table has 49 rows at the PR's opening and 54 after the review fixes (the learning-doc check, `c306cb3`). Normaliser: 18 cases at first.
- Speed: 0.5 ms a sentence with the fake index; real index: 9.5 ms before the speed-up, 1.6 ms worst case after, 0.99 ms measured by pr-reviewer.
- Run on the owner's laptop while building (the owner had not run it himself): `listen commands try "search what is an atom"` -> `search (browser.yaml:26)`, confidence 1.00, url with `q=what%20is%20an%20atom`; `"please open vs code"` -> `open (core.yaml:12)`, `app='vs code'`; `"Hey Jarvis, volume forty-five"` -> `volume_set (core.yaml:24)`, `level=45`; `"new tab"` -> not matched, exit 1; with `--app Terminal` -> `terminal_new_tab (terminal.yaml:6)`.

## Left open

- `commands try` builds the real app index each time, so it takes a few seconds.
- Nothing runs the matched command yet (S2-06); thresholds on `match_confidence` are S2-07's.
- "search cats on youtube for me" searches Google for "cats on youtube for me" (accepted cost of decision 9).
- What the live agent passes as the app in front (looked up fuzzily at 0.8 similarity or more) is S2-16's to decide.
- "volume forty percent" and spoken domain names ("open google.com") do not match; the first belongs to the speech issue.
- Not seen in the transcripts: the owner's answer to pr-explainer's check question; the owner running `commands try` himself (the PR body says he had not).
- Learning-doc commit `c306cb3` was not yet pushed when main-dev reported; main-dev asked for `push main (commit c306cb3, Doc 11 S2-02 section)` from github-ops.
