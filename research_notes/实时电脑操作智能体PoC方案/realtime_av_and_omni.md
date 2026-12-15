# Real-time voice/video stacks and omni (audio+video) models for a "talk while it acts" computer-use agent

Scope: as of 2026-12-14. Target: Windows 11, RTX 4080 SUPER 16GB, local models preferred. 21 tool calls were used. Where a claim comes from my prior knowledge rather than a source fetched this session, it is labelled "(unverified, prior knowledge)" and kept under Inferences or Gaps.

## 1. LiveKit Agents vs Pipecat (architecture, turn detection, interruption, video, local plugins, Windows, latency, licenses; is WebRTC needed?)

### Takeaway
Both frameworks are Python STT->LLM->TTS (or speech-to-speech) pipelines with VAD, model-based end-of-turn detection, barge-in and video-frame injection. Pipecat has more first-party local plugins: faster-whisper STT, Kokoro and Piper TTS, Ollama LLM, a Smart Turn v3 ONNX turn model that runs on CPU in about 12 ms, and both WebSocket and serverless SmallWebRTC transports. LiveKit is built around a room/SFU model and has a stronger hosted turn detector. For one desktop machine, a local pipeline (mic -> VAD -> STT -> LLM -> TTS -> speaker, plus a screen-capture thread) is enough. WebRTC is only worth it for echo cancellation and remote or browser clients.

### Cited Findings
**Pipecat local plugins and transports**
- Pipecat's service catalog lists these local-capable services: Whisper STT (`pipecat-ai[whisper]`), Moonshine STT, Kokoro TTS (`pipecat-ai[kokoro]`), Piper TTS (`pipecat-ai[piper]`), XTTS-vLLM (community; the old XTTS service is deprecated), the Ollama LLM, Moondream vision, SmolVLM (community) and Silero VAD (built in). Its transports are SmallWebRTC, Daily, LiveKit and WebSocket. — [Pipecat supported services](https://docs.pipecat.ai/server/services/supported-services)
- Pipecat's `WhisperSTTService` "Uses Faster Whisper for efficient local transcription on CPU or CUDA devices" (device `cpu`/`cuda`/`auto`; default model `DISTIL_MEDIUM_EN`; `LARGE_V3_TURBO` is available). `WhisperSTTServiceMLX` is for Apple Silicon only. Both are **segmented, not streaming**: they extend `SegmentedSTTService` and "process complete audio segments after VAD detects the user has stopped speaking." — [Pipecat Whisper STT docs](https://docs.pipecat.ai/server/services/stt/whisper)
- The catalog page has no dedicated vLLM/OpenAI-compatible entry, only the OpenAI service. It does not say whether that service accepts a custom base_url. — [Pipecat supported services](https://docs.pipecat.ai/server/services/supported-services)

**Pipecat turn detection (Smart Turn)**
- Smart Turn v3 is about 8 MB (int8) and does CPU inference "in as little as 12ms". Daily reports a 100x speedup over v2 on an AWS c8g.medium. — [Daily blog: Smart Turn v3](https://www.daily.co/blog/announcing-smart-turn-v3-with-cpu-inference-in-just-12ms/); [Daily blog: v3.1](https://www.daily.co/blog/improved-accuracy-in-smart-turn-v3-1/)
- `LocalSmartTurnAnalyzerV3` runs locally via ONNX with a bundled model. The repo reports about 65 ms on a standard Pipecat Cloud 1x instance. — [pipecat-ai/smart-turn GitHub](https://github.com/pipecat-ai/smart-turn); [Smart Turn overview](https://docs.pipecat.ai/server/utilities/turn-detection/smart-turn-overview)

**LiveKit turn detection**
- LiveKit's text turn detector is based on Qwen2.5-0.5B-Instruct (396 MB on disk). It takes about 50-160 ms per turn on CPU and uses less than 500 MB of RAM. It covers 14 languages, including Chinese, and Silero VAD is recommended alongside it. A multimodal (audio-aware) turn detector `v1-mini` uses about 310-340 MB per loaded copy and covers 14 languages including Chinese. With it, the endpointing defaults drop to min_delay 0.3 s and max_delay 2.5 s (from 0.5 s and 3.0 s). If no prediction arrives within about 1 s, the turn is committed anyway. The full `v1` runs only on hosted LiveKit Inference. — [LiveKit turn detector docs](https://docs.livekit.io/agents/build/turns/turn-detector/)
- License: the text turn detector and `v1-mini` are under the "LiveKit Model License", not Apache. — [LiveKit turn detector docs](https://docs.livekit.io/agents/build/turns/turn-detector/)

**LiveKit video input**
- In LiveKit Agents, "Only the single most recently published video track is used" (camera or screen share). With realtime models, the agent "samples one frame per second while the user speaks and one frame every three seconds otherwise", and this is configurable via `video_sampler` on `AgentSession`. Live video frames are resized to 1024x1024 JPEG. For an STT-LLM-TTS pipeline, the documented pattern keeps the latest frame from a `VideoStream` and appends it as `ImageContent` in `on_user_turn_completed`, so at most one frame goes in per user turn. `inference_width`/`inference_height` resize the frame while keeping the aspect ratio. — [LiveKit Agents video docs](https://docs.livekit.io/agents/multimodality/vision/video.md); [LiveKit vision overview](https://docs.livekit.io/agents/build/vision/)

### Inferences
- **Is WebRTC needed? No, not for a single-machine PoC.** Both frameworks' value is orchestration: VAD, turn detection, interruption (cancelling in-flight LLM/TTS when the user speaks), and frame aggregation. Pipecat can run with a non-WebRTC transport: WebSocket is listed, and a LocalAudioTransport exists (unverified, prior knowledge: `pipecat.transports.local.audio` using PyAudio; it was not on the catalog page). LiveKit Agents assumes a LiveKit room (an SFU server, or `livekit-server --dev` locally), which adds a server process. On one Windows box, WebRTC's practical benefit is built-in acoustic echo cancellation (AEC). Without AEC, the agent's own TTS coming out of speakers will trigger VAD barge-in. Use a headset, or enable AEC (WebRTC APM / SmallWebRTC in a browser tab) if speakers are used.
- **Recommendation:** Pipecat with SmallWebRTC (browser tab as mic/speaker with AEC, serverless peer connection) or LocalAudioTransport plus a headset, Silero VAD and Smart Turn v3. Use the faster-whisper large-v3-turbo on CUDA for STT, Kokoro for TTS (82M parameters, very light; unverified, prior knowledge), and the LLM through an OpenAI-compatible endpoint (Ollama, or vLLM/llama.cpp server). Screen frames are pushed as image frames, sampled at about 1 fps plus a fresh capture at turn end, which mirrors LiveKit's 1 fps / 0.33 fps default.
- Because Pipecat's Whisper is segmented, STT latency adds roughly one transcription pass after end-of-speech. On a 4080 with large-v3-turbo this should be well under 300 ms for short utterances (estimate, not measured).
- The 16 GB VRAM budget is shared: STT (about 1.5-3 GB for turbo at fp16/int8) + TTS (<1 GB for Kokoro) + VLM/LLM. That leaves about 10-12 GB for the main model (estimate).
- Licenses (unverified, prior knowledge): Pipecat is BSD-2-Clause and livekit/agents is Apache-2.0. Kokoro weights are Apache-2.0. Piper is MIT (the original rhasspy repo was archived and moved to OHF-Voice/piper1-gpl, which is GPL). Check the Piper license before shipping.
- Windows (unverified, prior knowledge): both are pure Python plus pip wheels and generally run on native Windows. faster-whisper (CTranslate2) has Windows CUDA wheels. vLLM does not run natively on Windows (see section 3), so LLM serving should use Ollama/llama.cpp on Windows, or vLLM inside WSL2 exposed on localhost.

### Gaps
- I found no official, comparable end-to-end voice-to-voice latency for either framework with local models. Commonly quoted targets of about 500-800 ms were not verified this session.
- I did not fetch LiveKit's interruption docs (min_interruption_duration, false-interruption resume) or Pipecat's interruption strategy docs, so their behaviour is not cited.
- Official Windows support statements and license files were not fetched for either repo.
- whisper.cpp and CosyVoice plugins: not listed in the Pipecat catalog page. Their LiveKit plugin availability was not checked.

## 2. Open omni models (Qwen2.5-Omni, Qwen3-Omni, Qwen3.5-Omni, MiniCPM-o): streaming A/V input, speech output, sizes, VRAM, 16 GB fit, latency

### Takeaway
MiniCPM-o 4.5 (9B) is the only open omni model that is explicitly full-duplex audio+video streaming and has a documented path to 16 GB: int4 at about 11 GB, GGUF/llama.cpp-omni needing 12 GB of NVIDIA memory, and Ollama. Qwen2.5-Omni-3B/7B only fit 16 GB in quantized form with short video. Qwen3-Omni-30B-A3B needs about 17-25 GB even at 4-bit, so it does not fit a 4080 SUPER. The newer Qwen3.5/3.8-Omni are mainly API-only.

### Cited Findings
**MiniCPM-o 4.5 (OpenBMB)**
- 9B total, built end-to-end on SigLip2 (vision), Whisper-medium (audio in), Qwen3-8B (LLM) and CosyVoice2 (speech out). It can "process real-time, continuous video and audio input streams simultaneously" while generating text and speech concurrently, so it is full-duplex. Video goes up to 10 fps, and the model decides whether to speak at 1 Hz. — [MiniCPM-o 4.5 model card](https://huggingface.co/openbmb/MiniCPM-o-4_5)
- Efficiency table (hardware not stated): bf16 has 0.6 s TTFT, 154.3 tok/s and 19.0 GB; int4 has 0.6 s TTFT, 212.3 tok/s and 11.0 GB. The PyTorch full demo needs at least 28 GB of GPU memory. llama.cpp-omni needs 12 GB of NVIDIA GPU memory, or 16 GB RAM on Apple M3/M4/M5 for half-duplex. Int4 and GGUF come in 16 sizes, with llama.cpp and Ollama support. vLLM and SGLang are listed. License is Apache-2.0. The tech report is arXiv 2604.27393 (Apr 30, 2026), and a realtime web demo was announced 2026-02-06. — [MiniCPM-o 4.5 model card](https://huggingface.co/openbmb/MiniCPM-o-4_5)
- vLLM-Omni lists "MiniCPM-o 4.5" among its supported omni models. — [vllm-omni GitHub](https://github.com/vllm-project/vllm-omni)

**Qwen2.5-Omni (3B / 7B)**
- Thinker-Talker architecture with TMRoPE (Time-aligned Multimodal RoPE) for syncing video and audio. It supports "chunked input and immediate output" and streaming text+speech. Apache-2.0. The 7B repo shows "11B params" in safetensors. — [Qwen2.5-Omni-7B model card](https://huggingface.co/Qwen/Qwen2.5-Omni-7B)
- Theoretical minimum GPU memory (BF16, flash-attn 2), with real usage "typically at least 1.2 times higher" — [Qwen2.5-Omni-7B model card](https://huggingface.co/Qwen/Qwen2.5-Omni-7B):

  | Model | 15 s video | 30 s | 60 s |
  |---|---|---|---|
  | 3B BF16 | 18.38 GB | 22.43 GB | 28.22 GB |
  | 7B BF16 | 31.11 GB | 41.85 GB | 60.19 GB |

**Qwen3-Omni-30B-A3B**
- MoE Thinker-Talker with AuT audio encoder and a multi-codebook talker "that drives latency to a minimum". 119 text languages, 19 speech-input languages, 10 speech-output languages. Apache-2.0. The card gives no first-packet latency number. vLLM is strongly recommended, but the vLLM serve path "currently only supports the thinker model". Evaluation uses fps=2. — [Qwen3-Omni-30B-A3B-Instruct card](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct)
- BF16 theoretical minimum memory: Instruct needs 78.85 GB for a 15 s video, 88.52 GB for 30 s, 107.74 GB for 60 s and 144.81 GB for 120 s. `disable_talker()` saves about 10 GB. — [Qwen3-Omni-30B-A3B-Instruct card](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct)
- Quantized: a community AWQ INT4 build is about 17 GB, with a stated minimum of 20 GB VRAM (64 GB for bf16). — [AMD ROCm Qwen3-Omni guide](https://huggingface.co/AMD-PAVS-AI/qwen3_omni); see also [cpatonn AWQ-4bit](https://huggingface.co/cpatonn/Qwen3-Omni-30B-A3B-Instruct-AWQ-4bit). The vLLM blog says AutoRound W4A16 cut it from 66 GB to 25 GB. — [vLLM blog: AutoRound](https://vllm.ai/blog/2026-06-02-vllm-omni-autoround). These sources conflict (17 GB vs 25 GB depending on the quantization recipe), and both are above a 16 GB budget once the KV cache and vision encoder are included.

**Qwen3.5-Omni / Qwen3.8-Omni**
- Qwen3.5-Omni was announced around 2026-03-30 (tech report arXiv 2604.15804). The Decoder reported that weights were not released and access was API only. Other outlets say only a "Light" variant is open-weight (Apache-2.0) while Plus and Flash stay API-only. — [The Decoder](https://the-decoder.com/?p=33841); [arXiv 2604.15804](https://arxiv.org/abs/2604.15804); [Digital Applied](https://www.digitalapplied.com/blog/qwen-3-5-omni-omnimodal-256k-113-languages-guide); [awesomeagents.ai](https://awesomeagents.ai/models/qwen-3-5-omni/). These conflict and could not be confirmed on HF directly.
- Qwen3.8-Omni-Flash-Realtime exists as an API model (see section 5).

### Inferences
- For a 16 GB card, the realistic open omni choices are: (a) MiniCPM-o 4.5 int4/GGUF (about 11-12 GB), which leaves little room for anything else, so the omni model would also do STT/TTS; (b) Qwen2.5-Omni-3B quantized with short frame windows. Qwen2.5-Omni-7B at 4-bit may squeeze in with very short video context. That is an estimate; I found no official figure.
- Omni models are tuned for natural-video and audio chat. For a computer-use agent, screen text and UI grounding matter more. A dedicated GUI/VLM model for actions plus a light pipeline (STT/TTS) for conversation is likely more reliable than an omni model doing both. Treat the omni model as an optional "conversational presence" layer.
- Qwen3-Omni on 16 GB: not feasible locally with vLLM. A llama.cpp GGUF Q4 (third-party estimate about 19 GB) with CPU offload of MoE experts might run slowly. This is not verified, and llama.cpp support for its audio output (talker) is unknown.

### Gaps
- No measured end-to-end voice latency on RTX 40-series for any omni model. The MiniCPM-o 0.6 s TTFT does not state its hardware.
- Whether Qwen3.5-Omni-Light weights are downloadable, and their size and VRAM, are unconfirmed.
- Other open omni models (Baichuan-Omni-1.5, Ming-Omni, VITA-1.5, Step-Audio 2, Kimi-Audio, Moshi) were not researched this session.

## 3. vLLM-Omni: what it is, status, streaming video, incremental prefill, platforms

### Takeaway
vLLM-Omni is the vLLM project's Apache-2.0 framework for omni-modality and non-autoregressive models (Qwen3-Omni, MiniCPM-o 4.5, TTS, diffusion). It is active, at v0.34.0 in Nov 2026, with full-duplex realtime serving, server VAD and newly mentioned "realtime video streaming". It is Linux-only: not native on Windows, so a 4080 desktop would need WSL2, which is not documented. Its published Qwen3-Omni benchmarks use three GPUs.

### Cited Findings
- It is "A framework for efficient model inference with omni-modality models", extending vLLM to text, image, audio, video and action data, and to non-autoregressive models such as DiTs. Listed omni examples are "Qwen3-Omni, MiniCPM-o 4.5, Cosmos3, HunyuanImage, BAGEL". Apache-2.0. About 8.4k stars and 5,149 commits. — [vllm-omni GitHub](https://github.com/vllm-project/vllm-omni)
- Release history: v0.34.0 (2026/11) is "aligned with vLLM 0.34.0 and requiring Model Runner V2" and mentions "realtime video streaming". v0.32.0 added server VAD for realtime requests. The project has a realtime full-duplex serving feature with "streaming audio input and output". v0.24.0 brought "broad CUDA/ROCm/XPU/NPU support". — [vllm-omni GitHub](https://github.com/vllm-project/vllm-omni)
- Platforms: the GPU install page says it is "currently not natively supported on Windows". It requires Python 3.12, CUDA 13 wheels that "require a CUDA 13 compatible driver", and compute capability ≥7.5. The page does not mention WSL. — [vLLM-Omni GPU installation](https://docs.vllm.ai/projects/vllm-omni/en/stable/getting_started/installation/gpu/). Source builds use CUDA 13.2 wheels and Torch 2.14. — [vLLM-Omni installation](https://docs.vllm.ai/projects/vllm-omni/en/latest/getting_started/installation/)
- Qwen3-Omni serving is staged as Thinker (AR multimodal understanding and text) -> Talker (RVQ codec codes) -> Code2Wav (waveform). "Async chunk" handoff lets Code2Wav emit audio after a few codec frames. At concurrency 64, audio TTFP fell from 5884 ms (batch baseline) to about 631 ms, with RTF 0.47 and 11.3 req/s. A long-context single request went from 3197 ms to 1796 ms audio TTFP and RTF from 0.71 to 0.28. The benchmark ran each stage on its own GPU (3 GPUs, model not stated). Requests use `/v1/chat/completions` with `modalities: ["text","audio"]`. Streaming input and chunked prefill are not discussed. — [vLLM blog: Qwen3-Omni in vLLM-Omni](https://vllm.ai/blog/2026-07-01-qwen3-omni-optimization)

### Inferences
- On the target box, vLLM-Omni would need WSL2 with CUDA passthrough. That is likely workable because WSL2 supports CUDA, but it is undocumented by vLLM-Omni, and a CUDA 13-capable Windows driver is required. Its flagship model, Qwen3-Omni, does not fit 16 GB. MiniCPM-o 4.5 via vLLM-Omni in WSL2 is the only plausible local combination, and llama.cpp-omni/Ollama on native Windows is simpler.
- I found no "incremental prefill of streaming video" documentation. The v0.34.0 "realtime video streaming" note is the only signal, so it should be treated as new and unproven.

### Gaps
- Details of the realtime duplex API protocol (WebSocket vs HTTP, frame format and fps for video) were not fetched.
- WSL2 compatibility reports were not found.

## 4. Streaming video understanding techniques (chunked prefill, KV reuse, pruning, frame rates)

### Takeaway
The standard recipe is to encode each new frame or clip once and append its KV to a cache (chunk-wise incremental prefill), keep a sliding or retrieval-based window (ReKV-style), compress or prune redundant visual tokens, and decouple a lightweight "should I respond?" decision from heavy generation (VideoLLM-online, Dispider). Production APIs sample at ≤1-2 fps, while research systems run at 5-15 fps on large GPUs.

### Cited Findings
- **VideoLLM-online (CVPR 2024)**: a streaming EOS objective lets the model stay silent until a response is warranted. The 7B model runs at >10 FPS on an A100 for 5-minute Ego4D clips, about 5-10 FPS on an RTX 3090 and 10-15 FPS on an A100, parallelizing video encoding, frame forwarding and response generation. — [CVPR paper](https://openaccess.thecvf.com/content/CVPR2024/html/Chen_VideoLLM-online_Online_Video_Large_Language_Model_for_Streaming_Video_CVPR_2024_paper); [showlab/videollm-online GitHub](https://github.com/showlab/videollm-online); [arXiv 2406.11816](https://arxiv.org/abs/2406.11816v1)
- **Dispider (arXiv 2501.03218)** disentangles perception, decision and reaction into asynchronous modules, so the model can keep perceiving while responding. The authors argue a single LLM (VideoLLM-online) cannot do both. It beats VideoLLM-online on StreamingBench (temporal grounding, proactive response, multi-step reasoning). — [Dispider arXiv](https://arxiv.org/html/2501.03218v1); [survey arXiv 2512.00891](https://arxiv.org/pdf/2512.00891)
- **StreamAgent (arXiv 2508.01875)** "encodes each video clip into key-value cache via chunk-wise incremental prefill". — [StreamAgent](https://arxiv.org/html/2508.01875v3)
- **ReKV (Di et al., 2025)** is the standard sliding-window KV retrieval baseline. **TaRo** reuses top-ranked KV entries across time for 1.37-3.58× LLM-prefill speedup over ReKV. — [TaRo arXiv 2611.35568](https://arxiv.org/pdf/2611.35568)
- **V-Rex** argues that iterative prefill, not decode, is the dominant bottleneck in streaming video LLMs, and that methods like InfiniGen only act during generation. — [V-Rex arXiv 2512.12284](https://arxiv.org/html/2512.12284v1)
- **CodecSight** uses video-codec signals (motion and residuals) to choose which tokens to refresh versus reuse in KV, which approximates full recompute. — [CodecSight arXiv 2604.06036](https://arxiv.org/pdf/2604.06036)
- **LiveVLM** uses a streaming-oriented KV cache with retrieval. — [LiveVLM arXiv 2505.15269](https://arxiv.org/pdf/2505.15269). "Decouple and Cache" builds a compact KV that avoids sliding-window recompute. — [arXiv 2605.01858](https://arxiv.org/pdf/2605.01858). "Cache Locally, Recompute Selectively" — [arXiv 2610.29229](https://arxiv.org/pdf/2610.29229). Hierarchical token compression for streaming video LLMs — [arXiv 2512.00891](https://arxiv.org/pdf/2512.00891).
- Frame rates in practice: Gemini Live accepts JPEG at ≤1 FPS ([Gemini Live API docs](https://aistudio.google.com/docs/live-api)). LiveKit samples 1 fps while the user speaks and 1 frame per 3 s otherwise ([LiveKit video](https://docs.livekit.io/agents/multimodality/vision/video.md)). Qwen3-Omni evaluation uses fps=2 ([Qwen3-Omni card](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct)). MiniCPM-o 4.5 handles up to 10 fps with a 1 Hz speak decision ([MiniCPM-o 4.5 card](https://huggingface.co/openbmb/MiniCPM-o-4_5)).

### Inferences
- For screen streams, most frames are near-identical. Cheap pixel diffing or dirty-rect change detection before sending a frame is the desktop analogue of CodecSight, and can cut sent frames by an order of magnitude. Practical policy: send a frame on significant change, on each user turn end, and after each agent action, with a 0.2-1 fps cap.
- On a local llama.cpp/vLLM server, prefix caching gives KV reuse cheaply if the prompt is append-only: system prompt + history + new frame appended at the end. Inserting or removing earlier frames invalidates the cache, so evict older frames in blocks rather than one at a time.
- A Dispider-style split maps well onto "talk while it acts". A fast conversation loop (STT/LLM/TTS) runs in parallel with a slower action loop (VLM + computer-use executor), joined by a shared state/event bus, so speech never blocks on action inference.

### Gaps
- StreamingVLM (and StreamingLLM attention-sink applied to video) could not be found in searches, so it is not cited.
- No paper measured screen-recording (UI) streams specifically. All benchmarks are on natural or egocentric video.

## 5. Paid realtime references: OpenAI Realtime, Gemini Live, Qwen-Omni realtime (latency, price)

### Takeaway
All three offer WebSocket (some also WebRTC) speech-to-speech with barge-in and image or video frames. Qwen3.8-Omni-Flash-Realtime is far cheaper ($0.93 in / $1.87 out per 1M audio tokens, Singapore) than OpenAI gpt-realtime-2.1 ($32 / $64). Gemini Live caps video at 1 JPEG frame per second. None publish a hard latency SLA in the pages fetched.

### Cited Findings
- **OpenAI**: gpt-realtime-2.1 audio is $32 input / $0.40 cached / $64 output per 1M tokens, text is $4 / $24, and image input is $5. gpt-realtime-2.1-mini audio is $10 / $20, text is $0.60 / $2.40 and image is $0.80. User audio is 1 token per 100 ms, and assistant audio is 1 token per 50 ms. — [OpenAI pricing](https://developers.openai.com/api/docs/pricing); [Realtime costs guide](https://developers.openai.com/docs/guides/realtime-costs); [gpt-realtime model page](https://developers.openai.com/api/docs/models/gpt-realtime). Older model pages list slightly different text output prices ($16 vs $24), so verify on the live page.
- Implied cost: 1 h of user speech is 36k tokens, about $1.15 at $32/M. 1 h of agent speech is 72k tokens, about $4.61 at $64/M. Context re-billing per turn is extra. (This is arithmetic on the cited rates.)
- **Gemini Live API**: stateful WSS WebSocket. Image input is "JPEG <= 1FPS". Audio output is 16-bit PCM 24 kHz. Users can barge in, and "proactive audio" controls when the model responds. Client-to-server mode connects the frontend directly. The model id seen is "gemini-4-live". — [Gemini Live API docs](https://aistudio.google.com/docs/live-api)
- **Qwen3.8-Omni-Flash-Realtime (Alibaba Model Studio)**: input is text, streaming audio and video (continuous image frames). Output is text and audio. Access is via WebSocket, WebRTC or AOQ. It supports voice interruption, function calling, web search and remote MCP. Context is 196,608 input tokens, with audio history up to 100 turns / 600 s and video history up to 50 turns / 240 s (older history auto-dropped). Price per 1M tokens: audio input $0.848 (Beijing) / $0.93 (Singapore), audio output $1.696 / $1.87, text/image/video input $0.212 / $0.23, and text output $0.636 / $0.70. Limits are 60 RPM and 2M TPM, and Singapore has a 1M free tokens quota for 90 days. — [Alibaba: qwen3.8-omni-flash-realtime](https://alibabacloud.com/help/en/model-studio/qwen3-8-omni-flash-realtime)
- Qwen3.5-Omni-Flash-Realtime audio input is listed at $3.71 (Beijing) / $4.5 (Singapore) per 1M. For the older Qwen3-Omni-Flash-Realtime, only a third-party aggregator figure ($0.52 in / $4.57 out per 1M) was found. — [Alibaba: qwen3.5-omni-flash-realtime](https://www.alibabacloud.com/help/en/model-studio/qwen3-5-omni-flash-realtime); [CloudPrice](https://cloudprice.net/models/qwen3-omni-flash-realtime) (aggregator, lower reliability)

### Inferences
- For a PoC, Qwen3.8-Omni-Flash-Realtime (WebRTC, video frames, function calling) is a cheap cloud baseline to benchmark the local stack against. Its 240 s video-history cap suggests sending sparse key frames rather than continuous video.
- Function calling in realtime APIs makes the "talk while acting" pattern possible: the voice model emits tool calls to a separate computer-use executor and keeps talking.

### Gaps
- No vendor-published latency numbers (time to first audio) were found for OpenAI, Gemini Live or Qwen realtime in the fetched pages.
- Gemini Live pricing, session duration limits with video, and the exact model list were not on the fetched page.
- OpenAI Realtime video support: only image input pricing was confirmed. Continuous video streaming was not confirmed.
