# keys: the one gate every key combination passes, in command files and before pressing (spec §3.5)
import string

from listen_agent.actions.registry import ActionError

# the allow list, with each key's Windows virtual-key code (pressed by WindowsSystem.press)
MODIFIERS = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10}  # no "win": it opens system tools
KEYS = {
    **{letter: ord(letter.upper()) for letter in string.ascii_lowercase},
    **{digit: ord(digit) for digit in string.digits},
    **{f"f{n}": 0x6F + n for n in range(1, 13)},
    "enter": 0x0D, "esc": 0x1B, "tab": 0x09, "space": 0x20, "backspace": 0x08, "delete": 0x2E,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
}
TYPING = set(string.ascii_lowercase + string.digits)  # these need ctrl or alt, or they type text
# the block list: critical combinations made only of allowed keys; extra modifiers don't unblock
# ctrl+esc opens Start (ctrl+shift+esc: Task Manager); alt+tab and alt+esc switch away from the app
BLOCKED = [{"ctrl", "alt", "delete"}, {"ctrl", "esc"}, {"alt", "tab"}, {"alt", "esc"},
           {"alt", "f4"}]


def check_keys(keys: str) -> tuple[frozenset[str], str]:
    """The modifiers and the one key of a combination like "ctrl+shift+t", or ActionError saying why
    not. Keys come from command files, never from speech, so naming them is allowed."""
    *modifiers, key = (part.strip() for part in keys.lower().split("+"))
    for part in modifiers:
        if part not in MODIFIERS:
            raise ActionError(f"keys {keys!r}: {part!r} is not an allowed key")
    if key not in KEYS:
        raise ActionError(f"keys {keys!r}: {key!r} is not an allowed key")
    if len(set(modifiers)) < len(modifiers):
        twice = next(part for part in modifiers if modifiers.count(part) > 1)
        raise ActionError(f"keys {keys!r}: {twice!r} appears twice")
    if key in TYPING and not {"ctrl", "alt"} & set(modifiers):
        raise ActionError(f"keys {keys!r}: a letter or digit without ctrl or alt would type text")
    if any(blocked <= {*modifiers, key} for blocked in BLOCKED):
        raise ActionError(f"keys {keys!r}: the combination is blocked (a system shortcut)")
    return frozenset(modifiers), key
