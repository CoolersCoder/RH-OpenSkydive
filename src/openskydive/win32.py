"""Thin ctypes layer over the Win32 APIs OpenSkydive uses.

Imported lazily by the Windows backends. Importing this module on another OS
works (so tests can collect), but calling anything here raises OSError.

Coordinates: the process is made per-monitor DPI aware before anything reads
geometry, so every coordinate here is a physical pixel in the virtual-desktop
space (origin at the primary monitor's top-left, other monitors may be at
negative offsets). That is the space SendInput, GetCursorPos, UI Automation
and the screen grabbers share.
"""
from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

IS_WINDOWS = sys.platform == "win32"

ULONG_PTR = ctypes.c_size_t
LRESULT = ctypes.c_ssize_t

# ----------------------------------------------------------------- constants
INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010
MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP = 0x0020, 0x0040
MOUSEEVENTF_WHEEL, MOUSEEVENTF_HWHEEL = 0x0800, 0x1000
MOUSEEVENTF_MOVE_NOCOALESCE = 0x2000
MOUSEEVENTF_VIRTUALDESK, MOUSEEVENTF_ABSOLUTE = 0x4000, 0x8000
KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0001, 0x0002, 0x0004
WHEEL_DELTA = 120

SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN = 76, 77
SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN = 78, 79

WH_KEYBOARD_LL, WH_MOUSE_LL = 13, 14
WM_QUIT = 0x0012
WM_KEYDOWN, WM_SYSKEYDOWN = 0x0100, 0x0104
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_MBUTTONDOWN = 0x0201, 0x0204, 0x0207
WM_MOUSEWHEEL, WM_MOUSEHWHEEL = 0x020A, 0x020E
LLKHF_INJECTED, LLMHF_INJECTED = 0x10, 0x01
VK_ESCAPE = 0x1B

MONITORINFOF_PRIMARY = 1
MDT_EFFECTIVE_DPI = 0


# ---------------------------------------------------------------- structures
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("pt", wintypes.POINT), ("mouseData", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM) if IS_WINDOWS else None
MONITORENUMPROC = (ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                      ctypes.POINTER(wintypes.RECT), wintypes.LPARAM) if IS_WINDOWS else None)


# ------------------------------------------------------------------- loading
_dlls: dict[str, object] = {}


def _dll(name: str):
    if not IS_WINDOWS:
        raise OSError(f"{name} is only available on Windows")
    lib = _dlls.get(name)
    if lib is None:
        lib = ctypes.WinDLL(name, use_last_error=True)
        _dlls[name] = lib
        if name == "user32":
            _declare_user32(lib)
        elif name == "kernel32":
            lib.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
            lib.GetModuleHandleW.restype = wintypes.HMODULE
            lib.GetCurrentThreadId.restype = wintypes.DWORD
    return lib


def _declare_user32(u) -> None:
    u.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    u.SendInput.restype = wintypes.UINT
    u.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    u.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
    u.GetSystemMetrics.argtypes = [ctypes.c_int]
    u.VkKeyScanW.argtypes = [wintypes.WCHAR]
    u.VkKeyScanW.restype = ctypes.c_short
    u.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
    u.MapVirtualKeyW.restype = wintypes.UINT
    u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    u.SetWindowsHookExW.restype = wintypes.HHOOK
    u.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    u.CallNextHookEx.restype = LRESULT
    u.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
    u.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    u.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.POINTER(wintypes.RECT), MONITORENUMPROC, wintypes.LPARAM]
    u.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFOEXW)]
    u.GetForegroundWindow.restype = wintypes.HWND
    u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]


def user32():
    return _dll("user32")


def kernel32():
    return _dll("kernel32")


# ---------------------------------------------------------------------- DPI
_dpi_done = False


def ensure_dpi_aware() -> str:
    """Make this process per-monitor DPI aware (idempotent). Returns the level set."""
    global _dpi_done
    if not IS_WINDOWS:
        return "n/a"
    if _dpi_done:
        return "already set"
    _dpi_done = True
    u = user32()
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        if u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return "per-monitor v2"
    except AttributeError:
        pass
    try:
        if _dll("shcore").SetProcessDpiAwareness(2) == 0:  # PROCESS_PER_MONITOR_DPI_AWARE
            return "per-monitor"
    except (AttributeError, OSError):
        pass
    try:
        u.SetProcessDPIAware()
        return "system"
    except AttributeError:
        return "unaware"


# ---------------------------------------------------------------- geometry
def virtual_screen() -> tuple[int, int, int, int]:
    """(x, y, width, height) of the whole virtual desktop in physical pixels."""
    ensure_dpi_aware()
    m = user32().GetSystemMetrics
    return m(SM_XVIRTUALSCREEN), m(SM_YVIRTUALSCREEN), m(SM_CXVIRTUALSCREEN), m(SM_CYVIRTUALSCREEN)


def cursor_pos() -> tuple[int, int]:
    if not IS_WINDOWS:
        raise OSError("cursor position is only read on Windows")
    ensure_dpi_aware()
    p = wintypes.POINT()
    if not user32().GetCursorPos(ctypes.byref(p)):
        raise OSError("GetCursorPos failed (secure desktop or locked screen?)")
    return p.x, p.y


def monitors() -> list[dict]:
    """[{handle, x, y, w, h, primary, device, dpi}] in physical pixels."""
    if not IS_WINDOWS:
        return _mss_monitors()
    ensure_dpi_aware()
    u = user32()
    out: list[dict] = []

    def cb(hmon, hdc, rect, data):
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if u.GetMonitorInfoW(hmon, ctypes.byref(info)):
            r = info.rcMonitor
            dpi = 96
            try:
                x, y = wintypes.UINT(), wintypes.UINT()
                if _dll("shcore").GetDpiForMonitor(hmon, MDT_EFFECTIVE_DPI, ctypes.byref(x), ctypes.byref(y)) == 0:
                    dpi = int(x.value)
            except (AttributeError, OSError):
                pass
            out.append({
                "handle": int(hmon or 0), "x": r.left, "y": r.top, "w": r.right - r.left, "h": r.bottom - r.top,
                "primary": bool(info.dwFlags & MONITORINFOF_PRIMARY), "device": info.szDevice, "dpi": dpi,
            })
        return True

    proc = MONITORENUMPROC(cb)
    u.EnumDisplayMonitors(None, None, proc, 0)
    return out


def foreground_window() -> dict | None:
    """{hwnd, title, pid, x, y, w, h} of the foreground window, or None."""
    if not IS_WINDOWS:
        return None
    u = user32()
    hwnd = u.GetForegroundWindow()
    if not hwnd:
        return None
    buf = ctypes.create_unicode_buffer(512)
    u.GetWindowTextW(hwnd, buf, 512)
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    r = wintypes.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    return {"hwnd": int(hwnd), "title": buf.value, "pid": int(pid.value),
            "x": r.left, "y": r.top, "w": r.right - r.left, "h": r.bottom - r.top}


def is_admin() -> bool:
    try:
        return bool(_dll("shell32").IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def _mss_monitors() -> list[dict]:
    """Non-Windows fallback (macOS/Linux) so tests and dry-runs work there.
    Live input is Windows-only; on macOS these are points, not pixels."""
    import mss

    with mss.mss() as sct:
        mons = sct.monitors[1:]
    return [dict(handle=None, x=m["left"], y=m["top"], w=m["width"], h=m["height"],
                 primary=(m["left"], m["top"]) == (0, 0) or i == 0, device=f"mss{i + 1}", dpi=96)
            for i, m in enumerate(mons)]
