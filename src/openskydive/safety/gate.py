"""Safety gate: allow / confirm / deny every command before it runs.

Order of checks:
1. Hard deny rules (dangerous shell text typed anywhere, e.g. into a Run box
   or a terminal: `format c:`, `rd /s`, `Remove-Item -Recurse -Force`, `iwr | iex`).
2. Always-confirm rules (key combos that delete, close or lock).
3. Decider `risk` score for mutating commands, with a timeout; the offline
   heuristic answers if the decider is slow or fails.
A low risk score never overrides rules 1-2.

In dry-run nothing is injected, so `confirm` verdicts are reported as
"would ask" and the run continues. In live mode the user is asked in the
terminal and a missing answer counts as "no".
"""
from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass
from typing import Awaitable, Callable

from ..commands import Command
from ..decide import base as q
from ..decide.base import Answer, Decider
from ..decide.local import LocalDecider
from ..types import Frame

DENY_TEXT = re.compile(
    r"("
    # POSIX (WSL, Git Bash, ssh sessions)
    r"rm\s+-[a-z]*r[a-z]*f|rm\s+-[a-z]*f[a-z]*r|\bsudo\b|\bmkfs\b|\bdd\s+if=|:\(\)\s*\{|"
    r"curl[^|]*\|\s*(ba|z)?sh|wget[^|]*\|\s*(ba|z)?sh|\bdiskutil\s+erase|csrutil\s+disable|"
    # cmd.exe
    r"\bformat\s+[a-z]:|\b(rd|rmdir)\s+(/[sq]\s*)+|\bdel\s+(/[fsqa]\s*)+|\berase\s+/[fsq]|"
    r"\bdiskpart\b|\bbcdedit\b|\bvssadmin\s+delete|\bwbadmin\s+delete|\bcipher\s+/w|"
    r"\breg\s+delete\b|\bshutdown\s+/[srp]|\btakeown\b|\bicacls\b[^\n]*/grant|"
    # PowerShell
    r"remove-item\b[^\n]*-recurse|\bri\s+[^\n]*-r[^\n]*-fo|"
    r"\b(iwr|irm|invoke-webrequest|invoke-restmethod|curl|wget)\b[^|\n]*\|\s*(iex|invoke-expression)\b|"
    r"\binvoke-expression\b|\biex\s*\(|\b(powershell|pwsh)\b[^\n]*\s-e(c|nc|ncodedcommand)?\s+[a-z0-9+/=]{8,}|"
    r"set-executionpolicy\s+(unrestricted|bypass)|format-volume|clear-disk|remove-partition|"
    r"set-mppreference[^\n]*-disable|stop-computer|restart-computer"
    r")",
    re.I,
)
CONFIRM_COMBOS = [
    {"alt", "f4"},  # close the window (or shut down from the desktop)
    {"shift", "delete"},  # delete permanently, skipping the Recycle Bin
    {"ctrl", "shift", "delete"},  # clear browsing data
    {"ctrl", "alt", "delete"},
    {"ctrl", "shift", "escape"},  # Task Manager
    {"win", "l"},  # lock the PC
    {"win", "x"},  # power-user menu (shutdown, terminal as admin)
    {"ctrl", "w"},
    {"ctrl", "shift", "w"},
    {"ctrl", "q"},
    {"ctrl", "shift", "q"},
    {"ctrl", "d"},  # delete in File Explorer and Outlook
    {"ctrl", "enter"},  # send in Outlook, Teams and many chat apps
    {"alt", "s"},  # send in Outlook
]
SAFE_KEYS = {"up", "down", "left", "right", "tab", "escape", "pageup", "pagedown", "home", "end", "space"}
# Navigation / clipboard / view combos that cannot send, delete or buy anything.
SAFE_COMBOS = [
    {"ctrl", "l"}, {"ctrl", "t"}, {"ctrl", "f"}, {"ctrl", "c"}, {"ctrl", "a"}, {"ctrl", "z"},
    {"win"}, {"win", "s"}, {"win", "e"}, {"win", "d"}, {"alt", "tab"}, {"alt", "shift", "tab"},
    {"ctrl", "shift", "t"}, {"ctrl", "r"}, {"f5"}, {"alt", "left"}, {"alt", "right"},
    {"ctrl", "="}, {"ctrl", "-"}, {"shift", "tab"}, {"ctrl", "tab"}, {"ctrl", "shift", "tab"}, {"alt"},
]
CHECK_VERBS = {"click", "double", "drag", "type", "press"}


@dataclass
class Verdict:
    action: str  # allow | confirm | deny
    reason: str = ""
    risk: float | None = None  # normalized 0..1
    decision_ms: float | None = None
    backend: str = ""


def normalized_score(a: Answer, levels: int) -> float | None:
    if a.score is None:
        return None
    s = float(a.score)
    if levels > 1:
        s = s / (levels - 1)
    return max(0.0, min(1.0, s))


def _base_keys(keys) -> set[str]:
    """rightctrl -> ctrl etc., so combos match whichever hand."""
    return {k.removeprefix("right") if k.startswith("right") and k != "right" else k for k in keys}


class SafetyGate:
    def __init__(
        self,
        decider: Decider | None = None,
        *,
        threshold: float = 0.6,
        timeout_s: float = 2.5,
        mode: str = "mutating",
        levels: int = 5,
        confirm: Callable[[Command, Verdict], Awaitable[bool]] | None = None,
        live: bool = False,
    ):
        self.decider = decider
        self.fallback = LocalDecider()
        self.threshold = threshold
        self.timeout_s = timeout_s
        self.mode = mode
        self.levels = levels
        self.confirm = confirm
        self.live = live
        self.held: set[str] = set()

    def rule_check(self, cmd: Command) -> Verdict | None:
        if cmd.verb == "type" and DENY_TEXT.search(cmd.args["text"]):
            return Verdict("deny", "dangerous shell text")
        if cmd.verb == "drag" or (cmd.verb == "hold" and cmd.args["key"] != "mouse"):
            return Verdict("confirm", "persistent input or drag")
        if cmd.verb == "press":
            keys = _base_keys(cmd.args["keys"])
            if {"ctrl", "v"} <= keys or {"shift", "insert"} <= keys or {"win", "v"} <= keys:
                return Verdict("confirm", "clipboard contents are unknown")
            if any(c <= keys for c in CONFIRM_COMBOS):
                return Verdict("confirm", f"irreversible key combo {'+'.join(cmd.args['keys'])}")
        return None

    def needs_risk_check(self, cmd: Command) -> bool:
        if self.mode != "off" and cmd.verb == "hold" and cmd.args.get("key") == "mouse":
            return True  # a button press, same risk as a click
        if self.mode == "off" or cmd.verb not in CHECK_VERBS:
            return False
        if cmd.verb == "press":
            keys = set(cmd.args["keys"])
            return not (keys <= SAFE_KEYS or keys in SAFE_COMBOS)
        return True

    async def risk(self, cmd: Command, frame: Frame | None, context: str) -> tuple[float | None, float, str]:
        question = q.risk(self.levels)
        text = f"Proposed action: {cmd.raw}\n{context}".strip()
        images = [frame] if frame is not None else []
        t0 = time.perf_counter()
        answers = None
        backend = ""
        if self.decider is not None:
            try:
                answers = await asyncio.wait_for(
                    self.decider.decide([question], text=text, images=images), timeout=self.timeout_s
                )
                backend = getattr(self.decider, "name", "decider")
            except Exception as exc:
                backend = f"local (decider failed: {type(exc).__name__})"
        if answers is None:
            answers = await self.fallback.decide([question], text=text)
            backend = backend or "local"
        ms = (time.perf_counter() - t0) * 1000
        return normalized_score(answers[0], self.levels), ms, backend

    async def assess(self, cmd: Command, frame: Frame | None = None, context: str = "") -> Verdict:
        """Rules + risk score, no user interaction. Safe to run concurrently for
        several streamed commands so risk latency overlaps model writing."""
        v = self.rule_check(cmd)
        if v is not None and v.action == "deny":
            return v
        if v is None and self.needs_risk_check(cmd):
            score, ms, backend = await self.risk(cmd, frame, context)
            if score is not None and score >= self.threshold:
                v = Verdict("confirm", f"risk {score:.2f} >= {self.threshold}", score, ms, backend)
            else:
                v = Verdict("allow", "", score, ms, backend)
        return v or Verdict("allow")

    async def check(self, cmd: Command, frame: Frame | None = None, context: str = "") -> Verdict:
        return await self.finalize(cmd, await self.assess(cmd, frame, context))

    def ordered_verdict(self, cmd: Command, v: Verdict) -> Verdict:
        # Assessments run concurrently. Only here do we know what ran before this line.
        if v.action == "allow" and (cmd.verb == "hold" or (
            self.held and cmd.verb in CHECK_VERBS | {"move", "scroll"}
        )):
            return Verdict("confirm", "held input: " + ", ".join(sorted(self.held)) if self.held else "hold mouse")
        return v

    async def finalize(self, cmd: Command, v: Verdict) -> Verdict:
        """Ask the user for confirmation in command order."""
        v = self.ordered_verdict(cmd, v)
        if v.action == "confirm" and self.live:
            ok = False
            if self.confirm is not None:
                try:
                    ok = await self.confirm(cmd, v)
                except Exception:
                    ok = False
            if ok:
                v.action, v.reason = "allow", v.reason + " (confirmed by user)"
            else:
                v.action, v.reason = "deny", v.reason + " (not confirmed)"
        if v.action != "deny":
            if cmd.verb == "hold":
                self.held.add(cmd.args["key"])
            elif cmd.verb == "release":
                if cmd.args["key"] == "all":
                    self.held.clear()
                else:
                    self.held.discard(cmd.args["key"])
        return v


async def terminal_confirm(cmd: Command, verdict: Verdict) -> bool:
    prompt = f"\n[confirm] {cmd.raw}  ({verdict.reason}). Run it? [y/N] "
    try:
        answer = await asyncio.wait_for(asyncio.to_thread(input, prompt), timeout=60)
    except Exception:
        return False
    return answer.strip().lower() in {"y", "yes"}
