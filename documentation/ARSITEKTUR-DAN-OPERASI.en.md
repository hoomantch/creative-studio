# Architecture and Operations

**Snapshot date: 2026-12-27**

> **Historical snapshot:** This document translates the architecture and machine-specific operational record captured on 2026-12-27. Versions, paths, hardware readings, runtime behavior, and procedures are historical observations—not guarantees about the current checkout or machine. Verify current source and configuration before following operational commands. In particular, do not pause, restart, or unload an active local model as an incidental test.

This document covers architecture, operations, Web UI design, versions, and licenses. Test results and benchmarks are in `HASIL-UJI-DAN-BENCHMARK.md`; the project overview is in `README.md`.

## 1. Hardware and operating system

| Component | Recorded value |
|---|---|
| CPU | Intel i5-12400F |
| GPU | NVIDIA GeForce RTX 4060, 8188 MiB VRAM |
| RAM | 32 GB (approximately 32600 MB measured) |
| Storage | 1 TB NVMe |
| OS | Windows 11 |
| Driver | NVIDIA 621.47 (CUDA UMD 13.5) |

## 2. Components and locations

| Component | Version | Location / access |
|---|---|---|
| Qwen4-35B-A3B abliterated (UD-IQ4_XS) | Strata 0.1.93 | Model in `C:\AI\Models`; OpenAI-compatible proxy at `http://127.0.0.1:47900` (managed by Strata); engine API from runtime status `api_url` (18502 when the proxy started the engine, 18500/18501 when the desktop did); management bridge: `C:\AI\Strata\control\python\python.exe -m strata_control.management` (cwd `C:\AI\Strata\control`, shared profile `app-1`) |
| OpenCode | — | Controller; local `opencode.json` based on shared `opencode.example.json` template (provider `strata`, model `qwen4-35b`) |
| ComfyUI | 0.50.0 (commit `934c2c68a64a`) + ComfyUI-GGUF (commit `6ea2651e7df6`) | `ai\ComfyUI`, launched only through `scripts\comfyui.cmd` at `http://127.0.0.1:8188` |
| Image models | Qwen-Image-Edit-2511 Q3_K_S + Qwen2.5-VL-7B-Instruct Q4_K_M + mmproj F16 + VAE + Lightning 8-step LoRA | `models\` (mapped into ComfyUI through `ai\ComfyUI\extra_model_paths.yaml`) |
| FFmpeg | 9.1-essentials_build (gyan.dev) | `core\ffmpeg\ffmpeg-9.1-essentials_build\bin\` |
| HyperFrames | 0.10.69 | `core\hyperframes`, launched only through `scripts\hf.cmd` (path gate `scripts\hf_path_check.py`, telemetry off, config home `core\hf-home`) |
| Project Python | 3.12.16 (uv-managed) + uv 0.14.0 | `ai\python\cpython-3.12.16-windows-x86_64-none\python.exe`, `ai\uv\uv.exe`; ComfyUI venv: `ai\venv` |
| Resource Manager | — | `core\resource_manager.py`, policy `core\resource_policy.json`, path registry `core\paths.json` |
| Web UI | — | `core\studio_ui.py`, `ui\index.html`, `ui\static\app.css`; local server at `http://127.0.0.1:8765` |

History: the former llama.cpp + llama-swap stack (`C:\AI\Qwen4-App`, `C:\AI\llama.cpp`, port 8080) had been removed from the system and replaced by Strata. No llama-swap component remained active. A proposed third-party CPU temperature sensor (LibreHardwareMonitor/PawnIO) was cancelled and all its artifacts removed.

## 3. Project directory structure

```
C:\AI\Creative-Studio\
  AGENTS.md  opencode.example.json  .python-version  .gitignore
  ai\            ComfyUI\  venv\  python\  uv\
                 requirements.in  requirements.lock.txt
  core\          paths.json  resource_policy.json  resource_manager.py
                 selftest.py  video_tools.py  analyze_video.py  select_highlights.py
                 download_models.py  check_local_assets.py
                 image_adjust.py  studio_ui.py
                 ffmpeg\  hyperframes\  hf-home\
  documentation\ README.md  ARSITEKTUR-DAN-OPERASI.md  HASIL-UJI-DAN-BENCHMARK.md
  image\         run_workflow.py  bench_run.py
                 workflows\qwen-edit-2511-gguf.json  bench-results\  test-images\
  motion\        templates\judul\  templates\kutipan\  templates\promo\  templates\sosial\
  scripts\       hf.cmd  hf_path_check.py  comfyui.cmd  mode.cmd  selftest.cmd
                 studio-ui.cmd  build_ui.py  gen_ui_css.py  audit_ui.mjs
                 verify_video_ops.py  verify_motion_backend.py  verify_image_adjust.py
  skills\        studio\  hyperframes\  hyperframes-cli\  local-media\
  ui\            index.html  logo.svg
                 src\shell_head.html  shell_mid.html  shell_tail.html
                 src\screens\{home,image,video,motion,agent,system}.html
                 src\app\core.js  src\ext\{home,image,video,motion,agent,system}.js
                 static\app.css  alpine.min.js  photo-1024.jpg  photo-768.jpg
  workflows\     queue\.gitkeep  (Resource Manager runtime lock/gate)
  logs\          model-downloads.json  resource_manager.log  studio_ui.log  video_tools.log
  models\        diffusion_models\  text_encoders\  vae\  loras\
  output\        UI/test job results (test-image\, test-video\, ui\, ...)
  projects\      user/test projects
```

Notes:

- `workflows\queue\` belongs to Resource Manager (contains `.gitkeep`; runtime locks/gates are created when needed). `image\workflows\` stores ComfyUI API workflows. They are separate and do not conflict.
- `ai\python\cpython-3.12-windows-x86_64-none` is a junction alias to `cpython-3.12.16-windows-x86_64-none`. This is intentional; `hf.cmd` uses the real path.
- `core\paths.json` is the path registry (all entries were verified to exist at the time). Key `strata_models_dir` points to `C:\AI\Models` (Qwen4/Strata model store); project diffusion models live in `models\` and are mapped through `extra_model_paths.yaml`.
- `core\mode.json` records the active model mode (then `local-ai`), managed by `scripts\mode.cmd`.
- The local Git repository at that snapshot had no remote and one clean initial commit. `.gitignore` excludes `ai\ComfyUI`, `ai\venv`, `ai\python`, `ai\uv`, `core\ffmpeg`, `core\hyperframes`, `core\hf-home`, `models`, `output`, `projects`, `logs`, runtime `workflows\queue`, and caches/locks. Only code, configuration, documentation, and small assets were versioned.

## 4. Operating rules

1. Free and local: no paid APIs, subscriptions, credits, or media uploads to the cloud.
2. Heavy jobs were required to use one synchronous invocation:
   `python core\resource_manager.py run --profile heavy -- <command>`.
   Resource Manager paused Qwen4, ran the job, resumed Qwen4, and warmed up chat. Qwen4 was expected to return after success or failure.
3. Run HyperFrames only through `scripts\hf.cmd` (telemetry off; path gate requires paths to remain inside the project and rejects junctions/reparse points and external paths).
4. Run ComfyUI only through `scripts\comfyui.cmd` (`127.0.0.1:8188`).
5. Source files are not overwritten. Outputs go to `output\`. Benchmarks record time, RAM, VRAM, CPU, GPU, and quality.
6. Do not change without explicit approval: Strata config (`C:\AI\Strata`), global OpenCode config, PATH, ExecutionPolicy, Qwen4 model, or mmproj.
7. A heavy job holds `workflows\queue\qwen4.hold` while Qwen4 is paused. The autoload proxy rejects non-GET `/v1/*` requests with HTTP 503 and message `Qwen4 sedang di-pause untuk job berat Creative Studio`, preventing auto-load and parallel Qwen4 inference during heavy work. Chat requests during this period fail with 503 and can be retried after the job.

## 5. Resource Manager (`core\resource_manager.py`)

### Commands

| Command | Function |
|---|---|
| `run --profile heavy -- <cmd>` | Full cycle: acquire `workflows\queue\heavy.lock` → pause Qwen4 (`runtime.stop`) → run job → resume (`runtime.start` and wait for loaded `/health`) → warmup → release lock. If pause fails, cancel the job before it starts (release lock and attempt Qwen4 recovery). If resume fails, command exits 1 even if the job succeeded. |
| `run --profile light -- <cmd>` | Run a light job without pausing Qwen4 (300 s timeout, stderr logging, timeout kills the process tree). |
| `status` / `check` | Proxy/engine/runtime/VRAM status report; exit 0 when proxy is UP and engine is loaded. |
| `pause` (alias `quiesce`) | Stop Qwen4 engine (`runtime.stop`). |
| `resume` | Start engine, wait until loaded, then warmup. |
| `recover` | Check health; report if proxy is down (it cannot recover the proxy); attempt resume if engine is down. |

Heavy/light job timeouts call `taskkill /F /T /PID` on Windows (POSIX fallback: `os.killpg`) so `cmd.exe`, ComfyUI, Node, and descendants are terminated without leaving VRAM-holding processes.

### Policy (`core\resource_policy.json`)

- `heavy_profile`: `pause_qwen4: true`, `resume_after_job: true`, `timeout_seconds: 3600`, `lock_file: workflows\queue\heavy.lock`, `gate_file: workflows\queue\qwen4.hold`, `watchdog_min_free_gib: 2`, `watchdog_interval_seconds: 30`.
- Heavy-job RAM watchdog: a daemon thread samples available RAM every `watchdog_interval_seconds` using ctypes `GlobalMemoryStatusEx` (no new dependency). If available RAM falls below `watchdog_min_free_gib`, it logs WARN (at most once per drop, again after RAM recovers). At job end, one INFO line summarizes minimum RAM and warning count. Heavy jobs also run below normal priority (Windows `CREATE_BELOW_NORMAL_PRIORITY_CLASS` = `0x4000`) to keep interactive apps responsive; light jobs retain normal priority.
- `light_profile`: `timeout_seconds: 300`, no pause.
- `heavy.lock` is created atomically (`O_CREAT|O_EXCL`) with JSON `{"pid","created","created_iso"}`. It is stale/orphaned if its owner PID is no longer alive (cleaned immediately) or its age exceeds `timeout_seconds + 300` (= 3900 s for heavy). A live owner within the age limit is always rejected. An empty lock younger than 5 s is treated as being created by another process. Release removes only a lock owned by the current PID.
- `qwen4.hold` is written with JSON `{"pid","created"}` (live PID, age < 7200 s) to indicate Qwen4 is paused. The autoload proxy reads this gate and rejects non-GET `/v1/*` requests with HTTP 503 and the message above while active. The gate is cleared before warmup (in `do_resume`) and in the heavy job's `finally` block.
- `stop_wait_seconds: 180`, `start_wait_seconds: 600`, `shutdown_timeout_seconds: 30`.
- `strata_profile: app-1` (the shared slot for the autoload proxy and the Strata desktop app). The engine health URL comes from runtime status `api_url`; `strata_control_api` (18502) is only a fallback. A `stale` state (host died without a clean stop) is not treated as done: `do_pause` calls `runtime.stop` without preconditions to end leftover engine processes before a heavy job runs.

### Strata behavior noted at the time

- The shared profile `app-1` is used by both the proxy and the desktop app (one engine at a time); the engine API port depends on who started it.
- The `strata-autoload` proxy on port 47900 automatically restarts the engine if an inference request arrives while the engine is down.
- The proxy is managed by the Strata application; Resource Manager controls only the engine through the bridge.
- If `runtime.start` returns `already has a live managed runtime`, Resource Manager treats it as WARN and verifies the engine through `/health`.

## 6. Model modes

| Mode | Model | Requirement |
|---|---|---|
| Local AI (default) | Qwen4 through Strata proxy 47900 | Inference requires no internet; no data leaves the machine. |
| OpenCode Free | Free models available at the time of use | Requires internet; every transfer of user data to an external provider requires explicit consent. |
| Manual | Selection through `/models` | Applies only to the active session. |

The mode is recorded in `core\mode.json` through `scripts\mode.cmd local-ai | free | manual`. Global OpenCode configuration is not changed; shared settings live in `opencode.example.json`, while private provider settings live in local, unuploaded `opencode.json`.

## 7. Workflows and commands

### 7.1 Image editing

```bat
rem 1. Start ComfyUI if needed
scripts\comfyui.cmd

rem 2a. Fast 8-step draft + Lightning LoRA (768x768)
python core\resource_manager.py run --profile heavy -- python image\run_workflow.py --image <photo> --prompt "<edit instruction>" --width 768 --height 768 --seed 42 --steps 8 --cfg 1.0 --lora Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors

rem 2b. One-command fast preset (Lightning LoRA 8 steps, cfg 1.0)
python core\resource_manager.py run --profile heavy -- python image\run_workflow.py --image <photo> --prompt "<edit instruction>" --width 1024 --height 1024 --fast

rem 3. Final 40-step run without LoRA (1024x1024)
python core\resource_manager.py run --profile heavy -- python image\run_workflow.py --image <photo> --prompt "<edit instruction>" --width 1024 --height 1024
```

Resolution behavior in `image\run_workflow.py`: 1024×1024 retains the `FluxKontextImageScale` node; other resolutions remove it and pre-resize the photo with Pillow. API workflow: `image\workflows\qwen-edit-2511-gguf.json` (40 steps, cfg 4.0, shift 3.1, CFGNorm 1.0, euler/simple sampler). LoRA is inserted through `LoraLoaderModelOnly` with `--lora`. The `--fast` preset uses Lightning LoRA, 8 steps, cfg 1.0; explicit `--steps`, `--cfg`, and `--lora` values take precedence.

`scripts\comfyui.cmd` launches ComfyUI with `--windows-standalone-build --disable-auto-launch --fast-disk --high-ram --fast`: it avoids opening a browser and enables performance options. `--fast-disk` uses disk-backed dynamic loading (NVMe), `--high-ram` targets a 32 GB system, and `--fast` enables performance features (fp16 accumulation, fp8 matrix multiplication, cuBLAS operations, autotune, diffusion graphs). `run_workflow.py` fails quickly with exit 1 if ComfyUI is unreachable on submission or five consecutive `/history` checks fail (about 8 seconds).

Local image adjustments (without ComfyUI/Resource Manager): `core\image_adjust.py` + `POST /api/image-adjust` provides seven sliders (-100..100: brightness, contrast, saturation, warmth, sharpness, shadow, highlight) and geometry operations (centered aspect-ratio crop, 90/180/270° CW rotation, H/V flip) using Pillow. `image\bench_run.py` cold-starts ComfyUI for each run, samples metrics at 1 Hz, then shuts ComfyUI down. Full results are in `HASIL-UJI-DAN-BENCHMARK.md` §§3–4.

### 7.2 Video (FFmpeg)

`core\video_tools.py` provides:

- CLI commands: `analyze`, `extract --fps N`, `clip --start S --duration D` (re-encode with libx264 veryfast crf 18 for frame accuracy), `concat`, `scenes --threshold T`, and `run <op> --params-json ...`.
- `VIDEO_OPS` registry: `concat`, `speed` (`factor`, optional `ramp` + `factor_end`), `transition` (fade/wipe/slide etc. + duration), `color` (brightness, contrast, saturation, warmth), `volume` (level, mix), `ratio` (16:9/9:16/1:1 etc.), `subtitle` (text or SRT + position/font size), and `audio` (replace/mix audio).
- All FFprobe/FFmpeg calls have timeouts (`FFPROBE_TIMEOUT=60` s, `FFMPEG_TIMEOUT=3600` s); temporary `concat_list.txt` is removed in `finally`.
- `core\analyze_video.py`: ffprobe + scene detection, with optional `--verify`.
- `core\select_highlights.py`: selects highlight segments and emits EDL JSON with total target tolerance ±0.5 s. `extend_picked` extends a segment only to the start of the next selected segment or source end, preventing shrinkage or overlap.
- `core\auto_compile.py`: compiles a highlight reel from one or more videos (`--target` seconds, default 30). Multi-signal scoring uses one FFmpeg pass for per-frame scene scores (cuts ≥ `--threshold`, motion activity for one-take footage) and one `ebur128=metadata=1,ametadata=print` pass for momentary loudness (EBU R128, 0.1 s averages, -95 dB floor). Window score = `max(cut, 0.85×motion, 0.9×audio)`; acoustic power is normalized per source, allowing loud moments (applause, shouts, speech peaks) to score even without prominent cuts/motion. Candidate explanations say “audio stands out” when audio dominates. No-audio or failed audio scans fall back to scene + motion scoring. Candidate windows are ≤ `--segment` seconds; greedy cross-source selection applies a per-video share cap (`--max-share`, default 0.6) and tie-break distribution. Adjacent clips are merged and expanded into gaps so final duration (after transition overlap) approaches target ±0.5 s. Rendering normalizes canvas/FPS/audio (loudnorm), adds xfade+acrossfade transitions and fades, and writes MP4 + JSON report (`--edl`). Web UI exposes it through the “Compile highlights” chip (`POST /api/video`, action `compile`) with `target`, `threshold`, `segment` (0.5–300 s, default 10), `max_share` (0.05–1, default 0.6), `transition`, and `transition_duration`; all are server-validated and stored in job metadata. Verification: `scripts\verify_auto_compile.py` (unit + CLI + HTTP, 39 checks).

### 7.3 HyperFrames

Use only `scripts\hf.cmd <args>`, for example `scripts\hf.cmd render <project> -o output\...`. 1080p render jobs are wrapped in Resource Manager heavy mode. Telemetry is permanently disabled (`HYPERFRAMES_NO_TELEMETRY=1`, `DO_NOT_TRACK=1`); config home is `core\hf-home`, and FFmpeg/FFprobe point to `core\ffmpeg`.

Motion starter templates live under `motion\templates\<id>\` (`judul`, `kutipan`, `promo`, `sosial`) and contain `index.html` + `template.json`. All four are GSAP 3.14.2 compositions with a paused timeline registered at `window.__timelines[comp]` and placeholders `{{TITLE}}`, `{{SUBTITLE}}`, `{{ACCENT}}`, `{{COMP_ID}}`, `{{DURATION}}`, `{{STYLE}}`, `{{LOGO}}`, `{{MEDIA}}`, and `{{AUDIO}}`. The UI creates starter projects through `POST /api/motion-scaffold`: it validates `duration` (3-120 s, template default when empty), `style` (max 120 chars), `subtitle` (max 300), `brief` (optional, max 4000), `accent` (`#RRGGBB`), and `assets` JSON `[{kind,file}]`; brand assets (logo/image-video/music) are moved from staging into `<project>\assets\` and injected into the composition as `img.asset-logo`, `img.asset-media`/`video.asset-media`, and `<audio id="bgm">` with timing attributes (`data-start`, `data-duration`, `data-volume`, `data-fade-in`, `data-fade-out`). `brief.json` records `template`, `title`, `subtitle`, `brief`, `style`, `duration`, `width`, `height`, `accent`, `composition_id`, `assets[]`, and `created_at`.

`POST /api/motion-preflight` runs `scripts\hf.cmd lint --json` (`mode=lint`) or `scripts\hf.cmd check --json --no-cache --budget 60s --no-browser-gpu --no-faces --no-craft` (`mode=check`) synchronously and returns `{ok, mode, errorCount, warningCount, infoCount, findings, sections?, elapsed_ms}` (`toolError` -> 502). `POST /api/render` runs a synchronous lint gate first: lint errors -> 422 with `lint` and no job; tool failure -> 502; a valid project -> render job via Resource Manager heavy mode as before.

### 7.4 Web UI (`core\studio_ui.py` + `ui\`)

A dependency-free HTTP server (stdlib `http.server`) at `http://127.0.0.1:8765`, launched through `scripts\studio-ui.cmd` or `python core\studio_ui.py`. Alpine.js and all assets are served locally; CSS is generated by `scripts\gen_ui_css.py`.

Screens:

- **Home:** four feature cards, global prompt + parameter chips, recent-project grid.
- **Image Editing:** choose/upload a photo, prompt, 768/1024 resolution, fast mode, result history, before/after, refine panel (geometry + seven Pillow sliders), download output.
- **Video (CapCut-like editor):** simple project system—create/select/rename/delete projects in the header; imported media and job results are recorded per project (`projects/<id>/`, metadata `projects/projects.json`). Media panel has one import control (click/drag-and-drop, multiple files), source filters (All/Project/Results) + search, grouping by project or Project vs Rendered Results, and a Results tab filtered by selected project. Multi-select supports compile/merge/transitions. Preview includes play/pause, timecode, seek, ±5-second jumps, fullscreen, and Source/Result toggle. Timeline has a clickable playhead for seeking and interactive clip ordering (add/remove/move/drag-and-drop), compiled in order; per-project export presets (ratio/target/transitions); storyboard sequence preview with per-clip transitions. Contextual inspector tabs (Clip, Moment, Transition, Color, Text, Audio) provide analyze/clip/extract/scenes and registry operations (`concat`, `speed`, `transition`, `color`, `volume`, `ratio`, `subtitle`, `audio`, `watermark`) plus highlight compilation settings. History/Results and MP4 export are available.
- **Motion Graphics:** four-template gallery + search/filter; five-step Create Video flow (Brief → Story Direction → Arrange → Preview → Render). Brief is optional; the first template is selected automatically; the starter project is created in Arrange (not on leaving Brief), with a configuration summary, changed-configuration warning + "Create new project" button, Agent prompt copy, Agent board link, and block catalog panel (`/api/hf-catalog`, default 24 items, search/type filter/copy). Duration, style, subtitle, and brand assets (logo/media/music) are stored in `brief.json` and injected into the composition. Preview is scoped to the selected project (render job matched by `meta.project`) with an empty-state hint when no render exists; Render includes `lint`/`check` preflight, 1080p render via Resource Manager heavy mode, and a job panel (status, elapsed, error/retry/cancel, result link). Render history and job clicks sync the selected project.
- **Agent:** task board (create task, safe `ready`/`blocked`/`cancelled` transitions, dependencies, detail + event history), approval center (ledger without `nonce`, approve/deny, approve & run), supervised `image.adjust` execution (seven sliders + geometry + format; request approval then run with the pending approval and preview the result), and read-only registry profile inspector (tools/intents/risk/provider). The UI only displays backend state; enforcement stays in the Policy Gate/Tool Gateway.
- **System:** CPU/RAM/GPU/VRAM cards, Qwen4 controls (pause/resume, quick/full test), AI service status, device details, cache cleanup, logs, image benchmark with comparison bars. API `null` values display as em dash/hidden rows, never as zero.

API:

- GET: `/api/test-images`, `/api/videos`, `/api/frames`, `/api/hf-projects`, `/api/hf-catalog`, `/api/motion-templates`, `/api/status`, `/api/stats`, `/api/logs`, `/api/log`, `/api/video-ops`, `/api/cache-info`, `/api/jobs`, `/api/job/<id>`, `/api/benchmarks`, `/api/models`, `/api/agent/tasks`, `/api/agent/task/<id>`, `/api/agent/profiles`, `/api/agent/approvals`. Output files are served through `/output/<file>` (folder `output/test-image`), `/output-root/<file>` (the `output/` root, including CLI video), and `/ui-output/<file>` (`output/ui/`). File serving supports `Range` (206 Partial Content) and 64 KB streaming so large-video preview/seeking does not load the entire file into memory.
- POST: `/api/edit-image`, `/api/image-adjust`, `/api/video`, `/api/upload-video`, `/api/upload-aux`, `/api/upload-motion-asset?kind=logo|media|music`, `/api/render`, `/api/motion-scaffold`, `/api/motion-preflight`, `/api/system` (actions `pause`, `resume`, `selftest`, `selftest-heavy`, `clearcache`, `benchmark`), `/api/cancel`, `/api/delete`, `/api/agent/tasks`, `/api/agent/task/<id>/status`, `/api/agent/task/<id>/dependencies`, `/api/agent/task/<id>/execute-image-adjust`, `/api/agent/approval`.
- Jobs run in background threads; UI polls `/api/jobs` about every 2 seconds. `run_workflow.py` automatically starts ComfyUI if it is not serving (`ensure_comfyui`).
- `/api/stats` returns CPU (`cpu`, `cpu_cores`, `cpu_physical`, `cpu_name`, `cpu_temp`), RAM (`mem`, `mem_used_gb`, `mem_total_gb`), GPU (`gpu`, `gpu_mem`, `gpu_mem_total`, `gpu_mem_pct`, `gpu_temp`, `gpu_power`, `gpu_power_limit`, `gpu_fan`, `gpu_name`), disk (`disk_*`), `uptime_sec`, and `os_name`. `cpu_temp` is populated only when an OS sensor is available; on Windows without a sensor driver it is `null`.

UI build and verification:

```bat
python scripts\build_ui.py            rem Assemble ui\index.html from ui\src
python scripts\build_ui.py --check    rem Fail if ui\index.html is stale
python scripts\gen_ui_css.py          rem Generate ui\static\app.css after token/class changes
node scripts\audit_ui.mjs             rem Audit 72 states via headless Edge (requires live server)
```

Do not edit `ui\index.html` or `ui\static\app.css` directly. Change `ui\src\*` fragments or `scripts\gen_ui_css.py`, then rebuild.

### 7.5 Utilities

- `core\download_models.py`: resumable model downloads + size/SHA256/GGUF-header verification; log at `logs\model-downloads.json`.
- `core\check_local_assets.py`: checks FFmpeg, HyperFrames, Python, and uv availability.
- `scripts\mode.cmd`: selects/records model mode.
- `scripts\selftest.cmd` (`core\selftest.py`): lightweight self-test without pausing Qwen4 (13 checks: Python syntax, JSON, path registry, assets, five model files + sizes, lock unit tests in a temp folder, video-tool logic, HyperFrames path gate, `hf.cmd --help`, telemetry, `--help` for six tools, runtime status, and a light Resource Manager job). An unready runtime is WARN unless `--require-runtime` is set. `--heavy` adds a 14th check: a real heavy cycle (pause → echo → resume → warmup), briefly pausing Qwen4.
- Backend verification suites: `scripts\verify_video_ops.py`, `scripts\verify_motion_backend.py`, `scripts\verify_image_adjust.py`.
- `scripts\audit_ui.mjs`: automated UI audit through headless Edge + CDP (see §8.6).

## 8. UI design, features, and internationalization

### 8.1 Design principles

- **Studio Neutral:** dark/light neutral palette; accent color only for primary actions, status, and active items.
- **Adaptive Dark/Light:** dark by default, light override, auto follows system. Theme stored in `localStorage` (`cs-settings`).
- **Balanced Density:** compact but readable; controls and typography are large enough for comfortable use without filling the screen.
- **Local-first:** UI depends only on local services (Strata, ComfyUI, FFmpeg, HyperFrames, Resource Manager) and loads no CDN assets.
- **Workspace first:** large canvas/preview in the center or at the top; controls and inspector stay near the work area.
- **Explicit job status:** every media operation is a job: `queued → running → completed/failed/cancelled`, with cancel/retry controls and history.
- **Human language:** labels and messages use everyday wording, not raw technical jargon or logs.

### 8.2 Tokens and implementation

- CSS token/utility source: `scripts\gen_ui_css.py`, which generates `ui\static\app.css`. Do not edit `app.css` directly.
- View source: fragments in `ui\src\` assembled into `ui\index.html` by `scripts\build_ui.py`. Do not edit `ui\index.html` directly.
- Accent palette: lime `#D1FE17` (dark) / `#4D6600` (light), with `--on-accent` for text on accent.
- Status tokens: `--ok`, `--warn`, `--err`; surfaces: `--bg`, `--panel`, `--border`, `--text`, `--muted`.
- Breakpoints: desktop ≥768px (icon + label rail; two-column Video panel at ≥1280px); mobile ≤767px (icon rail, six-tab bottom navigation).
- Icons: inline SVG stroke 1.6, `.ic` class, 16×16.
- Alpine.js is served locally from `ui\static\alpine.min.js`; the UI has no npm dependency.

### 8.3 Global shell

| Element | Behavior |
|---|---|
| Top bar | Logo + “Creative Studio” + active screen title; ID/EN toggle; theme toggle (label shows target theme: Light/Dark/Auto) |
| Sidebar rail | Six icon items: Home, Image, Video, Motion, Agent, System. Active item uses accent; collapse button switches to icons only. |
| Bottom status bar (desktop) | Server online/offline, Qwen4 status, VRAM in use, local address `127.0.0.1` |
| Bottom navigation (≤767px) | Six tabs with icon + label; active item highlighted. |
| Notifications | Lightweight success/failure toast; confirmation modal for destructive actions (delete, clear cache, full test). |
| Keyboard shortcuts | None; shortcut help dialog was removed. |

### 8.4 Actual screens and features

**Home**
- Four thumbnail feature cards: Image Editing (featured), Video, Motion, System.
- Global prompt bar for starting image edits + functional parameter chips (image upload, 768/1024 resolution, fast mode) and **Create** button.
- “Recent Projects” grid with thumbnails and job counts; “View all” when there are more than eight projects.

**Image Editing**
- Choose a test image, upload, or drag-and-drop; enter edit prompt; set 768×768 / 1024×1024 and fast mode (Lightning LoRA, 8 steps).
- Results appear on canvas with before/after comparison and download; result history per project.
- “Refine image” panel: centered aspect-ratio crop, 90/180/270° CW rotation, horizontal/vertical flip, and seven working sliders (brightness, contrast, warmth, saturation, sharpness, shadows, highlights) through `POST /api/image-adjust` (Pillow, no Resource Manager).
- Image jobs use ComfyUI + Resource Manager heavy mode; queue status, progress, cancel, failure, and retry are shown in UI.

**Video**
- Select/upload video; preview player and quick actions below it.
- Operations: analyze, clip, save frames, detect scenes/highlights, and advanced operations: merge clips, speed (including speed ramp), transitions, color (brightness, contrast, saturation, temperature), volume, aspect ratio, subtitles (text/SRT), and audio.
- Right-side inspector for operation parameters; timeline/segments and job history with status, retry, and delete.
- Two-column panel at screens ≥1280px.

**Motion Graphics**
- Template gallery from `motion\templates\` (four templates: Title Card, Quote Card, Product Promo, Social Card 9:16) with category filter and search.
- Five-step **Create Video** flow: Brief (does not create a project) → Story Direction (template select, auto-selected) → Arrange (create/scaffold project via `POST /api/motion-scaffold`, configuration summary, changed-configuration warning + "Create new project", Agent prompt copy, Agent board link, block catalog) → Preview (scoped to selected project, empty-state when no render exists) → Render (preflight `lint`/`check` via `/api/motion-preflight`, render, job panel).
- Persistent configuration: duration 3-120 s, style (max 120 chars), subtitle (max 300), optional brief, and accent color are stored in `brief.json` and drive `data-duration`/the GSAP timeline and `data-style`.
- Optional brand assets: logo, image/footage, music (uploaded to staging, then moved to `<project>\assets\` during scaffold and injected into the composition as `asset-logo`, `asset-media`, `<audio id="bgm">`).
- 1080p render through HyperFrames + Resource Manager heavy mode; server lint gate rejects renders (422) when the composition has errors; render history with status, elapsed, error/retry/cancel, result link, and selected-project sync.

**Agent**
- Summary counts for tasks, active tasks, pending approvals, and completed tasks; reload button fetches `/api/agent/tasks`, `/api/agent/profiles`, and `/api/agent/approvals`.
- **Create agent task** form (profile select, title, optional workflow, optional input reference) creates a `draft` task; the task board shows status chip, agent, workflow, input/output, safe transition actions (`Mark ready`, `Block`, `Cancel`), and per-task detail + event history.
- Detail panel allows adding a dependency while `draft`; for a `ready` `image` task with an `input_ref`, the **Run `image.adjust` (supervised)** panel offers seven sliders, rotation, crop, flip, and format, then requests approval (202) and shows the pending approval to approve and re-run with `approval_id`, ending with an `output_ref` preview.
- **Approval center** lists recent approvals (intent, status, target, risk, expiry) with approve/deny and approve & run for the active task's pending approval; **Agent inspector** shows read-only registry profiles (allowed tools/intents, risk, provider).

**System**
- Four statistic cards: CPU, RAM, GPU, VRAM, each with percentage + bar; API `null` values show as em dash (not zero) and empty bars.
- **Qwen4 Controls** panel: Resource Manager status, Pause Qwen4 / Resume, Quick Test, Full Test; AI service rows (connection, engine status, local services, VRAM use) and **Device Details** (processor, GPU, GPU temperature, fan, power/power limit, OS, project disk, uptime). Unavailable detail rows are hidden.
- **Clear cache…** (confirmation, counts files/MB freed) and **View logs** (last 200 server log lines + latest job error).
- **Image benchmark** panel: results list (resolution · steps · LoRA → duration) with relative bars, width/height/step/CFG/LoRA settings, and run benchmark button.
- CPU temperature is unavailable on Windows without a sensor driver; API returns `cpu_temp: null` and UI shows an em dash.

### 8.5 Internationalization and terminology

- Default language is Indonesian; EN is an equivalent translation. All strings go through `tr(key)`, with parallel ID/EN keys.
- ID and EN labels may differ in length; UI audit checks overflow in both languages.
- Preferred UI terminology:

| Avoid / jargon | Use (ID) | EN |
|---|---|---|
| `1024²` | `1024×1024 px` | `1024×1024 px` |
| “Fast, 8 steps” | “Mode cepat” | “Fast mode” |
| “Queue #2” | “Antrean posisi 2” | “Queue position 2” |
| “~48 sec left” | “sisa ~48 detik” | “~48s left” |
| “Version history” | “Riwayat hasil” | “Result history” |
| “Highlight” (video) | “Momen terbaik” | “Highlights” |
| “Extract frames” | “Simpan frame jadi gambar” | “Save frames as images” |
| “Speed ramp” | “Ubah kecepatan bertahap” | “Speed ramp” |
| “Exposure” | “Kecerahan” | “Brightness” |
| “Light/heavy self-test” | “Uji cepat / Uji lengkap” | “Quick test / Full test” |
| “Processing” | “Memproses” | “Processing” |

### 8.6 UI audit criteria

`scripts\audit_ui.mjs` runs the real UI in headless Microsoft Edge through CDP, without npm dependencies:

- **Full:** 3 viewports (1920×1080, 960×900, 390×844) × 2 themes (dark/light) × 2 languages (id/en) × 6 tabs = 72 states.
- **Quick (`--quick`):** 1920×1080 dark/id + 390×844 dark/id = 12 states.
- Pass criteria: zero console errors, zero page errors, zero failed requests (status ≥400), zero horizontal overflow, and zero harness state failures. Informational checks (truncated text, inactive buttons, terminology) are included in the report.
- Latest results and backend verification are in `HASIL-UJI-DAN-BENCHMARK.md` §6.

### 8.7 Known UI limitations

- Automatic audio-based subtitles (Whisper) were not implemented in this snapshot; manual text/SRT subtitles were available.
- Video timeline was not a full multi-track timeline; video track followed available clips/scenes.
- Motion wizard creates a render-ready starter project (GSAP timeline, duration/style/subtitle, brand assets, brief); advanced scene arrangement remains manual in HyperFrames.
- No global search or image undo/redo; navigation used result history.
- Machine-unavailable data (e.g. CPU temperature on Windows without sensor driver) is shown as em dash or hidden, never fabricated as zero.

## 9. Versions, dependency lock, and licenses

### 9.1 Version pins

| Component | Version / commit | Evidence |
|---|---|---|
| ComfyUI | 0.50.0, commit `934c2c68a64a` | `ai\ComfyUI\comfyui_version.py` and `git rev-parse HEAD` at installation |
| ComfyUI-GGUF | commit `6ea2651e7df6` | `ai\ComfyUI\custom_nodes\ComfyUI-GGUF` |
| Python venv / project | 3.12.16 (uv-managed) | `ai\python\cpython-3.12.16-windows-x86_64-none\python.exe --version` |
| uv | 0.14.0 | `ai\uv\uv.exe --version` |
| torch | 2.14.1+cu130 | `ai\requirements.lock.txt`; SHA256 `0a09031e93632d14ef49553acd6211ece3ae9cdc0969a369b8c24e3cc4d15be9` |
| torchvision | 0.29.1+cu130 | `ai\requirements.lock.txt`; SHA256 `14d3195e5e657fef46d08de0d3470da03a983fa383d8aa279e36e47e95d991c6` |
| FFmpeg | 9.1-essentials_build-www.gyan.dev | `core\ffmpeg\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe -version` |
| HyperFrames | 0.10.69 | `core\hyperframes\package.json`, `scripts\hf.cmd --help` |
| Strata | 0.1.93 | `C:\AI\Strata` |
| Web UI | Python stdlib + local Alpine.js | `core\studio_ui.py`, `ui\static\alpine.min.js`, `ui\static\app.css` (generated by `scripts\gen_ui_css.py`) |
| Pillow (image adjustment) | Installed in `ai\venv` through `ai\requirements.lock.txt` | `core\image_adjust.py` |

### 9.2 Python dependency lock

- Files: `ai\requirements.in` and `ai\requirements.lock.txt` (91 packages with hashes).
- Plain `uv pip sync` FAILED with `No solution found ... torch==2.14.1+cu130` because the default PyPI index did not contain the `+cu130` wheel.
- The working sync command (also recorded in the `ai\requirements.lock.txt` header) was:

```bat
uv pip sync ai\requirements.lock.txt --python ai\venv\Scripts\python.exe --index-strategy unsafe-best-match --index-url https://download.pytorch.org/whl/cu130 --extra-index-url https://pypi.org/simple
```

- Recompile the lock only with fresh approval: `uv pip compile --generate-hashes` from `ai\requirements.in`.

Last recorded verification:

- `uv pip sync` with index flags: exit 0.
- `uv pip freeze` vs lock: 91 = 91 packages, 0 missing, 0 extra.
- `torch.__version__` = 2.14.1+cu130; `torchvision.__version__` = 0.29.1+cu130; `torch.version.cuda` = 13.0.
- `torch.cuda.is_available()` = True; `torch.cuda.get_device_name(0)` = NVIDIA GeForce RTX 4060; 2048×2048 GPU matmul OK.
- No automatic fallback to cu128. Driver 621.47 reported CUDA UMD 13.5 (newer than torch CUDA 13.0 build and compatible).

### 9.3 Installed models and hashes

Downloads through `core\download_models.py` (resumable, size + SHA256 + GGUF-header verification) were recorded in `logs\model-downloads.json`.

| File | HF repository | Size (bytes) | SHA256 |
|---|---|---:|---|
| `models\diffusion_models\qwen-image-edit-2511-Q3_K_S.gguf` | `unsloth/Qwen-Image-Edit-2511-GGUF` | 9 274 468 960 | `09c10b8bc3fb24dbcd0b30a058f2d1bbbb4fda28241160552ad8f71101b182d7` |
| `models\text_encoders\Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf` | `unsloth/Qwen2.5-VL-7B-Instruct-GGUF` | 4 683 072 384 | `d16776dcd9a28d42758c2958ed3a752aabf20a305252cd64ff2be72b4a78c503` |
| `models\text_encoders\Qwen2.5-VL-7B-Instruct-mmproj-F16.gguf` | `unsloth/Qwen2.5-VL-7B-Instruct-GGUF` | 1 354 163 040 | `987dd0733033fb5dd9b124d1ca926ae865572e432384eee7618b2eec3e735e17` |
| `models\vae\qwen_image_vae.safetensors` | `Comfy-Org/Qwen-Image_ComfyUI` | 253 806 246 | `a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f` |
| `models\loras\Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors` | `lightx2v/Qwen-Image-Edit-2511-Lightning` | 849 608 296 | `a9e81a58a78f260f67b337a6f615e8fa4cd3bc79847c77b7d61a581b789b1ba8` |
| `models\whisper\faster-whisper-large-v3-turbo\` (5-file bundle) | `dropbox-dash/faster-whisper-large-v3-turbo` | 1 621 665 983 | per file; total verified by size |
| `models\tts\supertonic-3\` (16-file bundle) | `Supertone/supertonic-3` | 401 276 744 | per file; total verified by size |

Total image model data: 15.55 GB + 0.85 GB LoRA; audio bundles (Whisper 1.62 GB + Supertonic-3 0.40 GB) verified file-by-file. Filenames and sizes in `models\` were rechecked through `scripts\selftest.cmd` (2026-12-27; bundles verified 2026-12-31).

The Qwen4 controller model was stored in `C:\AI\Models` (Strata store, approximately 32.9 GB) and was not modified.

### 9.4 Licenses

All components were used locally on this machine; no binaries were distributed externally.

| Component | License | Evidence |
|---|---|---|
| ComfyUI 0.50.0 | GPL-3.0 | `ai\ComfyUI\LICENSE` |
| ComfyUI-GGUF 2.0.0 | Apache-2.0 | `custom_nodes\ComfyUI-GGUF\LICENSE` and `pyproject.toml` |
| Python 3.12.16 | PSF | Official python-build-standalone build |
| torch / torchvision | BSD-3-Clause | PyTorch index wheel metadata |
| FFmpeg 9.1 Essentials | LGPL/GPL build | gyan.dev Essentials binary |
| HyperFrames 0.10.69 | As specified by npm package | Local `core\hyperframes` package |
| Alpine.js | MIT | `ui\static\alpine.min.js` (served locally) |
| All models (Qwen-Image-Edit-2511, Qwen2.5-VL-7B-Instruct, VAE, Lightning LoRA) | Apache-2.0 | Verified through HF API (`cardData.license` / `license:apache-2.0` tag); LoRA via README frontmatter of `lightx2v/Qwen-Image-Edit-2511-Lightning` |
| Other 91 Python lock packages | Mostly MIT/BSD/Apache-2.0 | Hashes locked in `ai\requirements.lock.txt` |

Conclusions:

- All components were free for local use; no paid APIs, credits, or subscriptions.
- ComfyUI GPL-3.0 was not considered an issue because binaries were not distributed to others; internal modifications were permitted.
- User media was not uploaded to the cloud during image/video jobs (inference and processing were local).

## 10. Quick troubleshooting

| Symptom | Common cause | Action recorded in the snapshot |
|---|---|---|
| `run` rejected because of lock | Another heavy job is running (live PID) or an orphaned lock exists | Wait for the job; orphaned locks (dead PID) are cleaned on the next `run`; locks older than 3900 s are considered stale; inspect `workflows\queue\heavy.lock`. |
| `status` exits 1, engine down | Qwen4 paused or engine stopped | `python core\resource_manager.py resume` or `recover`. |
| Proxy down | Strata application is not running | Open the Strata application (Resource Manager does not manage the proxy). |
| `hf.cmd` rejects a path | Path outside project, junction, or unrecognized path argument | Move project/path inside `C:\AI\Creative-Studio` without junctions. |
| ComfyUI does not respond on 8188 | Not started | Run `scripts\comfyui.cmd`. |
| ComfyUI cannot find a model | Incorrect mapping | Check `ai\ComfyUI\extra_model_paths.yaml` and files in `models\`. |
| Chat returns HTTP 503 during heavy job | Qwen4 paused by heavy job (`qwen4.hold` active) | Wait for the job; gate is cleared automatically after warmup. Inspect `workflows\queue\qwen4.hold` if an orphaned gate is suspected. |
| Chat session is interrupted during heavy job | Qwen4 is paused | Run the job in the background and do not poll chat during the pause. |
| Web UI does not respond on 8765 | UI server is not running | Run `scripts\studio-ui.cmd` or `python core\studio_ui.py`. |
| `ui\index.html` is stale after editing `ui\src` | UI has not been rebuilt | Run `python scripts\build_ui.py`. |
| CPU temperature shows em dash | Windows does not expose CPU temperature without an additional sensor driver | Expected; API returns `cpu_temp: null`. |

## 11. Security and privacy

- Local image/video inference and processing do not send media to the cloud.
- HyperFrames runs with telemetry disabled and its config home inside the project.
- `hf_path_check.py` rejects paths outside the project and reparse points/junctions.
- OpenCode Free mode using an external provider requires explicit user consent before data is sent.
- No third-party temperature sensor driver or service was installed (scheduled task/firewall rule from the CPU sensor experiment had been removed).
