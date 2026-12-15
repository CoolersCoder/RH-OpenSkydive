"""Structured screen context for the planner: the foreground window and its
interactive controls from UI Automation, in the screenshot's coordinates.

This is the "UIA first" half of grounding: a named button with a known center
is cheaper and more reliable than a model reading pixels. The planner still
sees the screenshot and falls back to pixels (or the pointer lane) whenever a
target is not in the list.
"""
from __future__ import annotations

import asyncio
from typing import Callable

from ..commands import NORM1000
from ..types import Frame
from .mapping import Mapping


def format_controls(elements, frame: Frame, space: str = "pixels", limit: int = 40) -> list[str]:
    """UIElements -> ["button 'Save' 412 88", ...] for controls whose center is in the frame."""
    if frame.display is None:
        return []
    m = Mapping.for_frame(frame)
    out: list[str] = []
    seen: set[tuple] = set()
    for el in elements:
        cx, cy = el.center
        pt = m.to_shot(cx, cy)
        if pt is None:
            continue
        x, y = pt
        if space == NORM1000:
            x, y = round(x * 1000 / max(1, frame.width)), round(y * 1000 / max(1, frame.height))
        name = " ".join((el.title or el.description or "").split())[:40]
        key = (el.role, name, x // 4, y // 4)
        if key in seen:
            continue
        seen.add(key)
        flags = ("" if el.enabled else " (disabled)") + (" (focused)" if el.focused else "")
        out.append(f"{el.role} {name!r} {x} {y}{flags}")
        if len(out) >= limit:
            break
    return out


class UIAContext:
    """Callable for Brain(controls=...): (frame, space) -> (window title, control lines)."""

    def __init__(self, limit: int = 40, timeout: float = 0.6,
                 foreground: Callable[[], dict | None] | None = None, uia=None):
        self.limit = limit
        self.timeout = timeout
        self._foreground = foreground
        self._uia = uia

    def _window(self) -> dict | None:
        if self._foreground is not None:
            return self._foreground()
        from .. import win32

        return win32.foreground_window()

    def _client(self):
        if self._uia is None:
            from . import uia

            self._uia = uia.client()
        return self._uia

    async def __call__(self, frame: Frame, space: str = "pixels") -> tuple[str | None, list[str]]:
        win = await asyncio.to_thread(self._window)
        if not win:
            return None, []
        title = (win.get("title") or "").strip()[:80] or None
        elements = await asyncio.to_thread(self._client().controls, win.get("hwnd"), self.limit * 2, self.timeout)
        return title, format_controls(elements, frame, space, self.limit)
