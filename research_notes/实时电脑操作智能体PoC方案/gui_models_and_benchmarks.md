# Local GUI Grounding / Computer-Use Agent Models and Benchmarks (as of 2026-12-14)

Target: Windows 11, RTX 4080 SUPER 16GB, a local "eyes and hands" model for a real-time computer-use PoC.

Freshness warnings (read first):
- The field moved very fast between 2025 and 2026. Many 2025 models from the original question list (OS-Atlas, ShowUI, UGround, Aguvis, OmniParser v2, GUI-Actor, UI-TARS-1.5-7B, GTA1-7B, OpenCUA-7B) are now **well behind** 2026 open models built on Qwen3-VL / Qwen3.5. Use their numbers only as historical baselines.
- OSWorld-Verified is close to saturation at the top (around 78-86% claimed in 2026, against a human figure of about 72%). OSWorld 2.0 (June 2026) is the new hard benchmark.
- Many 2026 leaderboard numbers come from aggregators (steel.dev, llm-stats, benchlm) and are vendor self-reported. Several frontier model names on those aggregators ("Claude Mythos", "Claude Fable 5", "Qwen3.8-Max", "GPT-6 Astra") could not be checked against primary sources here. Treat them as unverified.

---

## Q1. Which models are strongest at each size? (comparison table)

### Takeaway
For a 16GB GPU in December 2026, the strongest open options are **Holo3.1-4B/9B** (Apache 2.0, Qwen3.5-based, GGUF available, made for local use), **GUI-Owl-1.5-4B/8B-Instruct** (Qwen3-VL-based, OSWorld-Verified 48-52%, ScreenSpot-Pro 67-71%) and **MAI-UI-2B/8B** (Apache 2.0). The best open model overall, **Holo3/3.1-35B-A3B** (77.8-80% OSWorld-Verified, Apache 2.0), fits only as Q4 with CPU offload of the MoE experts. Plain Qwen3-VL-8B is a solid general base (ScreenSpot-Pro 54.6) but trails the GUI fine-tunes. UI-TARS-1.5-7B and the 2025 grounders are now outdated.

### Master comparison table
Scores are vendor or paper self-reports unless noted. SS = ScreenSpot, SS-Pro = ScreenSpot-Pro, OSW-V = OSWorld-Verified, AW = AndroidWorld, WAA = WindowsAgentArena. A dash means not reported in the sources consulted. The VRAM columns are **my estimates** (weights only, plus about 1-2GB for activations, the vision encoder and KV cache at 1-3 images). They are not vendor figures; see the Q3 inferences.

| Model (org, date) | Params | License | Base | SS-v2 | SS-Pro | OSW / OSW-V | AW | WAA | Est. VRAM FP16 / 8-bit / 4-bit | Quantized builds | Fit on 16GB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Holo3.1-35B-A3B** (H Co., Jun 2026) | 35B total / 3B active MoE | Apache 2.0 (Holo3-35B-A3B card) | Qwen3.5-35B-A3B | – | chart only | OSW 80.0 (BF16); 77.8 (FP8/NVFP4) | 79.3 | – | ~70 / ~36 / ~20GB | FP8, NVFP4, Q4 GGUF (official) | Only Q4 with expert offload to CPU RAM (llama.cpp); slower |
| **Holo3-35B-A3B** (H Co., Mar 2026) | 35B/3B MoE | Apache 2.0 | Qwen3.5-35B-A3B | – | image only | OSW-V 77.8 | 67 | – | same | 9 community quants | Same as above |
| Holo3-122B-A10B (H Co., Mar 2026) | 122B/10B MoE | paid tier / API | – | – | – | OSW-V 78.85 | – | – | – | – | No |
| **Holo3.1-9B** (Jun 2026) | 9B | Apache 2.0 | Qwen3.5 family | – | chart only | – | ~71-72 | – | ~18 / ~10 / ~6GB | 6 quants (GGUF etc.) | **Yes at 8-bit or 4-bit** |
| **Holo3.1-4B** (Jun 2026) | 4B | Apache 2.0 (per family) | Qwen3.5 family | – | chart only | – | ~71-72 | – | ~9 / ~5 / ~3GB | yes | **Yes, even at FP16** |
| Holo3.1-0.8B (Jun 2026) | 0.8B | Apache 2.0 (per family) | Qwen3.5-0.8B | – | chart only | – | – | – | ~2GB | yes | Yes (a fast pre-filter or grounder candidate) |
| Holo2-4B (H Co., late 2025) | 4B | Apache 2.0 | Qwen3-VL-4B-Thinking | 93.2 | 57.2 | OSW 37.7 | 64.6 | – | ~9 / 5 / 3GB | 6 quants | Yes |
| Holo2-8B | 8B | Apache 2.0 | Qwen3-VL-8B | – | – (loc avg 78.0) | (nav avg 55.7) | – | – | ~17 / 9 / 5.5GB | yes | Yes at 8/4-bit |
| Holo2-30B-A3B | 30B/3B MoE | research-only | Qwen3-VL-30B-A3B | – | – (loc avg 81.9) | (nav avg 59.6) | – | – | ~60 / 32 / 18GB | – | Offload only |
| Holo1.5-3B / 7B / 72B (Sep 2025) | 3B / 7B / 72B | Qwen research lic. / **Apache 2.0** / non-commercial | Qwen2.5-VL | – | 51.5 / 57.9 / 63.3 | 7B nav avg 32.1 | – | – | 7B: ~16 / 8 / 5GB | community GGUF | 3B and 7B yes |
| **GUI-Owl-1.5-2B-Instruct** (Tongyi, Feb 2026) | 2B | "open-sourced" (license not stated in paper) | Qwen3-VL | 89.7 | 57.8 (70.4 w/ zoom) | OSW-V 43.5 | 67.9 | 25.8 | ~5 / 3 / 2GB | – | Yes |
| **GUI-Owl-1.5-4B-Instruct** | 4B | as above | Qwen3-VL | 93.2 | 66.8 (75.6 zoom) | OSW-V 48.2 | 69.8 | 29.4 | ~9 / 5 / 3GB | – | **Yes at FP16** |
| **GUI-Owl-1.5-8B-Instruct** | 8B | as above | Qwen3-VL | 93.7 | 71.1 (77.8 zoom) | OSW-V 52.3 | 69.0 | 31.7 | ~17 / 9 / 5.5GB | – | **Yes at 8-bit** |
| GUI-Owl-1.5-8B-Thinking | 8B | as above | Qwen3-VL | 93.2 | 57.6 (72.5) | OSW-V 52.9 | 71.6 | 35.1 | same | – | Yes 8-bit (thinking adds output tokens, so it is slower) |
| GUI-Owl-1.5-32B-Instruct | 32B | as above | Qwen3-VL | 95.3 | 72.9 (80.3) | OSW-V 56.5 | 69.8 | 44.8 | ~66 / 34 / 19GB | – | No (only with heavy offload) |
| **MAI-UI-2B / 8B** (Tongyi, Dec 2025) | 2B / 8B (also 32B, 235B-A22B) | Apache 2.0 (2B, 8B) | Qwen3-VL | – | 2B: 57.4 or 52.0; 8B: 65.8 or 60.1 (sources conflict) | – | 2B 49.1, 8B 70.7, 32B 73.3, 235B 76.7 | – | 8B ~17 / 9 / 5.5GB | – | Yes |
| UI-Venus-1.5-8B / 30B-A3B (Ant, Feb 2026) | 8B / 30B-A3B | Apache 2.0 (v1 repo badge) | Qwen3-VL (likely) | – | 8B 68.4; 30B-A3B 69.6 (74.8 zoom) (aggregator) | – | – | – | 8B as above | – | 8B yes |
| UI-Venus-Ground-7B / 72B (Aug 2025) | 7B / 72B | Apache 2.0 | Qwen2.5-VL | 94.1 / 95.3 | 50.8 / 61.9 | – | Navi 49.1 / 65.9 | – | 7B ~16 / 8 / 5GB | community | 7B yes (outdated) |
| **Qwen3-VL-2B / 4B / 8B / 32B** (Oct 2025) | dense | Apache 2.0 | – | 8B 94.4; 32B 95.8 | 8B 54.6; 8B-Thinking 46.6; 32B 57.9 | OSW-V 8B 33.9; 32B 32.6; 32B-Think 41.0 | 8B 47.6; 32B 57.3; 32B-Think 63.7 | 8B 28.8; 32B 30.9; 32B-Think 42.9 | 4B ~9GB FP16; 8B ~18 / 9.5 / 6GB | official FP8; 133+ community quants (GGUF) for 8B | 2B/4B yes; 8B at 8/4-bit |
| Qwen3-VL-30B-A3B (Oct 2025) | 30B/3B MoE | Apache 2.0 | – | – | – (loc avg 75.4, Thinking) | (nav avg 55.1, Thinking) | – | – | ~60 / 31 / 17GB | FP8, GGUF | Offload only |
| Qwen3-VL-235B-A22B (Sep 2025) | 235B/22B | Apache 2.0 | – | – | 62.0 | OSW-V 31.6 (Instr) / 38.1 (Think) | 63.7 | 28.9 | – | – | No |
| Qwen2.5-VL-7B (Jan 2025) | 7B | Apache 2.0 | – | – | 27.6-29.0 | – | – | – | ~16 / 8 / 5GB | official AWQ, GGUF | Yes (outdated) |
| UI-TARS-1.5-7B (ByteDance, Apr 2025) | 7B (8.3B incl. vision) | Apache 2.0 | Qwen2.5-VL | – | 49.6 | OSW 27.5 (100 steps); OSW-V 27.4 | – | – | ~17 / 9 / 5.5GB | community GGUF | Yes (outdated, but well supported by Agent S3 / UI-TARS-desktop) |
| UI-TARS-1.5 (full, not released) | undisclosed | closed | – | 94.2 | 61.6 | OSW 42.5 | 64.2 | 42.1 | – | – | – |
| UI-TARS-2 (ByteDance, Sep 2025) | undisclosed | weights not found as open | – | – | – | OSW-V 53.1 (per GUI-Owl table) | 73.3 | – | – | – | – |
| GTA1-7B / GTA1-New-7B / GTA1-32B / New-32B / 72B (Salesforce, 2025) | 7-72B | open | Qwen2.5-VL | 92.4 (7B), 93.2 (32B) | 50.1 / 55.5 / 53.6 / 63.6 / 58.4 | GTA1 + o3 planner: OSW 45.2 | – | – | 7B ~16 / 8 / 5GB | – | 7B yes (outdated) |
| OpenCUA-7B / 32B / 72B (XLANG, 2025) | 7-72B | open | Qwen2.5-VL | – | 7B 50.0 | OSW-V 28.2 / 34.8 / 45.0 | – | – | 7B ~16 / 8 / 5GB | – | 7B yes (outdated) |
| GUI-Actor-3B / 7B (Microsoft, Jun 2025) | 3B / 7B | MIT (MS) | Qwen2.5-VL | – | 42.2 / 44.6 (47.7 w/ verifier) | – | – | – | 7B ~16 / 8 / 5GB | – | Yes (outdated) |
| Phi-Ground (Microsoft, Jul 2025) | small, several sizes | MS research | Phi | – | 43.2 end-to-end; 55.0 agent setting | – | – | – | – | – | – |
| Fara-7B (Microsoft, Nov 2025) | 7B | MIT | Qwen2.5-VL | – | – | (WebVoyager 73.5; about 16 steps per task vs about 41 for UI-TARS-1.5-7B) | – | – | ~16 / 8 / 5GB | – | Yes (web-focused) |
| OmniParser v2 (Microsoft, Feb 2025) | YOLO detector + Florence-2 captioner (<1B) | AGPL (detector) / MIT (caption) | – | – | 39.6 (with GPT-4o as planner) | – | – | – | <4GB | – | Yes; 0.8s per frame on a 4090 |
| Kimi K2.5 (Moonshot, Jan 2026) | huge MoE | open weights | – | – | – | OSW-V 63.3 (GUI-only) | – | – | – | – | No |
| MiMo-V2.6-Pro / Flash (Xiaomi, Sep 2026) | undisclosed | listed "open" by aggregator | – | – | – | OSW-V 82.0 / 80.8 (aggregator) | – | – | – | – | Unknown |
| KV-Ground-GuiOwl1.5-8B (2026) | 8B | ? | GUI-Owl-1.5 | – | 73.2; 80.5 w/ ZoomIn (aggregator, unverified) | – | – | – | 8B | – | Possibly |

### Cited findings
- Holo2 family: 4B and 8B are Apache 2.0, 30B-A3B is research-only. Holo2-4B is based on Qwen3-VL-4B-Thinking and scores SS-Pro 57.2, OSWorld-G 69.4, SS-v2 93.2, OSWorld 37.7, AndroidWorld 64.6, WebVoyager 80.2. Localization averages: Holo2-30B-A3B 81.90, 8B 78.00, 4B 77.77, Qwen3-VL-30B-A3B-Thinking 75.40, Qwen3-VL-8B-Thinking 69.95, Qwen3-VL-4B-Thinking 70.72, UI-TARS-1.5-7B 70.35. Quants are usable in llama.cpp, Ollama and LM Studio. — [HF Holo2-4B](https://huggingface.co/Hcompany/Holo2-4B)
- Holo1.5 scores SS-Pro 51.49 (3B), 57.94 (7B), 63.25 (72B). Licenses: 3B Qwen research license, 7B Apache 2.0, 72B non-commercial. — [HF Holo1.5-3B](https://huggingface.co/Hcompany/Holo1.5-3B); [MarkTechPost](https://www.marktechpost.com/2025/09/18/h-company-releases-holo1-5-an-open-weight-computer-use-vlms-focused-on-gui-localization-and-ui-vqa/)
- Holo3 was released 2026-03-31. Holo3-122B-A10B scores 78.85% OSWorld-Verified. Holo3-35B-A3B is Apache 2.0, fine-tuned from Qwen3.5-35B-A3B, scores 77.8% OSWorld-Verified and serves with vLLM or SGLang. — [HF Holo3-35B-A3B](https://huggingface.co/Hcompany/Holo3-35B-A3B); [Gigazine](https://gigazine.net/gsc_news/en/20260409-holo3-open-computer-use/)
- Holo3.1 (2026-06-02, "Fast & Local Computer Use Agents") comes in 0.8B, 4B, 9B and 35B-A3B, based on the Qwen family. Official FP8, NVFP4 (W4A16) and Q4 GGUF builds exist for 35B-A3B. AndroidWorld: 35B-A3B rose from 67% to 79.3%; the 4B and 9B rose from 58% to about 71-72%. On OSWorld, FP8 and NVFP4 score about 2 points below BF16 (80.0% BF16, 77.8% quantized per the chart). — [HF blog Holo3.1](https://huggingface.co/blog/hcompany/holo31); [hcompany.ai/holo3.1](https://hcompany.ai/holo3.1)
- Holo3.1-9B is Apache 2.0, BF16 safetensors, with 6 quantized derivatives on HF. — [HF Holo-3.1-9B](https://huggingface.co/Hcompany/Holo-3.1-9B)
- GUI-Owl-1.5 (Mobile-Agent-v3.5, arXiv 2602.16855) is built on Qwen3-VL in 2B/4B/8B/32B/235B-A22B sizes. All numbers in the GUI-Owl / Qwen3-VL / UI-TARS-2 / OpenCUA / GTA1 rows of the table come from its Tables 1, 4, 5 and 7, including the closed baselines Claude-4.5-Sonnet (OSW-V 62.9, AW 56.0), Seed-1.8 (OSW-V 61.9, AW 70.7), OpenAI CUA o3 (OSW-V 31.3) and Gemini-3-Pro (SS-Pro 72.7). — [arXiv 2602.16855](https://arxiv.org/html/2602.16855)
- MAI-UI comes in 2B, 8B, 32B and 235B-A22B. The 2B and 8B are Apache 2.0. AndroidWorld: 32B 73.3%, 8B 70.7%, 2B 49.1%, 235B 76.7%. ScreenSpot-Pro headline is 67.9% (73.5% with zoom). 2B/8B SS-Pro numbers conflict between blog tables (57.4/65.8 vs 52.0/60.1). — [arXiv 2512.22047](https://arxiv.org/html/2512.22047v1); [MAI-UI blog](https://tongyi-mai.github.io/MAI-UI-blog/); [HF MAI-UI-2B](https://huggingface.co/Tongyi-MAI/MAI-UI-2B)
- UI-Venus v1 (Apache 2.0): Ground-7B / 72B score SS-v2 94.1 / 95.3 and SS-Pro 50.8 / 61.9. Navi AndroidWorld 49.1 / 65.9. — [UI-Venus README](https://raw.githubusercontent.com/inclusionAI/UI-Venus/main/README.md). UI-Venus-1.5 (arXiv 2602.09082): 8B 68.4 and 30B-A3B 69.6 (74.8 with ZoomIn) on SS-Pro, per an aggregator; I could not read the paper's tables. — [aggregator search snippet, perea.ai](https://www.perea.ai/research/gui-grounding-models-2026); [arXiv 2602.09082](https://arxiv.org/pdf/2602.09082)
- UI-TARS-1.5 (full) scores OSWorld 42.5 (100 steps), WAA 42.1 (50 steps), AW 64.2, SS-v2 94.2, SS-Pro 61.6. UI-TARS-1.5-7B scores OSWorld 27.5 and SS-Pro 49.6. Apache 2.0. Reference numbers: OpenAI CUA OSWorld 36.4 / SS-Pro 23.4; Claude 3.7 OSWorld 28 / SS-Pro 27.7. — [HF UI-TARS-1.5-7B](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B)
- Qwen3-VL release dates: 235B-A22B 2025-09-23, 30B-A3B 2025-10-04, 4B/8B 2025-10-15, 2B/32B 2025-10-21. Official FP8 builds exist. No official AWQ or GGUF is listed in the README. — [Qwen3-VL README](https://raw.githubusercontent.com/QwenLM/Qwen3-VL/main/README.md). Qwen3-VL-8B-Instruct is Apache 2.0, with 133 quantized community models (llama.cpp, Ollama, LM Studio). — [HF Qwen3-VL-8B](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct)
- GUI-Actor-7B scores 44.6 on SS-Pro (47.7 with verifier). GUI-Actor-3B scores 42.2. Qwen2.5-VL-7B scores 27.6. Jedi-7B scores 39.5. Phi-Ground scores 43.2 end-to-end and 55.0 in the agent setting. — [GUI-Actor arXiv](https://arxiv.org/html/2506.03143v1); [Phi-Ground arXiv](https://arxiv.org/html/2507.23779v1)
- Fara-7B is built on Qwen2.5-VL under MIT, scores 73.5% on WebVoyager (GPT-4o SoM 65.1%, UI-TARS-1.5-7B 66.4%) and takes about 16 steps per task versus about 41. — [VentureBeat](https://venturebeat.com/ai/microsofts-fara-7b-is-a-computer-use-ai-agent-that-rivals-gpt-4o-and-works); [HF Fara-7B](https://huggingface.co/microsoft/Fara-7B)
- OmniParser v2 runs at 0.6s per frame on an A100 and 0.8s on a single 4090. OmniParser plus GPT-4o scores 39.6 on SS-Pro (GPT-4o alone 0.8). Latency is 60% better than v1. — [HF OmniParser v2](https://huggingface.co/microsoft/omniparser-v2.0); [MSR blog](https://www.microsoft.com/en-us/research/articles/omniparser-v2-turning-any-llm-into-a-computer-use-agent/)
- GTA1-7B scores SS-Pro 50.1, SS-v2 92.4, OSWorld-G 67.7. GTA1 with a planner reaches 45.2% on OSWorld. — [GTA1 arXiv](https://arxiv.org/html/2507.05791v3)
- KV-Ground-GuiOwl1.5-8B is listed at 80.5% SS-Pro with ZoomIn (73.2% without), the top open entry on one aggregator. A self-reported repo claims 85.71% (1,355/1,581). Both are unverified. — [vectoringai](https://vectoringai.com/posts/benchmark/ScreenSpot-Pro.html); [gamai-io/cua](https://github.com/gamai-io/cua)

### Inferences
- **Best per size (open, December 2026):**
  - ≤2B: GUI-Owl-1.5-2B (SS-Pro 57.8, OSW-V 43.5) beats MAI-UI-2B. Holo3.1-0.8B is the smallest serious option.
  - ~4B: GUI-Owl-1.5-4B (SS-Pro 66.8, OSW-V 48.2) and Holo3.1-4B (AW about 71). Holo2-4B is the older Apache 2.0 fallback.
  - ~8-9B: GUI-Owl-1.5-8B-Instruct for grounding (SS-Pro 71.1) and Holo3.1-9B for end-to-end agentic use (Apache 2.0, official quants). MAI-UI-8B is strong on Android.
  - MoE 30-35B-A3B: Holo3.1-35B-A3B is the strongest open model you could plausibly run locally.
- Qwen3-VL-8B alone (SS-Pro 54.6, OSW-V 33.9) is about 15 SS-Pro points behind GUI fine-tunes of the same size. Use a fine-tune.
- "Thinking" variants do *worse* at pure grounding (GUI-Owl-8B-Thinking 57.6 vs Instruct 71.1 on SS-Pro) and generate more tokens. Use Instruct variants as the "hands".

### Gaps
- I could not extract per-size Holo3.1 ScreenSpot-Pro or OSWorld numbers for 0.8B/4B/9B (they appear only in chart images).
- I could not read UI-Venus-1.5 and Qwen3-VL-2B/4B/30B-A3B GUI-benchmark tables from primary sources.
- GUI-Owl-1.5 license: the paper says only "open-sourced". Check the X-PLUG/MobileAgent repo.
- I did not verify OS-Atlas, ShowUI, UGround or Aguvis numbers this session. They are 2024-2025 models (SS-Pro roughly 15-35% range in later comparison tables) and are superseded. UI-Vision reports UGround-7B and OS-Atlas-7B latency (see Q3).
- No Phi-based GUI model newer than Phi-Ground was found. Microsoft's 2025-26 GUI models (GUI-Actor, Fara-7B) use a Qwen2.5-VL base.
- No 2026 Qwen-official GUI numbers were found for "Qwen3.5" small VL models. Holo3/3.1 are the only checked 2026 Qwen3.5-based GUI models.

---

## Q2. Scores on ScreenSpot / v2 / Pro, OSWorld (Verified), WAA, AndroidWorld, with closed-model references

### Takeaway
ScreenSpot-v2 is saturated (93-96% for any decent ≥4B model). Use **ScreenSpot-Pro** (open ≤8B now 67-71% raw, 75-78% with zoom) and **OSWorld-Verified** (best open 8B about 52%; best open MoE about 78-80%; best closed claims 80-86%) to differentiate. OSWorld 2.0 (June 2026) is the new frontier: best about 20.6% at release, about 44% by late 2026.

### Cited findings
**Closed-model reference points (chronological)**
- OpenAI Operator/CUA: OSWorld 32.6 (50 steps), 19.7 (15 steps); SS-Pro 23.4; SS-v2 87.9. — [Agent S2 arXiv](https://arxiv.org/html/2504.00906v1); [UI-TARS-1.5 card](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B). OpenAI CUA o3 scores 31.3 on OSW-V. — [GUI-Owl-1.5](https://arxiv.org/html/2602.16855)
- Claude 3.7 Sonnet: OSWorld 28; SS-Pro 27.7; SS-v2 87.6. — [UI-TARS-1.5 card](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B)
- Claude Sonnet 4.5: 61.4 OSW-V (2025-09); Claude Haiku 4.5: 50.7; Claude Opus 4.5: 66.3 (2025-11); Opus 4.6: 72.7 (2026-02); Sonnet 4.6: 78.5; Opus 4.8: 83.4 (2026-05); Sonnet 5: 81.2 (2026-06); "Claude Mythos Preview" 85.4 / "Mythos 5" and "Fable 5" 85.0 (all 100-step OSW-V, aggregator-listed). GPT-5.4: 75.0 (2026-03). "Qwen3.8-Max": 86.1 (2026-08; open-weight status uncertain). Kimi K2.5: 63.3 (GUI-only). GLM-5V-Turbo: 62.3. UiPath Screen Agent with GPT-5: 53.6 (50 steps). — [steel.dev OSWorld leaderboard, updated 2026-10-11 / 2026-12-05](https://leaderboard.steel.dev/leaderboards/osworld/). Other aggregators list Kimi K3 at 84.8 and Qwen3.8-27B at 84.3 as the top open-weight models. — [benchlm](https://benchlm.ai/benchmarks/osworld-verified); [llm-stats](https://llm-stats.com/benchmarks/osworld-verified). **Unverified against primary vendor pages.**
- Gemini 2.5 Computer Use (Oct 2025): Online-Mind2Web 65.7% (vs Claude Sonnet 4 61.0%, OpenAI 44.3%); AndroidWorld 69.7%. OSWorld was "not supported" at launch. Google claims the lowest latency among compared systems. — [VentureBeat](https://venturebeat.com/ai/googles-ai-can-now-surf-the-web-for-you-click-on-buttons-and-fill-out-forms); [Google blog](https://blog.google/technology/google-deepmind/gemini-computer-use-model/). Gemini-3-Pro scores 72.7 on SS-Pro. — [GUI-Owl-1.5](https://arxiv.org/html/2602.16855)
- Seed-1.8 (ByteDance, closed) scores OSW-V 61.9, AW 70.7, SS-Pro 73.1 (with crop). — [GUI-Owl-1.5](https://arxiv.org/html/2602.16855)

**Agentic frameworks (planner + grounder)**
- Agent S3 (2025-10): OSWorld 69.9%; with Behavior Best-of-N 72.6% (claimed above the about 72% human level); 66% alone at 100 steps. WAA rises from 50.2% to 56.6% with best-of-3. Recommended setup: GPT-5 planner plus UI-TARS-1.5-7B grounder (grounding resolution 1920x1080). — [Agent S README](https://raw.githubusercontent.com/simular-ai/Agent-S/main/README.md)
- OSAgent (The AGI Company): 76.26% OSWorld (2025-10, aggregator). — [steel.dev](https://leaderboard.steel.dev/leaderboards/osworld/)

**OSWorld 2.0**
- 108 long-horizon tasks with a median human time of about 1.6h. First release 2026-06-24, recommended release 2026-08-08, plus a v2.1 tag. Best at release was Claude Opus 4.8 at about 20.6%; Claude Opus 5 later reached 44.3% on Snorkel's leaderboard. llm-stats lists "GPT-5.6 Sol" at 0.626 on a possibly different scale. — [OSWorld-V2 GitHub](https://github.com/xlang-ai/OSWorld-V2/releases); [Snorkel leaderboard](https://snorkel.ai/leaderboard/os-world-2-0/); [arXiv 2606.29537](https://arxiv.org/abs/2606.29537); [llm-stats](https://llm-stats.com/benchmarks/osworld-2.0)

### Inferences
- The gap between open 8B models (OSW-V about 52) and frontier closed models (about 80+) is still about 30 points on end-to-end tasks. On *grounding* alone (SS-Pro), open 8B models (71) are on par with or above Gemini-3-Pro (72.7). This is the core argument for planner (cloud/closed) + grounder (local) in the PoC.
- Comparisons across leaderboards are noisy: step budgets (15/50/100), harness revisions ("revised harness" rows), and GUI-only vs tool-augmented runs differ.

### Gaps
- No consolidated WAA leaderboard for 2026. Only GUI-Owl-1.5, UI-TARS-1.5, Agent S2/S3 and the Navi baseline report WAA numbers.
- Could not verify the 2026 frontier model names and scores on vendor pages.

---

## Q3. What fits on an RTX 4080 SUPER 16GB at usable speed? Latency, visual tokens, resolution tricks

### Takeaway
A 4B model at FP16, or an 8-9B model at 8-bit or 4-bit (Q4_K_M/AWQ/FP8), fits comfortably in 16GB with room for 1-3 screenshots. Expect roughly **0.3-1.5 s per grounding call** for a short coordinate output at 1080p. That figure is extrapolated from H100/H20 measurements, since no consumer-GPU measurement was found. A 1080p screenshot costs about **2,000 visual tokens (Qwen3-VL family, 32x32 px per token)** or about **2,700 (Qwen2.5-VL family, 28x28 px per token)**. Prefill of those tokens dominates latency, so downscaling or cropping is the main lever. 35B-A3B MoE models need Q4 plus CPU expert offload, and they will be several seconds per step.

### Cited findings
- Qwen3-VL uses image_patch_size 16 with 32x spatial compression, which is 32x32 px per visual token. Default image budget is 256-1280 visual tokens, configurable via `longest_edge = N*32*32` or `min_pixels`/`max_pixels`/`resized_height`/`resized_width` (multiples of 32). Grounding uses relative coordinates, with boxes and points. — [Qwen3-VL README](https://raw.githubusercontent.com/QwenLM/Qwen3-VL/main/README.md)
- Qwen2.5-VL maps each 28x28 px to one token (min_pixels/max_pixels configurable) and uses absolute coordinates. — [HF Qwen2.5-VL-7B card](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) (from model card knowledge; not re-fetched this session)
- Agent S3 notes that UI-TARS-1.5-7B outputs coordinates in a 1920x1080 grounding space. — [Agent S README](https://raw.githubusercontent.com/simular-ai/Agent-S/main/README.md)
- **Measured latencies (datacenter GPUs):**
  - On an H100, per query: UGround-7B about 0.6 s, OS-Atlas-7B about 0.76 s, UI-TARS-7B about 4.97 s (longer outputs). — [UI-Vision arXiv 2503.15661](https://arxiv.org/pdf/2503.15661)
  - On an H20 at batch 1: a Qwen2.5-VL-7B agent took about 207 ms per step on vLLM vs about 507 ms on HF transformers. — [GUI-JEPA arXiv 2610.36877](https://arxiv.org/pdf/2610.36877)
  - OmniParser v2 takes 0.8 s per frame on an RTX 4090. — [HF OmniParser v2](https://huggingface.co/microsoft/omniparser-v2.0)
  - Holo3.1-35B-A3B on a DGX Spark, with 12k input and 1k output tokens and three 1080p images per request: BF16 326, FP8 404, NVFP4 568 tok/s total throughput. Average step time drops from 6.8 s (FP8) to 3.3 s (NVFP4 plus harness optimizations). Agent speed ranges from 5.5 requests/min (Q4 on a MacBook M4 Pro) to 18.1 (NVFP4 on DGX Spark). — [hcompany.ai/holo3.1](https://hcompany.ai/holo3.1)
- An unverified aggregator lists UI-TARS-1.5-7B Q4 decode speed at about 158 tok/s on an RTX 4090. — [vram.run](https://vram.run/model/ByteDance-Seed/UI-TARS-1.5-7B/)
- **Zoom/crop trick:** two-stage "zoom-in" (ground coarsely on a downscaled full screen, then re-ground on a crop) adds 6-13 points on SS-Pro. Examples: GUI-Owl-1.5-2B 57.8 to 70.4, 4B 66.8 to 75.6, 8B 71.1 to 77.8; MAI-UI 67.9 to 73.5; UI-Venus-1.5-30B 69.6 to 74.8. — [GUI-Owl-1.5](https://arxiv.org/html/2602.16855); [MAI-UI](https://arxiv.org/html/2512.22047v1)
- Quantization cost on agentic tasks: Holo3.1 FP8 and NVFP4 score about 2 points below BF16 on OSWorld. — [HF blog Holo3.1](https://huggingface.co/blog/hcompany/holo31)

### Inferences (my calculations and estimates; not vendor numbers)
- **Visual tokens at 1920x1080:**
  - Qwen3-VL / Qwen3.5-based models (Holo2/3/3.1, GUI-Owl-1.5, MAI-UI, UI-Venus-1.5): 1920x1088 / 32² = 60x34 = **about 2,040 tokens** at native resolution. The *default* 1280-token cap silently downsamples to about 1.3 MP (for example about 1536x864). Raise `max_pixels` to about 2.1 MP for native 1080p on small targets.
  - Qwen2.5-VL family (UI-TARS-1.5, GTA1, OpenCUA, GUI-Actor, Holo1.5, Fara): 1932x1092 / 28² = 69x39 = **about 2,690 tokens**.
  - At 2560x1440 (Qwen3-VL family): about 3,600 tokens.
- **VRAM:** weights ≈ params × bytes per param (FP16 2, 8-bit about 1.05, Q4_K_M about 0.6), plus vision encoder and KV cache. 3k-6k context tokens on an 8B model add only a few hundred MB.
  - 4B FP16 needs about 9-10 GB. 8-9B Q8/FP8 needs about 10-11 GB. 8-9B Q4 needs about 6-7 GB.
  - All fit in 16 GB. An 8-9B model at FP16 (about 17-19 GB) does **not** fit.
  - 30-35B-A3B Q4 needs about 18-21 GB, so it requires `--n-cpu-moe` / `-ot` expert offload in llama.cpp. Because only 3B are active, it can still run at a few tok/s to tens of tok/s, but prefill of 2k image tokens on the CPU path will be slow (several seconds).
- **Latency estimate on a 4080 SUPER** (about 52 FP16/BF16 TFLOPS dense, 736 GB/s; roughly 60-70% of a 4090):
  - An 8B model prefill of about 2.1k tokens plus the vision encoder takes about 0.2-0.5 s on vLLM or llama.cpp CUDA.
  - Decoding a ~20-token coordinate answer at about 80-130 tok/s (Q4/Q8) takes about 0.15-0.25 s.
  - That gives **about 0.4-0.8 s per grounding call** for an Instruct grounder with short output. Thinking models or chatty agents (UI-TARS emitting "Thought:" text) take 2-5 s.
  - A 4B model is about 1.6-2x faster.
  - **Validate with the benchmark in Q5.**
- **Windows serving:** vLLM has no native Windows build (WSL2 or Docker is needed). llama.cpp (CUDA build, `llama-server` with `--mmproj`), Ollama and LM Studio run natively, and Holo2/3/3.1 and Qwen3-VL ship GGUF quants usable there. For lowest latency, use llama.cpp natively or vLLM in WSL2 with FP8/AWQ. NVFP4 is Blackwell-only; the 4080 SUPER (Ada) supports FP8 but not NVFP4 hardware acceleration.
- **Resolution tricks:**
  1. Downscale to about 1280-1440 px wide for coarse grounding, then crop around the predicted point (about 512-768 px) and re-ground at native scale (zoom-in).
  2. Send only the active window or region.
  3. Diff consecutive frames and skip the VLM when nothing changed.
  4. Keep prompts short and use Instruct (non-thinking) grounders to cut output tokens.
  5. Use prefix caching for the static system prompt.

### Gaps
- **No primary-source measurement of per-call latency for any GUI model on an RTX 4080/4090-class consumer GPU was found** (the only 4090 number is OmniParser v2 at 0.8 s). The estimates above must be validated locally.
- No vendor-stated VRAM requirements for Holo3.1 or GUI-Owl-1.5.
- Whether llama.cpp's multimodal path fully supports Qwen3.5-based Holo3/3.1 vision towers on Windows was not verified. The model cards say "usable with llama.cpp".

---

## Q4. Planner (big model) + grounder (small model) split: evidence

### Takeaway
There is strong evidence. Modular "generalist planner + specialist grounder" systems dominated OSWorld from 2025 until native frontier models caught up: Agent S2 (34.5%), GTA1 (45.2% with an o3 planner), Agent S3 (69.9-72.6% with GPT-5 + UI-TARS-1.5-7B). Grounding specialists of only 7B can outperform frontier models at grounding. For a 16GB local setup, a cloud or large planner plus a local 4-9B grounder is the best-supported pattern.

### Cited findings
- Agent S2 (Manager/Worker on Claude-3.7-Sonnet; visual grounding with UI-TARS-72B-DPO; text grounding with Tesseract OCR; structural grounding with the LibreOffice UNO API) scores OSWorld 27.0 (15 steps) / 34.5 (50 steps), against OpenAI CUA 19.7 / 32.6 and UI-TARS-72B-DPO alone 22.7 / 24.6. Mixture-of-Grounding raises success from 27.69 to 30.77 (15 steps) and from 33.85 to 38.46 (50 steps). Smaller specialists (UI-TARS-7B-DPO, UGround-V1-7B) can outperform Claude-3.7-Sonnet as grounders inside the framework. WAA 29.8% (vs Navi 19.5%), screenshot-only. AndroidWorld 54.3%. — [Agent S2 arXiv 2504.00906](https://arxiv.org/html/2504.00906v1)
- Agent S3 with a GPT-5 planner and UI-TARS-1.5-7B grounder scores OSWorld 69.9%; with Behavior Best-of-N 72.6%. WAA 50.2 to 56.6% with best-of-3. — [Agent S README](https://raw.githubusercontent.com/simular-ai/Agent-S/main/README.md)
- GTA1: an RL-trained grounder predicts coordinates directly without reasoning. The planner samples multiple candidate actions per step and a multimodal judge picks one (test-time scaling), reaching 45.2% on OSWorld. A later GTA1 with GPT-5 reached 63.4%. — [GTA1 arXiv](https://arxiv.org/html/2507.05791v3)
- OmniParser v2 (detector + captioner) turns any LLM into a CUA. GPT-4o's SS-Pro rises from 0.8 to 39.6. — [MSR blog](https://www.microsoft.com/en-us/research/articles/omniparser-v2-turning-any-llm-into-a-computer-use-agent/)
- MAI-UI advertises "end-cloud collaboration" (small on-device model plus cloud model), reported as boosting success by 33%. — [Pandaily](https://pandaily.com/alibaba-open-sources-mai-ui-gui-agent-from-2-b-to-235-b-models-with-end-cloud-collaboration-boosting-success-rate-33)

### Inferences
- Recommended PoC split:
  - **Planner:** a cloud frontier model (Claude / GPT / Gemini) or a local text LLM.
  - **Grounder ("eyes and hands"):** a local GUI-Owl-1.5-4B/8B-Instruct, Holo3.1-4B/9B, or MAI-UI-8B, returning a single (x,y) per instruction such as "click the Save button".
  - **Speed path:** the planner is called less often (once per subgoal), while the grounder is called per action at under 1 s.
- Grounder outputs are model-specific (absolute 1920x1080 for UI-TARS-1.5; relative 0-1000-style for Qwen3-VL-family). The harness must rescale. Agent S3 requires setting grounding width and height accordingly.
- Native frontier models (Claude 4.6+, GPT-5.4) now exceed modular open stacks end-to-end. The split is mainly a latency, cost and privacy win, not an accuracy win over the best closed CUA.

### Gaps
- No direct ablation of "same planner, monolithic vs split" on OSWorld-Verified with 2026 models was found.
- No published latency breakdown (planner vs grounder share) for Agent S3 was found.

---

## Q5. Benchmarks: what they measure, running them locally on Windows, building a custom latency/success benchmark

### Takeaway
ScreenSpot-Pro is a cheap, offline, single-step grounding test (1,581 samples, about 23 professional apps, high-res) that you can run on Windows with just the model server. OSWorld and WAA are online, multi-step, execution-checked suites that need VMs (OSWorld: VMware/VirtualBox/Docker; WAA: Docker + WSL2 + a Windows 11 eval ISO, about 30GB image). For a real-time PoC, build a small custom harness that logs per-call latency and click-hit accuracy on your own screenshots.

### Cited findings
- **ScreenSpot-Pro**: GUI grounding for professional high-resolution computer use. About 30 professional apps across dev, creative, CAD, scientific, office and OS, with separate icon and text scores. Greedy decoding and micro-average. Leaderboard updated 2026-11-10. — [ScreenSpot-Pro leaderboard](https://gui-agent.github.io/grounding-leaderboard/). The sample count of 1,581 is consistent with the gamai-io "1,355/1,581" claim. — [gamai-io/cua](https://github.com/gamai-io/cua)
- **OSWorld**: 369 tasks (361 if 8 Google Drive tasks are excluded) across web and desktop apps, OS file I/O and cross-app workflows, on Ubuntu/Windows/macOS, with execution-based evaluation. Humans exceed 72.36%; the best model at original publication reached 12.24%. OSWorld-Verified was announced 2025-07-28. The leaderboard classifies entries as general model, specialized model, or agentic framework. — [OSWorld site](https://osworld-v1.xlang.ai/)
- **OSWorld 2.0**: 108 long-horizon tasks (median human about 1.6h) on self-hosted websites and desktop apps. — [OSWorld-V2 README](https://raw.githubusercontent.com/xlang-ai/OSWorld-V2/main/README.md); [Snorkel](https://snorkel.ai/blog/osworld-2-0-why-computer-u)
- **WindowsAgentArena**: 154 multi-step tasks across Windows apps and web. In the original paper Navi scored 19.5% vs a 74.5% human. To run locally:
  1. Use Docker (WSL2 on Windows).
  2. Place a Windows 11 Enterprise Evaluation ISO as `setup.iso` in `src/win-arena-container/vm/image`.
  3. Run `./run-local.sh --prepare-image true` (about 20 min, about 30GB golden image).
  4. Run `./run-local.sh`; the VM is viewable at localhost:8006.
  5. For the strongest Navi config, use `--som-origin mixed-omni --gpu-enabled true`.

  It defaults to an OpenAI/Azure key; a local model needs a custom agent. Azure parallelization is supported. — [WAA GitHub](https://github.com/microsoft/WindowsAgentArena); [MSR](https://www.microsoft.com/en-us/research/publication/windows-agent-arena-evaluating-multi-modal-os-agents-at-scale/). UFO2 also documents WAA and OSWorld (Windows) setup. — [UFO docs](https://microsoft.github.io/UFO/benchmark/windows_agent_arena)
- **AndroidWorld**: used by Holo, MAI-UI, GUI-Owl and UI-TARS as the mobile online benchmark (success rate). Numbers are in Q1/Q2.
- **OSWorld-G / OSWorld-G-Refine**: desktop grounding sets used alongside SS-Pro (GUI-Owl-1.5-8B: 65.8 / 69.3). — [GUI-Owl-1.5](https://arxiv.org/html/2602.16855)

### Inferences: custom PoC benchmark design
- **Dataset:** 100-300 screenshots of the actual target apps at native 1920x1080 (and 2560x1440 if relevant), each with an instruction ("click the Export button") and a ground-truth bbox. Use Windows UI Automation (UIA) accessibility rects to auto-label bboxes, then spot-check. Tag each item as text, icon, small (<0.1% of area) or dense UI.
- **Success metric:** a hit if the predicted point falls inside the GT bbox (SS-Pro convention). Report overall and per-tag accuracy.
- **Latency metrics per call:**
  - Image preprocessing time, prefill/TTFT, decode time, total wall time, plus input visual-token count and output-token count.
  - Report p50/p95 after warm-up. Use batch 1, matching real-time use.
  - Record VRAM peak via `nvidia-smi --query-gpu=memory.used` sampling.
- **Sweep axes:**
  - Model: GUI-Owl-1.5-4B/8B, Holo3.1-4B/9B, MAI-UI-8B, Qwen3-VL-8B baseline, UI-TARS-1.5-7B legacy baseline.
  - Precision: BF16, FP8/Q8, Q4.
  - Resolution cap: 1280 / 2040 / 3600 tokens.
  - Zoom-in two-stage on or off.
  - Runtime: llama.cpp native Windows, vLLM in WSL2, Ollama.
- **Episode-level test:** 10-20 short scripted tasks (open app, navigate menu, fill form) run on a disposable Windows VM or Windows Sandbox. Measure task success, steps and wall-clock per task, with a planner (cloud) + local grounder vs an end-to-end local agent (Holo3.1-9B).
- Use ScreenSpot-Pro (offline) as the public sanity check that the local quantized deployment reproduces published numbers within about 2 points (the Holo3.1 quantization drop is about 2 points).

### Gaps
- Did not verify current OSWorld v1/v2 Windows-host setup instructions (OSWorld supports VMware/VirtualBox/Docker providers; Windows-task support requires a Windows VM image). Check the repo README before running.
- No official ScreenSpot-Pro eval script details (prompt templates per model) were captured. Each model repo ships its own prompt, and using the wrong template materially lowers scores.
