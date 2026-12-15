# Latency and Safety Techniques for Computer-Use Agents (CUAs)

Scope: concrete, evidence-backed techniques for fast CUAs, targeting a Windows PoC on a 16GB GPU with about 1.5s to first action and under 800ms P50 frame-to-action, plus safety controls. Research current to Dec 2026. Many sources are 2026 arXiv preprints whose numbers are self-reported.

## Q1. Where does CUA latency actually go? (Published latency and efficiency studies)

### Takeaway
In research agents, large-model planning and reflection calls take 75–94% of task time. Screenshot capture, grounding and action execution are each only a few percent. Latency grows with history length because prefill gets longer, and agents take 1.4–2.7x more steps than humans need. So the biggest wins come from fewer and shorter big-model calls and fewer steps, not from faster capture.

### Cited Findings
- OSWorld-Human (Abhyankar, Qi, Zhang; MLSys 2026) gives this per-component share of task latency for Agent S2 across 10 app groups: planning 48.9–59.2%, reflection 15.9–45.2%, retrieval 0.7–8.9% (once per task), grounding 3.1–6.1%, screenshot 1.0–3.6%, action execution 0.9–2.3%. Planning plus reflection is 75–94%. — [OSWorld-Human arXiv v1](https://arxiv.org/html/2506.16042v1)
- Later steps can take up to 3x longer than early ones because each planning and reflection call carries the full history of screenshots and reasoning. The calls are dominated by prefill. Grounding stays small and constant (one screenshot in, about 12 output tokens). — [OSWorld-Human](https://arxiv.org/html/2506.16042v1)
- The MLSys slides give typical per-step cost as 20–30s, driven by a median of 10–15k uncached prompt tokens. — [MLSys 2026 slides](https://mlsys.org/media/mlsys-2026/Slides/3865.pdf) (figure seen in search summary only; not verified in the full deck)
- Generating the accessibility tree takes 3–26s depending on element count, and the serialized tree adds thousands of prompt tokens per step. — [OSWorld-Human](https://arxiv.org/html/2506.16042v1)
- Anecdotes: changing the line spacing of two paragraphs took an agent 12 minutes versus under 30s for a human. Agent S2 on one SSH task ran for over 40 minutes and hit the 50-step cap. — [OSWorld-Human](https://arxiv.org/html/2506.16042v1)
- Leading agents take 1.4–2.7x more steps than the human minimum. Agent S2 with Gemini 2.5 reached 41.4% success but only 28.2% weighted efficiency (single-action human reference) and 17.4% (grouped-action reference). — [OSWorld-Human](https://arxiv.org/html/2506.16042v1). Caveat: other versions of the paper give 1.5–2.4x and 2.7–4.3x, so the range depends on the version ([arXiv abs](https://arxiv.org/abs/2506.16042v1)).
- Agent S3 versus Agent S2 (GPT-5, OSWorld): success rose from 48.8% to 62.6%, LLM calls per task fell from 73.6 to 35.1 (-52.3%), and average task time fell from 2,366.8s to 891.2s (-62.4%). The gain came from a flatter loop with fewer calls. — [Agent S3 "Scaling Agents for Computer Use" arXiv 2510.02250](https://arxiv.org/html/2510.02250v2)
- Agent S3's Behavior Best-of-N (N=10, with a judge) reaches 69.9% (GPT-5) and 72.6% (GPT-5 plus Opus 4.5) on OSWorld. It multiplies compute, so it is an accuracy technique, not a latency one. — [Agent S3](https://arxiv.org/pdf/2510.02250)
- UFO2: LLM inference averages about 10s per call and dominates latency. Hybrid control detection (mostly OmniParser-v2) adds about 1s per step. An average task takes about 1 minute, and complex tasks take 1–2 minutes. — [UFO2 arXiv 2504.14603v2](https://arxiv.org/html/2504.14603v2)

### Inferences
- With planning at roughly 10–30s per call in these systems, an under-800ms frame-to-action target is only reachable if the hot loop is not a large cloud planner call on every frame. It needs either a local small VLM or grounding model with a short prompt and short output, or a cached or deterministic action path, with the big planner running rarely and asynchronously.
- Capture and action execution (a few percent of a multi-second step) are unlikely to be the bottleneck until model latency drops below about 1s. At that point capture and encoding at roughly 10–50ms start to matter.
- Accessibility-tree extraction can take seconds on complex apps (3–26s on OSWorld/Linux), so a UIA tree must be queried in a scoped, incremental way (focused window or subtree, cached) rather than serialized in full each step.

### Gaps
- No published per-step latency table for OSWorld-Human's 16 agents was found. The authors said the data would be released at github.com/WukLab/osworld-human.
- No disclosed engineering details or latency numbers were found for commercial "fast" agents (Skydive, Simular's product, Perplexity Comet, OpenAI Operator). Simular is the company behind Agent S; only the Agent S3 paper numbers above are citable.

## Q2. Perception: change detection, cropping and zoom, UIA tree vs pixels, visual token reduction

### Takeaway
Pair cheap structural signals (Windows UIA, DXGI dirty rects) with pixels, and send the model fewer and smaller image tokens through downscaling, cropping and zoom, and token pruning. Hybrid UIA plus vision detection improves success by a few points at about 1s cost. Training-free token pruning reports about 3x faster vision encoding for GUI screenshots.

### Cited Findings
- DXGI Desktop Duplication `IDXGIOutputDuplication::GetFrameDirtyRects` returns non-overlapping rectangles of changed desktop regions since the last frame. `GetFrameMoveRects` returns moved regions, and the pointer shape comes from a separate call. You must own the frame (otherwise DXGI_ERROR_INVALID_CALL), size the buffer correctly (otherwise DXGI_ERROR_MORE_DATA), and handle access-lost on desktop switches, e.g. UAC or the secure desktop. — [Microsoft Learn GetFrameDirtyRects](https://learn.microsoft.com/en-us/windows/win32/api/dxgi1_2/nf-dxgi1_2-idxgioutputduplication-getframedirtyrects); [Desktop Duplication API](https://learn.microsoft.com/en-ie/Windows/Win32/direct3ddxgi/desktop-dup-api)
- UFO2 hybrid control detection (UIA plus OmniParser-v2 vision). With GPT-4o on WAA, success rose from 23.4% (UIA only) to 26.6% (hybrid), recovering 9.9% of UIA-only failures. With o1 on WAA it rose from 25.3% to 27.9%, and with o1 on OSWorld-W from 24.5% to 28.6% (25% of failures recovered). OmniParser-v2 alone did worse than UIA alone (o1 on WAA: 20.8%). Cost is about 1s per step. — [UFO2](https://arxiv.org/html/2504.14603v2)
- On Linux/OSWorld, adding the a11y tree raised steps in some apps: LibreOffice Calc went from 14 steps (screenshot) to 50 (screenshot plus tree) to 10 (screenshot plus tree plus Set-of-Mark). GIMP went from 49 to 17 to 12. Set-of-Mark annotation cut steps in several apps with little overhead. — [OSWorld-Human Table 2](https://arxiv.org/html/2506.16042v1)
- Anthropic recommends 1024x768 or 1280x720 for desktop tasks and avoiding anything above 1920x1080. Each screenshot costs about 1,000–1,800 input tokens. Its `zoom` action reads small text from a region without raising full-screen resolution. Putting the target description before the image improves click accuracy. — [Claude computer use tool docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- OpenAI's guidance takes the opposite approach on detail: use `detail: "original"` screenshots and a fixed viewport (e.g. 1440x900 or 1024x768), and map coordinates back if you downscale. — [OpenAI computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use)
- GUIPruner (arXiv 2602.23235, training-free spatio-temporal pruning): on Qwen2-VL-2B it reports 3.4x fewer FLOPs and 3.3x faster vision encoding while keeping over 94% of performance. Background tokens are over 60% of the visual context in GUI screenshots. — [GUIPruner](https://arxiv.org/html/2602.23235v1)
- AQuaUI (arXiv 2605.19260) merges tokens with an adaptive quadtree and cuts visual tokens by about 30% on Qwen3-VL without loss. It notes visual tokens dominate prefill latency and KV memory. No latency number was given. — [AQuaUI](https://arxiv.org/pdf/2605.19260)
- Historical-screenshot budget allocation (more tokens for recent frames, fewer for old ones) cut compute with nearly unchanged performance. This paper is marked withdrawn, so treat it with caution. — [arXiv 2603.26041](https://arxiv.org/html/2603.26041)
- SpecGUI combines speculative decoding with pruning of historical visual tokens before prefill. No figures were confirmed. — [SpecGUI arXiv 2611.36290](https://arxiv.org/pdf/2611.36290)

### Inferences
- PoC perception loop: use DXGI dirty rects as a free change detector (no rects means no change, so skip inference). Use the dirty-rect union to pick a region of interest for crop or zoom. Send a downscaled full frame (about 1280x720) only on major changes, and region crops otherwise. Add perceptual-hash or SSIM thresholding on top to ignore cursor blink and animations (no benchmark found; standard practice).
- Use UIA as the primary detector for standard Win32/WPF/UWP apps, because it is cheap and gives exact control bounds and names. Fall back to a vision grounder for canvas, Electron or games where UIA is empty. UFO2 data suggests hybrid detection adds about 2–4 points of success.
- On a 16GB GPU, a 2–8B VLM with GUIPruner-style pruning is the practical grounding tier.

### Gaps
- No measured end-to-end latency for DXGI capture plus dirty-rect processing in a CUA context was found. Microsoft docs give semantics, not timings.
- No published study of perceptual hashing or adaptive frame sampling specifically for CUAs was found.
- UIA query latency on Windows (versus the 3–26s Linux a11y-tree figure) was not quantified in the sources found.

## Q3. Inference: KV and prefix cache reuse, speculative decoding, small and large model split, short actions, async pipelines

### Takeaway
Keep the prompt prefix stable so prefix caching works. Rolling screenshot windows break naive prefix caching, and newer methods such as PastForward and TRACE recover KV reuse, cutting prefill about 2–3x (328ms to 102–141ms on an 8B model). Reuse helps TTFT, but end-to-end latency may hardly move if decoding dominates, so outputs must be short. Speculative next-action execution reports about 20% (general agents) to 3.28x (research agents) latency reduction.

### Cited Findings
- Prefix caching only reuses the longest identical prefix. A rolling screenshot window shifts image tokens to new positions, so they must be recomputed. PastForward handles the unchanged prefix, retained screenshots and new content separately to reuse KV for shifted images. This reuse is approximate. — [PastForward arXiv 2609.32166](https://arxiv.org/pdf/2609.32166)
- TRACE (GUI-Owl-1.5-8B, per step): reuse alone cut prefill from 328.6ms to 140.6ms, and to 101.9ms with token selection. TTFT fell from 452.7 to 397.8ms, but end-to-end step latency barely changed (2298.9 to 2291.5ms), so decode time dominates. — [TRACE arXiv 2609.10297](https://arxiv.org/pdf/2609.10297)
- GUI-KV (training-free KV compression) cut decoding FLOPs by 38.9% and raised step accuracy by 4.1% in a 5-screenshot AgentNetBench setting. It reports UI-TARS-1.5-7B using over 80GB with 5 screenshots and 50 steps, and over 15s for one 5-screenshot step on an H200. — [GUI-KV arXiv 2510.00536](https://arxiv.org/html/2510.00536v1)
- Anthropic: place a `cache_control` breakpoint after the system prompt and tools. Do not prune screenshots every turn, because that invalidates the cache; a default is to keep the last 3 screenshots and prune every 25 turns. On 5.x-generation models, avoid client-side pruning entirely because it invalidates later thinking blocks. Lower thinking effort for high-throughput UI work ("max adds token cost without improving accuracy on UI tasks"). — [Claude computer use docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- OpenAI's examples use `reasoning: { effort: "low" }` and keep the session and screenshots in memory between calls. — [OpenAI computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use)
- Speculative Actions (Columbia, ICLR 2026): a fast model guesses the next action and runs it in parallel with the slow model, losslessly. About 55% next-action prediction accuracy gives up to 20% latency reduction, tested in environments including OS tasks. — [Speculative Actions arXiv 2510.04371](https://arxiv.org/html/2510.04371v1)
- DualSpec (deep-research agents): a small reasoning model drafts actions and the base model verifies them by confidence, for up to 3.28x end-to-end speedup at comparable quality. This is not GUI-specific. — [arXiv 2603.07416](https://arxiv.org/html/2603.07416)
- LEAP trains a tiny draft model to predict the target model's canonical actions, because an untrained small draft rarely agrees with the target. — [LEAP arXiv 2610.02670](https://arxiv.org/pdf/2610.02670)
- OSWorld-Human: grounding is a fixed about 12 output tokens, so a short action format keeps the grounding call cheap. Planning and reflection prefill is the cost driver. — [OSWorld-Human](https://arxiv.org/html/2506.16042v1)

### Inferences
- PoC model split: run a local small VLM or grounder (e.g. 2–8B, quantized, fits 16GB) for frame-to-action with a compact output grammar (e.g. `click(x,y)`, `type("...")`, `key(ctrl+s)`, about 10–20 tokens). Run a larger planner (local or cloud) asynchronously that emits subgoals or multi-step plans, not per-frame actions. At roughly 30–50 tokens/s decode for small local models (an estimate, not sourced), 15 output tokens is about 300–500ms, which fits the 800ms budget only if prefill is cached or pruned. TRACE's 2.3s end-to-end at 8B shows how tight this is.
- Order the prompt as static system and tools, then a stable task and plan, then the newest screenshot last, so prefix caching (vLLM, SGLang, llama.cpp) covers everything except the new image.
- Speculative or async pipelining: start capturing and encoding the next frame while the current action executes. A fast model's guessed next action can be prepared, with the slow model confirming.

### Gaps
- No published measurement of "action streaming" (executing an action as soon as its tokens finish decoding, mid-response) for CUAs was found. It is a plausible technique without a citable speedup.
- No disclosed latency numbers were found for small GUI grounders (UI-TARS-2B/7B, GUI-Actor, OS-Atlas) on consumer 16GB GPUs.

## Q4. Action: batching, deterministic fast paths, replay and caching, verification

### Takeaway
Fewer model round-trips is the largest proven lever. Grouping actions roughly halves steps (Calc 13.6 to 5.9). UFO2's speculative multi-action cuts steps by up to 51% and GUI-plus-API actions cut o1 steps by 58.5%. Trajectory replay runs about 2.4x faster with 49% fewer LLM calls. Each needs cheap validation with fallback to the model.

### Cited Findings
- Grouping consecutive actions that can run on one observation cut average steps in every app: LibreOffice Calc from 13.6 to 5.9, Impress from 8.5 to 4.5. — [OSWorld-Human](https://arxiv.org/html/2506.16042v1)
- UFO2 speculative multi-action predicts several actions in one call, checks each against live UIA state, and falls back to single-action mode on mismatch. Measured: OSWorld-W with GPT-4o went from 13.3 to 7.4 steps (success 22.4% to 24.5%), and with o1 from 6.8 to 3.3 steps (24.5% to 26.5%). WAA with GPT-4o went from 10.0 to 8.78 steps at unchanged success. Up to 51.5% lower inference cost. Enable with `ACTION_SEQUENCE: true`. — [UFO2 paper](https://arxiv.org/html/2504.14603v2); [UFO docs](https://microsoft.github.io/UFO/ufo2/core_features/multi_action)
- UFO2 GUI-plus-API hybrid actions (app APIs or COM instead of clicking): with GPT-4o, success rose from 16.3% to 22.4% and steps fell from 13.8 to 12.9. With o1, success rose from 16.3% to 24.5% and steps fell from 16.0 to 6.6 (-58.5%). Deep OS integration cuts steps by up to 50%. — [UFO2](https://arxiv.org/html/2504.14603v2)
- The Claude API returns batched actions. Run them in order, stop at the first failure, and attach a screenshot to the last result to save a round trip. Prompt the model to use keyboard shortcuts for dropdowns and scrollbars. Add a short delay (the example uses 0.5s) for apps to update. — [Claude computer use docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- OpenAI: one `computer_call` may hold an ordered list of actions. Run them all, then capture once, and verify after a short group of actions rather than every step. Recheck the target position at click time. — [OpenAI computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use)
- SkillDroid (Android) skill replay: 100% success over 79 replay rounds at 2.4x the speed of full LLM execution. Over 150 rounds, 85.3% success with 49% fewer LLM calls than a stateless baseline. — [arXiv 2604.14872](https://arxiv.org/html/2604.14872v1) (attribution from search summary)
- MobiMem/AgentRR record-and-replay runs a check before each cached step. On failure it assumes the layout changed, falls back to the LLM, and updates memory. Its 280x figure is for retrieval latency, not end-to-end. — [MobiMem arXiv 2512.15784](https://arxiv.org/html/2512.15784)
- EchoPath (OSWorld-Verified) turns validated trajectories into parameterized callable memories, cutting model use and execution time at comparable reliability. Exact figures were not retrieved. — [EchoPath arXiv 2609.16635](https://arxiv.org/pdf/2609.16635)
- DeltaReplay: each retrieved step should be chosen per step as replay as-is, re-ground on the current screen, or discard. — [DeltaReplay arXiv 2610.11707](https://arxiv.org/pdf/2610.11707)

### Inferences
- PoC action hierarchy, fastest first: (1) cached or replayed macro with a UIA-state precondition check; (2) deterministic fast path such as a keyboard shortcut, UIA `InvokePattern`/`ValuePattern`, a COM or app API, or a PowerShell script (no pixels, roughly tens of ms); (3) UIA-bounded click using exact control rectangles; (4) vision-grounded pixel click.
- Verification should be cheap: a UIA property or state check or a dirty-rect check after the action, with a full screenshot round-trip to the model only on mismatch.

### Gaps
- No quantitative study comparing keyboard shortcuts with pixel clicks in latency or reliability on Windows was found, beyond UFO2's GUI-plus-API results.

## Q5. Safety: confirmation, prompt-injection defense, sandboxing, kill switch

### Takeaway
Vendors and red-team guidance agree: contain the agent first (VM or sandbox, least privilege, no secrets, egress allowlist). Treat on-screen content as untrusted. Require human confirmation for consequential actions, checked before each batch runs. Use classifiers as a backstop. Prompt injection is not solved: up to 66.2% attack success in RedTeamCUA, and about 5–6% for a strong model under 100 adaptive attempts.

### Cited Findings
- Anthropic's precautions: a dedicated VM or container with minimal privileges; no access to sensitive data or credentials; an internet allowlist; human confirmation for actions with real-world consequences or that need affirmative consent (cookies, financial transactions, terms of service). — [Claude computer use docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Anthropic runs classifiers on screenshots to flag prompt injection and steer the model to check whether an instruction really came from the user. Precautions still apply with them on. With batched actions, confirm before each block runs, because a batch can complete a multistep action in one turn. — [Claude computer use docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Anthropic engineering: "supervise what it's able to do", using sandboxes, VMs and egress controls rather than watching actions. — [How we contain Claude](https://anthropic.com/engineering/how-we-contain-claude)
- Anthropic reports that on Gray Swan's Agent Red Teaming benchmark, Claude Opus 4.7 holds attack success to about 0.1% on single attempts and about 5–6% after 100 adaptive attempts. — [How we contain Claude](https://anthropic.com/engineering/how-we-contain-claude) (figure via search summary)
- Claude Cowork asks for explicit permission before permanent file deletion and reviews each action for safety in auto-approve mode. — [Claude Help Center](https://support.claude.com/en/articles/13364135)
- OpenAI: use an isolated browser or VM with a fresh profile; "treat screen content as untrusted"; allowlist sites and driver actions; keep credentials out of screenshots; confirm purchases, data transmission and destructive changes at the point of risk (entering form data counts as transmission). Set step, time and cost limits with cancellation (examples cap at 20 responses and 30s timeouts). Let the user take or return control or stop. Verify actual app state before reporting success. — [OpenAI computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use)
- UFO2 pauses for user confirmation on risky actions (no figures). Picture-in-Picture runs the agent in an isolated virtual desktop so it doesn't interfere with the user. — [UFO2](https://arxiv.org/html/2504.14603v2)
- RedTeamCUA: frontier CUAs remain vulnerable to indirect prompt injection, with up to 66.2% attack success in one setting. Text-only defenses such as LlamaFirewall are poorly suited to multimodal computer use. — [RedTeamCUA arXiv 2505.21936](https://arxiv.org/pdf/2505.21936)
- NVIDIA AI Red Team: keep secrets out of the agent's environment, restrict egress to known-good destinations, block writes outside the workspace and to agent config, and prefer VM-level isolation (microVM, Kata, full VM) over command allow/deny lists. — [NVIDIA blog](https://developer.nvidia.com/blog/practical-security-guidance-for-sandboxing-agentic-workflows-and-managing-execution-risk)
- A CaMeL-style dual-LLM design keeps the planner from seeing untrusted or sensitive screen content. — [arXiv 2601.09923](https://arxiv.org/pdf/2601.09923)
- Permission prompts can fail through user fatigue. Recovery tools restore files but not disclosed data, so scoped data and egress control are what stop exfiltration. This is a lecture source. — [UT Austin slides](https://www.cs.utexas.edu/~witchel/378AC/lectures/030_safety_sandboxing-slides.pdf)

### Inferences
- PoC safety design: run in a Windows Sandbox or Hyper-V VM (or a UFO2-style separate virtual desktop for low-risk tasks). Use a risk-tiered action policy where reads and navigation are automatic, while send, delete, purchase, credential entry and system settings need confirmation before the batch executes. Give the agent a structured channel that separates user instructions from screen text. Add a global hotkey kill switch plus a physical-input override that pauses the agent when the user moves the mouse or presses a key. Enforce step, time and cost caps.
- Confirmation gates add human latency, so apply them only to the high-risk tier so the P50 loop is unaffected. Classifier checks should run asynchronously or only on the planner path, not on the 800ms hot loop.

### Gaps
- No primary source was found with measured overhead or design for Windows Sandbox specifically as a CUA environment.
- No published kill-switch or user-interrupt latency standard for CUAs was found. OpenAI only describes take, return and stop control in demos.
- The specific OpenAI `pending_safety_checks` types (malicious_instructions, irrelevant_domain, sensitive_domain) were not confirmed in the current guide page; check the API reference.
