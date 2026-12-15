# OpenSkydive

<p align="center">
  <a href="README.md">🇺🇸 English</a> · <b>🇨🇳 简体中文</b>
</p>

本地优先、可切换付费 API 的 **Windows 实时电脑操作智能体**：持续看屏、边听边做、逐行流式执行。由 macOS 版 Freefall 移植而来（大脑、命令语言、安全闸门、计时、服务端、MCP 全部复用），把采集、输入、无障碍、热键、权限检查换成了 Windows 原生实现。

> 状态：PoC / v0.2.0。默认是 **dry-run**（只打印要做的动作，不注入任何输入）。`--live` 才会真的移动鼠标、敲键盘。

## 平台支持

| 平台 | 能做什么 |
|---|---|
| Windows 10/11 | 全部功能：采集、UIA 控件、SendInput 真操作、钩子急停、本地语音 |
| macOS / Linux | 测试套件、dry-run（mss 截屏）、`serve`/`mcp`、各家模型接口。`--live` 会被拒绝；macOS 上的真操作请用 Freefall |

```bash
# macOS / Linux 快速试用
uv venv .venv -p 3.12 && uv pip install -p .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest -p no:cacheprovider -q
.venv/bin/osky run --provider fake:demo --text hi --no-tap     # macOS 需给终端开"屏幕录制"权限
```

## 架构一览

```
屏幕 ──DXGI/mss──> ChangeGate(只在画面变化时取帧) ──> FrameRing
                                                       │
UI Automation ──> 前台窗口 + 可交互控件列表 ──────────────┤
                                                       ▼
麦克风 ─VAD─> 本地 faster-whisper ─partial─> 意图判定 ─> Brain（planner 流式输出命令行，
                                                       每行到达即解析→安全闸门→执行）
                                                       │
           point "目标描述" ──> VLM 指点通道（粗定位 + 放大裁剪精定位）
                                                       ▼
                         SafetyGate（硬拒绝规则 → 确认组合键 → 风险打分）
                                                       ▼
                         SendInput（绝对坐标，带自有标记；LL 钩子识别用户输入并让位）
                         Esc 连按两次 = 急停；用户一碰鼠标键盘 = 暂停
```

- **坐标**：进程开启 Per-Monitor DPI 感知，所有坐标都是虚拟桌面物理像素；多屏、负坐标、125% 缩放实测逐像素命中。
- **模型坐标空间**：Qwen3-VL / Gemini / GUI-Owl / Holo 系列用 0-1000 网格，Qwen2.5-VL / UI-TARS / Claude 用像素，按模型名自动选择（`commands.model_space`）。
- **控件优先**：每轮把前台窗口的 UIA 控件（`button 'Save' 412 88`）连同截图一起给 planner，命名控件比读像素更准更省。

## 安装

```powershell
uv venv .venv -p 3.12
uv pip install -p .venv\Scripts\python.exe -e ".[dev,dxgi,voice]"
# 本地语音识别（GPU）：
uv pip install -p .venv\Scripts\python.exe -e ".[local-voice]"
```

命令行入口：`osky`（等同 `openskydive`）。

## 本地模型（默认）

```powershell
ollama pull qwen3-vl:8b-instruct      # planner + 指点通道，约 6 GB，Q4
.venv\Scripts\osky doctor             # 自检：DPI、提权、UIA、钩子、麦克风、GPU、本地服务、密钥
.venv\Scripts\osky run --text "打开记事本并输入 hello"            # dry-run
.venv\Scripts\osky run --live --text "打开记事本并输入 hello"     # 真操作，需要输入 live 确认
```

- 必须用 **instruct** 版：`qwen3-vl:8b`（Thinking 版）会先长篇思考，实时场景不可用。对 Qwen3/3.5 等混合模型，OpenSkydive 已自动关闭 thinking（Ollama 发 `think:false`，vLLM/llama.cpp 发 `enable_thinking:false`）。
- 也支持 llama.cpp server（`llamacpp:`，:8080）、LM Studio（`lmstudio:`）、vLLM（`vllm:`），全部走 OpenAI 兼容接口。
- 16 GB 显卡注意：其它程序（浏览器、其它 AI 应用）占显存时，Ollama 会掉速甚至 runner 崩溃。可关闭占显存的程序，或设 `OLLAMA_CONTEXT_LENGTH=8192` 降低 KV cache。

## 付费 API（随时切换）

密钥只从环境变量读取，永不落盘：`OPENAI_API_KEY`、`ANTHROPIC_API_KEY`、`GEMINI_API_KEY`、`OPENROUTER_API_KEY`、`DASHSCOPE_API_KEY`（Qwen API）。

```powershell
osky run --provider anthropic:claude-sonnet-5-5 --text "..."
osky run --provider gemini:gemini-3.1-flash-lite --text "..."
osky run --provider qwen-api:qwen3-vl-plus --text "..."
osky run --provider openrouter:google/gemini-3.1-flash-lite --text "..."
```

安全判定（decider）默认是离线的 `local`；可改为 `openai:gpt-6-luna` 或 `structured:ollama:<model>`。

## 指点通道（pointer lane）

planner 可以写 `point "Save 按钮"`，交给专门的 GUI grounding 模型定位：

```powershell
osky run --pointer vlm:ollama:qwen3-vl:8b-instruct --text "..."
osky bench pointer --model ollama:qwen3-vl:8b-instruct --instruction "the Start button"   # 只定位不点击
```

两遍：整屏粗定位 → 以该点为中心裁剪放大再精定位。RTX 4080 SUPER 实测热启动每遍约 1 s，开始按钮误差约 9 px。

## 语音

```powershell
osky run --voice                       # 麦克风 → VAD → 本地 whisper large-v3-turbo（CUDA float16，失败回退 CPU int8）
osky run --voice --stt openai:gpt-4o-mini-transcribe
```

用户还没说完，partial 转写一旦被判为"是对智能体说的、意图完整"，就开始行动。

## 其它命令

| 命令 | 作用 |
|---|---|
| `osky doctor [--ping]` | 系统与模型自检，给出白话修复建议 |
| `osky bench [-n 20] [--capture-backend dxgi]` | 采集 / 编码 / UIA 延迟 |
| `osky bench pointer` | grounding 模型延迟与落点 |
| `osky controls` | 打印前台窗口的 UIA 控件（3 秒后读取） |
| `osky replay runs/` | 回放一次运行的逐行六段计时 |
| `osky serve` | WebSocket 大脑（`ws://127.0.0.1:8765/v1/session`），给未来的原生客户端用 |
| `osky mcp` | 把大脑能力暴露为 MCP 工具 |

## 安全

- 默认 dry-run；`--live` 需要交互确认，且拒绝在键鼠钩子不可用时运行。
- 硬拒绝：`rm -rf`、`format c:`、`rd /s`、`del /f /s`、`Remove-Item -Recurse`、`iwr … | iex`、`powershell -enc …`、`vssadmin delete`、`reg delete`、`Set-ExecutionPolicy Bypass` 等。
- 需确认：`alt+f4`、`ctrl+w`、`ctrl+q`、`win+l`、`win+x`、`shift+delete`、`ctrl+shift+esc`、粘贴（`ctrl+v`/`shift+insert`/`win+v`）等。
- 请在**非管理员**终端运行，这样智能体够不到管理员窗口和 UAC 提示（UIPI）。
- UIA 永不读取密码框的值。

## 实测（RTX 4080 SUPER 16 GB，两块 2560×1440 屏，其一 125% 缩放）

| 项目 | 结果 |
|---|---|
| SendInput 落点 | 7 个跨屏测试点全部逐像素命中 |
| 采集 | mss 约 90 ms/帧；DXGI 新帧约 28 ms，无变化时复用上一帧 |
| UIA 控件列表 | 160–500 ms |
| 本地 grounding（qwen3-vl 8B instruct） | 热启动每遍约 1 s，两遍 2.2–2.7 s，开始按钮误差约 9 px |
| live 任务"打开记事本输入 hello" | 记事本打开、hello 输入成功；但 8B planner 不会判断完成，重复输入直到轮数上限；显存被其他程序占满时每轮首 token 约 10 s |

结论：本地 8B 适合当指点（grounding）模型；planner 目前用付费模型更可靠。

## 开发

```powershell
.venv\Scripts\python -m pytest -p no:cacheprovider -q
```

开发约定、常用命令和坑都写在 [CLAUDE.md](CLAUDE.md)，Claude Code 每次会话会自动读取。

### 用 Claude Code 开发（vibe coding 工作流）

按 Claude Code 官方最佳实践（https://code.claude.com/docs/en/best-practices）：

1. **先探索再动手**：较大的改动先进入 plan mode（Shift+Tab），让 Claude 读相关代码、给出方案，确认后再写。
2. **给它能自己跑的验证**：每个改动都要求跑 `pytest` 并报告通过数；改到输入、采集、UIA 时，再跑 `osky doctor`、`osky bench` 或 dry-run，必要时截图看结果。
3. **小步提交**：每完成一个可验证的小功能就提交一次，出问题容易回退。
4. **管理上下文**：不相关的任务之间用 `/clear`；纠正两次还不对，就 `/clear` 后换个更清楚的提示重来。
5. **把重复纠正写进 CLAUDE.md**：同一件事纠正过两次，就把规则加到 CLAUDE.md（保持在 200 行以内，只写读代码看不出来的东西）。个人设置放 `CLAUDE.local.md`（已 gitignore）。
6. **必须遵守的规则用机制保证**：例如 `.claude/settings.json` 里的 deny 规则禁止读取 `.env`，比在文档里强调更可靠。

已知问题：Windows 回环上 websockets 关闭被拒连接时，客户端偶尔要等 20 秒 keepalive 才感知，导致少数 server 测试偶发变慢或超时；单独重跑可通过。

## 许可

OpenSkydive 以 [Apache License 2.0](LICENSE) 发布。部分代码来自 [Freefall](https://github.com/walidboulanouar/freefall)，该部分遵循 MIT 协议，原版权声明见 [NOTICE](NOTICE)。
