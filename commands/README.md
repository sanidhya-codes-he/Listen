# commands/  - YOUR command and routine files (Doc 03, Doc 06)

YAML files the agent loads, in name order: browser.yaml, core.yaml, media.yaml, routines.yaml,
terminal.yaml. Each may have `targets`, `defaults`, `aliases` and `commands`; the rules are in
`../shared/recipe.schema.json`.

- **Check after editing**: `cd agent` then `uv run listen commands check` lists every problem as
  `file:line: ...` and exits 1 if there is one.
- **Try a sentence**: `uv run listen commands try "open vs code"` shows the command it picks, its
  slots and params, and runs nothing; add `--app Terminal` for the app in front (`when_app`).
- A pattern needs at least one plain word (`"{query}"` alone would catch every sentence). When a
  slot's name differs from the action's param, map it in `params`: `{level: "{number}"}`.
- A broken entry is skipped (the others still work); a file that can't be read at all keeps its
  last good version; a deleted file's commands are gone. A running agent rereads changed files
  within 2 seconds.

The laptop copy is the master. Web-app edits are written in here. Note: this repository is public.
