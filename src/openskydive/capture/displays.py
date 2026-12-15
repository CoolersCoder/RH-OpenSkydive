"""Display enumeration and cursor position (Windows, per-monitor DPI aware).

DisplayGeometry is in physical virtual-desktop pixels with scale 1.0: that is
the space SendInput, GetCursorPos, UI Automation and the grabbers share, so
screenshot pixels map to global points with no DPI math.
"""
from __future__ import annotations

from .. import win32
from ..types import DisplayGeometry


def list_displays() -> list[DisplayGeometry]:
    out = []
    for i, m in enumerate(win32.monitors()):
        out.append(
            DisplayGeometry(
                display_id=i + 1,
                x=float(m["x"]),
                y=float(m["y"]),
                width_pt=float(m["w"]),
                height_pt=float(m["h"]),
                scale=1.0,
                is_main=m["primary"],
            )
        )
    out.sort(key=lambda d: (not d.is_main, d.x, d.y))
    for i, d in enumerate(out):
        d.display_id = i + 1  # 1 = primary, then left to right
    return out


def dpi_scales() -> dict[int, float]:
    """display_id -> Windows scale setting (1.0 = 100 %), for doctor."""
    mons = sorted(win32.monitors(), key=lambda m: (not m["primary"], m["x"], m["y"]))
    return {i + 1: m["dpi"] / 96 for i, m in enumerate(mons)}


def cursor_position() -> tuple[float, float]:
    x, y = win32.cursor_pos()
    return float(x), float(y)


def display_at(x: float, y: float, displays: list[DisplayGeometry] | None = None) -> DisplayGeometry | None:
    for d in displays or list_displays():
        if d.x <= x < d.x + d.width_pt and d.y <= y < d.y + d.height_pt:
            return d
    return None


def pick_display(index: int = 0) -> DisplayGeometry:
    """index 0 = display under the cursor; 1..N = sorted list (primary first)."""
    displays = list_displays()
    if not displays:
        raise RuntimeError("no active display: the screen is off or locked, wake it and retry")
    if index > 0:
        return displays[min(index, len(displays)) - 1]
    try:
        x, y = cursor_position()
    except OSError:
        return displays[0]
    return display_at(x, y, displays) or displays[0]
