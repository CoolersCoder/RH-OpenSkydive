# Local VLM Inference Engines on Windows 11 + RTX 4080 SUPER (16GB) for a Computer-Use PoC

Scope: serving VLMs locally (screenshot in, action/coordinates out) with low latency, behind one OpenAI-compatible API that can also route to paid providers. Researched 2026-12-14. Budget: about 20 searches/fetches. Many numbers below come from community posts or research papers, not engine maintainers, and are labeled as such.

## 1. Engine support matrix: models, OS (native / WSL2 / Docker), quantization

### Takeaway
Only llama.cpp (llama-server), Ollama and LM Studio (both built on llama.cpp/GGUF), LMDeploy and ExLlamaV3 are documented as running natively on Windows. vLLM and SGLang are officially Linux-first: on Windows, use WSL2 or Docker Desktop (vLLM is in Docker Model Runner since Dec 2025). Unofficial native Windows vLLM forks also exist. Qwen2.5-VL is supported almost everywhere. Qwen3-VL is in vLLM, llama.cpp (since Oct 2025), Ollama (>=0.12.7) and LM Studio. Qwen2.5-Omni and Qwen3-Omni are in llama.cpp's multimodal path. I found no engine docs that list UI-TARS-1.5 by name. It is a Qwen2.5-VL-7B fine-tune, so it should load wherever Qwen2.5-VL does (inference, see below).

### Cited Findings
**vLLM**
- The official vLLM install docs (v0.18.1) say vLLM does not support Windows natively. They recommend WSL, or community forks such as SystemPanic/vllm-windows. — [vLLM docs v0.18.1 GPU install](https://docs.vllm.ai/en/v0.18.1/getting_started/installation/gpu/)
- The community fork SystemPanic/vllm-windows publishes native Windows releases. Recent releases list NCCL and tensor/pipeline parallelism as experimental. — [SystemPanic/vllm-windows releases](https://github.com/SystemPanic/vllm-windows/releases)
- Other native-Windows vLLM write-ups (2026): [dasroot.net, May 2026](https://dasroot.net/posts/2026/05/run-vllm-natively-windows-without-wsl/), [DEV: Running vLLM natively on Windows](https://dev.to/aivrar/running-vllm-natively-on-windows-4ahm).
- Docker Model Runner gained a vLLM backend on Docker Desktop for Windows (WSL2 backend) on 2025-12-11. Requirements: Docker Desktop >=4.54, NVIDIA GPU with compute capability >=8.0 (RTX 4080 SUPER is Ada, sm_89, so it qualifies). It shipped vLLM 0.12.0 at launch. It only runs models packaged as `-vllm` variants on Docker Hub. — [Docker blog](https://www.docker.com/blog/docker-model-runner-vllm-windows)
- WSL2 vLLM: one author reports about 5-10% overhead versus native and says GPU passthrough "occasionally breaks after Windows updates". Approximate numbers for Qwen3 27B on an RTX 3090: native vLLM BF16 about 72 tok/s, WSL vLLM about 65-70 tok/s, llama.cpp Q4_K_M about 45-55 tok/s, Ollama about 40-50 tok/s. The author says these are "based on community reports", so they are not first-hand measurements. — [DEV, Alan West, May 2026](https://dev.to/alanwest/running-llms-on-windows-native-vllm-vs-wsl-vs-llamacpp-compared-37a9)
- vLLM has a Qwen3-VL model implementation (in the v0.21.0 API docs). — [vLLM qwen3_vl API](https://docs.vllm.ai/en/v0.21.0/api/vllm/model_executor/models/qwen3_vl/)
- vLLM's official Qwen2.5-VL recipe: `vllm serve Qwen/Qwen2.5-VL-7B-Instruct --limit-mm-per-prompt '{"image":2,"video":0}'`. The default context is 128K and the recipe suggests `--max-model-len 65536` to save memory. `--gpu-memory-utilization` defaults to about 0.9. The recipe says BF16 gives the best accuracy. — [vLLM Qwen2.5-VL recipe](https://docs.vllm.ai/projects/recipes/en/stable/Qwen/Qwen2.5-VL.html)
- Qwen3-VL-8B-Instruct-FP8 runs into problems on some NVIDIA hardware in vLLM (Jetson Thor report). This shows that FP8 VLM checkpoints depend on the hardware. — [NVIDIA forums](https://forums.developer.nvidia.com/t/can-not-run-qwen3-vl-8b-instruct-fp8-on-jetson-agx-thor-using-vllm/366086)

**llama.cpp (llama-server + libmtmd)**
- llama.cpp handles multimodal input through libmtmd. `llama-server` exposes an OpenAI-compatible `/chat/completions` endpoint that accepts images. Load with `-hf <repo>`, or with `-m model.gguf --mmproj mmproj.gguf`. The projector is offloaded to the GPU by default (`--no-mmproj-offload` keeps it on the CPU). Some models need `-c 8192` or more. — [llama.cpp docs/multimodal.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md)
- Families that doc lists: Qwen2-VL, Qwen2.5-VL (3B/7B/32B/72B), Qwen2.5-Omni (3B/7B), Qwen3-Omni 30B-A3B (Instruct and Thinking, audio and vision input), Gemma 3/4, InternVL 2.5/3, Pixtral, Mistral Small 3.1, Llama 4 Scout, and others. Qwen3-VL and UI-TARS are **not listed** on that page. — [llama.cpp docs/multimodal.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md)
- Qwen3-VL support was merged anyway in PR #16780 ("model: add support for qwen3vl series", 2025-10-30). Qwen publishes official Qwen3-VL GGUFs (2B/8B/30B-A3B/235B) with separate mmproj files, for use with `llama-mtmd-cli` / `llama-server`. — [Qwen/Qwen3-VL-8B-Thinking-GGUF](https://huggingface.co/Qwen/Qwen3-VL-8B-Thinking-GGUF); [Qwen/Qwen3-VL-30B-A3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen3-VL-30B-A3B-Instruct-GGUF)
- Known bugs: a Qwen3-VL-Embedding GGUF crashes during llama-server warmup ([issue #18910](https://github.com/ggml-org/llama.cpp/issues/18910)). One report describes very slow vision encoding (82 s inside `mtmd_encode_chunk()`) for a Qwen3.5 model ([issue #22582](https://github.com/ggml-org/llama.cpp/issues/22582)). LM Studio has a crash in `libmtmd_encode` with Qwen3-VL ([lmstudio-bug-tracker #1176](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/1176)).
- llama.cpp ships native Windows binaries (`llama-server.exe`, CUDA builds). — [DEV, Alan West](https://dev.to/alanwest/running-llms-on-windows-native-vllm-vs-wsl-vs-llamacpp-compared-37a9)

**Ollama / LM Studio (native Windows apps, GGUF-based)**
- The Ollama library lists `qwen3-vl` (2B to 235B) and requires Ollama >=0.12.7. Local models came after an initial cloud-only release in Oct 2025. One user reported a crash loading a third-party Qwen3-VL GGUF on 0.12.9. — [Ollama library qwen3-vl](https://registry.ollama.ai/library/qwen3-vl); [Ollama blog](https://registry.ollama.ai/blog/qwen3-vl); [HF discussion](https://huggingface.co/yairpatch/Qwen3-VL-30B-A3B-Thinking-GGUF/discussions/3)
- LM Studio offers Qwen3-VL (4B/8B/30B/32B) in GGUF and MLX, with vision and tool use. Image bugs were reported in 0.3.30. — [LM Studio qwen3-vl](https://lmstudio.ai/models/qwen3-vl); [bug #1176](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/1176)
- Ollama runs GGUF only (no safetensors, AWQ or GPTQ). Ollama is about 10-20% slower than raw llama.cpp, and llama.cpp is about 10-25% faster on identical hardware (third-party guide, July 2026). — [DEV complete guide, July 2026](https://dev.to/sreeraj-sreenivasan/the-complete-guide-to-local-llm-inference-tools-in-july-2026-llamacpp-ollama-vllm-sglang-and-4mh1)

**SGLang**
- SGLang supports VLMs including Qwen2.5-VL and Gemma3 and serves them through an OpenAI-compatible vision API. — [SGLang multimodal models](https://docs.sglang.io/docs/supported-models/multimodal_language_models); [SGLang OpenAI vision API](https://docs.sglang.io/docs/basic_usage/openai_api_vision); [SGLang Qwen2.5-VL cookbook](https://lmsysorg.mintlify.app/cookbook/autoregressive/Qwen/Qwen2.5-VL)
- I found no source that confirms native Windows support for SGLang. Treat it as **Linux-only** (WSL2/Docker on Windows).

**LMDeploy**
- LMDeploy's docs say it supports LLM and VLM deployment on both Linux and Windows (CUDA >=11.3). Its supported-models table lists Qwen2.5-VL 3B-72B on the **PyTorch engine** only, with no KV-cache or W8A8 quantization for it. — [LMDeploy docs PDF 0.13.0, May 2026](https://lmdeploy.readthedocs.io/_/downloads/en/stable/pdf/); [Supported models](https://lmdeploy.readthedocs.io/en/latest/supported_models/supported_models.html); [Qwen2.5-VL page](https://lmdeploy.readthedocs.io/en/latest/multi_modal/qwen2_5_vl.html)

**ExLlamaV3**
- ExLlamaV3 supports NVIDIA CUDA on **Linux and Windows** (Turing sm_75 and newer). Its architecture table marks Qwen 2.5 VL as multimodal. — [turboderp-org/exllamav3](https://github.com/turboderp-org/exllamav3)

**TensorRT-LLM**
- TensorRT-LLM is NVIDIA-only. Its precisions include FP8 and NVFP4. Engine compile time is about 15-30 min (third-party guide). — [DEV complete guide, July 2026](https://dev.to/sreeraj-sreenivasan/the-complete-guide-to-local-llm-inference-tools-in-july-2026-llamacpp-ollama-vllm-sglang-and-4mh1)

**Quantization formats by engine (third-party summary, July 2026)**
- GGUF: llama.cpp, Ollama, LM Studio. AWQ: vLLM, SGLang. GPTQ: vLLM. FP8: vLLM, SGLang, TensorRT-LLM. The guide says FP8 is for "Hopper+". That is inaccurate for Ada: RTX 40-series has FP8 tensor cores, and vLLM supports FP8 on sm_89. This correction is my own knowledge, not sourced. EXL3: ExLlamaV3. — [DEV complete guide](https://dev.to/sreeraj-sreenivasan/the-complete-guide-to-local-llm-inference-tools-in-july-2026-llamacpp-ollama-vllm-sglang-and-4mh1)

**Quantization vs grounding accuracy**
- Closest evidence (GUI-Q paper, Nov 2026): with 4-bit weight quantization of UI-TARS-1.5-7B, mean TargetHit is 53.47 at BF16, 33.21 with a naive (ActQuant-style) 4-bit transfer, and 45.76 with their GUI-Q method. Static peak GPU memory drops 49.9-56.2%. So naive 4-bit quantization **costs a lot of grounding accuracy** on GUI agents. — [GUI-Q, arXiv 2611.30170](https://arxiv.org/pdf/2611.30170)
- Full-precision UI-TARS-1.5-7B references: 67.15 accuracy and 445 ms latency in one Phi-Ground table setting ([Phi-Ground](https://arxiv.org/html/2507.23779v1)). The original UI-TARS-7B scores 91.6 on ScreenSpot-v2 ([UI-TARS paper](https://arxiv.org/pdf/2501.12326)). SCREENHAYSTACK finds that UI-TARS-1.5-7B has the broadest "blind zones" of the models tested, with accuracy dropping from 40.9% to 30.6% on some probes ([arXiv 2609.32036](https://arxiv.org/pdf/2609.32036)).
- One author's opinion is that Q5_K_M is "barely distinguishable" from FP16 for most tasks. That is a general LLM claim, not about grounding. — [DEV, Alan West](https://dev.to/alanwest/running-llms-on-windows-native-vllm-vs-wsl-vs-llamacpp-compared-37a9)

### Inferences
- UI-TARS-1.5-7B uses the Qwen2.5-VL architecture, so any engine that supports Qwen2.5-VL (vLLM, SGLang, llama.cpp, LMDeploy, ExLlamaV3) should load it. GGUF conversions on HF are community-made, not official.
- VRAM on 16 GB: a 7B/8B VLM in BF16 is about 15-17 GB of weights alone, which leaves almost no KV cache. Realistic choices are FP8 (vLLM in WSL2, about 8-9 GB), AWQ/GPTQ 4-bit (vLLM), Q8_0 or Q6_K GGUF (llama.cpp), or EXL3 around 6 bpw.
- Given the GUI-Q result, prefer 8-bit (FP8 or Q8_0) over 4-bit for coordinate grounding. Keep the mmproj/vision tower at F16 (llama.cpp mmproj files are usually F16). Validate with a small ScreenSpot-v2/Pro subset at each quant level.

### Gaps
- No official statement found on TensorRT-LLM Windows status (it historically shipped Windows builds, later deprecated) or on its Qwen2.5-VL/Qwen3-VL support.
- No source on ExLlamaV2 VLM support, ExLlamaV3 Qwen3-VL support, or LMDeploy Qwen3-VL support.
- No vLLM or SGLang support status found for Qwen2.5-Omni/Qwen3-Omni (vLLM-Omni not researched).
- No benchmark measures GGUF quant levels (Q4/Q6/Q8) on UI-TARS-1.5 or Qwen3-VL grounding (ScreenSpot).

## 2. Measured speed: TTFT, image encoding, tokens/s, and prefix/KV caching with images

### Takeaway
Hard numbers for this exact setup (1080p screenshot, 7-8B VLM, 4080/4090, by engine) are scarce. The best data point: Qwen2.5-VL-7B on a single RTX 4090 has about 366 ms TTFT (about 149 ms vision encoding + 217 ms prefill) in a research paper's baseline. Prefix caching with images works in vLLM: image hashes are folded into the block hash. A cached block only matches if the text prefix before it is identical too. llama.cpp's prompt cache with multimodal input has had crash bugs.

### Cited Findings
- PACE paper: on one RTX 4090, vanilla Qwen2.5-VL-7B averages 365.89 ms TTFT, split into 148.84 ms vision encoding and about 217 ms LLM prefill. Their token-reduction method cuts encoding to 49.47 ms and TTFT to 116.79 ms. This is a fixed-resolution research setting, not an engine benchmark. — [PACE, arXiv 2608.27206](https://arxiv.org/pdf/2608.27206)
- vLLM recipe benchmarks (4 GPUs, GPU model unstated, 128 prompts, high concurrency): Qwen2.5-VL-7B on VisionArena-Chat had mean TTFT 4,433 ms and TPOT 58.19 ms; Random 8000/1000 had TTFT 10,941 ms and TPOT 41.64 ms. These are throughput-load numbers, not single-user latency. The recipe says to use `--no-enable-prefix-caching` when benchmarking. — [vLLM Qwen2.5-VL recipe](https://docs.vllm.ai/projects/recipes/en/stable/Qwen/Qwen2.5-VL.html)
- RTX 4090 text-only reference: Qwen2.5-7B has 55 ms median TTFT (119 ms p95) on vLLM. — [RunPod best GPU guide 2026](https://www.runpod.io/articles/guides/best-gpu-for-llm-inference)
- DatabaseMart RTX 4090 vLLM offline test: Qwen2.5-VL-7B-Instruct reaches about 579 input tok/s (no TTFT reported). — [DatabaseMart RTX4090 vLLM benchmark](https://www.databasemart.com/blog/vllm-gpu-benchmark-rtx4090)
- UI-TARS-1.5-7B end-to-end latency of 445 ms in a Phi-Ground table setting (hardware per paper). — [Phi-Ground](https://arxiv.org/html/2507.23779v1)
- **vLLM APC with images:** each KV block hash covers the block's tokens and the prefix before it. For multimodal input, the frontend image processor's image hash is included as an "extra hash", because placeholder tokens look identical across images. LoRA IDs and `cache_salt` are included too. Only full blocks are cached. The default hash is sha256 (pickle-based, not reproducible across versions); `sha256_cbor` is the reproducible option. — [vLLM prefix caching design](https://docs.vllm.ai/en/latest/design/prefix_caching.html)
- Even identical images miss the cache when the text before them differs. Position-independent reuse (VLCache, CacheBlend, MPIC) is a research topic, not in mainline engines. — [Visual Cache Reuse, arXiv 2610.25136](https://arxiv.org/pdf/2610.25136); [MPIC, arXiv 2502.01960](https://arxiv.org/pdf/2502.01960)
- **SGLang RadixAttention** reuses KV cache across requests that share a prefix and is on by default. It claims up to 6x in RAG scenarios (vendor/third-party claim). — [DEV complete guide](https://dev.to/sreeraj-sreenivasan/the-complete-guide-to-local-llm-inference-tools-in-july-2026-llamacpp-ollama-vllm-sglang-and-4mh1)
- **llama.cpp prompt cache:** `cache_prompt` (default on) re-evaluates only the unmatched suffix and can make results nondeterministic (secondhand Q&A dataset, [HF](https://huggingface.co/datasets/ping98k/llama-cpp-server-doc-qa/viewer/default/train?p=10)). Slot selection picks a "sufficient" longest-common-prefix match, not the optimal one ([discussion #13606](https://github.com/ggml-org/llama.cpp/discussions/13606)). Issue #17071: llama-server aborted with `GGML_ASSERT(!slot.prompt.tokens.has_mtmd)` when combining `json_schema` + `cache_prompt` + a multimodal model (gemma-3) after a context checkpoint. Resolution not confirmed. — [llama.cpp #17071](https://github.com/ggml-org/llama.cpp/issues/17071)

### Inferences
- Token budget drives latency. Qwen2.5-VL uses 28x28-pixel patches per token after merging, so a native 1920x1080 screenshot is about 2,600-2,700 visual tokens. Cap pixels to cut TTFT and VRAM: vLLM `--mm-processor-kwargs '{"max_pixels": ...}'`, or downscale client-side to about 1280x720 (about 1,200 tokens). Remember to rescale predicted coordinates afterwards. The arithmetic is mine, not sourced.
- On a 4080 SUPER (about 70-80% of 4090 throughput), expect roughly 0.4-0.8 s TTFT for one 720p-1080p screenshot with a 7B VLM in vLLM/FP8. Decode should run around 60-100 tok/s at 8-bit for short action outputs. This is extrapolated from the 4090 data above, not measured.
- For an agent loop, the system prompt and tool schema are a stable prefix, so APC/RadixAttention helps there. Each new screenshot is a new image hash, so the image and everything after it are recomputed. Keep history screenshots in a stable order (append-only) to get prefix hits on older turns.

### Gaps
- No engine-vs-engine (llama.cpp vs vLLM vs ExLlamaV3) TTFT comparison for a 1080p screenshot on 4080/4090 was found. The user should benchmark locally.
- No measured Qwen3-VL-8B or UI-TARS-1.5-7B tok/s figures on 4080-class GPUs were found.
- No authoritative doc on whether llama.cpp's mtmd image chunks are reused by the prompt cache across requests.

## 3. Structured output (JSON schema / grammar) for action outputs

### Takeaway
vLLM and SGLang both offer native structured outputs (JSON schema / constrained decoding) on their OpenAI-compatible endpoints. llama.cpp supports `json_schema`/GBNF grammars, but combining them with multimodal input and prompt caching has caused crashes. UI-TARS and Qwen-VL grounding models are trained on their own text action formats, so forcing JSON may change their behavior.

### Cited Findings
- SGLang: native JSON-schema enforcement, function calling and constrained generation. vLLM: function calling, structured outputs, streaming (third-party summary). — [DEV complete guide](https://dev.to/sreeraj-sreenivasan/the-complete-guide-to-local-llm-inference-tools-in-july-2026-llamacpp-ollama-vllm-sglang-and-4mh1)
- llama-server accepts `json_schema` in requests. Issue #17071 shows a crash when it is used with multimodal input + `cache_prompt`. — [llama.cpp #17071](https://github.com/ggml-org/llama.cpp/issues/17071)
- LM Studio advertises tool use for Qwen3-VL. — [LM Studio qwen3-vl](https://lmstudio.ai/models/qwen3-vl)

### Inferences
- For UI-TARS-1.5, parse its native `Thought: ... Action: click(start_box='(x,y)')` text with a regex adapter instead of constraining it. For Qwen2.5-VL/Qwen3-VL (trained on JSON-style grounding outputs), a light JSON schema (`{"action": enum, "x": int, "y": int, "text": str}`) via vLLM `response_format`/`guided_json` is low-risk.
- Constrained decoding slightly raises per-token overhead. Action outputs are tens of tokens, so the cost is negligible next to image prefill.

### Gaps
- Official vLLM/SGLang structured-output doc pages were not fetched in this pass. Backend names (xgrammar/guidance/outlines) and flag names should be confirmed in the current docs.
- No study found on whether constrained JSON decoding degrades grounding accuracy in GUI VLMs.

## 4. Router layer and paid computer-use tool format differences

### Takeaway
LiteLLM (SDK or proxy) can sit in front of local OpenAI-compatible endpoints (vLLM, llama-server, Ollama) and paid APIs. Its computer-use support is Anthropic-centric (Anthropic, Bedrock, Vertex Claude). Gemini `computer_use` support and OpenAI `computer_use_preview` to Claude mapping are being added through PRs. The three paid computer-use formats differ in coordinate systems (pixels vs 0-1000 normalized), API surface (Messages vs Responses vs generateContent) and action vocabularies. A thin custom adapter that normalizes to one internal action schema is the more robust choice for a PoC.

### Cited Findings
- LiteLLM computer use is officially documented for `anthropic/`, `bedrock/` and `vertex_ai/` (Claude). It accepts the Anthropic tool shape, e.g. `{"type":"computer_20241022","name":"computer","display_width_px":1024,"display_height_px":768,"display_number":0}`, plus `bash`, `text_editor` and `web_search` tools. The capability check is `litellm.utils.supports_computer_use`. The page does not mention OpenAI Responses or Gemini translation. — [LiteLLM computer use docs](https://docs.litellm.ai/docs/completion/computer_use)
- LiteLLM Gemini provider docs show a `computer_use` tool type with `environment` and `excluded_predefined_functions`, example model `gemini-2.5-computer-use-preview-10-2025`. — [LiteLLM Gemini docs](https://docs.litellm.ai/docs/providers/gemini); [litellm-docs gemini.md](https://github.com/BerriAI/litellm-docs/blob/main/docs/providers/gemini.md)
- PR #49743 maps OpenAI's `computer_use_preview` tool to Claude's computer toolset and adds the `computer_20251124` beta header. Unmappable tools return 400, or are dropped when `drop_params` is set. — [LiteLLM PR #49743](https://github.com/BerriAI/litellm/pull/49743)
- PR #49252 flags computer-use support on the Gemini models that Google's docs list. — [LiteLLM PR #49252](https://github.com/BerriAI/litellm/pull/49252)
- **Gemini computer use** returns predefined UI functions (click, type, scroll, ...) with coordinates on a **0-1000 normalized grid**, so the client scales them (`x/1000*screen_width`). It can return several actions in one turn, and unwanted actions go in `excluded_predefined_functions`. The Gemini 2.5 computer-use model was shut down on 2026-07-28. Current docs point to newer models; verify which ones before use. — [Gemini API computer use](https://ai.google.dev/gemini-api/docs/computer-use?authuser=2); [Vertex AI computer use](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/computer-use?authuser=1); [Browserless Gemini CU](https://docs.browserless.io/ai-integrations/computer-use/gemini-computer-use)
- **OpenAI** `computer-use-preview` (snapshot `computer-use-preview-2025-03-11`) is only usable through the **Responses API**. The tool takes `display_width`, `display_height` and `environment` (e.g. "browser"). The model returns `computer_call` items with actions in **pixel coordinates**, and the client replies with `computer_call_output` containing a screenshot. Newer OpenAI guides describe a `computer` tool / `ComputerToolset`. — [OpenAI computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use?site_locale=en); [computer-use-preview model](https://developers.openai.com/api/docs/models/computer-use-preview); [Azure OpenAI computer use](https://learn.microsoft.com/azure/ai-foundry/openai/how-to/computer-use)
- **Anthropic** uses a versioned `computer_YYYYMMDD` tool with `display_width_px`/`display_height_px` via the Messages API plus a beta header (e.g. `computer_20251124`). Actions use pixel coordinates in the declared display space. — [LiteLLM docs](https://docs.litellm.ai/docs/completion/computer_use); [LiteLLM PR #49743](https://github.com/BerriAI/litellm/pull/49743)
- LiteLLM is described as an OpenAI-format gateway for 100+ providers, including vLLM and NVIDIA NIM. — [BerriAI/litellm](https://github.com/BerriAI/litellm)

### Inferences
- Recommended architecture: define an internal `Action` schema (click/double_click/drag/type/key/scroll/wait/done, with absolute pixel coordinates). Each provider adapter does three things:
  - (a) builds the request: a native computer-use tool for Claude/OpenAI/Gemini; plain chat + image + prompt for local VLMs and DashScope Qwen.
  - (b) parses responses: Anthropic `tool_use`, OpenAI `computer_call`, Gemini function calls ×(screen/1000), UI-TARS `start_box` text, Qwen-VL JSON.
  - (c) rescales coordinates from the model's input image size to the real screen.
- LiteLLM is useful for plain chat/vision routing, keys, fallbacks and cost logging across local and paid endpoints. Don't rely on its computer-use translation across providers; parts are still landing via PRs and are Claude-centric.
- OpenRouter is cloud-only, so it can't route to local endpoints. It could cover the paid side, but provider-native computer-use tools generally won't pass through it.
- DashScope (Qwen) offers an OpenAI-compatible mode, so Qwen-VL cloud models can share the local-VLM adapter. This is from my own knowledge; I didn't verify it in this pass.

### Gaps
- Not verified: OpenRouter's handling of provider-native computer-use tools, and DashScope's OpenAI-compatible endpoint and GUI-agent model names (e.g. Qwen3-VL / GUI-Plus) as of Dec 2026.
- Current (Dec 2026) model IDs for OpenAI's GA computer tool and Gemini's computer-use-capable models were not confirmed.

## 5. Practical recommendation for this PoC (Windows 11, RTX 4080 SUPER 16GB)

### Takeaway
**Primary option: llama.cpp `llama-server` (native Windows CUDA build) with Qwen3-VL-8B-Instruct or UI-TARS-1.5-7B at Q8_0 (or Q6_K) + F16 mmproj.** Its strengths are the lowest setup friction, native Windows, an OpenAI-compatible endpoint, and official Qwen GGUFs. **Performance option / fallback: vLLM in WSL2 (or Docker Desktop Model Runner)** with an FP8 or AWQ checkpoint and `max_pixels` capped. It is better for prefix caching with images, structured outputs and throughput. Ollama/LM Studio are fine for quick demos. Pin versions, given the Qwen3-VL image bugs reported in earlier releases.

### Cited Findings
- llama-server: native Windows binary, OpenAI `/chat/completions` with images, `--mmproj` on the GPU by default. — [llama.cpp multimodal.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md)
- Official Qwen3-VL GGUFs with mmproj exist. — [Qwen3-VL-8B GGUF](https://huggingface.co/Qwen/Qwen3-VL-8B-Thinking-GGUF)
- vLLM on Windows: WSL2, or Docker Desktop >=4.54 with a CC >=8.0 GPU. WSL2 costs about 5-10% overhead and passthrough is occasionally fragile. — [Docker blog](https://www.docker.com/blog/docker-model-runner-vllm-windows); [DEV, Alan West](https://dev.to/alanwest/running-llms-on-windows-native-vllm-vs-wsl-vs-llamacpp-compared-37a9)
- vLLM APC handles image hashes correctly. — [vLLM prefix caching](https://docs.vllm.ai/en/latest/design/prefix_caching.html)
- Naive 4-bit quantization hurts UI-TARS-1.5 grounding (53.5 to 33.2 TargetHit). — [GUI-Q](https://arxiv.org/pdf/2611.30170)
- vLLM needs about 16 GB+ VRAM in practice; plan 20-30% headroom over model size (third-party). — [DEV complete guide](https://dev.to/sreeraj-sreenivasan/the-complete-guide-to-local-llm-inference-tools-in-july-2026-llamacpp-ollama-vllm-sglang-and-4mh1)

### Inferences
- Suggested configs:
  - llama.cpp: `llama-server -m Qwen3-VL-8B-Instruct-Q8_0.gguf --mmproj mmproj-F16.gguf -ngl 99 -c 16384 --port 8080`. Downscale screenshots client-side to about 1280x720 and rescale coordinates.
  - vLLM (WSL2): `vllm serve <Qwen3-VL-8B FP8 or UI-TARS-1.5-7B AWQ> --max-model-len 16384 --limit-mm-per-prompt '{"image":3,"video":0}' --gpu-memory-utilization 0.9 --mm-processor-kwargs '{"max_pixels":1003520}'`. APC is on by default in V1.
- Keep the vision encoder off the CPU. Close GPU-heavy apps, since the Windows desktop compositor itself uses about 0.5-1 GB of VRAM.
- Avoid SGLang and TensorRT-LLM for this PoC. SGLang is Linux-only. TensorRT-LLM has heavy build steps and unclear Windows/VLM status. ExLlamaV3 (native Windows, EXL3) is a promising third option for Qwen2.5-VL/UI-TARS, but its Qwen3-VL support is unverified.
- Measure first: TTFT and end-to-end step latency on 20 real screenshots for (llama.cpp Q8_0) vs (vLLM FP8 in WSL2), plus ScreenSpot-v2 subset accuracy, before committing.

### Gaps
- No first-hand 4080 SUPER measurements exist in the sources. All latency expectations above are extrapolations.
- Availability of official FP8/AWQ checkpoints for UI-TARS-1.5-7B and Qwen3-VL-8B was not verified in this pass.
