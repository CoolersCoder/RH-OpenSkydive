"""Live input injection with Win32 SendInput. Only used with --live.

Every event we post carries OUR_TAG in dwExtraInfo so the low-level hooks in
`interrupt.py` can tell agent input from user input.

Coordinates arrive as physical virtual-desktop pixels (the process is per-
monitor DPI aware) and are posted as absolute positions normalized over the
virtual desktop, so multi-monitor setups with negative origins work.

Windows refuses (UIPI) to inject into windows of a higher integrity level,
such as an app run as administrator, unless this process is elevated too.
That is a useful boundary: run OpenSkydive unelevated and it cannot touch
admin windows or UAC prompts.
"""
from __future__ import annotations

import ctypes
import math
import time

from .. import win32
from .events import OSEvent
from .keys import EXTENDED_KEYS, KEY_CODES

OUR_TAG = 0x05C7D1FE  # "openskydive" marker in dwExtraInfo

_BUTTONS = {
    "left": (win32.MOUSEEVENTF_LEFTDOWN, win32.MOUSEEVENTF_LEFTUP),
    "right": (win32.MOUSEEVENTF_RIGHTDOWN, win32.MOUSEEVENTF_RIGHTUP),
    "middle": (win32.MOUSEEVENTF_MIDDLEDOWN, win32.MOUSEEVENTF_MIDDLEUP),
}


def normalize_abs(x: float, y: float, vx: int, vy: int, vw: int, vh: int) -> tuple[int, int]:
    """Virtual-desktop pixel -> SendInput absolute (0..65535) that lands on that pixel.

    Windows maps a normalized value n back to pixel floor(n * size / 65536),
    so the smallest n whose pixel is p is ceil(p * 65536 / size).
    """
    px = min(max(math.floor(x) - vx, 0), vw - 1)
    py = min(max(math.floor(y) - vy, 0), vh - 1)
    return min(65535, math.ceil(px * 65536 / vw)), min(65535, math.ceil(py * 65536 / vh))


class SendInputBackend:
    name = "sendinput"

    def __init__(self) -> None:
        win32.ensure_dpi_aware()
        self.user32 = win32.user32()
        self.buttons_down: set[str] = set()
        self.down_vks: dict[str, tuple[int, bool]] = {}
        self._screen = win32.virtual_screen()
        self._screen_at = time.monotonic()

    # ------------------------------------------------------------- helpers
    def _send(self, *inputs: win32.INPUT) -> None:
        arr = (win32.INPUT * len(inputs))(*inputs)
        sent = self.user32.SendInput(len(inputs), arr, ctypes.sizeof(win32.INPUT))
        if sent != len(inputs):
            err = ctypes.get_last_error()
            raise OSError(f"SendInput posted {sent}/{len(inputs)} events (error {err}; the target may be "
                          "elevated, or the secure desktop is showing)")

    def _virtual(self) -> tuple[int, int, int, int]:
        # Monitors can be plugged or rearranged mid-session; re-read every few seconds.
        if time.monotonic() - self._screen_at > 3.0:
            self._screen = win32.virtual_screen()
            self._screen_at = time.monotonic()
        return self._screen

    def _mouse(self, flags: int, x: float | None = None, y: float | None = None, data: int = 0) -> win32.INPUT:
        inp = win32.INPUT(type=win32.INPUT_MOUSE)
        inp.mi.dwFlags = flags
        inp.mi.mouseData = ctypes.c_uint32(data).value
        inp.mi.dwExtraInfo = OUR_TAG
        if x is not None and y is not None:
            nx, ny = normalize_abs(x, y, *self._virtual())
            inp.mi.dx, inp.mi.dy = nx, ny
            inp.mi.dwFlags |= (win32.MOUSEEVENTF_MOVE | win32.MOUSEEVENTF_ABSOLUTE
                               | win32.MOUSEEVENTF_VIRTUALDESK | win32.MOUSEEVENTF_MOVE_NOCOALESCE)
        return inp

    def _key(self, vk: int, down: bool, extended: bool) -> win32.INPUT:
        inp = win32.INPUT(type=win32.INPUT_KEYBOARD)
        inp.ki.wVk = vk
        inp.ki.wScan = self.user32.MapVirtualKeyW(vk, 0) & 0xFF
        inp.ki.dwFlags = (0 if down else win32.KEYEVENTF_KEYUP) | (win32.KEYEVENTF_EXTENDEDKEY if extended else 0)
        inp.ki.dwExtraInfo = OUR_TAG
        return inp

    def _unicode(self, unit: int, down: bool) -> win32.INPUT:
        inp = win32.INPUT(type=win32.INPUT_KEYBOARD)
        inp.ki.wVk = 0
        inp.ki.wScan = unit
        inp.ki.dwFlags = win32.KEYEVENTF_UNICODE | (0 if down else win32.KEYEVENTF_KEYUP)
        inp.ki.dwExtraInfo = OUR_TAG
        return inp

    def vk_for(self, key: str) -> tuple[int, bool]:
        """(virtual key, extended) for a canonical key name, honoring the active layout."""
        if len(key) == 1:
            scan = self.user32.VkKeyScanW(key)
            if scan == -1:
                raise ValueError(f"the active keyboard layout has no key for {key!r}")
            return scan & 0xFF, False
        return KEY_CODES[key], key in EXTENDED_KEYS

    def _type(self, text: str) -> None:
        for ch in text:
            if ch == "\n":
                self._send(self._key(0x0D, True, False), self._key(0x0D, False, False))
                continue
            if ch == "\t":
                self._send(self._key(0x09, True, False), self._key(0x09, False, False))
                continue
            units = ch.encode("utf-16-le")
            codes = [int.from_bytes(units[i:i + 2], "little") for i in range(0, len(units), 2)]
            self._send(*[self._unicode(c, True) for c in codes], *[self._unicode(c, False) for c in codes])

    # ---------------------------------------------------------------- post
    def post(self, e: OSEvent) -> None:
        if e.kind == "sleep":
            time.sleep(e.ms / 1000.0)
            return
        if e.kind in {"mouse_move", "mouse_drag"}:
            if e.x is None or e.y is None:
                return
            self._send(self._mouse(0, e.x, e.y))
            return
        if e.kind in {"mouse_down", "mouse_up"}:
            down_flag, up_flag = _BUTTONS[e.button]
            flag = down_flag if e.kind == "mouse_down" else up_flag
            if e.kind == "mouse_down":
                self.buttons_down.add(e.button)
            else:
                self.buttons_down.discard(e.button)
            self._send(self._mouse(flag, e.x, e.y))
            return
        if e.kind in {"key_down", "key_up"}:
            down = e.kind == "key_down"
            vk = self.down_vks.get(e.key) if not down else None
            if vk is None:
                vk = self.vk_for(e.key)
            self._send(self._key(vk[0], down, vk[1]))
            if down:
                self.down_vks[e.key] = vk
            else:
                self.down_vks.pop(e.key, None)
            return
        if e.kind == "unicode":
            self._type(e.text or "")
            time.sleep(0.004)
            return
        if e.kind == "scroll":
            # events.py uses CGEvent line signs: dy < 0 scrolls down, dx < 0 scrolls right.
            # Windows: WHEEL > 0 scrolls up, HWHEEL > 0 scrolls right.
            inputs = []
            if e.dy:
                inputs.append(self._mouse(win32.MOUSEEVENTF_WHEEL, data=e.dy * win32.WHEEL_DELTA))
            if e.dx:
                inputs.append(self._mouse(win32.MOUSEEVENTF_HWHEEL, data=-e.dx * win32.WHEEL_DELTA))
            if inputs:
                self._send(*inputs)
            return
        raise ValueError(f"unknown event kind {e.kind}")
