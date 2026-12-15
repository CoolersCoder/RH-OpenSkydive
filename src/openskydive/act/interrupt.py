"""Low-level keyboard and mouse hooks: real user input interrupts the agent,
Esc twice kills it.

The hooks only listen: every event is passed on with CallNextHookEx, never
blocked or changed. Events we injected carry OUR_TAG in dwExtraInfo and are
ignored. Input injected by other software (remote desktop, a macro tool)
counts as the user, which is the safe side.

The hook callbacks run on a dedicated thread with its own message loop and
must return quickly, or Windows drops the hook (LowLevelHooksTimeout), so the
handler only records a timestamp and sets flags. Mouse moves are counted at
most every 50 ms to keep the hook cheap.
"""
from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes
from typing import Callable

from ..safety.killswitch import KillSwitch
from .sendinput import OUR_TAG

ESC_KEYCODE = 0x1B
MOVE_EVERY_S = 0.05


class UserInputMonitor:
    def __init__(
        self,
        killswitch: KillSwitch,
        on_user_input: Callable[[str], None] | None = None,
        on_kill: Callable[[], None] | None = None,
        watch_mouse_moves: bool = True,
    ):
        self.killswitch = killswitch
        self.on_user_input = on_user_input
        self.on_kill = on_kill
        self.watch_mouse_moves = watch_mouse_moves
        self.last_user_input: float | None = None  # time.monotonic
        self.user_events = 0
        self.error: str | None = None
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._ready = threading.Event()
        self._last_move = 0.0
        self._procs: list = []  # keep the ctypes callbacks alive

    # Exposed for tests: feed a synthetic event description.
    def handle(self, kind: str, keycode: int | None, tagged: bool, now: float | None = None) -> None:
        if tagged:
            return
        now = time.monotonic() if now is None else now
        if kind == "mouse_move":
            if now - self._last_move < MOVE_EVERY_S:
                self.last_user_input = now
                return
            self._last_move = now
        if kind == "key_down" and keycode == ESC_KEYCODE:
            if self.killswitch.on_escape(now) and self.on_kill:
                self.on_kill()
                return
        self.last_user_input = now
        self.user_events += 1
        if self.on_user_input:
            self.on_user_input(kind)

    def idle_for(self) -> float:
        if self.last_user_input is None:
            return float("inf")
        return time.monotonic() - self.last_user_input

    def _run(self) -> None:
        try:
            from .. import win32
        except Exception as exc:  # pragma: no cover - import never fails
            self.error = f"win32 unavailable: {exc}"
            self._ready.set()
            return
        if not win32.IS_WINDOWS:
            self.error = "input hooks need Windows"
            self._ready.set()
            return
        u = win32.user32()
        k32 = win32.kernel32()
        self._thread_id = k32.GetCurrentThreadId()
        mouse_kinds = {
            win32.WM_LBUTTONDOWN: "mouse_down", win32.WM_RBUTTONDOWN: "mouse_down",
            win32.WM_MBUTTONDOWN: "mouse_down", win32.WM_MOUSEWHEEL: "scroll",
            win32.WM_MOUSEHWHEEL: "scroll", win32.WM_MOUSEMOVE: "mouse_move",
        }
        hooks: list = []

        def keyboard(n_code, w_param, l_param):
            if n_code == 0 and w_param in (win32.WM_KEYDOWN, win32.WM_SYSKEYDOWN):
                try:
                    info = ctypes.cast(l_param, ctypes.POINTER(win32.KBDLLHOOKSTRUCT)).contents
                    self.handle("key_down", int(info.vkCode), info.dwExtraInfo == OUR_TAG)
                except Exception:
                    pass
            return u.CallNextHookEx(None, n_code, w_param, l_param)

        def mouse(n_code, w_param, l_param):
            if n_code == 0:
                kind = mouse_kinds.get(w_param)
                if kind and (kind != "mouse_move" or self.watch_mouse_moves):
                    try:
                        info = ctypes.cast(l_param, ctypes.POINTER(win32.MSLLHOOKSTRUCT)).contents
                        self.handle(kind, None, info.dwExtraInfo == OUR_TAG)
                    except Exception:
                        pass
            return u.CallNextHookEx(None, n_code, w_param, l_param)

        kb_proc, ms_proc = win32.HOOKPROC(keyboard), win32.HOOKPROC(mouse)
        self._procs = [kb_proc, ms_proc]
        module = k32.GetModuleHandleW(None)
        for hook_id, proc in ((win32.WH_KEYBOARD_LL, kb_proc), (win32.WH_MOUSE_LL, ms_proc)):
            h = u.SetWindowsHookExW(hook_id, proc, module, 0)
            if not h:
                self.error = f"SetWindowsHookExW({hook_id}) failed (error {ctypes.get_last_error()})"
                for old in hooks:
                    u.UnhookWindowsHookEx(old)
                self._ready.set()
                return
            hooks.append(h)
        self._ready.set()
        msg = wintypes.MSG()
        try:
            while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass
        finally:
            for h in hooks:
                u.UnhookWindowsHookEx(h)

    def start(self) -> "UserInputMonitor":
        self._thread = threading.Thread(target=self._run, name="openskydive-input-hooks", daemon=True)
        self._thread.start()
        self._ready.wait(2.0)
        return self

    def stop(self) -> None:
        if self._thread_id is not None:
            try:
                from .. import win32

                win32.user32().PostThreadMessageW(self._thread_id, win32.WM_QUIT, 0, 0)
            except Exception:
                pass
            self._thread_id = None
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
