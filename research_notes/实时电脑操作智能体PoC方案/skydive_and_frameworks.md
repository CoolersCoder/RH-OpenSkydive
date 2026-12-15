# OpenAI Skydive and Open-Source Desktop-Control Frameworks (for a Windows-native open Skydive)

Research date: 2026-12-14. Skydive launched the same day, so all Skydive coverage is launch-day material. I found no independent benchmarks of it. GitHub metadata (stars, last push, license, archived flag) comes from the GitHub REST API (`gh api repos/<owner>/<repo>`) on 2026-12-14/15 UTC. The API link is cited as the repo URL.

## Q1. What is Skydive (company, launch, product form, pricing, platforms, claims, architecture)?

### Takeaway
Skydive is **OpenAI's** real-time computer-use mode inside the ChatGPT desktop app, launched 2026-12-14 and available on macOS only. It replaces the screenshot→think→click loop with a continuous live video stream of the desktop plus streamed microphone audio tokens to a GPT-6 family model (benchmarked as GPT-6.1 Terra). Perception, speech, reasoning and actions run in parallel. The "17x/26x" figures are *response-time* speedups (time from new screen information to a click) against OpenAI's *own* existing ChatGPT computer use running the same GPT-6.1 Terra model on its Fast tier. They are **not** measured against Claude computer use or other vendors' agents. Task-level speedup on OSWorld 2.1 is about 5x (about 11 min down to about 2 min per task) at similar accuracy.

### Cited Findings
**Identity and availability**
- Maker: OpenAI. Page "Meet Skydive", dated 2026-12-14, with rollout starting "today". — [OpenAI](https://openai.com/index/meet-skydive/)
- Product form: a computer-control interface in the **ChatGPT desktop app**, driven by voice or text. It opens from a sidebar icon, a Dock icon or a keyboard shortcut. — [OpenAI](https://openai.com/index/meet-skydive/)
- Platforms: **macOS only at launch**. Windows is planned "soon", with no date given. — [OpenAI](https://openai.com/index/meet-skydive/); [Developers Digest](https://www.developersdigest.tech/blog/openai-skydive-realtime-computer-use-developer-guide-2026)
- Requires the macOS Screen Recording and Accessibility permissions, but not Full Disk Access. — [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime)
- Availability: all Pro users outside the EEA, UK and Switzerland, plus all Business Premium users globally. Enterprise and European Pro come later. — [OpenAI](https://openai.com/index/meet-skydive/); [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime)
- Pricing: no separate price. Usage draws on the shared ChatGPT and Codex allowance. If 100% of the allowance went to Skydive, OpenAI estimates these weekly hours: Pro 100 about 5 h, Pro 200 about 10 h, Pro 500 Default about 25 h, Pro 500 **Fastest about 2.7 h**, Business Premium about 5 h. The Fastest tier is Pro 500 only and costs more. — [OpenAI](https://openai.com/index/meet-skydive/)
- There is no standalone developer API or streaming computer-use endpoint, and the launch page does not mention one. — [Developers Digest](https://www.developersdigest.tech/blog/openai-skydive-realtime-computer-use-developer-guide-2026); [SiliconANGLE/Decrypt summary via search](https://siliconangle.com/2026/12/14/openai-launches-skydive-a-faster-real-time-way-for-chatgpt-to-operate-a-mac/)

**Model**
- Built on the "GPT-6 model family". The speed comparisons use GPT-6.1 Terra, but the launch page does not explicitly name the production model. — [OpenAI](https://openai.com/index/meet-skydive/)
- VentureBeat says it runs exclusively on GPT-6.1 Terra with no model choice. OpenAI describes Terra as strong at visual and voice understanding and as balancing speed and cost. — [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime)
- GPT-6.1 Terra was released about 2026-10-26. Its system card is an "Addendum to GPT-6 Astra System Card". The Skydive launch page says details are in a "Skydive appendix of the GPT-6.1 Terra system card", but I could not find or verify that appendix. — [OpenAI](https://openai.com/index/meet-skydive/); [Terra model docs](https://developers.openai.com/api/docs/models/gpt-6.1-terra); [techjacksolutions (secondary)](https://techjacksolutions.com/ai-brief/gpt-6-1-terra-system-card-enterprise-deployment-requirements/)

**Architecture (as disclosed)**
- Instead of a screenshot loop, Skydive streams a **live video feed of the entire desktop**, so the model sees the screen continuously, including while actions run. — [OpenAI](https://openai.com/index/meet-skydive/)
- Voice goes directly to the model as a **stream of audio tokens**, with no separate speech-to-text step. — [OpenAI](https://openai.com/index/meet-skydive/); [Developers Digest](https://www.developersdigest.tech/blog/openai-skydive-realtime-computer-use-developer-guide-2026)
- OpenAI says it rebuilt the **inference stack** and the **software that connects the model to the computer** for speed and real-time control. No further detail is given (no fps, resolution, codec or action protocol). — [OpenAI](https://openai.com/index/meet-skydive/); [Developers Digest](https://www.developersdigest.tech/blog/openai-skydive-realtime-computer-use-developer-guide-2026)
- Video, voice, reasoning and mouse/keyboard actions run **in parallel**. **Talk-while-acting:** it starts executing the first step while the user is still speaking. It usually detects whether speech is addressed to it, so there is no push-to-talk, and the user can switch between voice and text mid-session. — [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime)
- It can draw overlays, annotations, highlights and on-screen text to show what it is doing or to teach the user. — [OpenAI](https://openai.com/index/meet-skydive/)
- Safety layer: lightweight real-time "probes" inspect each token before execution and escalate risky actions to a reasoning model. Real-time safeguards can block speech or stop an action before it happens. — [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime); [OpenAI](https://openai.com/index/meet-skydive/)
- The prior turn-based screenshot loop stalled about 5–15 s between actions. — [Developers Digest](https://www.developersdigest.tech/blog/openai-skydive-realtime-computer-use-developer-guide-2026) (secondary claim)
- Fastest mode reaches up to about 300 clicks per minute, per TechCrunch as relayed by Developers Digest. I did not verify this at TechCrunch. — [Developers Digest](https://www.developersdigest.tech/blog/openai-skydive-realtime-computer-use-developer-guide-2026)

**Speed and success claims, and what they are measured against**
- "**Over 10x** faster" is the headline comparison against **ChatGPT's existing computer use**. The method is not detailed. — [OpenAI](https://openai.com/index/meet-skydive/)
- **17x (Default) and 26x (Fastest)** measure *response time*, defined as how quickly the model sees new information and clicks on it. The baseline is **GPT-6.1 Terra in the existing ChatGPT computer use on its Fast tier**. — [OpenAI](https://openai.com/index/meet-skydive/)
- **OSWorld 2.1:** accuracy is "similar" to Terra in the existing computer use, but **no success-rate number is published**. Average time per task fell from about 11 min to about 2 min (">5x faster"). Median human time is 1.6 h per task. — [OpenAI](https://openai.com/index/meet-skydive/)
- For context, the original Operator scored 38.1% on OSWorld, per VentureBeat. This is an older (2025) number, not a Skydive comparison. — [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime)
- I found no independent verification beyond the launch materials. — [OpenAI Community announcement](https://community.openai.com/t/meet-skydive-use-your-computer-at-the-speed-of-thought/1431315); [The Decoder](https://the-decoder.com/openai-launches-skydive-to-let-chatgpt-control-computers-via-live-video/); [MacStories](https://www.macstories.net/stories/openais-skydive-redefines-computer-use-again/); [Decrypt](https://decrypt.co/385095/openai-skydive-chatgpt-control-your-computer-real-time)

**Control, privacy and limitations**
- The user's physical mouse movement overrides the agent. Stop it with an on-screen button, by pressing Esc twice or by voice correction, and cursor speed is adjustable. — [OpenAI](https://openai.com/index/meet-skydive/); [Developers Digest](https://www.developersdigest.tech/blog/openai-skydive-realtime-computer-use-developer-guide-2026)
- Before sending messages or permanently deleting files it pauses for a few seconds and asks for review. — [OpenAI](https://openai.com/index/meet-skydive/)
- Images, video and audio are not saved. If safety checks flag a session, OpenAI keeps the transcript, a text summary of the screen and a record of actions (VentureBeat says for 30 days, human-reviewed). — [OpenAI](https://openai.com/index/meet-skydive/); [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime)
- It streams the whole desktop, including background windows and other monitors, with no blackout zones. Pinch-to-zoom is unsupported, false positives happen, speed is bounded by app responsiveness and some apps rate-limit input. — [VentureBeat](https://venturebeat.com/orchestration/openai-unveils-skydive-a-persistent-audio-visual-agent-that-controls-your-entire-computer-by-voice-in-near-realtime); [OpenAI](https://openai.com/index/meet-skydive/)

### Inferences
- The 17x/26x figures are an intra-OpenAI, same-model comparison (Skydive vs legacy ChatGPT computer use). They should not be quoted as "17x faster than Claude computer use" or Operator. The prompt's framing ("vs other computer-use agents") is not supported by the primary source.
- Most of the speedup likely comes from (1) removing per-step round-trips by keeping a persistent streaming session with server-side context (video tokens appended continuously), (2) a fast inference tier, and (3) speculative or parallel action while still listening. An open replica should copy the *pipeline* (persistent session, incremental frames, streamed ASR/audio, action while decoding), not any single model.
- Since there is no API, an "open Skydive" must use its own model stack. On a single RTX 4080 SUPER (16 GB), that means a small VLM (about 3–8B, quantized) for frequent grounding or acting, with optional cloud escalation.

### Gaps
- No fps, resolution, codec, token rate, latency in ms or OSWorld success % is published. The "Skydive appendix" of the Terra system card was not located.
- HN and Product Hunt threads for Skydive were not found. The product is a same-day launch.
- No Windows release date.

## Q2. Open-source desktop-control frameworks: comparison (focus on Windows)

### Takeaway
Of the frameworks examined, **Microsoft UFO (UFO² desktop agent)** is the only mature, Windows-first agent with UIA/Win32/COM-native control and MCP. **OpenComputerUse** (small, Rust, MIT) has the most Skydive-like Windows plumbing: Windows.Graphics.Capture live view, PrintWindow screenshots, UIA trees, background window-message input and MCP. Several big names are **archived** (UI-TARS-desktop, UI-TARS, Bytebot) or have **pivoted** away from desktop control (Open Interpreter, now a Rust Codex fork; Cua, now focused on Mac and Linux VMs plus "Cua Driver"; OpenAdapt, now record→compile→replay). None of them implements Skydive's continuous-video plus streamed-audio, talk-while-acting loop.

### Cited Findings

| Project | Stars (2026-12-14) | Last push (UTC) | License | Status | Windows native | Source |
|---|---|---|---|---|---|---|
| IAmJSD/OpenComputerUse | 22 | 2026-10-21 | MIT | active, tiny | Yes | [GitHub](https://github.com/IAmJSD/OpenComputerUse) |
| Xeakaes/computer-use-for-all-agents | 10 | 2026-10-29 | MIT | active, tiny | Yes (reference backend) | [GitHub](https://github.com/Xeakaes/computer-use-for-all-agents) |
| openinterpreter/openinterpreter | 69,070 | 2026-12-14 | Apache-2.0 | pivoted to a Rust Codex fork | Yes (sandboxed CLI) | [GitHub](https://github.com/openinterpreter/open-interpreter) |
| endolith/open-interpreter (legacy Python fork, OS mode) | 40 | 2026-12-15 | AGPL-3.0 | community fork | (legacy) | [GitHub API](https://api.github.com/repos/endolith/open-interpreter) |
| bytebot-ai/bytebot | 11,090 | 2025-09-12 | Apache-2.0 | **archived 2026-03-07** | No (Linux Docker desktop) | [GitHub](https://github.com/bytebot-ai/bytebot) |
| bytedance/UI-TARS-desktop | 39,597 | 2026-10-09 | Apache-2.0 | **archived** (API archived=true) | Yes (claimed) | [GitHub](https://github.com/bytedance/UI-TARS-desktop) |
| bytedance/UI-TARS (model repo) | 11,712 | 2026-01-27 | Apache-2.0 | **archived** | n/a | [GitHub API](https://api.github.com/repos/bytedance/UI-TARS) |
| simular-ai/Agent-S | 13,187 | 2026-12-14 | Apache-2.0 | active (S4) | Yes (installer) | [GitHub](https://github.com/simular-ai/Agent-S) |
| microsoft/UFO (UFO² / UFO³ Galaxy) | 10,290 | 2026-10-30 | MIT | active (UFO² LTS) | Yes, Windows-first | [GitHub](https://github.com/microsoft/UFO) |
| OpenAdaptAI/OpenAdapt | 1,927 | 2026-12-15 | MIT | active, restructured | Not stated | [GitHub](https://github.com/OpenAdaptAI/OpenAdapt) |
| trycua/cua | 35,785 | 2026-12-15 | MIT (some FSL/AGPL parts) | active, many deprecations | Partial (Cua Driver on Windows) | [GitHub](https://github.com/trycua/cua) |
| browser-use/browser-use | 123,489 | 2026-12-14 | MIT | active | Browser only | [GitHub](https://github.com/browser-use/browser-use) |

**OpenComputerUse (IAmJSD)**
- It describes itself as "Background computer use for agents, as an MCP server." It is written in Rust (Cargo) with 77 commits, 4 forks, MIT © 2026 Astrid Gealer, and supports Windows, macOS and Linux, plus optional Android and iOS targets. — [GitHub](https://github.com/IAmJSD/OpenComputerUse)
- **Windows:** screenshots via `PrintWindow`, live view via **Windows.Graphics.Capture**, and input by **posting window messages to the control under the pointer** (background input, no focus steal). Accessibility comes from **UI Automation**. macOS uses ScreenCaptureKit, SkyLight event posting and the AX API. Linux uses Xvfb or headless Wayland, XTEST and AT-SPI. — [GitHub](https://github.com/IAmJSD/OpenComputerUse)
- MCP: `opencomputeruse mcp` over stdio, and MCP-over-HTTP at `/mcp`. Installers exist for Claude Code, Claude Desktop, Codex, OpenCode and Kimi Code. — [GitHub](https://github.com/IAmJSD/OpenComputerUse)
- Models: none are built in for agent reasoning. "Recipes" and `extract` use Cloudflare Workers AI models. — [GitHub](https://github.com/IAmJSD/OpenComputerUse)
- Maturity: early, with a small community but tests, a signed release pipeline and extensive docs. Wayland is opt-in. — [GitHub](https://github.com/IAmJSD/OpenComputerUse)

**computer-use-for-all-agents (Xeakaes)**
- Python 3.10+, 67 commits, MIT, 10 stars. It is a perception and actuation layer over a local HTTP API plus MCP, and calls no model of its own. — [GitHub](https://github.com/Xeakaes/computer-use-for-all-agents)
- Windows 10/11 is the reference backend. Linux works on X11 only, Wayland is refused and macOS is a stub. — [GitHub](https://github.com/Xeakaes/computer-use-for-all-agents)
- Capture uses **mss** (GDI BitBlt-based) plus Pillow, and PrintWindow for focus-free window capture. An **MJPEG stream** is available, and there is optional RapidOCR plus a text frame-diff endpoint for text-only models. — [GitHub](https://github.com/Xeakaes/computer-use-for-all-agents)
- Input uses pyautogui for absolute mouse and keyboard, **SendInput** for relative mouse and Unicode typing, and **PostMessage** for background input. It adds virtual-desktop control and a "game mode". Safety: token auth, blocked key combos, focus guard, stuck-key watchdog and failsafe. — [GitHub](https://github.com/Xeakaes/computer-use-for-all-agents)
- MCP: 16 tools over stdio or token-protected streamable HTTP, with optional cloudflared tunneling. — [GitHub](https://github.com/Xeakaes/computer-use-for-all-agents)

**Open Interpreter**
- The main repo is now a **Rust rewrite based on OpenAI's Codex**, aimed at harnesses for low-cost models. The original Python project, which included OS mode, "lives on as a community-maintained fork" at endolith/open-interpreter (AGPL-3.0, 40 stars). — [GitHub](https://github.com/openinterpreter/open-interpreter); [GitHub API](https://api.github.com/repos/endolith/open-interpreter)
- The new version runs any OpenAI-compatible provider via Chat Completions, has MCP, runs commands in native sandboxes on macOS, Linux and Windows, and delegates native-app driving to trycua. — [GitHub](https://github.com/openinterpreter/open-interpreter)

**Bytebot**
- **Archived 2026-03-07.** Last push 2025-09-12. — [GitHub](https://github.com/bytebot-ai/bytebot); [GitHub API](https://api.github.com/repos/bytebot-ai/bytebot)
- It runs a virtual Ubuntu 22.04 XFCE desktop in Docker, with a NestJS agent service and a Next.js UI. Backends: Claude, GPT, Gemini, Ollama, and LiteLLM. It does not drive the Windows host. — [GitHub](https://github.com/bytebot-ai/bytebot)

**UI-TARS-desktop (ByteDance)**
- 39.6k stars, Apache-2.0, and **archived**. Last announced releases: Agent TARS CLI v0.3.0 (2025-11-05) and UI-TARS Desktop v0.2.0 (2025-06-12). There are 352 open issues. — [GitHub](https://github.com/bytedance/UI-TARS-desktop)
- It claims cross-platform support (Windows, macOS, browser) and is driven by UI-TARS and Seed-1.5-VL/1.6 models. Agent TARS is "built on MCP" and can mount MCP servers. — [GitHub](https://github.com/bytedance/UI-TARS-desktop)
- The UI-TARS model repo is also archived (last push 2026-01-27). — [GitHub API](https://api.github.com/repos/bytedance/UI-TARS)

**Agent S (Simular)**
- 13.2k stars, Apache-2.0, with a push on 2026-12-14. **Agent S4** was released 2026-10-20, while S3 is what ships in the `gui-agents` package. — [GitHub](https://github.com/simular-ai/Agent-S)
- Reported scores: S3 **72.60% on OSWorld**, claimed as the first above human level. S4 scored 21.3% on **OSWorld V2** with Qwen3.8-27B (strict pass/fail). Simular's production "Sai" scored 73% on OSWorld 2.0. These are different benchmark versions and not comparable. — [GitHub](https://github.com/simular-ai/Agent-S)
- There is a Windows 10/11 x64 installer and portable zip. Backends include local Ollama, OpenRouter, Claude Code and the Simular API. MCP is not mentioned. — [GitHub](https://github.com/simular-ai/Agent-S)
- The repo's primary language is now Swift (desktop app). — [GitHub API](https://api.github.com/repos/simular-ai/Agent-S)

**Microsoft UFO (UFO² / UFO³ Galaxy)**
- 10.3k stars, MIT, last push 2026-10-30, Python 3.10/3.11. **UFO² v2.0.0 (2025-04) is LTS.** UFO³ Galaxy (2025-11) is a multi-device orchestrator in active development. — [GitHub](https://github.com/microsoft/UFO)
- UFO² is a Windows desktop agent that uses **Windows UIA, Win32 and WinCOM native control**. It does hybrid visual plus UIA control detection, a **hybrid GUI+API action** layer and speculative multi-action batching (claimed 51% fewer LLM calls). — [GitHub](https://github.com/microsoft/UFO)
- Backends: OpenAI and Azure OpenAI configs, with Qwen, Gemini and Claude in the model guide. Local or UI-TARS backends are not mentioned on the README. MCP is used in Galaxy for tool augmentation and for Linux and Android devices. — [GitHub](https://github.com/microsoft/UFO)

**OpenAdapt**
- 1.9k stars, MIT. It has been restructured into a monorepo that "wraps browser and desktop agents": **record demonstration → compile to deterministic program → replay**, with verification. The pre-1.0 code is frozen at v0.46.0. — [GitHub](https://github.com/OpenAdaptAI/OpenAdapt)
- MCP: `openadapt agent serve` (stdio) and `mcpify`. It ships a local 4B verifier model. Install docs cover macOS and Linux only, so Windows support is unstated. Its marketing claims ("0% silent errors", "1,000x cheaper") are contradicted by its own benchmark table. — [GitHub](https://github.com/OpenAdaptAI/OpenAdapt)

**Cua (trycua)**
- 35.8k stars, mostly MIT (Cua Spaces is FSL-1.1-MIT, cua-som is AGPL). The focus has shifted to **Cua Driver** (native app and browser control via CLI, MCP or SDKs, with background delivery where supported) and **Cua Spaces** VMs (macOS on Apple Silicon via Lume, plus Linux images). `cua-spacesd` offers screenshots, input and **low-latency video and audio streaming**. — [GitHub](https://github.com/trycua/cua)
- Cua Driver installs on Windows via PowerShell, with documented platform limits that I did not read. `cua-agent`, `cua-computer`, `cua-computer-server` and `cua-som` are **deprecated**, and `cuabot` has "known security issues". There are 755 open issues and 933 open PRs. — [GitHub](https://github.com/trycua/cua)

**browser-use (comparison only)**
- 123.5k stars, MIT. The agent writes Python in a persistent REPL that uses **raw Chrome DevTools Protocol**, with an "ultrafast" accessibility-tree-ID mode. It supports local models via any OpenAI-compatible server (Ollama example) and MCP (`browser-use --mcp`). It drives the browser only, and desktop control sits in a separate macOS-only harness. — [GitHub](https://github.com/browser-use/browser-use)

### Inferences
- The tiny projects (OpenComputerUse with 22 stars, Xeakaes with 10 stars) are not abandoned (pushed in October 2026), but they are single-maintainer and early-stage. Treat them as reference code or MCP actuation layers, not as platforms.
- Avoid basing new work on archived repos (UI-TARS-desktop, Bytebot). Their code can still be mined, for example the UI-TARS action-space prompt format.

### Gaps
- I did not verify the exact screen capture and input libraries for UI-TARS-desktop, Agent S3/S4, UFO² or Cua Driver on Windows from their READMEs. From memory, UI-TARS-desktop uses nut.js, Agent S uses pyautogui and UFO uses pywinauto/UIA, but none of this was confirmed in this session.
- I did not review recent issue trackers for known Windows bugs in each project.

## Q3. Best base for a Windows-native, low-latency, local-model-first agent, and the relevant Windows APIs

### Takeaway
No existing framework is a turnkey "open Skydive". The recommended approach is to **build a custom streaming core** (Windows.Graphics.Capture or DXGI Desktop Duplication → GPU-side downscale and frame-diff → a local VLM on the RTX 4080 SUPER, with SendInput for foreground actions and UIA for structured grounding). That core can borrow **UFO²'s UIA/Win32 control layer and hybrid GUI+API action ideas**, and **OpenComputerUse's Rust WGC/UIA/background-input implementation and MCP surface**. Agent S is the strongest open *agent policy* with local Ollama support, but it remains a screenshot loop.

### Cited Findings
- UFO² already provides UIA/Win32/WinCOM native control, hybrid visual plus UIA detection and action batching on Windows, under MIT. — [GitHub](https://github.com/microsoft/UFO)
- OpenComputerUse already uses Windows.Graphics.Capture for the live view, PrintWindow for screenshots, UIA for trees and window-message input, under MIT in Rust, exposed over MCP. — [GitHub](https://github.com/IAmJSD/OpenComputerUse)
- Xeakaes already exposes an MJPEG screen stream plus SendInput and PostMessage input over MCP in Python, but uses mss (GDI) capture, which is slower than WGC or DXGI. — [GitHub](https://github.com/Xeakaes/computer-use-for-all-agents)
- Agent S supports local Ollama models and ships a Windows installer. — [GitHub](https://github.com/simular-ai/Agent-S)
- Skydive's own design points: continuous video, audio tokens, parallel action and user-mouse override. — [OpenAI](https://openai.com/index/meet-skydive/)
- Windows API reference. These are standard Microsoft docs that I did not re-fetch this session:
  - **DXGI Desktop Duplication** (`IDXGIOutputDuplication::AcquireNextFrame`) returns GPU textures plus dirty and move rects for each monitor. It is good for whole-desktop streaming with change detection. — [Microsoft Learn](https://learn.microsoft.com/en-us/windows/win32/direct3ddxgi/desktop-dup-api)
  - **Windows.Graphics.Capture** (`GraphicsCaptureItem` / `Direct3D11CaptureFramePool`) captures per-window or per-monitor to D3D11 textures. It is the modern API (Win10 1803+) and can disable the yellow border or cursor on Win11. — [Microsoft Learn](https://learn.microsoft.com/en-us/windows/uwp/audio-video-camera/screen-capture)
  - **SendInput** injects synthesized mouse and keyboard events into the foreground input stream. It is blocked by UIPI for higher-integrity windows unless the agent runs elevated or with uiAccess. — [Microsoft Learn](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput)
  - **UI Automation** provides the accessibility tree: element names, control types, bounding rects, and patterns such as Invoke, Value and Scroll. It enables click-free actions and precise grounding. — [Microsoft Learn](https://learn.microsoft.com/en-us/windows/win32/winauto/entry-uiauto-win32)

### Inferences
- **Latency architecture for the RTX 4080 SUPER 16 GB:** keep frames on the GPU (WGC/DXGI texture → downscale → encode or feed the VLM directly). Use dirty rects or frame-diff to skip unchanged frames. Run a persistent VLM session with KV-cache reuse (vLLM, SGLang or llama.cpp) so each new frame only appends tokens. Use streaming ASR (for example a Whisper-class model) running concurrently with the VLM, and execute actions as soon as they are decoded. A 16 GB card realistically fits a quantized 7–8B VLM plus a small ASR model. Larger planners would need cloud escalation.
- **Hybrid grounding:** UIA rects let the model click by element ID rather than pixel prediction, which is faster and more reliable (the approach UFO² and browser-use's accessibility-ID mode take). Fall back to pixel grounding for UIA-less apps such as games, canvases and some Electron apps.
- **User override, Skydive style:** a low-level mouse hook (`SetWindowsHookEx` WH_MOUSE_LL) can detect real user input. SendInput-injected events carry the LLMHF_INJECTED flag, so the agent can tell its own events apart.
- **Background vs foreground input:** PostMessage-style background input (OpenComputerUse, Xeakaes) avoids stealing focus but fails in many apps (DirectX, some UWP or Chromium surfaces). SendInput is more universal but is foreground-only.

### Gaps
- No public benchmark compares per-step latency across these frameworks on Windows.
- No open-source project was found that implements continuous-video plus streamed-voice talk-while-acting control on Windows.
- I did not research local VLM choices in depth (for example the post-UI-TARS successors or Qwen-VL generation as of December 2026). The Agent S4 README cites Qwen3.8-27B, which is too large for 16 GB unquantized.
