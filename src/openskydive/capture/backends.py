"""Screen grab backends. Each returns a PIL image already at the target size.

- dxgi: DXGI Desktop Duplication through `dxcam` (optional extra `dxgi`).
  The GPU hands over the desktop image directly; fastest on Windows.
- mss: portable fallback (GDI BitBlt on Windows). Scales on CPU.

Both read physical pixels because the process is per-monitor DPI aware.
"""
from __future__ import annotations

from PIL import Image

from .. import win32
from ..types import DisplayGeometry
from .gate import downscale


class CaptureError(RuntimeError):
    pass


class DXGIBackend:
    name = "dxgi"

    def __init__(self) -> None:
        win32.ensure_dpi_aware()
        import dxcam  # noqa: F401  (import check)

        self._dxcam = dxcam
        self._cams: dict[tuple, object] = {}
        self._last: dict[tuple, Image.Image] = {}
        self._outputs = self._map_outputs()

    def _map_outputs(self) -> dict[tuple[int, int], tuple[int, int]]:
        """(x, y) of each monitor -> (device_idx, output_idx) for dxcam."""
        out = {}
        try:
            info = self._dxcam.output_info()
        except Exception:
            return out
        # dxcam prints "Device[d] Output[o]: Res:(w, h) Rot:0 Primary:True"; pair them with
        # EnumDisplayMonitors in order, which lists the same outputs.
        import re

        pairs = [(int(d), int(o)) for d, o in re.findall(r"Device\[(\d+)\] Output\[(\d+)\]", info or "")]
        mons = win32.monitors()
        for mon, pair in zip(mons, pairs):
            out[(mon["x"], mon["y"])] = pair
        return out

    def grab(self, display: DisplayGeometry, max_edge: int) -> Image.Image:
        key = self._outputs.get((int(display.x), int(display.y)), (0, 0))
        cam = self._cams.get(key)
        if cam is None:
            cam = self._dxcam.create(device_idx=key[0], output_idx=key[1], output_color="RGB")
            if cam is None:
                raise CaptureError(f"DXGI output {key} not available")
            self._cams[key] = cam
        arr = cam.grab()
        if arr is None:
            # Desktop Duplication only returns a frame when the screen changed.
            last = self._last.get(key)
            if last is not None:
                return last
            arr = cam.grab()
            if arr is None:
                raise CaptureError("DXGI returned no frame yet (the screen has not changed since start)")
        img = downscale(Image.fromarray(arr), max_edge)
        self._last[key] = img
        return img


class MSSBackend:
    name = "mss"

    def __init__(self) -> None:
        win32.ensure_dpi_aware()
        import mss

        self._mss = mss.mss()

    def grab(self, display: DisplayGeometry, max_edge: int) -> Image.Image:
        region = {
            "left": int(display.x),
            "top": int(display.y),
            "width": int(display.width_pt),
            "height": int(display.height_pt),
        }
        shot = self._mss.grab(region)
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        return downscale(img, max_edge)


def make_backend(prefer: str = "auto", exclude_bundle_ids: list[str] | None = None):
    """`exclude_bundle_ids` is accepted for config compatibility; Windows capture
    cannot hide other apps' windows (use a target window instead)."""
    errors = []
    if prefer in ("auto", "dxgi"):
        try:
            return DXGIBackend()
        except Exception as exc:  # dxcam not installed or no DXGI output
            errors.append(f"dxgi: {exc}")
    if prefer in ("auto", "mss"):
        try:
            return MSSBackend()
        except Exception as exc:
            errors.append(f"mss: {exc}")
    raise CaptureError("; ".join(errors) or f"unknown capture backend {prefer}")
