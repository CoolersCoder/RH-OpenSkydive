"""Input backends: dry-run (records, injects nothing) and the live OS backend."""
from __future__ import annotations

import sys

from .events import OSEvent


class DryRunBackend:
    """Records events instead of posting them. Injects nothing."""

    name = "dry-run"

    def __init__(self) -> None:
        self.posted: list[OSEvent] = []

    def post(self, e: OSEvent) -> None:
        self.posted.append(e)


def make_input_backend(live: bool):
    """SendInput on Windows when live, otherwise the dry-run recorder."""
    if not live:
        return DryRunBackend()
    if sys.platform != "win32":
        raise RuntimeError("live input is implemented for Windows only in this build")
    from .sendinput import SendInputBackend

    return SendInputBackend()
