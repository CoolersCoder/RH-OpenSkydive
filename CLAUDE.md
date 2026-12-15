# OpenSkydive

Local-first, real-time computer-use agent for Windows, ported from the macOS agent Freefall (`../freefall`). See README.md (English) or README.zh.md (Chinese) for what it does and how to use it. Reply to the user in Chinese; keep code, identifiers and commit messages in English.

## Commands

- Setup (Windows): `uv venv .venv -p 3.12` then `uv pip install -p .venv\Scripts\python.exe -e ".[dev,dxgi,voice]"`
- Setup (macOS/Linux): `uv venv .venv -p 3.12 && uv pip install -p .venv/bin/python -e ".[dev]"`
- Full test suite (~1 min): `.venv\Scripts\python -m pytest -p no:cacheprovider -q`
- One file: `.venv\Scripts\python -m pytest -p no:cacheprovider -q tests/test_windows.py`
- One test: append `-k <name>`
- System check: `.venv\Scripts\osky doctor`
- Safe end-to-end check without any model: `.venv\Scripts\osky run --provider fake:demo --text hi`
- Grounding check (clicks nothing): `.venv\Scripts\osky bench pointer --model ollama:qwen3-vl:8b-instruct --instruction "the Start button"`
- Capture/UIA latency: `.venv\Scripts\osky bench -n 20 --capture-backend dxgi`

## Verify before saying done

- Run the full suite and report the pass count. A change to `act/`, `capture/` or `win32.py` also needs the matching real-machine check above (doctor, bench, or a dry run).
- `run` is dry-run by default. Never pass `--live` unless the user asked for a live run in this conversation: it moves the user's real mouse and keyboard.
- After a live run, look at the screen (capture a screenshot) and report what actually happened, not what the log claims.

## Conventions

- All global coordinates are virtual-desktop physical pixels (the process is per-monitor DPI aware). `DisplayGeometry.width_pt/height_pt` are legacy names from macOS; they hold pixels.
- Call `win32.ensure_dpi_aware()` before reading any geometry in a new entry point.
- A model's coordinate space comes from `commands.model_space()`: grid models (Qwen3-VL, Gemini, GUI-Owl, Holo) use 0-1000, others use pixels. Add new grid models to `NORM1000_MODELS`.
- Key names are Windows names (`ctrl`, `alt`, `win`, `backspace`, `delete` = forward delete). macOS names are aliases (`cmd` → ctrl, `option` → alt).
- New dangerous shell patterns go in `safety/gate.py` `DENY_TEXT`; risky shortcuts go in `CONFIRM_COMBOS`. Add a parametrized case to `tests/test_windows.py` for each.
- API keys are read from environment variables at call time (`Config.api_key`). Never write a key to a file, log or test.
- Windows-only modules (`win32.py`, `act/sendinput.py`, `act/interrupt.py`, `act/uia.py`) must stay importable on macOS/Linux: guard calls with `win32.IS_WINDOWS`, not imports.
- Tests use `tests/loopback.py` (TCP) instead of Unix sockets and `TemporaryDirectory()` without `dir=`.

## Gotchas

- Use the `-instruct` variant of local Qwen3-VL. `qwen3-vl:8b` is the Thinking build and spends its token budget thinking. Local providers send `think: false` / `enable_thinking: false` for hybrid models.
- On a 16 GB GPU, other apps holding VRAM make Ollama slow (10 s+ per turn) or crash its runner with HTTP 500. Check `nvidia-smi` before blaming the code.
- UI Automation runs on one MTA worker thread (`act/uia.py`). Do not call comtypes from other threads; importing comtypes initializes COM on the importing thread.
- `dxcam` returns no new frame when the screen has not changed. The backend reuses the last frame, so a 0.1 ms grab median is expected.
- A few `tests/test_server.py` tests occasionally stall for 20 s: a websockets close on Windows loopback is only noticed at the next keepalive ping. Rerun the single test before debugging.
- Windows 11 Notepad restores old tabs, so "open Notepad" can type into an existing tab. Live tests should not save anything.
- Do not modify `../freefall`; it is a separate repo with the user's own uncommitted changes.
