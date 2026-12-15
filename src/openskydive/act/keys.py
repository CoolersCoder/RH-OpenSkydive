"""Key names -> Windows virtual-key codes (US layout) and modifier flags.

Pure data, no ctypes import, so the parser and tests can use it anywhere.

Canonical modifier names are ctrl, shift, alt and win. Models trained on
macOS often write cmd+c or option+tab; cmd/command map to ctrl and
option/opt to alt, because that is what those shortcuts mean on Windows.

Single characters are resolved against the active keyboard layout when they
are posted (VkKeyScanW), so `press a` works on AZERTY too. The table below is
only the US fallback and what the logs show.
"""
from __future__ import annotations

KEY_CODES: dict[str, int] = {
    # letters
    **{chr(c): c - 0x20 for c in range(ord("a"), ord("z") + 1)},  # VK_A..VK_Z = 0x41..0x5A
    # digits
    **{str(d): 0x30 + d for d in range(10)},
    # punctuation (US OEM keys)
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
    # named keys
    "return": 0x0D, "tab": 0x09, "space": 0x20, "backspace": 0x08, "escape": 0x1B,
    "delete": 0x2E, "insert": 0x2D, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "capslock": 0x14, "printscreen": 0x2C, "apps": 0x5D, "pause": 0x13,
    **{f"f{n}": 0x6F + n for n in range(1, 13)},  # VK_F1 = 0x70
    "volumemute": 0xAD, "volumedown": 0xAE, "volumeup": 0xAF,
    "playpause": 0xB3, "nexttrack": 0xB0, "prevtrack": 0xB1,
    # modifiers (left-hand variants; right-hand ones below)
    "ctrl": 0xA2, "shift": 0xA0, "alt": 0xA4, "win": 0x5B,
    "rightctrl": 0xA3, "rightshift": 0xA1, "rightalt": 0xA5, "rightwin": 0x5C,
}

# Keys that need KEYEVENTF_EXTENDEDKEY so they are not read as their numpad twins.
EXTENDED_KEYS = frozenset({
    "delete", "insert", "home", "end", "pageup", "pagedown", "left", "up", "right", "down",
    "printscreen", "apps", "win", "rightwin", "rightctrl", "rightalt",
    "volumemute", "volumedown", "volumeup", "playpause", "nexttrack", "prevtrack",
})

ALIASES: dict[str, str] = {
    # macOS habits -> what the shortcut means on Windows
    "cmd": "ctrl", "command": "ctrl", "⌘": "ctrl", "rightcmd": "rightctrl",
    "option": "alt", "opt": "alt", "⌥": "alt", "rightoption": "rightalt", "altgr": "rightalt",
    "control": "ctrl", "ctl": "ctrl", "⌃": "ctrl", "rightcontrol": "rightctrl",
    "⇧": "shift",
    "meta": "win", "super": "win", "windows": "win", "start": "win", "lwin": "win", "rwin": "rightwin",
    "enter": "return", "ret": "return", "↩": "return",
    "esc": "escape",
    "del": "delete", "forwarddelete": "delete",
    "bksp": "backspace", "back": "backspace",
    "ins": "insert",
    "pgup": "pageup", "pgdn": "pagedown", "page_up": "pageup", "page_down": "pagedown",
    "arrowleft": "left", "arrowright": "right", "arrowup": "up", "arrowdown": "down",
    "spacebar": "space", "minus": "-", "equal": "=", "equals": "=", "comma": ",",
    "period": ".", "slash": "/", "backslash": "\\", "semicolon": ";", "quote": "'",
    "backtick": "`", "grave": "`", "plus": "=",
    "prtsc": "printscreen", "prtscn": "printscreen", "menu": "apps", "contextmenu": "apps",
    "mute": "volumemute",
}

MODIFIER_FLAGS: dict[str, int] = {
    "shift": 0x1,
    "ctrl": 0x2,
    "alt": 0x4,
    "win": 0x8,
    "rightshift": 0x1,
    "rightctrl": 0x2,
    "rightalt": 0x4,
    "rightwin": 0x8,
}

MODIFIERS = frozenset(MODIFIER_FLAGS)


def normalize_key(name: str) -> str | None:
    """Return the canonical key name, or None if unknown."""
    k = name.strip().lower()
    if not k:
        return None
    if len(k) == 1 and k in KEY_CODES:
        return k
    k = ALIASES.get(k, k)
    return k if k in KEY_CODES else None


def parse_combo(combo: str) -> list[str] | None:
    """"ctrl+shift+t" -> ["ctrl", "shift", "t"]; None if any key is unknown."""
    text = combo.strip()
    if text == "+":
        return None
    parts = [p for p in text.replace(" ", "").split("+")]
    # "ctrl++" means ctrl and "=" (plus is shift+=); treat empty trailing part as "="
    if parts and parts[-1] == "" and text.endswith("++"):
        parts = parts[:-2] + ["="]
    keys: list[str] = []
    for p in parts:
        if not p:
            return None
        n = normalize_key(p)
        if n is None:
            return None
        keys.append(n)
    return keys or None


def flags_for(keys: list[str] | set[str]) -> int:
    f = 0
    for k in keys:
        f |= MODIFIER_FLAGS.get(k, 0)
    return f
