<h1 align="center">OpenSkydive</h1>

<p align="center">
  <b>Open-source, local-first AI computer-use agent for Windows.</b><br>
  It watches your screen, listens to your voice, and drives the mouse and keyboard in real time,<br>
  with local vision models (Ollama, llama.cpp, vLLM) or paid APIs (Claude, Gemini, OpenAI, Qwen).
</p>

<p align="center">
  <b>🇺🇸 English</b> · <a href="README.zh.md">🇨🇳 简体中文</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue?style=flat-square"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Windows 10/11" src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?style=flat-square">
  <img alt="Local first" src="https://img.shields.io/badge/AI-local--first-success?style=flat-square">
  <img alt="Tests: 261 passing" src="https://img.shields.io/badge/tests-261%20passing-brightgreen?style=flat-square">
  <a href="https://github.com/CoolersCoder/RH-OpenSkydive/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/CoolersCoder/RH-OpenSkydive?style=flat-square"></a>
</p>

---

OpenSkydive is an open-source **real-time computer use agent** (CUA): a voice-and-screen AI assistant that operates desktop apps the way a person does. It is inspired by real-time computer-use products such as OpenAI's Skydive, and it is built to run **on your own GPU with open models** (Qwen3-VL, UI-TARS, GUI-Owl, Holo), while letting you switch to **Claude computer use, Gemini, OpenAI or the Qwen API** with one flag.

It is a Windows port of the macOS agent [Freefall](https://github.com/walidboulanouar/freefall). The brain, command language and safety gate come from Freefall; screen capture, input injection, accessibility and the kill switch are native Windows code.

> **Status:** proof of concept, v0.2.0. Runs are **dry-run by default** (it prints every planned click and key and injects nothing). Pass `--live` to let it control the PC.

## ✨ Features

- **Real-time loop**: change-gated screen capture (DXGI Desktop Duplication or mss). The planner **streams line commands**, and each line runs as soon as it arrives, without waiting for the full reply.
- **Local-first AI**: defaults to `ollama:qwen3-vl:8b-instruct` on a consumer GPU. Ollama, llama.cpp, LM Studio and vLLM all work through their OpenAI-compatible APIs.
- **Paid APIs on demand**: Anthropic Claude, Google Gemini (including Gemini computer use), OpenAI, OpenRouter, and Alibaba Qwen (DashScope).
- **Windows UI Automation context**: every turn, the planner gets the foreground window's named buttons, fields and tabs with their screen positions. Named controls are more reliable than reading pixels.
- **GUI grounding pointer lane**: the planner can write `point "the Save button"` and a vision model locates the target in two passes, first on the full frame and then on a zoomed crop.
- **Voice**: microphone → voice activity detection → local **faster-whisper** (large-v3-turbo on CUDA). The agent starts acting on a partial transcript before you finish speaking.
- **Pixel-exact input**: SendInput with per-monitor DPI awareness. Multi-monitor, negative origins and 125 % scaling are verified pixel by pixel.
- **Safety gate**: deny rules for destructive shell and PowerShell commands, confirmation for risky shortcuts, a model risk score, **Esc twice to stop everything**, and the agent pauses when you touch the mouse or keyboard.
- **Measured latency**: six clocks per action (observation, network, inference, line, dispatch, app response) and JSONL run logs you can replay.
- **Integrations**: a WebSocket brain server for native clients, and an **MCP server** that exposes the agent to Claude Code, Cursor and other MCP hosts.

## 🚀 Quick start (Windows)

```powershell
# 1. Install (needs uv: https://docs.astral.sh/uv/)
git clone https://github.com/CoolersCoder/RH-OpenSkydive
cd RH-OpenSkydive
uv venv .venv -p 3.12
uv pip install -p .venv\Scripts\python.exe -e ".[dev,dxgi,voice]"

# 2. Get a local vision model (about 6 GB)
ollama pull qwen3-vl:8b-instruct

# 3. Check the system: DPI, UI Automation, hooks, mic, GPU, local servers, API keys
.venv\Scripts\osky doctor

# 4. Safe dry run: plans every action, injects nothing
.venv\Scripts\osky run --text "open Notepad and type hello"

# 5. Real control (asks you to type "live"; press Esc twice to stop)
.venv\Scripts\osky run --live --text "open Notepad and type hello"
```

There is also a demo that needs no model at all: `osky run --provider fake:demo --text hi`.

## 🧠 Models

| Use | Local (free) | Paid API |
|---|---|---|
| Planner | `ollama:qwen3-vl:8b-instruct`, `llamacpp:<model>`, `vllm:<model>`, `lmstudio:<model>` | `anthropic:claude-sonnet-5-5`, `gemini:gemini-3.1-flash-lite`, `openai:<model>`, `openrouter:<model>`, `qwen-api:qwen3-vl-plus` |
| Pointer (grounding) | `vlm:ollama:qwen3-vl:8b-instruct`, GUI-Owl, Holo, UI-TARS via any local server | `vlm:gemini:...`, `vlm:openrouter:...` |
| Speech-to-text | `whisper:large-v3-turbo` (faster-whisper, CUDA) | `openai:gpt-4o-mini-transcribe` |
| Safety decider | `local` (offline rules) or `structured:ollama:<model>` | `openai:<model>` |

```powershell
osky run --provider anthropic:claude-sonnet-5-5 --pointer vlm:ollama:qwen3-vl:8b-instruct --text "..."
```

API keys are read only from environment variables (`ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `DASHSCOPE_API_KEY`) and are never written to disk.

Coordinate spaces are handled for you. Grid models (Qwen3-VL, Gemini, GUI-Owl, Holo) answer on a 0–1000 grid, and pixel models (Qwen2.5-VL, UI-TARS, Claude) answer in pixels.

> Use the **instruct** build of Qwen3-VL. `qwen3-vl:8b` is the Thinking build, which spends its whole budget thinking. For hybrid models, OpenSkydive turns thinking off automatically.

## 🏗️ How it works

```
screen ─DXGI/mss─> ChangeGate ─> FrameRing ─┐
UI Automation ─> window + controls ─────────┤
mic ─VAD─> faster-whisper ─partial─> intent ┤
                                            ▼
                       Brain: planner streams line commands
                       (click / type / press / scroll / point / done)
                                            ▼
                 SafetyGate: deny rules → confirm combos → risk score
                                            ▼
           SendInput (tagged)  ←→  low-level hooks: Esc×2 kill, user input pauses
```

## 📊 Measured on an RTX 4080 SUPER (16 GB), two 2560×1440 displays

| What | Result |
|---|---|
| SendInput accuracy | 7/7 test points across both displays (one at 125 %) hit the exact pixel |
| Screen capture | mss ≈ 90 ms/frame; DXGI ≈ 28 ms for a new frame, and an unchanged screen reuses the last frame |
| UI Automation control list | 160–500 ms |
| Local grounding, qwen3-vl 8B instruct | ≈ 1 s per pass when warm; Start button located within 9 px |
| Live "open Notepad and type hello", local 8B planner | Notepad opened and the text was typed, but the 8B planner repeated the step instead of finishing |

Takeaway: a local 8B model is a good **pointer**, while a stronger planner (paid API or a larger local model) finishes tasks more reliably.

## 🖥️ Platforms

| Platform | Supported |
|---|---|
| Windows 10 / 11 | Everything: capture, UI Automation, live input, kill switch, local voice |
| macOS / Linux | Test suite, dry runs (mss capture), `serve` / `mcp`, all model providers. `--live` is refused; on macOS use [Freefall](https://github.com/walidboulanouar/freefall) |

## 🧰 Commands

| Command | What it does |
|---|---|
| `osky doctor [--ping]` | System and model check with plain-language fixes |
| `osky run --text "..." [--voice] [--live]` | Run the agent |
| `osky bench [-n 20] [--capture-backend dxgi]` | Capture, encode and UI Automation latency |
| `osky bench pointer --instruction "..."` | Grounding latency and hit point (clicks nothing) |
| `osky controls` | Print the foreground window's UI Automation controls |
| `osky replay runs/` | Replay a run with its per-action timing table |
| `osky serve` | WebSocket brain at `ws://127.0.0.1:8765/v1/session` |
| `osky mcp` | Expose the agent as MCP tools |

## 🛡️ Safety

- Dry-run is the default. `--live` asks for confirmation and refuses to start if the keyboard and mouse hooks are unavailable.
- **Always denied**: `rm -rf`, `format c:`, `rd /s`, `del /f /s`, `Remove-Item -Recurse`, `iwr … | iex`, `powershell -enc …`, `vssadmin delete`, `reg delete`, `Set-ExecutionPolicy Bypass`, and more.
- **Needs confirmation**: `alt+f4`, `ctrl+w`, `ctrl+q`, `win+l`, `win+x`, `shift+delete`, `ctrl+shift+esc`, and pasting.
- Run it from a **non-administrator** terminal, so that UIPI keeps it away from elevated windows and UAC prompts.
- UI Automation never reads password fields.

## 🧑‍💻 Development

```powershell
.venv\Scripts\python -m pytest -p no:cacheprovider -q
```

Project conventions, commands and known pitfalls for AI coding assistants are in [CLAUDE.md](CLAUDE.md). The workflow follows the [Claude Code best practices](https://code.claude.com/docs/en/best-practices): plan first, give the assistant a check it can run, commit in small steps, and `/clear` between unrelated tasks.

## 🗺️ Roadmap

- [ ] Stop repeated actions and feed the previous turn's actions back to the planner
- [ ] Native Windows overlay client (tray icon, push-to-talk, live action captions)
- [ ] Benchmarks on OSWorld, WindowsAgentArena and ScreenSpot-Pro
- [ ] Streaming video input and KV-cache reuse for local omni models

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=CoolersCoder/RH-OpenSkydive&type=Date)](https://star-history.com/#CoolersCoder/RH-OpenSkydive&Date)

## 📄 License

[Apache License 2.0](LICENSE). Parts of the code come from [Freefall](https://github.com/walidboulanouar/freefall) and stay under its MIT License. See [NOTICE](NOTICE).

<sub>Keywords: computer use agent, AI desktop automation, Windows AI agent, local LLM agent, vision language model, GUI grounding, Qwen3-VL, UI-TARS, Ollama, llama.cpp, voice assistant, MCP server, Claude computer use, Gemini computer use, open-source Operator alternative, RPA.</sub>
