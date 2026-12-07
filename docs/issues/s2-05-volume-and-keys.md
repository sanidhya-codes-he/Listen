# [S2-05] Volume and key primitives

| | |
|---|---|
| Stage | S2 voice agent in the terminal |
| Depends on | S2-04 |
| Labels | stage-2, agent |
| Spec | §3.5 |
| Status | in progress |

## Goal
`set_volume`, `change_volume`, `set_mute` (was `toggle_mute`, decision 2026-12-06) and a
tightly restricted `press_keys`.

## Why
Volume is one of the most common voice commands. `press_keys` is powerful and therefore dangerous,
so its limits are part of the design, not an afterthought.

## Scope
(updated 2026-11-07 after S2-04 merged (PR #80): the registry, the `system` object and the privacy
rule now exist; updated 2026-11-12 after S2-01 merged (PR #85): the refused key combinations must
cover `undo.keys` and routine steps too)
- each primitive is one file in `actions/primitives/` with `@primitive("name", params={"level": int})`
  (a dict of parameter name -> type; `run()` refuses missing, extra and wrong-typed ones before the
  function is called); the file returns a value and takes `system` first, like `launch_app.py`
- volume primitives on the master volume; each returns the **previous** state (for exact undo)
- `press_keys`: only with `when_app`; refuses system combinations (`win+r`, `win+x`,
  `ctrl+alt+del`); cannot type free text; validation errors name the reason, as an `ActionError`
  (S2-04's rule: messages never quote spoken words; a refused combination comes from a command
  file, not speech, so naming it is fine)
- **one list of refused combinations, applied to every place keys appear** (handed over by S2-01,
  whose schema only makes `when_app` mandatory): a command's `params.keys`, its `undo.keys`
  (`terminal.yaml` has one) and `press_keys` steps in routines. S2-01 does not check these, and
  `listen commands check` still says "no problems" for `keys: "win+r"`. The list is also called
  from `CommandFiles` (`intent/library.py`) so a refused combination is a skipped entry with a
  `file:line` warning at load and in `check`, not only a failure at run time (decision 2026-11-12,
  recommended: it is one call, and the owner sees the mistake when saving the file); add a test
  with `keys: "win+r"` in `undo.keys` and in a routine step
- the real calls are new methods on `WindowsSystem` (`actions/windows.py`) and on `FakeSystem`
  (`tests/actions/conftest.py`, which records each call in `.calls`); the primitives never touch
  Windows themselves
- new dependency for volume: **pycaw** (latest 20260927, released 2026-09-26; needs `comtypes>=1.4.8`
  and `psutil>=5.9.0`, Python 3.10+), so `uv add pycaw` adds three packages. Import it inside
  `WindowsSystem`, not at the top of a primitive, so tests with `FakeSystem` never load it. S2-04
  used `ctypes` only to keep `uv.lock` clear of #79; that reason is gone (pywin32 is merged)
- `when_app` names an app through the app index like the other app primitives
  (`installed_app()` in `actions/apps.py`)

## Out of scope
Ducking other apps' sessions (S2-15).

## Done when
- [x] each refused key combination has a test
- [x] volume primitives return the previous level and mute state
- [x] a refused combination in `params.keys`, `undo.keys` or a routine step is a skipped entry with
      its `file:line` at load and in `listen commands check` (tested)
- [x] `press_keys` presses nothing when its app is not in front (tested); the volume works on a
      worker thread (tested on real Windows)
- [x] manual check documented in the PR (done 2026-12-06: Terminal, Chrome, neither; 11 volume steps; a bad key in a file)

## How to test
```
cd agent
uv run pytest tests/actions -k "volume or keys" -v
```

## Decisions (made 2026-12-01 to 2026-12-06, step 3 with the owner)
- **Measured first** (2026-12-01): pycaw 20260927 reads the volume in about 50 ms, but on a worker
  thread only after COM is switched on (`CoInitialize has not been called` otherwise, as in S2-20),
  so each volume method sets COM up itself, like `launch()`. Windows names the store app behind a
  window (`GetApplicationUserModelId`): Terminal's window gives `Microsoft.WindowsTerminal_8wekyb3d8bbwe!App`,
  the id in the app index. Command Prompt opens inside Terminal on the owner's laptop.
- **`set_volume`**: a level outside 0-100 changes nothing and says nothing (a log line without the
  number: it was spoken). A level inside the range also unmutes.
- **`change_volume`**: the file's `step` (10 / -10 in `core.yaml`) is halved when the volume is above
  80 (81 and up), both ways; the result stops at 0 and 100. "louder" unmutes, "quieter" does not.
  50 -> 60 / 40, 80 -> 90 / 70, 85 -> 90 / 80, 95 -> 100 / 90, 100 -> 100 / 95, 5 -> 15 / 0.
- **`set_mute`** replaces `toggle_mute` ("unmute" must never mute): "mute" mutes; "unmute" unmutes
  and keeps the level, or sets 10 if the level is 0.
- Every volume primitive returns the state before it, `(level, muted)`, for S2-06's exact undo.
- **Keys: an allow list, then a block list.** Allowed: any of `ctrl`, `alt`, `shift`, then exactly
  one key (a letter, a digit, `f1`-`f12`, `enter`, `esc`, `tab`, `space`, `backspace`, `delete`,
  the arrows, `home`, `end`, `pageup`, `pagedown`); no `win` key at all. A letter or digit needs
  `ctrl` or `alt` (a bare `c` or `shift+c` is typing). Blocked, even with more modifiers added:
  `ctrl+alt+delete`, `ctrl+shift+esc`, `alt+tab`, `alt+f4` (`ctrl+esc` and `alt+esc` added in the
  review, below).
- **`press_keys` presses only into the app in front**: if the `when_app` app is not in front, nothing
  is pressed and Listen says so; it never brings an app forward itself. Choosing between two
  commands with one sentence by the app in front (Chrome's "new tab", Terminal's "new tab") is
  S2-02's matcher. So **`focus_first` is removed** from the schema and `Command` (owner, 2026-12-06):
  it meant "bring the app forward first", nothing used it, and it contradicted this rule.
- `terminal.yaml` names the app `Terminal` (Windows' name; `Windows Terminal` matched nothing).
- Chrome commands in `browser.yaml`, in this PR: new tab (`ctrl+t`, undo `ctrl+w`), close tab
  (`ctrl+w`, undo `ctrl+shift+t`, low risk because undo reopens it), reopen tab, next tab.

## Decisions (made 2026-12-07, review of PR 91)
- **Two more blocked combinations**, by the owner's rule "the block list holds the critical ones":
  `ctrl+esc` opens Start (what the refused `win` key does; it covers `ctrl+shift+esc`), and `alt+esc`
  sends the front window to the back (the next keys land elsewhere, like `alt+tab`).
- **Muting goes silent before the level changes** (unmuting still sets the level first): S2-06's
  undo of "volume 20" said while muted at 100 is `set_volume(100, True)`, which would otherwise
  play at 100 for a moment.
- Left for the owner: `alt+space` (the window menu) and `ctrl+alt+arrow` (rotates the screen on
  some graphics drivers) are still allowed.

## Learning
Allowlists versus blocklists; why "can't type free text" matters for safety.
