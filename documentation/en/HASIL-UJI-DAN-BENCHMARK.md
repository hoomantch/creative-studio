# Test Results and Benchmarks

**Last updated: 2026-12-27**

All measurements below were recorded on the development machine: Intel i5-12400F, NVIDIA RTX 4060 8 GB (8188 MiB), 32 GB RAM, Windows 11, NVIDIA driver 621.47 (CUDA UMD 13.5).

> Historical evidence only. These results are not current CI status or guarantees for another machine or checkout. Heavy tests in this record paused the local Qwen4 runtime; do not repeat them merely to refresh a number without explicit approval.

## 1. Resource Manager and Strata

The recorded setup had replaced the former llama.cpp + llama-swap stack.

| Test | Recorded result |
|---|---|
| Pause (runtime.stop) | 3–5 s; VRAM 6859–7232 → 544–834 MiB; proxy remained UP |
| Status while paused | proxy=UP engine=down runtime=stopped; exit 1 |
| Resume | Engine loaded in 26–30 s; VRAM returned to approx. 6.9–7.0 GB; warmup 2–4 s |
| Heavy echo job | Lock → pause → job OK → resume → warmup → lock released; exit 0 |
| Consecutive heavy job | Repeated cycle succeeded; exit 0 |
| Lock held by another PID | Job rejected; exit 1 |
| Pause then recover | Engine detected down and automatically resumed; exit 0 |
| Recover while healthy | "no recovery needed"; exit 0 |
| HyperFrames 1080p, 10 s render | 46.7 s total; VRAM min 447 / peak 6943 MiB; peak GPU 59%, CPU 97%, RAM 30268/32600 MB; valid 1920×1080 H.264 output |
| ComfyUI smoke start | ComfyUI 0.50.0 ready in 16.7 s after Qwen4 pause; resume approx. 30 s + 2.8 s warmup; total approx. 56 s; exit 0 |

## 2. FFmpeg 9.1 and HyperFrames 0.10.69

- NVENC vs software on a 60 s 1080p30 clip: h264_nvenc preset p5 took 7.17 s (8.55× real time), libx264 medium CRF 23 took 10.06 s; NVENC was 1.4× faster. Software was faster on a 10 s clip because of GPU initialization overhead.
- Frame-accurate clip operation: 5.000 s / 150 frames. Concatenating two 5 s clips produced 10.023 s with intact H.264 + AAC streams.
- Video analysis matched ffprobe: duration 60.0 s, size 63646432, fps 30.0.
- Scene detection found a change at t=10.0, score 0.4, threshold 0.3.
- Highlight selection: 30 s from 60 s produced 30.0 s (3 entries); 10 s from 15 s produced 10.0 s; impossible 30 s from 15 s returned 15.0 s, within_tolerance=false, exit 2 rather than forcing duration.
- HyperFrames telemetry was disabled in its config. The user-level .hyperframes directory was not recreated by hf.cmd.
- Path gate rejected external projects, junctions/reparse points, and output destinations outside the project; internal paths and render commands passed.

## 3. ComfyUI image benchmark — Qwen-Image-Edit-2511 Q3_K_S

Workflow: 40 steps, CFG 4.0, seed 42, prompt to change the background to a sunset beach, source photo-1024.jpg. Each run cold-started ComfyUI, sampled metrics at 1 Hz, and used Resource Manager heavy mode with Qwen4 paused.

| Metric | 768 run | 1024 run |
|---|---:|---:|
| Status | success | success |
| ComfyUI startup | 20.7 s | 13.1 s |
| Wall time | 990.5 s | 1248.1 s |
| Seconds per step | 24.8 | 31.2 |
| Peak VRAM | Not recorded (parser bug) | 6943 MiB |
| Peak GPU utilization | Not recorded | 100% |
| Peak GPU temperature | Not recorded | 63.1 °C |
| Peak RAM | 29054 MiB (89.1%) | 31160 MiB (95.6%) |
| Peak CPU | 55.8% | 65.4% |
| ComfyUI peak RSS | 22220 MiB | 24559 MiB |
| Model offload to RAM | 3453.99 MB | 3722.90 MB |
| OOM | No | No |
| Nodes registered / missing | 1179 / 0 | 1179 / 0 |
| Output | 768×768 PNG, 628401 B | 1024×1024 PNG, 1118334 B |

Both runs used the Qwen2.5-VL text encoder and mmproj. The 1024 result was sharper; both were judged usable. The subject and composition remained intact, with clean edges and no major artifacts. Actual speed was about 20–28 minutes per megapixel, far above the 1–5 minute target, mainly due to forced RAM offload and saturated GPU. A parser issue where nvidia-smi power.draw returned [N/A] was fixed per field. The 768 VRAM value remained unrecorded; 3.45 GB offload suggested nearly full VRAM use (about 7.9 GB).

Cold-start times (20.7 s then 13.1 s) differed due to OS/disk cache; node registration and load/offload behavior were consistent, not bitwise deterministic.

## 4. Lightning LoRA fast mode

The Lightning LoRA used 8 steps, CFG 1.0, shift 3.1 + CFGNorm, seed 42. It was loaded through LoraLoaderModelOnly and verified through ComfyUI object info. CFG 1.0 was used because the preset disables CFG.

| Metric | 40 steps, no LoRA, 768 | 8 steps + LoRA, 768 | 8 steps + LoRA, 1024 clean |
|---|---:|---:|---:|
| Wall time | 990.5 s | 147.3 s | 125.1 s |
| Seconds per step | 24.8 | 18.4 | 15.6 |
| Speedup | — | 6.7× | 7.9× |
| Output | 768 PNG, 628401 B | 768 PNG, 596186 B | 1024 PNG, 1176402 B |
| Quality | Sharper fine detail | Very close, slightly softer | Very close, slightly softer |

The recorded recommendation was 8-step LoRA for drafts/iterations and 40 steps without LoRA for final output. The clean 1024 run used the Qwen4 hold gate and completed in 125.1 s. ComfyUI optimization flags fast-disk, high-ram, and fast recorded 10.1 s startup, 127.1 s wall time, 7516 MB peak VRAM, and equivalent quality (0.2% output-size difference).

## 5. End-to-end tests

Temporary test media were deleted after testing; the projects directory was empty at that time.

| Path | Result |
|---|---|
| Video analyze | 8 s, 640×360, H.264 High, 24 fps, 192 frames; exit 0 |
| Clip from 1 s for 3 s | 3 s / 72 frames; exit 0 |
| Extract at 1 fps | 3 PNG frames; exit 0 |
| Strata process shape | One strata.exe + one serve.server, plus runtime supervisor and strata-vision.exe |
| HyperFrames via heavy RM | 10 s / 300 frames at 30 fps; render 8.1 s; valid MP4 |
| Image edit via heavy RM | 512×512, 8 steps; 211.5 s including load/unload; ComfyUI ready in 14.1 s; valid PNG |

All recorded E2E paths passed. Follow-up fixes included the nvidia-smi parser, live-managed-runtime handling in Resource Manager, and a 3600 s heavy-job timeout.

## 6. Backend, UI, and live API verification (2026-12-27)

Three backend suites ran against a separate test server:

| Suite | Coverage | Result |
|---|---|---:|
| verify_video_ops.py | Trim, merge, text/audio/transitions/speed/color/ratio, delete, stats/status, cache | 77/77 PASS |
| verify_motion_backend.py | Template gallery, project scaffold, wizard brief wiring | 55/55 PASS |
| verify_image_adjust.py | Seven Pillow adjustment sliders, crop/rotate/flip, history, Indonesian errors | 70/70 PASS |
| **Total** | | **202/202 PASS** |

Light self-test: 13 PASS, 0 WARN, 0 FAIL. It covered Python syntax, JSON, path registry, assets, model files, RM lock logic, video tools, HyperFrames path gate, telemetry, tool help, runtime status, and a light RM job.

Live server smoke checks returned expected responses: GET /api/status, /api/stats, /api/benchmarks, /api/hf-projects, /api/video-ops, /api/cache-info, /api/hf-catalog, and /api/logs returned 200. Unknown POST /api/system action returned 400. POST pause then resume jobs completed. GET /api/system returned 404 because the endpoint is POST-only.

System stats included CPU/RAM/GPU/VRAM/disk/OS/uptime fields. CPU temperature was null on Windows without a sensor driver. UI displayed null as an em dash or hid the row rather than showing zero. The LibreHardwareMonitor + PawnIO experiment was cancelled and its driver, service, scheduled task, firewall rules, files, and code artifacts were removed.

Full UI audit: 60 states across three viewports, two themes, two languages, and five tabs; zero console/page errors, failed requests, horizontal overflow, dead buttons, or terminology violations. UI build check passed. Rubric scores (threshold 9/10): Dashboard 9.2, Image 9.4, Video 9.2, Motion 9.4, System 9.2.

The repository documentation was then consolidated into README, Architecture and Operations, and this test/benchmark document. Obsolete design and handoff docs were merged or removed. The local Git history was reinitialized at that historical point.

## 7. Highlight compilation verification (2026-12-28)

Audio-aware scoring and Web UI parameters segment, max_share, and threshold were added.

| Check | Result |
|---|---|
| verify_auto_compile.py, including audio scoring/fallback, CLI, POST validation | 39/39 PASS |
| Synthetic audio scoring | -20 dB window beat -45 dB with score 0.9 and "audio stands out"; no-audio path retained prior score |
| UI build check | Passed |
| UI audit | 60/60 states PASS; zero overflow and console errors |
| Live compile endpoint | Job b44a55c0 completed; params persisted; output duration 3.000000 s |

PySceneDetect was not installed; scene detection continued through FFmpeg select.

## 8. Speech E2E: automatic subtitles and TTS narration (2026-12-29)

Video registry gained transcribe (video → SRT, faster-whisper large-v3-turbo) and narrate (text → WAV, Supertonic 3). One heavy RM test ran a 6 s synthetic clip through narration, audio mixing, and transcription.

| Step | Wall time | Peak VRAM | Peak RAM | Peak CPU |
|---|---:|---:|---:|---:|
| Clip setup | 0.9 s | 969 MiB | 7690 MB | 0% |
| Narrate, Supertonic 3 CPU ONNX | 3.3 s | 948 MiB | 8013 MB | 94% |
| FFmpeg audio mix | 0.3 s | 948 MiB | 7520 MB | 0% |
| Transcribe, faster-whisper CUDA fp16 | 4.0 s | 2601 MiB | 8781 MB | 18% |

The RTX 4060 8 GB was used. Resource Manager paused Qwen4 (VRAM 7300 → 969 MiB), then resumed and warmed it in 2.2 s. Whisper model size was 1.62 GB (SHA256 verified); Supertonic 3 was 401 MB across 16 files.

Narration produced an 8.92 s, 44.1 kHz WAV in 3.3 s. Transcription produced two SRT segments with valid monotonic timestamps. Word recall was 0.667; the phrase "secara lokal di komputer Anda" was cut because a 6 s shortest mix truncated the 8.9 s narration tail, not because of model failure. A pure sine tone produced a hallucinated phrase, a known Whisper behavior on non-speech tones. verify_video_ops passed 103/103; selftest passed 13/13.

Fixes included HTTP 416 resume handling in the downloader, NumPy duration handling in Supertonic, pinning av==18.1.0 because PyAV 19 removed metadata_errors used by faster-whisper 1.2.1, adding cu12 CUDA DLL packages for ctranslate2, and per-field nvidia-smi sampling.

## 9. Agent Task & Approval UI (Stage 6, 2026-12-31)

The **Agent** tab was added to the Web UI (`ui\src\screens\agent.html` + `ui\src\ext\agent.js`) with supporting read-only endpoints `GET /api/agent/profiles` (registry metadata without `system_prompt_ref`) and `GET /api/agent/approvals` (agent approval ledger without `nonce`).

| Check | Result |
|---|---|
| `ai\venv\Scripts\python.exe scripts\verify_agent_task_api.py` | **19/19 PASS** (including profiles, approvals without nonce, draft-only policy) |
| `ai\venv\Scripts\python.exe scripts\verify_agent_task_executor.py` | **5/5 PASS** (pending approval, changed parameters rejected, single use, wrong agent rejected) |
| `ai\venv\Scripts\python.exe core\selftest.py --ci` | **8 PASS, 0 WARN, 0 FAIL** |
| `python scripts\build_ui.py --check` | OK (`ui\index.html` in sync with `ui\src`) |
| `node scripts\audit_ui.mjs` (full) | **72/72 states PASS**, zero console/page errors, failed requests, overflow, dead buttons, or terminology violations |
| `scripts\verify_agent_policy.py`, `verify_agent_registry.py`, `verify_tool_gateway.py`, `verify_task_manager.py`, `verify_orchestrator.py` | PASS |
| Live server smoke `GET /api/agent/profiles` & `GET /api/agent/approvals` | 200 JSON |

Supervised UI flow: a `ready` `image` task with an `input_ref` → seven sliders/geometry/format panel → approval request (202) → pending approval shown → "Approve & run" reuses the same `approval_id` → `output_ref` preview. The UI only displays backend state; enforcement stays in the Policy Gate/Tool Gateway.

Note: `scripts\gen_ui_css.py --check` still fails on baseline component classes styled inline in `ui\src\shell_head.html` (not part of CI); the new `agent-*` classes are mapped in `gen_ui_css.py` and `ui\static\app.css` was regenerated.

## 10. Motion flow verification (2027-01-01)

Motion flow overhaul: starter templates rewritten as GSAP 3.14.2 compositions with paused timelines (`window.__timelines[comp] = tl`) and duration/style/subtitle/brand-asset placeholders; backend stores `duration`/`style`/`subtitle`/`brief`/`assets` in `brief.json`, injects logo/media/music into the composition, and provides `POST /api/motion-preflight` (`lint`/`check`) plus a synchronous lint gate in `POST /api/render` (422 with no job); UI reworks the five-step wizard, changed-configuration warning, project-scoped preview, render job panel, and block catalog panel.

| Verification | Result |
|---|---|
| `scripts\verify_motion_backend.py` | **74/74 PASS, exit 0** — placeholders + GSAP markers in all 4 templates, persisted duration/style/brief, duration clamp, logo/media/music markup, `lint`/`check`/invalid-mode preflight, broken project, 422 render gate with no job, RM heavy cmd/meta contract, no real RM job |
| Starter templates (4) | `hf lint --json` 0 errors/0 warnings/0 info; `hf check --json` `ok: true` with 0 errors/0 warnings in lint/runtime/layout/motion/contrast/craft (audio `infoCount` 1); `sosial` layout fits the 9:16 safe area |
| Live API (`127.0.0.1:8765`) | Scaffold `duration=7.5`, `style="3D Brand"` -> `data-duration="7.5"`, `data-style="3D Brand"`, timeline and `brief.json` fields correct; upload logo/media/music -> scaffold injects `asset-logo`, `asset-media`, `<audio src="assets/...">` and moves all three files to `assets/`; preflight `lint` `ok:true` 0/0/0, `check` `ok:true` 0/0 (sections lint/runtime/layout/motion/contrast/craft/audio) |
| Real render via RM heavy | 3 s `promo` project + logo + media + real 440 Hz MP3: **8.0 s** render; output 1920x1080 30 fps H.264 + **AAC 48 kHz stereo**, 3.000 s, 781,919 bytes; audio mean -24.1 dB / max -19.7 dB (not silent); frames at 0.4/1.5/2.7 s show logo, media, and subtitle; Qwen4 resumed + warmed up; test artifacts cleaned |
| Live UI (headless Edge CDP) | Brief step has no create-project button; 4 template cards + auto-select; UI scaffold creates 1 project; re-creating unchanged adds no project; configuration changes show the warning; catalog 24 items of 452; preflight `lint`/`check` from UI; Preview shows empty state for new project and job `bda30cde` for `animasi-10-detik`; history click syncs project; intrinsic video ratio (`aspect-ratio: auto`); 0 CDP errors |
| Full UI audit (`node scripts\audit_ui.mjs`) | **72/72 states PASS, exit 0** — 0 console/page errors, 0 failed requests, 0 overflow, 0 state errors, 0 dead buttons, 0 terminology violations (report-only info: 32 ellipsis, 32 clipped text) |
| Build & self-test | `scripts\build_ui.py --check` OK (365,510 bytes); `core\selftest.py --ci` **8 PASS, 0 WARN, 0 FAIL** |

## 11. Limitations at the time of testing

See [feature status in Indonesian](../id/STATUS-FITUR.md) for current capabilities.

1. Image processing speed was about 20–28 minutes/MP, far above the 1–5 minute target, due to 32 GB RAM and 8 GB VRAM constraints.
2. nvidia-smi power.draw returned [N/A] on this GPU; per-field parsing was fixed.
3. Qwen4 pause lasts only until an inference request arrives; the Strata proxy can restart the engine. Heavy jobs use qwen4.hold to prevent parallel auto-loading.
4. A heavy job pausing Qwen4 can interrupt chat sessions. Run such work in the background and do not poll chat during the pause.
5. CPU temperature is unavailable on Windows without a sensor driver; API returns null and UI shows an em dash. No third-party driver was installed.
6. RM locks use PID + age. Dead-owner locks are cleaned on the next run; residual risks include PID reuse within the 3900 s heavy window or a live stuck owner.
7. No firewall-free packet capture evidence was recorded for HyperFrames; telemetry-off configuration was verified.
8. Free model terms in OpenCode Free mode depend on external provider policies.
9. Whisper transcribe supports 31 languages including Indonesian. TTS recall can be reduced if shortest mix truncates narration; non-speech tones can cause hallucinated segments. vad_filter is enabled. Dependencies were pinned to av==18.1.0 plus nvidia-cublas-cu12 and nvidia-cudnn-cu12 for CUDA.

## 12. Brief history

- 2026-12-25: Former-stack audit and backup; project foundation and initial Resource Manager.
- 2026-12-26: Strata integration replacing llama.cpp/llama-swap; FFmpeg, HyperFrames, ComfyUI, models and benchmarks; OpenCode modes; E2E; Lightning LoRA; Resource Manager hardening and self-test.
- 2026-12-26: Git initialization and ignore rules; video-tool robustness; Qwen4 hold gate; fast preset and ComfyUI optimization.
- 2026-12-26: First local Web UI for Image, Video, Motion, and System.
- 2026-12-27: Image adjustments, five-screen bilingual/theme UI, advanced video operations, system details/logs, 60-state UI audit, 202/202 backend checks.
- 2026-12-27: CPU sensor experiment removed; documentation consolidated; repository reinitialized.
- 2026-12-28: Adaptive AI Orchestrator, model modes, video projects, audio-aware scoring and compile controls; 39/39 auto-compile checks and 60/60 UI states passed.
- 2026-12-28: Audit reference pack, Home aggregate cards, System Model Catalog, thumbnail race fixes.
- 2026-12-29: Whisper transcription and Supertonic narration; bilingual UI; heavy RM wrapper; E2E speech benchmark; 103/103 video checks; downloader, PyAV, and CUDA DLL fixes.
- 2026-12-31: Stage 6 Agent UI (task board, approval center, supervised `image.adjust`, profile inspector) plus `GET /api/agent/profiles` & `/api/agent/approvals`; 19/19 API checks; 72/72 UI audit states; 8 self-test passes.
- 2027-01-01: Motion flow overhaul — four render-ready GSAP templates, persisted/injected duration/style/subtitle/brand assets, `lint`/`check` preflight + 422 render gate, five-step wizard with changed-configuration warning, project-scoped preview, render job panel, and block catalog; 74/74 motion backend checks; real 3 s RM heavy render with music/logo/media verified; 72/72 UI audit states; 8 self-test passes.
