# Development Plan

Updated: 2026-12-28  
Basis: capability facts verified directly against engine code (baseline `ea5e9b7`, clean working tree). Measured figures refer to `HASIL-UJI-DAN-BENCHMARK.md`. `DESAIN-FITUR.md` and `DESAIN-MOCKUP-UI.md` are no longer in the repository (removed/consolidated on 2026-12-27; see §6.3 of the test-results document). Feature candidates below come from the operator brief and repository documentation.

## 1. Finalized decisions

1. First rename the video chip “Best moments” to “Scene detection”; a real highlight reel (select_highlights → create_clip → concatenate sequence) is assigned to **P4**.
2. Video watermarking and multi-reference image editing are **planned**, with the note “requires a small engine change.”
3. This document (`documentation\\RENCANA-PENGEMBANGAN.md`) is the canonical location for the finalized plan.

## 2. Development stages

### P1 — Rename the chip to “Scene detection” (label only)

| Aspect | Details |
|---|---|
| Scope | `ui\\src\\ext\\video.js:8` (`chipMomen:'Momen terbaik'`) and `:34` (`'Best moments'`) → “Deteksi scene” / “Scene detection” |
| Engine | No change. `POST /api/video` action=`scenes` already exists and is tested (`core\\studio_ui.py:1662-1667`, subprocess `core\\select_highlights.py`) |
| Verification | `python scripts\\build_ui.py`, `python scripts\\build_ui.py --check`, `node scripts\\audit_ui.mjs` (server running) |
| Status | **COMPLETED 2026-12-28** (commit `c383649`): ID+EN labels changed; build and check OK; UI audit 60/60 PASS |

Reason: the chip currently performs scene detection and produces an EDL; it does not create a reel. “Best moments” overpromises. Renaming first keeps the UI honest before P4.

### P2 — Two small engine features (planned; decision #2)

**a) Video watermark**

| Aspect | Details |
|---|---|
| Engine status | Initially absent (repository-wide search for “watermark” returned zero). FFmpeg `drawtext` pattern is already used by `_op_subtitle` (`core\\video_tools.py:287`). |
| Work | Add an operation to `VIDEO_OPS` (`core\\video_tools.py:363-475`) reusing the drawtext pattern; parameters: text, position, size, opacity. |
| UI | Add a panel to the Video screen; all strings go through parallel ID+EN `tr()` translations. |
| Verification | Extend `scripts\\verify_video_ops.py`; the previous baseline was 77/77. |
| Status | **COMPLETED 2026-12-28**: added `_op_watermark` and `watermark` registry entry (text/position/size/opacity), UI panel, and ID+EN strings; `verify_video_ops` 83/83 PASS (77 existing + 6 watermark checks), UI audit 60/60 PASS. |

**b) Multi-reference image editing**

| Aspect | Details |
|---|---|
| Engine status | The workflow blueprint already supports multiple references: two `TextEncodeQwenImageEditPlus` nodes (`image\\workflows\\qwen-edit-2511-gguf.json:64,82`) and two `FluxKontextMultiReferenceLatentMethod` nodes (`:74,92`). However, `image\\run_workflow.py` fills only one `LoadImage` (`--image` single input at line 203; one node override at line 147). |
| Work | Add a second image input and connect it to the second encode node; preserve the 1024 path (non-1024 resolution removes `FluxKontextImageScale`). |
| UI | Add a second file input to the Image screen; strings use `tr()`. |
| Verification | Extend `scripts\\verify_image_adjust.py` or add a workflow-specific check; preserve the 70/70 baseline. |

### P3 — 2048×2048 benchmark (before promising high resolution)

| Aspect | Details |
|---|---|
| Engine status | Code permits the size (no cap in `run_workflow.py`), but it has NOT been measured. Official records cover only 768 and 1024 (`image\\bench-results\\`). |
| Measured comparison | 1024×1024 at 40 steps: wall time 1248.1 s, peak VRAM 6943 MiB, peak RAM 31160 MiB (95.6%, 3.7 GB offload). Lightning LoRA at 8 steps, 1024: 125.1 s. |
| Extrapolation (not a measurement) | 2048×2048 is about 4.19 MP → roughly 4× wall time, about 87 minutes at 40 steps on an 8 GB GPU / 32 GB RAM. |
| Work | One official run: `python core\\resource_manager.py run --profile heavy -- python image\\bench_run.py` targeting 2048×2048; record in `image\\bench-results\\` and the test-results document (time, RAM, VRAM, CPU, GPU, quality). |
| Decision gate | Promise 2048 in the UI only if measured results fall within acceptable limits; otherwise cap and document it. |

### P4 — One-click highlight reel

| Aspect | Details |
|---|---|
| Engine status | Three primitives exist and have measurements: `select_highlights()` (`core\\select_highlights.py:100`, EDL JSON output; measured: 30 s target from a 60 s video → 30.0 s, `within_tolerance=True`; from a 15 s video → 15.0 s, exit code 2), clip (`core\\studio_ui.py:1634-1656`), and concat (`core\\video_tools.py:364-371`). GAP: no job currently chains EDL → clip loop → concatenate. |
| Work | Add an engine step that consumes the EDL and produces one reel; then expose a UI button after “Scene detection” results are available. |
| Dependency | P1 (the chip label must first accurately say “Scene detection”). |
| Verification | Add checks to `scripts\\verify_video_ops.py`; run an end-to-end test using an existing test video. |

## 3. Out of scope for now

| Item | Reason |
|---|---|
| Automatic Whisper subtitles | Not implemented (see §8 of the test-results document); the `subtitle` operation accepts manual SRT/text only (`core\\video_tools.py:445-460`). |
| HyperFrames block catalog in motion scaffold | `/api/hf-catalog` is browse-only; `/api/motion-scaffold` rejects templates outside the four-entry registry (400, `core\\studio_ui.py:1956`). Requires a larger engine change; reassess after P2. |
| `cpu_temp` is null on Windows | Cosmetic; sensor-source improvement (test-results §8). |
| Instant image-generation speed promises | Physical limit is about 20–28 minutes/MP (RAM/GPU-bound; test-results §8). |

## 4. Quality gates for every stage

1. UI: edit only `ui\\src\\*`, then run `python scripts\\build_ui.py`; `--check` must PASS; `node scripts\\audit_ui.mjs` must PASS (60 states).
2. Keep the regression suite green: `verify_video_ops` 83/83, `verify_motion_backend` 55/55, `verify_image_adjust` 70/70 (208/208 total), and `selftest` 13 PASS.
3. Heavy jobs (2048 benchmark, 1080p render) must run through `python core\\resource_manager.py run --profile heavy -- <command>`.
4. All UI strings must have parallel ID+EN entries through `tr(key)`.

## 5. Appendix: final GAP table (capability facts)

| Candidate feature | Engine evidence | UI evidence | Gap / decision |
|---|---|---|---|
| “Best moments” chip | `select_highlights.py:100` exists; invoked only as CLI from `scenes` (`studio_ui.py:1662-1667`) | Chip at `ui\\src\\screens\\video.html:53`; label in `ui\\src\\ext\\video.js:8` | Rename to “Scene detection” (P1); reel is P4 |
| One-click highlight reel | Primitives exist; no EDL orchestrator | Not present | Engine primitives exist / UI missing; P4 |
| Video watermark | Initially absent; `drawtext` pattern in `_op_subtitle` (`video_tools.py:287`) | Not present | Planned as a small engine feature (P2a) |
| Multi-reference image editing | Two encode nodes in blueprint; runner accepts one image (`run_workflow.py:203,147`) | One file input on Image screen | Planned as a small engine feature (P2b) |
| 2048×2048 output | Code allows it, but unmeasured; only 768/1024 records | — | Benchmark first (P3) |
| Block catalog in Motion | `hf-catalog` browse-only; scaffold returns 400 for unknown template (`studio_ui.py:1956`) | Four templates only | Larger engine change; defer |
| Automatic subtitles | Not implemented | Manual only | Out of scope |

Three questions answered by the capability facts: (1) scaffold accepts only the four registered templates, not arbitrary catalog blocks; (2) `select_highlights` is not yet a one-click reel and needs a composition step; (3) there is no 2048×2048 measurement—only an extrapolation.
