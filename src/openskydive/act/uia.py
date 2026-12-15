"""Windows UI Automation (UIA): read the element under a point, list the
foreground window's controls, press a control without moving the mouse.

UIA plays the role macOS Accessibility (AX) plays in Freefall, and more: the
planner gets a short list of the interactive controls on screen with their
centers, so it can click a named button instead of guessing pixels. Pixels
stay the fallback for canvases, games and apps that expose no tree.

All COM work happens on one dedicated worker thread that owns the UIA client
(multithreaded apartment, as Microsoft recommends for UIA clients). Every
call fails soft: on any error it returns None or [] and the agent keeps
working from pixels. Password fields are never read.
"""
from __future__ import annotations

import concurrent.futures
import threading
from dataclasses import dataclass

# UIA ids (UIAutomationClient.h)
INVOKE, SELECTION_ITEM, TOGGLE, VALUE, EXPAND_COLLAPSE = 10000, 10010, 10015, 10002, 10005
P_BOUNDS, P_CONTROL_TYPE, P_LOCALIZED_TYPE, P_NAME = 30001, 30003, 30004, 30005
P_ENABLED, P_AUTOMATION_ID, P_PASSWORD, P_OFFSCREEN, P_FOCUS = 30010, 30011, 30019, 30022, 30008
TREE_SCOPE_DESCENDANTS = 4

CONTROL_TYPES = {
    50000: "button", 50002: "checkbox", 50003: "combobox", 50004: "edit", 50005: "link",
    50007: "listitem", 50011: "menuitem", 50013: "radio", 50015: "slider", 50019: "tab",
    50024: "treeitem", 50029: "dataitem", 50031: "splitbutton", 50034: "header item",
}


@dataclass
class UIElement:
    role: str = ""  # localized control type, e.g. "button"
    title: str = ""  # Name
    description: str = ""  # AutomationId
    value: str = ""
    x: float = 0.0  # virtual-desktop pixels
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    enabled: bool = True
    focused: bool = False
    ref: object = None

    def label(self) -> str:
        name = self.title or self.description or self.value
        name = (name or "").replace("\n", " ")[:60]
        return f"{self.role or 'element'} {name!r}".strip()

    @property
    def center(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y + self.h / 2


AXElement = UIElement  # the name the ported brain code uses


class UIAClient:
    """Owns the IUIAutomation object on a single worker thread."""

    def __init__(self) -> None:
        self._pool = concurrent.futures.ThreadPoolExecutor(1, thread_name_prefix="openskydive-uia",
                                                           initializer=self._init)
        self._busy = threading.Lock()
        self.error: str | None = None
        self.uia = None
        self.mod = None

    # ---------------------------------------------------------- worker side
    def _init(self) -> None:
        try:
            import ctypes
            import sys

            # This worker joins the MTA before comtypes is touched: importing
            # comtypes initializes COM on the importing thread (STA unless
            # sys.coinit_flags says otherwise), and UIA from an STA thread
            # without a message pump can hang on cross-process calls.
            hr = ctypes.windll.ole32.CoInitializeEx(None, 0x0)  # COINIT_MULTITHREADED
            if hr < 0 and hr & 0xFFFFFFFF != 0x80010106:  # RPC_E_CHANGED_MODE: keep the thread's mode
                raise OSError(f"CoInitializeEx failed: 0x{hr & 0xFFFFFFFF:08X}")
            if "comtypes" not in sys.modules:
                sys.coinit_flags = 0  # MTA for any thread comtypes initializes on import
            import comtypes.client

            comtypes.client.GetModule("UIAutomationCore.dll")
            from comtypes.gen import UIAutomationClient as mod

            cls = getattr(mod, "CUIAutomation8", None) or mod.CUIAutomation
            self.uia = comtypes.client.CreateObject(cls, interface=mod.IUIAutomation)
            self.mod = mod
        except Exception as exc:
            self.error = f"UI Automation unavailable: {type(exc).__name__}: {exc}"

    def _describe(self, el, read_value: bool = True) -> UIElement:
        out = UIElement(ref=el)
        try:
            out.role = CONTROL_TYPES.get(el.CurrentControlType) or el.CurrentLocalizedControlType or ""
            out.title = el.CurrentName or ""
            out.description = el.CurrentAutomationId or ""
            r = el.CurrentBoundingRectangle
            out.x, out.y, out.w, out.h = r.left, r.top, r.right - r.left, r.bottom - r.top
            out.enabled = bool(el.CurrentIsEnabled)
            if read_value and not el.CurrentIsPassword:
                pat = el.GetCurrentPattern(VALUE)
                if pat:
                    v = pat.QueryInterface(self.mod.IUIAutomationValuePattern).CurrentValue
                    out.value = (v or "")[:200]
        except Exception:
            pass
        return out

    def _chain(self, gx: float, gy: float, depth: int) -> list[UIElement]:
        if self.uia is None:
            return []
        el = self.uia.ElementFromPoint(self.mod.tagPOINT(int(gx), int(gy)))
        if not el:
            return []
        chain = [self._describe(el)]
        walker = self.uia.ControlViewWalker
        cur = el
        for _ in range(depth):
            cur = walker.GetParentElement(cur)
            if not cur:
                break
            d = self._describe(cur, read_value=False)
            if d.role in {"window", "pane"} and not d.title:
                break
            chain.append(d)
            if d.role == "window":
                break
        return chain

    def _controls(self, hwnd: int | None, limit: int) -> list[UIElement]:
        if self.uia is None:
            return []
        root = self.uia.ElementFromHandle(hwnd) if hwnd else self.uia.GetFocusedElement()
        if not root:
            return []
        cache = self.uia.CreateCacheRequest()
        for pid in (P_BOUNDS, P_CONTROL_TYPE, P_LOCALIZED_TYPE, P_NAME, P_ENABLED, P_AUTOMATION_ID,
                    P_PASSWORD, P_OFFSCREEN, P_FOCUS):
            cache.AddProperty(pid)
        cond = self.uia.CreateAndCondition(
            self.uia.ControlViewCondition, self.uia.CreatePropertyCondition(P_OFFSCREEN, False))
        found = root.FindAllBuildCache(TREE_SCOPE_DESCENDANTS, cond, cache)
        out: list[UIElement] = []
        for i in range(found.Length if found else 0):
            e = found.GetElement(i)
            try:
                ctype = e.CachedControlType
                if ctype not in CONTROL_TYPES:
                    continue
                r = e.CachedBoundingRectangle
                w, h = r.right - r.left, r.bottom - r.top
                if w <= 1 or h <= 1:
                    continue
                name = e.CachedName or ""
                if not name and ctype not in (50004, 50003):  # unnamed edits/combos still matter
                    continue
                out.append(UIElement(
                    role=CONTROL_TYPES[ctype], title=name,
                    description=e.CachedAutomationId or "", x=r.left, y=r.top, w=w, h=h,
                    enabled=bool(e.CachedIsEnabled), focused=bool(e.CachedHasKeyboardFocus), ref=e,
                ))
            except Exception:
                continue
            if len(out) >= limit:
                break
        return out

    def _press(self, element: UIElement) -> bool:
        el = element.ref
        if el is None or self.mod is None:
            return False
        for pid, iface, method in ((INVOKE, "IUIAutomationInvokePattern", "Invoke"),
                                   (TOGGLE, "IUIAutomationTogglePattern", "Toggle"),
                                   (SELECTION_ITEM, "IUIAutomationSelectionItemPattern", "Select"),
                                   (EXPAND_COLLAPSE, "IUIAutomationExpandCollapsePattern", "Expand")):
            try:
                pat = el.GetCurrentPattern(pid)
                if pat:
                    getattr(pat.QueryInterface(getattr(self.mod, iface)), method)()
                    return True
            except Exception:
                continue
        return False

    # ---------------------------------------------------------- caller side
    def _run(self, fn, *args, timeout: float = 2.0, default=None):
        if not self._busy.acquire(blocking=False):
            return default  # a slow tree walk is still running: skip, do not queue
        try:
            fut = self._pool.submit(fn, *args)
        except RuntimeError:
            self._busy.release()
            return default
        fut.add_done_callback(lambda _f: self._busy.release())
        try:
            return fut.result(timeout=timeout)
        except Exception:
            return default

    def element_chain(self, gx: float, gy: float, depth: int = 4) -> list[UIElement]:
        return self._run(self._chain, gx, gy, depth, default=[]) or []

    def controls(self, hwnd: int | None = None, limit: int = 60, timeout: float = 0.6) -> list[UIElement]:
        return self._run(self._controls, hwnd, limit, timeout=timeout, default=[]) or []

    def press(self, element: UIElement) -> bool:
        return bool(self._run(self._press, element, default=False))

    def available(self) -> bool:
        self._run(lambda: None)
        return self.uia is not None

    def close(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)


_client: UIAClient | None = None


def client() -> UIAClient:
    global _client
    if _client is None:
        _client = UIAClient()
    return _client


def element_chain(gx: float, gy: float, depth: int = 4) -> list[UIElement]:
    """The element at a virtual-desktop point plus up to `depth` ancestors."""
    try:
        return client().element_chain(gx, gy, depth)
    except Exception:
        return []


def press(element: UIElement) -> bool:
    """Invoke / toggle / select the element (live mode only). True on success."""
    try:
        return client().press(element)
    except Exception:
        return False


def is_trusted() -> bool:
    """UIA needs no permission on Windows; True when the client could be created."""
    try:
        return client().available()
    except Exception:
        return False
