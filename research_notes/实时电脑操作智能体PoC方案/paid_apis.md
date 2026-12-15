# Paid / Hosted Computer-Use and Vision APIs a Local-First Desktop Agent Could Fall Back To

All pages were read on **2026-12-14**. Prices are list prices in USD per 1M tokens (MTok) unless noted. "Self-reported" means the lab published the benchmark score itself and OSWorld did not verify it.

## Comparison table (summary; details and sources follow in the sections below)

| Provider | Model(s) (Dec 2026) | CU tool / API shape | Platforms | Per-step latency reported | Price $/MTok in / out | 1080p screenshot tokens -> cost | OSWorld-Verified | Rate limits | Data / privacy |
|---|---|---|---|---|---|---|---|---|---|
| Anthropic | Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2, Mythos 5.2 (limited) | Messages API `tools:[{"type":"computer_toolset_20260801"}]`, no beta header; 17 actions incl. `zoom`; several actions per response; client executes actions | Desktop (any OS you screenshot), plus a separate `browser_toolset_20260801` | No official number. Fast mode gives up to 2.5x output tokens/s (Opus 5.5 at $8/$40) | Opus 5.5 $4/$20; Sonnet 5.5 $2/$10; Haiku 5.5 $0.10/$0.50 (prompts up to 100k tokens); cache hit 0.05x on Opus/Sonnet 5.5 | 2,691 tok (formula ⌈w/28⌉×⌈h/28⌉) -> Opus $0.011, Sonnet $0.0054, Haiku $0.00027; 1280x720 = 1,196 tok | Fable 5 / Mythos 5 85%, Opus 4.8 83.4%, Sonnet 5 81.2% (all self-reported); Sonnet 4.6 72.1% (verified) | Start / Build / Scale tiers (numbers not captured) | Computer use is ZDR-eligible because it is a client-side tool; screenshots are stored in your own environment |
| OpenAI | gpt-6.2-sol (in docs examples), gpt-6-astra (docs recommend code execution); computer-use-preview shut down | Responses API `tools:[{type:"computer"}]`; `computer_call` returns an ordered `actions[]` batch; reply with `computer_screenshot` using `detail:"original"` | Browser and desktop (OS not specified) | None found | gpt-6.2-sol $2/$10; gpt-6.3-astra $8/$40; gpt-6.1-terra $1/$5; gpt-6-luna $0.10/$0.50; no separate CU fee | Not confirmed (gap) | GPT-5.5 78.7%, GPT-5.4 75% (self-reported); no GPT-6 entry found | Not on the guide page; the 2025 preview was limited to tiers 3–5 | `store:false` "does not remove every form of data retention" |
| Google | gemini-4-carbon, gemini-4-neon, gemini-4-hydrogen, gemini-3.8-flash, gemini-3.5-flash-lite (gemini-4-argon is deprecated and routes to Carbon from 2026-12-15) | `{"type":"computer_use","environment":"browser"\|"mobile"\|"desktop"}`; normalized coordinates on a 0–999 / 1000 grid; `safety_decision` asks the user to confirm | Browser, desktop, and Android mobile | Only a 2025 figure for the retired Gemini 2.5 CU: about 225 s per task (secondary source) | Carbon $4/$20; Neon $3/$15; Hydrogen $1.50/$7.50; 3.8 Flash $0.75/$3.75 until 2026-12-31, then $1.50/$7.50; 3.5 Flash-Lite $0.30/$2.50 | Not confirmed (gap) | Gemini 3.6 Flash 83%, 3.5 Flash 78.4%, 3.5 Flash-Lite 74% (self-reported) | Not captured | Paid-tier data is not used to improve products; free-tier data is |
| Google Live API | gemini-4-live, gemini-3.8-live | Streaming audio/video session, not a CU tool | Any (streaming) | Not captured | $0.75 text in, $1.00/MTok or $0.002/min image/video in, $4.50 text out | Billed per minute of video: $0.002/min | n/a | n/a | Same free/paid split as above |
| Alibaba Model Studio (DashScope) | qwen4-max, qwen3.7-plus (vision), qwen3.8-omni-flash, qwen3.8-omni-flash-realtime | OpenAI-compatible chat; no named GUI/CU model in the catalog | General VL; you supply the action layer | None found | Qwen3.8-Max $2/$6, Qwen3.8-Flash $0.15/$0.47 (secondary sources) | Not confirmed (gap) | Qwen3.8 Max 86.1%, Qwen3.8-27B 84.3% (self-reported) | Not captured | Not captured |
| ByteDance Volcengine Ark | Doubao-Seed-2.1-pro / turbo / lite | Ark chat API; no hosted UI-TARS SKU found | General VL | None found | Seed-2.1-pro ¥6/¥30, turbo ¥3/¥15, lite ¥0.8/¥2.7 per MTok (secondary sources) | Not confirmed | Not on the BenchLM board | Not captured | Not captured |
| H Company | Holo models (Holo3/Holo4), Agents API (`h/web-surfer-flash`, `h/holo-desktop`) | Holo Models API is OpenAI-compatible (`api.hcompany.ai/v1`); Agents API is managed sessions | Cloud browser, cloud desktop, or the user's local desktop through the `holo` CLI | None found | Agents API: Free 60M tok/period, $20/mo for 1B, $200/mo for 10B, then model price +20%; Holo4-27B $0.40/$3.00 (third-party listing) | n/a | Holo3-35B-A3B 82.6% (**verified**); Holo3-122B 78.8% | No API request rate limit; 10 cloud environment starts/min per user, 20 per org | Not captured |
| Simular | Agent S | No public API pricing found | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

---

## Q1. Vendor-by-vendor: model, tool shape, platforms, pricing, privacy

### Takeaway
All three US frontier vendors now ship a general computer-use tool that covers desktop as well as browser. Anthropic's toolset is the most fully documented, with exact image-token math, 4.5k tokens of definition overhead, and ZDR eligibility. Google adds Android mobile and normalized coordinates, and its Gemini 3.8 Flash is the cheapest frontier option. OpenAI's `computer` tool lives in the Responses API and accepts batched actions. Chinese vendors (Qwen, Doubao) sell strong VL models but no dedicated hosted CU tool that I could find. H Company is the notable specialist: it has managed CU agents and the only *verified* OSWorld score above 80%.

### Cited Findings

**Anthropic (verified from official docs)**
- Current tool is `computer_toolset_20260801`, with no beta header. Supported models: Claude Fable 5.2, Mythos 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5, plus earlier 5.x models, Opus 4.8 and Haiku 4.5. The older `computer_20251124` tool (header `computer-use-2025-11-24`) is for Opus 4.5–4.7 and Sonnet 4.6. Sending `computer_20251124` to Opus 5.5 returns a 400 error. — [Anthropic computer use tool docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- The toolset has 17 actions: screenshot, zoom, left/right/middle/double/triple_click, left_click_drag, mouse_move, left_mouse_down/up, cursor_position, scroll, type, key (repeat 1–100), hold_key, wait. Coordinates are in screenshot pixel space. Claude can return several actions in one response, so a batch can end with a screenshot to save a round trip. — [Anthropic CU docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Image cost is `⌈width/28⌉ × ⌈height/28⌉` visual tokens, and the docs say screenshots typically cost "~1,000–1,800 input tokens each". For toolset models the cap is a 2,576 px long edge and 4,784 visual tokens (~3.75 MP). The toolset rejects oversized images rather than downscaling them. Recommended sizes are 1024x768 or 1280x720 for desktop work, with 1280x720 as a baseline; avoid anything above 1920x1080. — [Anthropic CU docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Declaring `computer_toolset_20260801` with its default members adds about 4,520 input tokens (about 4,590 on Sonnet 5). Disabling `zoom` removes about 410 tokens. The browser toolset adds about 6,600 tokens. — [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Prices per MTok (input / output): Opus 5.5 $4/$20, Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 for prompts up to 100k tokens ($0.50/$2.50 above that), Fable 5.2 $8/$40. Cache hits cost 0.05x base input on Opus/Sonnet 5.5 ($0.20 / $0.10 per MTok). Batch is -50%. Fast mode on Opus 5.5 costs $8/$40 and gives "up to 2.5x higher output tokens per second". Pinning US-only inference with `inference_geo:"us"` costs 1.1x. — [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Available on the Claude API, Bedrock, Claude Platform on AWS, Google Cloud (Anthropic- and Google-managed) and Microsoft Foundry. Not available in Claude Managed Agents. — [Anthropic CU docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Privacy: computer use is "ZDR eligible" because it is client-side, so screenshots are captured and stored in your environment. Anthropic classifiers scan tool-returned screenshots for prompt injection, and you can contact support to opt out. — [Anthropic CU docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Rate limits come in Start, Build and Scale tiers. I did not capture the specific numbers. — [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)

**OpenAI**
- The tool is `tools:[{type:"computer"}]` in the Responses API. Each `computer_call` carries an ordered `actions` array: click, double_click, drag, move, scroll, keypress, type, wait, screenshot. The harness runs them in order, then returns a `computer_screenshot` with `detail:"original"`. The examples use `gpt-6.2-sol`. For GPT-6 Astra the guide recommends code execution and keeps `computer` as an alternative. It covers browser and desktop environments but names no OS. — [OpenAI computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use)
- `computer-use-preview-2025-03-11` is shut down. It was priced at $3/$12. — [OpenAI model page](https://developers.openai.com/api/docs/models/computer-use-preview); launch pricing and the tier 3–5 restriction — [OpenAI, New tools for building agents](https://openai.com/index/new-tools-for-building-agents/)
- Current prices per MTok: gpt-6.3-astra $8/$40 (cached $0.40), gpt-6.2-sol $2/$10 (cached $0.10), gpt-6.1-terra $1/$5, gpt-6-luna $0.10/$0.50, gpt-5.5 $5/$30, gpt-5.4 $2.50/$15. The pricing page lists no computer-use-specific fee. — [OpenAI pricing](https://developers.openai.com/api/docs/pricing)
- Secondary pricing guides also say there is no separate hosted-tool line item and that screenshots are billed as image input. — [eesel.ai](https://www.eesel.ai/blog/openai-agents-api-pricing); [nOps](https://www.nops.io/blog/openai-api-pricing/)
- Privacy: the examples set `store:false`, but the guide says that "does not remove every form of data retention" and points to the data-controls page and its image-input exceptions. — [OpenAI CU guide](https://developers.openai.com/api/docs/guides/tools-computer-use)

**Google Gemini**
- Computer Use models: `gemini-4-carbon`, `gemini-4-argon`, `gemini-4-neon`, `gemini-4-hydrogen`, `gemini-3.8-flash`, `gemini-3.5-flash-lite`, `gemini-3-flash-preview`. The tool is `{"type":"computer_use","environment":"browser"|"mobile"|"desktop"}`. Desktop gets the browser action set minus navigate/back/forward. Mobile is Android-optimized and adds open_app, list_apps and long_press. — [Gemini Computer Use docs](https://aistudio.google.com/docs/computer-use)
- Coordinates are normalized. The action tables say 0–999, but the execution code divides by 1000, so the docs are internally inconsistent. Requests do not need a screen size. A `safety_decision` / `require_confirmation` flow covers 7 policy categories (e.g. FINANCIAL_TRANSACTIONS). Prompt-injection screening is opt-in. — [Gemini CU docs](https://aistudio.google.com/docs/computer-use)
- Prices per MTok: Carbon $4/$20, Argon $4/$20 (deprecated; routes to Carbon from 2026-12-15), Neon $3/$15, Hydrogen $1.50/$7.50, 3.8 Flash $0.75/$3.75 until 2026-12-31 and $1.50/$7.50 from 2027-01-01, 3.5 Flash-Lite $0.30/$2.50. Paid-tier data is **not** used to improve products. Free tiers exist for Hydrogen, 3.8 Flash and Flash-Lite, and free-tier data **is** used. — [Gemini API pricing](https://aistudio.google.com/docs/pricing)
- There is no separate Computer Use fee; it is billed at the model's token rate. — [datastudios.org](https://www.datastudios.org/post/gemini-api-computer-use-generally-available-interactions-generatecontent) (secondary)
- Live API (`gemini-4-live`, `gemini-3.8-live`): $0.75 text in, $1.00/MTok or $0.002/min image/video in, $3.00 or $0.005/min audio in, $4.50 text out, $12.00 or $0.018/min audio out. — [Gemini API pricing](https://aistudio.google.com/docs/pricing)

**Alibaba Qwen (Model Studio / DashScope)**
- The catalog lists vision models qwen4-max, qwen3.7-plus and qwen3.8-omni-flash, and the realtime model `qwen3.8-omni-flash-realtime` for audio-video conversation. No GUI-agent / computer-use model is listed. — [Alibaba Model Studio models](https://www.alibabacloud.com/help/en/model-studio/models)
- Qwen3.8-Max is $2/$6 per MTok (Singapore region) and Qwen3.8-Flash is $0.15/$0.47. These come from secondary blogs, and other blogs give conflicting figures. — [mercatus-ai](https://www.mercatus-ai.com/blog/qwen-api-pricing); [eesel.ai](https://www.eesel.ai/blog/qwen-pricing)

**ByteDance Doubao / UI-TARS (Volcengine Ark)**
- Doubao-Seed-2.1-pro lists at ¥6/¥30 per MTok, turbo at ¥3/¥15 and lite at ¥0.8/¥2.7. Batch is reportedly -50%. These come from secondary reviews and price sheets. — [ofox.ai](https://ofox.ai/blog/doubao-seed-2-1-api-pro-turbo-no-volcano-signup-2026/); [hkai-ai mirror of Volcengine pricing](https://github.com/hkai-ai/LLM_OFFICIAL_DOCUMENTATION/blob/main/volcengine/pricing.md)
- I found no hosted UI-TARS SKU or price on Volcengine in this round. — search results above

**H Company (Runner H / Holo)**
- The Holo Models API is OpenAI-compatible at `https://api.hcompany.ai/v1`, with a rate-limited free tier and pay-as-you-go beyond it. — [H Company docs llms-full](https://hub.hcompany.ai/llms-full.txt)
- Agents API plans: Free $0 (60M tokens/period, 3 concurrent sessions), Builder $20/mo (1B tokens, 10 sessions), Startup $200/mo (10B tokens, 100 sessions), Enterprise custom. Overage is billed at model price +20%. API requests are not rate-limited; cloud environment starts are capped at 10/min per user and 20/min per org. Agents run in a cloud browser or desktop, or drive the user's own desktop through the `holo` CLI (`-a h/holo-desktop`). — [H Company billing](https://hub.hcompany.ai/computer-use-agents/billing)
- Holo4-27B is $0.40/$3.00 per MTok according to a third-party listing (unverified). — [llmreference](https://www.llmreference.com/model/holo-4-27b/h-company-api)
- Runner H pricing is sales-led, and the AWS Marketplace listing is private-offer only. — [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-43nrsug6sj3yk)

### Inferences
- For a local-first agent, Anthropic and Gemini are the cleanest desktop fallbacks. Both accept arbitrary desktop screenshots and have documented action schemas. Anthropic's ZDR eligibility and client-side execution suit privacy-sensitive desktop data best. Gemini's normalized coordinates remove resolution-mapping bugs.
- H Company stands out because it offers both a hosted model API and a local-desktop driver, and its open-weight Holo3 has a verified OSWorld score. The same model family can run locally and in the cloud, which makes it a natural hybrid partner.

### Gaps
- Simular (Agent S) public API or pricing: none found.
- "Skydive's own API": no evidence of a hosted Skydive CUA API was found.
- Official Qwen and Volcengine price pages were not fetched directly (the Qwen catalog page has no prices), so their prices rest on secondary sources.
- Numeric rate limits (RPM/TPM) for Anthropic, OpenAI, Google and Alibaba were not captured.

---

## Q2. Per-action latency and screenshot token cost

### Takeaway
No vendor publishes a per-step latency figure, and independent December-2026 latency comparisons were not found. Screenshot cost is precisely documented only for Anthropic: a 1080p frame is about 2,691 tokens, which costs about $0.005 on Sonnet 5.5 and about $0.0003 on Haiku 5.5. Downscaling to 1280x720 cuts that to about 1,196 tokens. For other vendors the image-token formula was not confirmed in this round.

### Cited Findings
- Anthropic formula `⌈w/28⌉×⌈h/28⌉`, with typical screenshots at 1,000–1,800 tokens. — [Anthropic CU docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Anthropic latency guidance is qualitative: batch actions, end each batch with a screenshot, add about 0.5 s delays for slow apps, and prune screenshot history. — [Anthropic CU docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Anthropic fast mode gives up to 2.5x output tokens/s for Opus 5.5, Opus 5, Fable 5.2 and Mythos 5.2, at 2x price. — [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- The Gemini docs say only that Argon has "faster responses and lower token spend per turn" than Carbon. They give no numbers. — [Gemini CU docs](https://aistudio.google.com/docs/computer-use)
- The only latency figure found is for the retired Gemini 2.5 Computer Use: >70% accuracy at about 225 s latency on Online-Mind2Web (Oct 2025, per task, not per step). That model was shut down in the Gemini API on 2026-07-28. — [Simular alternatives page](https://www.simular.ai/alternatives/gemini-computer-use-alternatives) (secondary, vendor-adjacent)
- Gemini 3.6 Flash is claimed at 304 tok/s output (secondary headline). — [aimadetools](https://www.aimadetools.com/blog/gemini-3-6-flash-complete-guide/)
- OpenAI recommends `detail:"original"` for screenshots. The token count per image was not stated on the CU guide. — [OpenAI CU guide](https://developers.openai.com/api/docs/guides/tools-computer-use)

### Computed screenshot costs (Anthropic formula; my arithmetic from the cited prices)
| Resolution | Tokens | Opus 5.5 ($4) | Sonnet 5.5 ($2) | Haiku 5.5 ($0.10) |
|---|---|---|---|---|
| 1920x1080 | 69×39 = 2,691 | $0.0108 | $0.0054 | $0.00027 |
| 1280x720 | 46×26 = 1,196 | $0.0048 | $0.0024 | $0.00012 |
| 1024x768 | 37×28 = 1,036 | $0.0041 | $0.0021 | $0.00010 |

### Inferences
- Per-step wall-clock time for a hosted CUA is a network round trip plus screenshot upload (about 100–300 KB PNG) plus model time to first token plus decoding about 100–300 action/reasoning tokens. In practice that is likely several seconds per step. This is not a vendor-reported figure, and the agent should measure it in its own harness.
- Batching (Anthropic multi-action responses, OpenAI `actions[]`) is the main lever for cutting round trips. The second lever is a fast or small tier (Haiku 5.5, Gemini Flash / Flash-Lite, gpt-6-luna).

### Gaps
- Per-image token cost at 1080p for OpenAI GPT-6.x, Gemini 4/3.8 and Qwen3.8 was not confirmed from primary docs in this round.
- No independent per-step latency benchmark across vendors (Dec 2026) was found.

---

## Q3. Benchmarks (OSWorld etc.)

### Takeaway
OSWorld-Verified is close to saturation among frontier models (about 83–86%), but almost all of those scores are self-reported. Only Holo3-35B-A3B (82.6%) and Claude Sonnet 4.6 (72.1%) are verified on the board. Treat cross-vendor comparisons as approximate.

### Cited Findings
- Scores (BenchLM, dated 2026-12-15): Qwen3.8 Max 86.1%, Claude Fable 5 / Mythos 5 85%, Qwen3.8-27B 84.3%, Claude Opus 4.8 83.4%, Gemini 3.6 Flash 83%, Holo3-35B-A3B 82.6% (verified), Claude Sonnet 5 81.2%, GPT-5.5 78.7%, Gemini 3.5 Flash 78.4%, Claude Opus 4.7 78%, GPT-5.4 75%, Gemini 3.5 Flash-Lite 74%, Claude Sonnet 4.6 72.1% (verified). No Doubao/UI-TARS or Agent S entries appear. — [BenchLM OSWorld-Verified](https://benchlm.ai/benchmarks/osworld-verified)
- Another aggregator notes that Fable 5's 85% is provider-reported and that the best independently measured result is 80.4%. — [search summary of OSWorld leaderboards](https://www.datalearner.com/en/benchmarks/osworld-verified)
- An "Intelligence-Indeed Agent 90.19%" entry appears on one page only, so it is unconfirmed. — [presenc.ai](https://presenc.ai/research/osworld-computer-use-leaderboard-2026)
- Gemini 3.8 Flash is reported at 59.0% on OSWorld-2.0, a different, harder version. This comes from a secondary source citing the model card. — [digitalapplied](https://www.digitalapplied.com/blog/gemini-3-5-flash-computer-use-agent-automation-2026)

### Inferences
- There were no OSWorld entries for Opus 5.5, Sonnet 5.5, Haiku 5.5, GPT-6.x or Gemini 4 on the board I read. Newer models probably match or exceed their predecessors, but that is unverified.
- Open-weight models (Qwen3.8-27B, Holo3-35B-A3B) at 82–84% suggest that a local grounder can approach paid-API accuracy, which weakens the case for using a paid model on every step.

### Gaps
- I did not read the official os-world.github.io leaderboard directly.
- Latest-generation model OSWorld scores (Claude 5.5 family, GPT-6, Gemini 4) were not found.

---

## Q4. Hybrid patterns: paid planner/verifier plus local grounding; cost per 10-step task

### Takeaway
A full 10-step task on a hosted CUA costs roughly $0.02–$0.30 on the frontier mid tier, depending on caching and history pruning, and well under $0.01 on the smallest tiers. Using the paid model only as planner and verifier, while a local model handles grounding, cuts that to 1–3 calls per task. That is about $0.01–$0.03 on a Sonnet-class model, and it also cuts latency. All figures in this section are my estimates built from the cited prices, not reported numbers.

### Cited Findings (inputs to the estimate)
- Toolset overhead is about 4,520 tokens per request, and it can be cached. The cache hit price is $0.10/MTok on Sonnet 5.5 and $0.20/MTok on Opus 5.5. A 5-min cache write costs 1.25x. — [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- A 1280x720 screenshot is about 1,196 tokens (formula above). — [Anthropic CU docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)
- Gemini 3.8 Flash costs $0.75/$3.75 until 2026-12-31. — [Gemini pricing](https://aistudio.google.com/docs/pricing)
- A secondary source estimates about $0.85 per session on Gemini 4 Argon and about $0.14 per session on 3.5 Flash-Lite. Session length is not defined. — [ecorpit / search summary](https://ecorpit.com/gemini-vs-claude-vs-openai-computer-use-browser-agent-2026/)
- H Company's Agents API free tier gives 60M tokens per period, so a prototype could run thousands of tasks free. — [H billing](https://hub.hcompany.ai/computer-use-agents/billing)

### Estimates (my arithmetic, 1280x720 screenshots, last 3 screenshots kept, about 300 output tokens per step)
| Pattern | Model | Approx. cost / step | Approx. cost / 10-step task |
|---|---|---|---|
| Full CUA, no caching (about 8.6k in, 0.3k out per step) | Sonnet 5.5 | ~$0.020 | ~$0.20 |
| Full CUA, no caching | Opus 5.5 | ~$0.040 | ~$0.40 |
| Full CUA, prefix cached (about 7k cache read plus 1.4k new) | Sonnet 5.5 | ~$0.007 | ~$0.07 |
| Full CUA, prefix cached | Opus 5.5 | ~$0.014 | ~$0.14 |
| Full CUA, no caching | Haiku 5.5 | ~$0.001 | ~$0.01 |
| Full CUA (~8.6k in, 0.3k out) | Gemini 3.8 Flash (intro price) | ~$0.0076 | ~$0.08 (about 2x from 2027-01-01) |
| Hybrid: 1 planning call (task plus 1 screenshot, about 3k in / 0.5k out) plus 1 final verify call (about 2k in / 0.2k out); local model does all grounding | Sonnet 5.5 | — | ~$0.017 |
| Hybrid plus a verify call after each "risky" step (about 3 extra calls) | Sonnet 5.5 | — | ~$0.03 |
| Hybrid, planner on Opus 5.5 | Opus 5.5 | — | ~$0.03–0.06 |

### Inferences
- Escalation design: run local grounding by default and call the paid API only (a) to plan at task start, (b) when the local verifier detects no screen change or a failure 2x in a row, and (c) to confirm completion. Send text-only state, such as an accessibility tree or OCR, plus one downscaled screenshot, rather than full history.
- Prompt caching gives a 3x or greater cost reduction on Anthropic for multi-step loops. Keep the tool definitions and system prompt byte-stable to get it.
- For privacy, Anthropic (ZDR-eligible client-side tool) and Gemini (paid tier not used for training) are the safest fallbacks. Avoid free tiers for user-screen data, because Gemini free-tier data is used to improve products.

### Gaps
- No published real-world measurements of hybrid planner/grounder cost or latency were found in this round. The table above is an analytical estimate.
- Exact token usage per step varies with reasoning/effort settings (thinking tokens are billed as output), and that was not modeled.
