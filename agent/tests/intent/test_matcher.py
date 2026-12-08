# tests for the matcher: a sentence + the command library -> one command with its params, or not
import time

import pytest

from listen_agent.core.paths import COMMANDS_DIR
from listen_agent.intent.library import CommandFiles
from listen_agent.intent.matcher import Match, NotMatched, match, try_sentence


class FakeApps:
    """The app index's find(): installed names and aliases, plus one misheard name. YouTube's app
    is installed, so "open youtube" shows the website winning on file order, not by luck."""

    NAMES = {"google chrome", "visual studio code", "notepad", "terminal", "youtube"}
    ALIASES = {"chrome": "google chrome", "vs code": "visual studio code",
               "code": "visual studio code"}

    def find(self, spoken):
        # like AppIndex.find: any case, an alias gives its app, the app itself stands for App
        spoken = spoken.lower()
        if spoken == "notepadd":
            return "notepad", 0.9
        spoken = self.ALIASES.get(spoken, spoken)
        return (spoken, 1.0) if spoken in self.NAMES else None


LIBRARY = CommandFiles(COMMANDS_DIR).library  # the real files: each row guards a real sentence
GOOGLE = "https://www.google.com/search?q="
YOUTUBE = "https://www.youtube.com"
CHROME, TERMINAL = "Google Chrome", "Terminal"

# (sentence, app in front) -> (command id, params), or None for "not matched"
TABLE = {
    ("open chrome", None): ("open", {"app": "chrome"}),
    ("please open vs code", None): ("open", {"app": "vs code"}),
    ("Hey Jarvis, open Chrome.", None): ("open", {"app": "chrome"}),
    ("open chrome for me", None): ("open", {"app": "chrome"}),
    ("launch notepad", None): ("open", {"app": "notepad"}),
    ("start notepad", None): ("open", {"app": "notepad"}),
    ("open banana", None): None,  # no such app
    ("switch to chrome", None): ("focus", {"app": "chrome"}),
    ("focus notepad", None): ("focus", {"app": "notepad"}),
    ("close notepad", None): ("close", {"app": "notepad"}),
    # a target beats an app on file order: browser.yaml before core.yaml (owner, 2026-12-07)
    ("open youtube", None): ("open_site", {"url": YOUTUBE}),
    ("go to youtube", None): ("open_site", {"url": YOUTUBE}),
    ("open github", None): ("open_site", {"url": "https://github.com"}),
    # more literal words win
    ("start dsa", None): ("dsa", {}),
    ("let's do dsa", None): ("dsa", {}),
    # numbers: digits or words, reaching set_volume's level (owner, 2026-12-07)
    ("volume 40", None): ("volume_set", {"level": 40}),
    ("Volume 40%", None): ("volume_set", {"level": 40}),
    ("volume 150", None): ("volume_set", {"level": 150}),  # set_volume skips it
    ("volume zero", None): ("volume_set", {"level": 0}),
    ("volume twenty", None): ("volume_set", {"level": 20}),
    ("set volume to forty five", None): ("volume_set", {"level": 45}),
    ("set the volume to forty-five", None): ("volume_set", {"level": 45}),
    ("set the volume to one hundred", None): ("volume_set", {"level": 100}),
    ("volume loud", None): None,
    ("volume up", None): ("volume_up", {"step": 10}),
    ("louder", None): ("volume_up", {"step": 10}),
    ("turn it down", None): ("volume_down", {"step": -10}),
    ("mute", None): ("mute", {"muted": True}),
    ("unmute", None): ("unmute", {"muted": False}),
    # targets and defaults; values are URL-encoded
    ("search what is an atom", None): ("search", {"url": GOOGLE + "what%20is%20an%20atom"}),
    ("search cats on youtube", None):
        ("search", {"url": YOUTUBE + "/results?search_query=cats"}),
    ("search github for listen", None): ("search", {"url": "https://github.com/search?q=listen"}),
    ("google c++ tutorial", None): ("search", {"url": GOOGLE + "c%2B%2B%20tutorial"}),
    ("look up rust's borrow checker", None):
        ("search", {"url": GOOGLE + "rust%27s%20borrow%20checker"}),
    ("play lofi beats", None): ("play", {"url": YOUTUBE + "/results?search_query=lofi%20beats"}),
    ("play lofi on spotify", None): ("play", {"url": "https://open.spotify.com/search/lofi"}),
    ("play hey jude", None): ("play", {"url": YOUTUBE + "/results?search_query=hey%20jude"}),
    # a search keeps the end filler; everything else loses it (owner, 2026-12-08)
    ("search is coffee bad for me", None):
        ("search", {"url": GOOGLE + "is%20coffee%20bad%20for%20me"}),
    ("could you look up why cats purr please", None):
        ("search", {"url": GOOGLE + "why%20cats%20purr%20please"}),
    ("play lofi for me", None): ("play", {"url": YOUTUBE + "/results?search_query=lofi"}),
    ("louder please", None): ("volume_up", {"step": 10}),
    # the app in front picks between same sentences (spec §3.3 rule 4)
    ("new tab", CHROME): ("chrome_new_tab", {"keys": "ctrl+t"}),
    ("new tab", TERMINAL): ("terminal_new_tab", {"keys": "ctrl+shift+t"}),
    ("new tab", "chrome"): ("chrome_new_tab", {"keys": "ctrl+t"}),  # the front app by alias too
    ("new tab", None): None,  # neither in front: nothing runs (owner)
    ("new tab", "Notepad"): None,
    ("open a new tab", CHROME): ("chrome_new_tab", {"keys": "ctrl+t"}),
    ("next tab", TERMINAL): ("terminal_next_tab", {"keys": "ctrl+tab"}),
    ("close tab", CHROME): ("chrome_close_tab", {"keys": "ctrl+w"}),
    ("close tab", None): None,  # "tab" is not an app
    ("split pane", TERMINAL): ("terminal_split", {"keys": "alt+shift+d"}),
    ("hello there", None): None,
    ("please", None): None,
    ("", None): None,
}


@pytest.mark.parametrize("heard, expected", TABLE.items(), ids=[s for s, _ in TABLE])
def test_the_sentence_table(heard, expected):
    sentence, front = heard
    result = match(sentence, LIBRARY, FakeApps(), front)
    if expected is None:
        assert isinstance(result, NotMatched)
        assert result.reason == "no command matches"
    else:
        assert isinstance(result, Match)
        assert (result.command.id, result.params) == expected


def test_slots_hold_what_was_heard_and_the_default_target():
    result = match("search what is an atom", LIBRARY, FakeApps())
    assert result.slots == {"query": "what is an atom", "target": "google"}


def test_confidence_is_the_app_index_similarity():
    assert match("open notepadd", LIBRARY, FakeApps()).match_confidence == 0.9
    assert match("volume 40", LIBRARY, FakeApps()).match_confidence == 1.0


def test_a_target_without_a_url_for_the_verb_is_a_clear_error():
    result = match("search cats on spotify", LIBRARY, FakeApps())
    assert result == NotMatched("target 'spotify' has no 'search' URL")


def write_library(tmp_path, text):
    (tmp_path / "a.yaml").write_text(text, encoding="utf-8")
    return CommandFiles(tmp_path).library


def test_a_url_needing_a_query_the_pattern_lacks_is_a_clear_error(tmp_path):
    library = write_library(tmp_path, """\
targets:
  google: {search: "https://www.google.com/search?q={query}"}
commands:
  - {id: s, patterns: ["find {target}"], action: open_url, url_from: search}
""")
    assert match("find google", library, FakeApps()) == NotMatched(
        "the 'search' URL of 'google' needs {query}; the pattern has none")


def test_no_target_and_no_default_is_a_clear_error(tmp_path):
    library = write_library(tmp_path, """\
commands:
  - {id: s, patterns: ["find {query}"], action: open_url, url_from: search}
""")
    assert match("find cats", library, FakeApps()) == NotMatched(
        "no target named and no default for 'search'")


def test_a_when_app_command_beats_one_without_on_equal_words(tmp_path):
    library = write_library(tmp_path, """commands:
  - {id: plain, patterns: ["new tab"], action: set_mute}
  - {id: in_x, patterns: ["new tab"], action: press_keys, when_app: Notepad,
     params: {keys: ctrl+t}}
""")
    assert match("new tab", library, FakeApps(), "Notepad").command.id == "in_x"
    assert match("new tab", library, FakeApps(), None).command.id == "plain"


def test_when_app_names_its_app_like_press_keys_does_aliases_too(tmp_path):
    # press_keys finds when_app through the app index; the matcher must agree, or a file that
    # checks clean never runs (review of PR 92)
    library = write_library(tmp_path, """commands:
  - {id: t, patterns: ["new tab"], action: press_keys, when_app: chrome, params: {keys: ctrl+t}}
""")
    assert match("new tab", library, FakeApps(), "Google Chrome").command.id == "t"
    assert isinstance(match("new tab", library, FakeApps(), "Notepad"), NotMatched)


def test_pattern_text_is_literal_not_a_regex(tmp_path):
    # "c++" as a regex would match "cc", and "(" alone would not compile
    library = write_library(tmp_path, """\
commands:
  - {id: s, patterns: ["C++ (a {query}"], action: set_mute}
""")
    assert match("c++ (a x", library, FakeApps()).command.id == "s"
    assert isinstance(match("cc a x", library, FakeApps()), NotMatched)


def test_matching_takes_under_5_ms():
    sentences = list(TABLE) * 25
    start = time.perf_counter()
    for sentence, front in sentences:
        match(sentence, LIBRARY, FakeApps(), front)
    assert (time.perf_counter() - start) / len(sentences) < 0.005


def test_commands_try_prints_the_decision():
    lines = []
    assert try_sentence("search what is an atom", apps=FakeApps(), out=lines.append) == 0
    assert lines == ["search (browser.yaml:26), confidence 1.00",
                     "  slots: query='what is an atom', target='google'",
                     "  params: url='https://www.google.com/search?q=what%20is%20an%20atom'"]


def test_commands_try_says_when_nothing_matched():
    lines = []
    assert try_sentence("new tab", apps=FakeApps(), out=lines.append) == 1
    assert lines == ["not matched: no command matches"]
