"""VLMPointer: a pointer lane backed by any vision model, local first.

The planner writes `point "Click the Save button"`. This lane asks a GUI
grounding model (GUI-Owl-1.5, Holo3, UI-TARS-1.5, Qwen3-VL ... served by
Ollama, llama.cpp, LM Studio or vLLM, or a paid API) where that target is, in
two passes:

1. coarse: the whole frame -> one point;
2. zoom: a crop around that point, upscaled -> a refined point.

Small models ground much better on the zoomed crop (ScreenSpot-Pro gains of
6-13 points are reported for this trick), and the crop costs one more short
call. The result is an ordinary command line (`click X Y`, `double X Y`,
`click X Y right`, `scroll X Y 0 DY`) that the brain sends through the safety
gate like any other.

    pointer = "vlm:ollama:qwen3-vl:8b-instruct"
    pointer = "vlm:llamacpp:gui-owl-1.5-8b"
"""
from __future__ import annotations

import re
import time
from collections.abc import Awaitable, Callable
from io import BytesIO

from PIL import Image

from ..commands import NORM1000, PIXELS, model_space
from ..providers.base import Message
from ..types import Frame
from .dexter import PointResult

PROMPT = """You are a GUI grounding model. Find the single on-screen target the instruction refers to.
Reply with exactly one line and nothing else:
click X Y | double X Y | rightclick X Y | scroll X Y DY | notfound
X Y is the center of the target, {space}. DY > 0 scrolls down.
Instruction: {instruction}"""

SPACE_TEXT = {
    PIXELS: "in pixels of this {w}x{h} image (0 0 = top-left)",
    NORM1000: "on a 0-1000 grid over this image (0 0 = top-left, 1000 1000 = bottom-right)",
}

_NUM = r"-?\d+(?:\.\d+)?"


def parse_point(text: str) -> tuple[str, float, float, float] | None:
    """Model reply -> (verb, x, y, dy) in the model's space, or None (notfound/garbage).

    Accepts the requested line format and the formats GUI models tend to fall
    back to: `click(start_box='(x,y)')`, `{"point_2d": [x, y]}`, `<point>x y</point>`,
    `[x1, y1, x2, y2]` boxes (their center) and a bare `(x, y)`.
    """
    s = text.strip().lower()
    if not s or s.startswith("notfound") or "not found" in s[:40]:
        return None
    verb = "click"
    for name, canon in (("rightclick", "right"), ("right_click", "right"), ("right click", "right"),
                        ("double", "double"), ("scroll", "scroll"), ("click", "click")):
        if name in s:
            verb = canon
            break
    s = re.sub(r"[a-z_]+_?\d+d\b", " ", s)  # point_2d, bbox_2d: keys, not coordinates
    nums = [float(n) for n in re.findall(_NUM, s)]
    box = re.search(r"\[\s*(" + _NUM + r")\s*,\s*(" + _NUM + r")\s*,\s*(" + _NUM + r")\s*,\s*(" + _NUM + r")\s*\]", s)
    if box and "point" not in s:  # a box, not a [x, y] point list
        x1, y1, x2, y2 = (float(v) for v in box.groups())
        return verb, (x1 + x2) / 2, (y1 + y2) / 2, 0.0
    if len(nums) < 2:
        return None
    dy = nums[2] if verb == "scroll" and len(nums) >= 3 else (300.0 if verb == "scroll" else 0.0)
    return verb, nums[0], nums[1], dy


def to_pixels(x: float, y: float, space: str, w: int, h: int) -> tuple[float, float]:
    if space == NORM1000:
        return x / 1000 * w, y / 1000 * h
    return x, y


def _jpeg_frame(img: Image.Image, t: float, label: str) -> Frame:
    buf = BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=85)
    return Frame(jpeg=buf.getvalue(), width=img.width, height=img.height, t=t, label=label)


class VLMPointer:
    def __init__(self, provider, *, space: str = "auto", zoom: bool = True, max_tokens: int = 48,
                 zoom_fraction: float = 0.4, zoom_max_edge: int = 1280):
        self.provider = provider
        self.name = f"vlm:{provider.name}"
        model = provider.name.split(":", 1)[-1]
        self.space = model_space(model) if space in ("", "auto") else space
        self.zoom = zoom
        self.max_tokens = max_tokens
        self.zoom_fraction = zoom_fraction
        self.zoom_max_edge = zoom_max_edge
        self.last_raw: list[str] = []

    async def _ask(self, instruction: str, frame: Frame) -> tuple[str, float]:
        space = SPACE_TEXT[self.space].format(w=frame.width, h=frame.height)
        prompt = PROMPT.format(space=space, instruction=instruction)
        t0 = time.perf_counter()
        parts = [c async for c in self.provider.stream([Message("user", prompt)], images=[frame],
                                                       max_tokens=self.max_tokens)]
        text = "".join(parts)
        self.last_raw.append(text.strip()[:200])
        return text, (time.perf_counter() - t0) * 1000

    async def locate(self, instruction: str, frame: Frame) -> tuple[str, float, float, float, list[float]] | None:
        """(verb, x, y, dy) in frame pixels plus per-pass latencies, or None."""
        self.last_raw = []
        with Image.open(BytesIO(frame.jpeg)) as im:
            img = im.convert("RGB")
        text, ms1 = await self._ask(instruction, frame)
        hit = parse_point(text)
        if hit is None:
            return None
        verb, x, y, dy = hit
        px, py = to_pixels(x, y, self.space, frame.width, frame.height)
        times = [ms1]
        if self.zoom:
            cw = max(64, int(frame.width * self.zoom_fraction))
            ch = max(64, int(frame.height * self.zoom_fraction))
            x0 = int(min(max(px - cw / 2, 0), frame.width - cw))
            y0 = int(min(max(py - ch / 2, 0), frame.height - ch))
            crop = img.crop((x0, y0, x0 + cw, y0 + ch))
            scale = min(self.zoom_max_edge / max(cw, ch), 3.0)
            if scale > 1:
                crop = crop.resize((int(cw * scale), int(ch * scale)), Image.Resampling.LANCZOS)
            zf = _jpeg_frame(crop, frame.t, "zoom")
            text2, ms2 = await self._ask(instruction, zf)
            times.append(ms2)
            hit2 = parse_point(text2)
            if hit2 is not None:
                zx, zy = to_pixels(hit2[1], hit2[2], self.space, zf.width, zf.height)
                if 0 <= zx < zf.width and 0 <= zy < zf.height:
                    px, py = x0 + zx * cw / zf.width, y0 + zy * ch / zf.height
        px = min(max(round(px), 0), frame.width - 1)
        py = min(max(round(py), 0), frame.height - 1)
        return verb, px, py, dy, times

    async def point(self, instruction: str, *, frames, dispatch: Callable[[str], Awaitable[bool]],
                    should_stop: Callable[[], bool] = lambda: False, stop_after_press: bool = False) -> PointResult:
        t0 = time.perf_counter()
        frame = frames.newest()
        if frame is None:
            return PointResult("error", "no frame")
        try:
            found = await self.locate(instruction, frame)
        except Exception as exc:
            return PointResult("error", f"{type(exc).__name__}: {str(exc)[:200]}")
        result = PointResult("impossible", setup_ms=0.0)
        if found is None:
            result.detail = "target not found: " + (self.last_raw[-1] if self.last_raw else "")
            return result
        verb, x, y, dy, times = found
        result.steps = len(times)
        result.step_ms = times
        result.inference_ms = times
        if should_stop():
            result.status, result.detail = "stopped", "interrupted"
            return result
        line = {
            "click": f"click {x} {y}",
            "double": f"double {x} {y}",
            "right": f"click {x} {y} right",
            "scroll": f"scroll {x} {y} 0 {int(dy)}",
        }[verb]
        result.lines = [line]
        ok = await dispatch(line)
        result.first_press_ms = (time.perf_counter() - t0) * 1000
        if not ok:
            result.status, result.detail = "stopped", f"command not run: {line}"
            return result
        result.status = "pressed" if stop_after_press else "done"
        result.detail = f"{line} ({' + '.join(f'{t:.0f}' for t in times)} ms)"
        return result
