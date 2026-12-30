# Creative Studio Master Audit and Roadmap — Stages 0–11

**Audit date:** 2026-12-28. **Method:** read-only review of source, configuration, and documents, plus repeat verification (test suites and live probes). No source was changed, and no installation or model download was performed during the audit. Audit HEAD: f9938bf (main).

Status legend: **IV** = IMPLEMENTED & VERIFIED · **IBU** = IMPLEMENTED BUT UNVERIFIED · **PI** = PARTIALLY IMPLEMENTED · **NI** = NOT IMPLEMENTED · **BR** = BROKEN.

> **Historical snapshot:** This document records repository state as of the audit date. Later work may have changed code and verification counts. Check current source and newer PRs before treating any status below as current.

## 1. Re-verification performed (2026-12-28)

| Test | Recorded result |
|---|---|
| scripts/selftest.cmd | 13 PASS / 0 FAIL; Qwen4 proxy UP, engine loaded, VRAM approx. 7368 MiB |
| scripts/verify_orchestrator.py | 104 PASS / 0 FAIL |
| scripts/verify_video_ops.py | 83 PASS / 0 FAIL |
| scripts/verify_auto_compile.py | 39 PASS / 0 FAIL |
| scripts/verify_motion_backend.py | 62/63; one environment failure because output/test-video/hf-project fixture was absent (handle_render 404, created=None) |
| scripts/verify_image_adjust.py | 68/69; one thumbnail race: thumb_url=None because thumbnail was created after job status became completed (studio_ui.py lines 1156 vs 1164) |
| node scripts/audit_ui.mjs | 60/60 states PASS; zero console/page errors or overflow |
| python scripts/build_ui.py --check | STALE; ui/index.html had not been rebuilt from latest ui/src |
| Live orchestrate() in local-ai mode | source=qwen4, intent=video_clip, no approval for a light job; real Qwen4 path demonstrated end-to-end |
| Runtime ports | 47900, 18500, 8765 UP; 8188 down (ComfyUI on-demand, normal) |

## 2. Key findings

1. **OpenCode Free had no adapter.** The free mode was a stub returning free-ai-unavailable and deterministic fallback. No OpenCode invocation existed in core. UI text accurately stated that Free mode did not call external AI.
2. **No provider abstraction existed.** QwenClient was hard-coded; the orchestrator was one AI plus deterministic fallback, not multi-AI.
3. **Adaptive was not cross-provider.** It only fell back within local-ai for preflight, bad JSON, unavailable, or error cases.
4. **Two of seven planned models were absent:** Z-Image-Turbo and Wan 2.2 had no files, downloader entries, workflows, or integration. Whisper and Supertonic 3 were subsequently completed on 2026-12-29 (transcribe/narrate operations, UI, benchmark). Qwen2.5-VL mmproj existed but had no vision consumer after llama.cpp removal; its text encoder was used by ComfyUI.
5. **Shared systems existed but were separate:** job pipeline (threads + subprocess + persistent history, no persistent queue), tested Resource Manager, tested approval system, and per-project assets without a global library.
6. **No educational-video pipeline existed.** Motion compose copied instructions manually to Claude or OpenCode; no complete narration/subtitle/video-generation workflow existed at audit time.
7. **Working-tree hygiene was poor at audit time:** five uncommitted files, stale UI build, commit f9938bf occurred during the audit, and core/mode.json was set to free, so orchestration used deterministic fallback rather than Qwen4.
8. **Two verification failures were small real defects:** the Motion fixture was not auto-created by its suite, and the image-adjust thumbnail race caused a missing thumb_url. Neither represented a major feature regression.

## 3. Gap comparison

| # | Area | Actual state at audit | Target | Status | Gap |
|---:|---|---|---|---|---|
| 1 | Qwen4-35B controller | Strata 0.1.93, proxy 47900 UP, engine loaded; live orchestrate source=qwen4 | Local primary controller | IV | — |
| 2 | Qwen-Image-Edit-2511 | Q3_K_S + VAE + Lightning LoRA; ComfyUI workflow and 768/1024 benchmarks | Local AI image editing | IV | Multi-reference P2b and 2048 benchmark P3 remained |
| 3 | Qwen2.5-VL-7B | ComfyUI text encoder; mmproj without vision consumer | Image/video vision analysis | PI | Vision role not integrated into a workflow |
| 4 | Z-Image-Turbo | No model/workflow/downloader entry | Fast text-to-image | NI | Entire feature absent |
| 5 | Wan 2.2 | Absent | Text/image-to-video | NI | Entire feature absent |
| 6 | Whisper | faster-whisper large-v3-turbo; transcribe → SRT; UI and benchmark later recorded | Automatic subtitles | IV (after 2026-12-29) | — |
| 7 | Supertonic 3 | ONNX model; narrate → WAV; audio mix and benchmark later recorded | TTS narration | IV (after 2026-12-29) | — |
| 8 | Local AI mode | Qwen4 through Strata; deterministic fallback | Local AI mode | IV | — |
| 9 | OpenCode Free | Stub and deterministic fallback; no adapter | External free AI | NI | Adapter, preflight, and outbound-data consent |
| 10 | Manual mode | No-AI deterministic fallback, tested | No-AI mode | IV | — |
| 11 | Adaptive mode | Internal local-ai fallback only | Automatic provider selection with explanation | PI | Provider abstraction and real Free adapter required |
| 12 | Approval system | ApprovalStore, revalidation, four handlers, TTL/deny/traversal/expiry tests | Unified approval | IV | One orchestrator entry point; manual UI actions intentionally separate |
| 13 | Provider abstraction | Hard-coded QwenClient | Multi-provider adaptive system | NI | Provider interface and registry |
| 14 | Five UI screens | Home/Image/Video/Motion/System, 60-state audit, ID+EN | Five screens | IV | — |
| 15 | Home orchestrator | Prompt → plan → intent → approval → execute; whitelist clarification; 104 checks | Unified orchestration | IV | Only one AI provider |
| 16 | Job pipeline | Threads/subprocess, persistent history, cancel, timeout, orphan recovery, heavy RM lock | Persistent unified jobs | PI | No persistent queue, retry, provenance, or cross-screen job entity |
| 17 | Resource Manager | Lock/gate, Strata pause/resume, watchdog, recovery; measured and tested | All heavy jobs through RM | IV | — |
| 18 | Asset library | Per-project assets; list_media limited to MP4/image glob | Global reusable library | PI | No global index, tags, or cross-module reuse |
| 19 | Video tools | Nine registry operations plus analyze/scenes/extract/compile; 83/83 checks at audit | FFmpeg editing | IV | — |
| 20 | Highlight compilation | Scene + motion + EBU R128 audio scoring, multi-video, crossfade; 39/39 | Highlight reel | IV | One-click EDL-to-reel path (P4) remained |
| 21 | Motion graphics | Four template scaffolds, browse-only catalog, RM rendering; 62/63 | Motion scaffold | IV | Other catalog blocks rejected by design |
| 22 | Video projects/timeline/export presets | Interactive timeline, presets, storyboard commits existed | Projects + presets | IBU | No dedicated verification suite; static UI audit only |
| 23 | Educational video pipeline | Manual prompt-copy workflow | Script → narration → visuals → subtitles → render | NI | Multi-step orchestration and model capabilities required |
| 24 | HyperFrames | 0.10.69 via hf.cmd, path gate, telemetry off, measured render | Motion rendering | IV | — |
| 25 | ComfyUI | 0.50.0 + GGUF node; on-demand | Image/video engine | IV | No Wan/Z-Image nodes/workflows |
| 26 | Documentation | README, plan, test, architecture docs | Living documentation | IBU | Some verification counts stale; P2b/P3/P4 open |
| 27 | Working-tree hygiene | Five uncommitted files, stale build, mode=free | Clean tree and synchronized build | BR (temporary) | Rebuild and commit WIP |

## 4. Staged roadmap (Stages 0–11)

The order follows actual dependencies. Recorded hardware target: i5-12400F, 32 GB RAM, RTX 4060 8 GB VRAM, Windows 11.

### Stage 0 — Working-tree hygiene and verification baseline
**Goal:** clean tree, green suites, accurate documentation. No new feature. Resolve stale UI build, five uncommitted files, fixture setup, thumbnail race, and stale test counts. Rebuild UI; fix the Motion fixture and create thumbnails before marking jobs completed; run five suites, UI audit, and self-test; update docs. Acceptance: clean or explicitly committed WIP, all suites exit 0, 60/60 UI states, accurate documented counts. Preserve job API behavior, response shapes, and approval flow.

### Stage 1 — Provider abstraction
**Goal:** introduce a minimal provider interface without rewriting orchestration. Add ProviderClient with preflight() and chat(messages); make QwenClient the first implementation; add a provider registry. Keep orchestrate() signature and all source/note/fallback behavior unchanged. Use fake-client contract tests and a live local-ai probe. Acceptance: identical behavior across existing modes and regression suite green. Preserve intent whitelist, plan validation, ApprovalStore, and API JSON shapes.

### Stage 2 — Real OpenCode Free adapter
**Goal:** make free mode call an external free model through OpenCode, only after explicit consent for outbound user data. First probe the local OpenCode API read-only; do not assume its protocol. Implement OpencodeClient, health preflight, recorded session consent, deterministic fallback, and honest ID/EN UI indicators. Do not modify the project's local opencode.json. Acceptance: source=opencode-free when healthy; honest fallback when unavailable; no outbound request without consent.

### Stage 3 — Real Adaptive mode
**Goal:** select providers by health and expose the reason. Priority: healthy local-ai first; otherwise Free only with consent; otherwise deterministic fallback. Implement a pure, tested choose_provider() function, integrate it into orchestrate(), and add transparent provider/reason UI badges. Preserve existing API contract, approvals, and deterministic fallback.

### Stage 4 — Unified persistent job pipeline
**Goal:** make jobs durable across screens and server restarts. Add an atomic persistent queue under workflows/queue, provenance (orchestrator/manual/approval ID), retry policy by job type, project_id, and recovery of interrupted jobs as queued. Keep Resource Manager as the sole heavy-job gate. Add idempotency keys and a verify_jobs.py suite covering restart, cancel, and retry. Keep existing /api/jobs response shape additive-only, RM lock, and 3600 s timeout.

### Stage 5 — Global asset library
**Goal:** index image/video/audio assets globally and reuse them across modules. Add JSON registry, reusable thumbnails, minimal provenance tags, /api/assets endpoint, pickers in Image/Video/Motion, and make orchestrator list_media() read the registry. Register completed job outputs automatically. Integrate retention so referenced assets are not pruned; reference files rather than duplicating them. Preserve existing project behavior and make projects.json changes additive.

### Stage 6 — Whisper automatic subtitles
**Status recorded 2026-12-29: COMPLETE.** faster-whisper large-v3-turbo (1.62 GB fp16) was selected; measured peak VRAM 2.6 GB. transcribe produces SRT, benchmark is in the test-results document, verify_video_ops reached 103/103, and the nine existing operations plus manual SRT path remained unchanged.

### Stage 7 — Supertonic 3 TTS narration
**Status recorded 2026-12-29: COMPLETE.** Supertonic 3.1.1 ONNX CPU, repository Supertone/supertonic-3, openrail license, 31 languages including Indonesian, voices M1–M5/F1–F5. narrate produces WAV and existing audio operation mixes it. E2E benchmark recorded 3.3 s narration and 0.3 s mix. Existing mix/volume operations remained unchanged.

### Stage 8 — Z-Image-Turbo text-to-image
**Goal:** fast text-to-image drafts for visuals and motion assets. Verify ComfyUI/node support and model fit within 8 GB before committing to implementation. Add downloader, workflow, runner, benchmark, and Image UI mode. Acceptance: measured image generation under a documented threshold. Preserve the existing Qwen-Image-Edit path.

### Stage 9 — Wan 2.2 video generation
**Goal:** short text/image-to-video clips for motion/educational content. Verify ComfyUI support and smallest quantized model first; benchmark 480p/720p through RM, ingest outputs into Video timeline and asset library, and document honest capacity limits. Review the 3600 s job timeout if render times require it. Preserve nine editing operations and interactive timeline.

### Stage 10 — End-to-end educational video pipeline
**Goal:** one prompt produces an educational video: script → scenes → narration → visuals → subtitles → render. Add a multi-step video_education intent, per-stage approval, project artifacts, resumability, progress UI, mock-engine tests, and one documented real 30–60 s E2E run. Every step must be idempotent and resumable. Preserve existing intents, single-step approval, and motion templates.

### Stage 11 — Consolidation and closure of earlier gaps
**Goal:** close P2b/P3/P4 from the development plan and run full regression. Items: multi-reference image edit via second image input; official 2048×2048 benchmark; one-click EDL-to-highlight-reel composer; update plan/test/architecture/README docs; run all verification suites. Dependencies: Stages 0–10. Acceptance: all plan items closed, docs match source, all suites green, and a new audit reports zero open gaps. Preserve public API contracts, Resource Manager, and approval behavior.

## 5. Operational notes

- At the audit snapshot, core/mode.json was set to free; orchestration therefore used deterministic fallback until Stage 2. To use real Qwen4 at that time, the recorded command was scripts/mode.cmd local-ai.
- The working tree was out of sync; complete Stage 0 before feature stages.
- ComfyUI on port 8188 was intentionally stopped while idle; image jobs were started on demand through scripts/comfyui.cmd and Resource Manager.

**Vision summary at audit time:** seven planned models: three present (one partially integrated, Qwen2.5-VL vision); three modes: two real and one stub; five UI screens complete and tested; shared systems: Resource Manager and approval tested, jobs and assets partial, educational pipeline absent. The largest gaps were provider adapters/multi-AI and the planned generative models. Stages 6 and 7 were subsequently marked complete on 2026-12-29.
