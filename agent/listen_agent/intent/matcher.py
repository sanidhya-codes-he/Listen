# matcher: a sentence + the command library -> the most specific command and its params (spec §3.3)
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

from listen_agent.core.paths import COMMANDS_DIR
from listen_agent.intent.library import SLOT, Command, CommandFiles, CommandLibrary
from listen_agent.intent.normalise import clean, normalise

# owner, 2026-12-07: digits, or the words from zero to one hundred
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen").split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
NUMBER_WORDS = {word: n for n, word in enumerate(ONES)} | {"hundred": 100, "a hundred": 100,
                                                          "one hundred": 100}
for _i, _ten in enumerate(TENS):
    NUMBER_WORDS[_ten] = 20 + 10 * _i
    NUMBER_WORDS |= {f"{_ten} {one}": 20 + 10 * _i + n for n, one in enumerate(ONES[1:10], 1)}


@dataclass(frozen=True)
class Match:
    command: Command
    slots: dict[str, Any]  # what each slot heard; a missing target is filled from defaults
    params: dict[str, Any]  # what the action gets
    match_confidence: float  # the app index's similarity for {app}, else 1.0


@dataclass(frozen=True)
class NotMatched:
    reason: str  # names only what comes from the files (targets, verbs), never the sentence


def match(sentence: str, library: CommandLibrary, apps: Any,
          front_app: str | None = None) -> Match | NotMatched:
    """The most specific command for the sentence: most literal words, then a when_app command
    (only when its app is in front), then file order. apps is the app index (anything with
    find(name) -> (app, similarity) or None)."""
    words = normalise(sentence)
    # owner, 2026-12-08: a search keeps its end filler, so "for me" stays in the question
    search_words = normalise(sentence, keep_end=True)
    targets = {clean(name): name for name in library.targets}
    target_group = "|".join(map(re.escape, sorted(targets, key=len, reverse=True))) or "(?!)"
    # when_app and the app in front both go through the app index, aliases too, as press_keys's
    # when_app does; each name once, and none at all when no app is in front
    front = apps.find(front_app) if front_app else None
    applies = {name: bool(front) and (apps.find(name) or (None,))[0] == front[0]
               for name in {command.when_app for command in library.commands if command.when_app}}
    found = []
    for order, command in enumerate(library.commands):
        if command.when_app and not applies[command.when_app]:
            continue  # its app isn't in front: not a candidate
        for pattern in command.patterns:
            regex, literal_words = _compile(pattern, target_group)
            text = search_words if command.url_from == "search" else words
            if hit := re.fullmatch(regex, text):
                found.append(((-literal_words, command.when_app is None, order), command,
                              hit.groupdict()))
    for _, command, slots in sorted(found, key=lambda candidate: candidate[0]):
        # a slot that fails rejects this candidate only (spec §3.3 rule 3); the app index last,
        # as it is the slow check
        if "number" in slots:
            slots["number"] = _number(slots["number"])
            if slots["number"] is None:
                continue
        confidence = 1.0
        if "app" in slots:
            if not (app := apps.find(slots["app"])):
                continue
            confidence = app[1]
        if "target" in slots:
            slots["target"] = targets[slots["target"]]
        return _with_params(command, slots, library, confidence)
    return NotMatched("no command matches")


def _compile(pattern: str, target_group: str) -> tuple[str, int]:
    # an anchored regex (fullmatch) and its literal word count; literal text is escaped, so any
    # pattern compiles ("c++" is three characters, not a regex)
    words, literal_words = [], 0
    for i, piece in enumerate(SLOT.split(pattern)):  # literal, slot name, literal, ...
        if i % 2:
            words.append(f"(?P<{piece}>{target_group if piece == 'target' else '.+?'})")
        else:
            literal = clean(piece).split()
            words += map(re.escape, literal)
            literal_words += len(literal)
    return " ".join(words), literal_words


def _number(words: str) -> int | None:
    return int(words) if re.fullmatch("[0-9]+", words) else NUMBER_WORDS.get(words)


def _with_params(command: Command, slots: dict[str, Any], library: CommandLibrary,
                 confidence: float) -> Match | NotMatched:
    # a "{slot}" value in the file's params is that slot (owner, 2026-12-07: "volume {number}"
    # reaches set_volume's level); any other slot reaches the param of its own name
    params, used = {}, set()
    for key, value in command.params.items():
        slot = SLOT.fullmatch(value) if isinstance(value, str) else None
        params[key] = slots[slot[1]] if slot else value
        used |= {slot[1]} if slot else set()
    if command.url_from:
        verb = command.url_from
        target = slots.get("target") or library.defaults.get(verb)
        if target is None:
            return NotMatched(f"no target named and no default for {verb!r}")
        slots["target"] = target
        url = library.targets[target].get(verb)
        if url is None:
            return NotMatched(f"target {target!r} has no {verb!r} URL")
        if "{query}" in url:
            if "query" not in slots:
                return NotMatched(f"the {verb!r} URL of {target!r} needs {{query}}; "
                                  "the pattern has none")
            url = url.replace("{query}", quote(slots["query"], safe=""))
        params["url"] = url
        used |= {"query", "target"}
    params |= {name: value for name, value in slots.items() if name not in used | set(params)}
    return Match(command, slots, params, confidence)


def try_sentence(sentence: str, front_app: str | None = None, apps: Any = None,
                 folder: Path = COMMANDS_DIR, out=print) -> int:
    """`listen commands try`: what a sentence would run, without running it; 1 if nothing."""
    library = CommandFiles(folder).library
    if apps is None:  # the real index reads the Start Menu and store apps: a few seconds
        from listen_agent.intent.app_index import AppIndex, start_menu_folders

        apps = AppIndex(start_menu_folders(), aliases=library.aliases)
    result = match(sentence, library, apps, front_app)
    if isinstance(result, NotMatched):
        out(f"not matched: {result.reason}")
        return 1
    command = result.command
    out(f"{command.id} ({command.file}:{command.line}), confidence {result.match_confidence:.2f}")
    for label, values in (("slots", result.slots), ("params", result.params)):
        out(f"  {label}: " + (", ".join(f"{k}={v!r}" for k, v in values.items()) or "none"))
    return 0
