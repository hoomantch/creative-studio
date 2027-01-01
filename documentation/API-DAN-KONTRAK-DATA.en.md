# API and Data Contracts

The contracts below were read from `core\\studio_ui.py`, `core\\orchestrator.py`, and the corresponding data files—not copied from older documentation. Server: `http://127.0.0.1:8765` (`core\\studio_ui.py`). For operating instructions and troubleshooting, see §7.4 of `ARSITEKTUR-DAN-OPERASI.md`.

---

## 1. GET endpoints (read-only)

| Endpoint | Handler | Returns |
|---|---|---|
| `/api/test-images` | `handle_test_images` | Image file list from `image\\test-images\\` |
| `/api/videos` | — | Videos in the scanned media folders |
| `/api/projects` | — | Video project metadata from `projects\\projects.json` |
| `/api/hf-projects` | — | Scaffolded HyperFrames projects (motion project folders) |
| `/api/hf-catalog` | — | HyperFrames block catalog (browse-only; an empty `[]` is not an error) |
| `/api/motion-templates` | — | Motion template registry (`motion\\templates\\`, at least 3; unique IDs, ID+EN names) |
| `/api/status` | — | Runtime health: Strata proxy (47900), engine, VRAM, and ports |
| `/api/logs`, `/api/log` | — | Server log contents |
| `/api/stats` | — | Summary statistics |
| `/api/video-ops` | — | Video operation registry (9 operations: concat, speed, transition, color, volume, ratio, subtitle, audio, watermark) |
| `/api/cache-info` | — | Cache information |
| `/api/jobs` | `handle_list_jobs` | Job array (shape in §2.1), sorted by `started_at` descending |
| `/api/job/<id>` | `handle_job_status` | One job (shape in §2.2); 404 if absent |
| `/api/benchmarks` | `handle_benchmarks` | Results from `image\\bench-results\\*.json` |
| `/api/models` | `handle_models` | `{loras, diffusion, catalog}`: installed files plus a catalog of 7 `download_models.MODELS` entries, including `installed` (filesystem check; bundle entries point at directories and are checked file-by-file), `sha256`/`verified_at` from `logs\\model-downloads.json`, `size_bytes`, `folder`, and `target`. Legacy `loras`/`diffusion` keys remain for backward compatibility. |
| `/api/mode` | — | `{mode, modes[]}`: active mode and available modes |
| `/api/approvals` | — | Active approvals (`ApprovalStore`, TTL 300 s) |
| `/api/frames` | — | Frames prepared for analysis |
| `/api/agent/tasks?workflow_id=` | `handle_agent_task_list` | Agent task list (`output\ui\tasks.json`), newest `updated_at` first; optional workflow filter |
| `/api/agent/task/<id>` | `handle_agent_task_detail` | `{task, events}`; 404 when the task is absent |
| `/api/agent/profiles` | `handle_agent_profiles` | Registry profile metadata (`id`, `name`, `role`, `description`, `allowed_tools`, `allowed_intents`, `risk_class`, `provider_policy`, `timeout_seconds`, `enabled`); `system_prompt_ref` is not exposed |
| `/api/agent/approvals?limit=` | `handle_agent_approvals` | Agent approval ledger (`output\ui\agent-approvals.json`), newest first; the internal `nonce` field never reaches the UI |

## 2. Job data shapes

### 2.1 Item returned by `/api/jobs`

```json
{
  "job_id": "...", "type": "...", "status": "queued|running|completed|failed|cancelled",
  "meta": { "...type-specific context..." }, "output_path": "output/ui/...",
  "thumb_url": "/output/thumbs/...|null", "error": ""|null,
  "started_at": 0.0, "completed_at": 0.0
}
```

### 2.2 Additional fields from `/api/job/<id>`

`result` (JSON result string, type-dependent; for adjust this includes `output`, `width`, `height`, and `sliders`) and `recovery` (orphan recovery information).

Verified lifecycle behavior: a job is created through `create_job` → thread → `subprocess.Popen` (3600 s timeout); heavy jobs are wrapped by `resource_manager.py run --profile heavy --`; history is persisted atomically to `output\\ui\\history.json` and trimmed to `HISTORY_MAX`; orphaned `running` jobs are marked `cancelled` on restart; adjust jobs do not spawn a subprocess (`cmd=null`, Qwen4 is not paused).

## 3. POST endpoints (actions)

| Endpoint | Handler | Effect |
|---|---|---|
| `/api/edit-image` | `handle_edit_image` | Heavy ComfyUI job (Resource Manager heavy profile, lock `_image_job_lock`) |
| `/api/image-adjust` | `handle_image_adjust` | Local geometry/sliders via `core\\image_adjust.py`; no Resource Manager |
| `/api/video` | `handle_video` | FFmpeg operation job (Resource Manager heavy profile where applicable) |
| `/api/upload-video`, `/api/upload-aux`, `/api/upload-motion-asset` | — | Upload media/project assets |
| `/api/projects` | — | Create, rename, or delete a video project |
| `/api/render` | `handle_render` | Render a HyperFrames project via `scripts\\hf.cmd` (Resource Manager heavy profile); validates that the project exists (400/404), runs a synchronous `hf lint` gate (errors -> 422 `{error, lint}` with no job; tool failure -> 502), writes a plain output path to `output\\ui\\<name>.mp4`, and on success always responds with `{job_id, status:"queued"}` |
| `/api/motion-scaffold` | `handle_motion_scaffold` | Scaffold a motion project and its `brief.json`; validates `duration` (3-120), `style` (max 120), `subtitle` (max 300), `brief` (optional, max 4000), `accent` (`#RRGGBB`), and `assets` JSON `[{kind,file}]`; brand assets are moved to `<project>\\assets\\` and injected into `index.html`; response `{project, slug, template, composition_id, default_output, width, height, duration, style, assets, files}` |
| `/api/motion-preflight` | `handle_motion_preflight` | Synchronous motion project preflight: `mode=lint` (`hf lint --json`, 30 s timeout) or `mode=check` (`hf check --json --no-cache --budget 60s --no-browser-gpu --no-faces --no-craft`, 100 s timeout); response `{ok, mode, errorCount, warningCount, infoCount, findings, sections?, elapsed_ms}`; other mode 400, missing project 404, tool error 502 |
| `/api/system` | — | System actions (Resource Manager status/pause/resume/recover, self-test, and `benchmark` → `image\\bench_run.py`) |
| `/api/cancel` | — | Cancel a running job |
| `/api/delete` | — | Delete a file/result and atomically update job history |
| `/api/orchestrate` | — | Prompt → validated plan (`orch.orchestrate`); **does not create a job** |
| `/api/approval` | `handle_approval` | Decide an approval: revalidate stored parameters (`validate_plan` + handler match), then dispatch `edit_image`/`image_adjust`/`video`/`motion_scaffold` |
| `/api/agent/tasks` | `handle_agent_task_create` | Create a `draft` agent task; client fields are restricted (`agent_id`, `title`, `workflow_id`, `parent_task_id`, `depends_on`, `input_ref`); provider is always pinned to `strata` |
| `/api/agent/task/<id>/status` | `handle_agent_task_transition` | User-safe transitions: `ready`, `blocked`, or `cancelled` |
| `/api/agent/task/<id>/dependencies` | `handle_agent_task_dependency` | Add a dependency (`dependency_id`), rejecting cycles |
| `/api/agent/task/<id>/execute-image-adjust` | `handle_agent_task_execute` | Run supervised `image.adjust` for a `ready` `image` task; JSON body `{params, approval_id?}`. Responds 202 `{decision:"requires_approval", approval_id}` when approval is needed, 200 `{decision:"executed", result:{output_ref,...}}` after a valid approval, 403 when denied |
| `/api/agent/approval` | `handle_agent_approval` | Decide an agent approval (`approval_id`, `decision`: `approve`/`deny`) in the same ledger as the Policy Gate |
| `/api/mode` | — | Change AI mode (`local-ai`/`free`/`manual`; writes `core\\mode.json`) |

## 4. Persistent data files

| File | Owner | Shape / notes |
|---|---|---|
| `output\\ui\\history.json` | `studio_ui.py` | Job history (trimmed to `HISTORY_MAX`), written atomically with `_atomic_write_json` |
| `output\\ui\\approvals.json` | `orch.ApprovalStore` | Pending approvals; 300 s TTL, single-use |
| `output\\ui\\tasks.json` | `task_manager.TaskStore` | Agent tasks + event log (state machine, dependency graph, atomic writes) |
| `output\\ui\\agent-approvals.json` | `agent_policy.AgentApprovalLedger` | Agent approval ledger bound to task/params/target; 300 s TTL, single-use; internal `nonce` is never exposed |
| `core\\mode.json` | `orch.load_mode/save_mode` | `{mode, updated}`; mode was `free` at the audit snapshot |
| `projects\\projects.json` | `studio_ui.py` | Video project metadata; the default project is restored automatically |
| `projects\\<id>\\` | — | Per-project video media |
| `output\\ui\\motion\\<project>\\brief.json` | scaffold | `{template, title, subtitle, brief, style, duration, width, height, accent, composition_id, assets:[{kind,path}], created_at}` |
| `image\\bench-results\\*.json` | `bench_run.py` | Benchmark results (time/RAM/VRAM) |
| `logs\\model-downloads.json` | `download_models.py` | Model inventory and SHA256 hashes |
| `workflows\\queue\\` | Resource Manager | Runtime locks only: `heavy.lock`, `qwen4.hold(.tmp)` — **no persistent job queue yet** (gap #16; roadmap Stage 4) |

## 5. Orchestrator contract (`core\\orchestrator.py`)

- `orchestrate(prompt, store, client=None, mode=None, media=None, templates=None)` → `{ok, source, intent, needs_approval, plan, fallback_reason, note, ...}`. It only plans; execution is separate and goes through `/api/approval`.
- `source`: `qwen4` or `fallback` (deterministic). A live probe on 2026-12-28 reported `qwen4`/`video_clip` working.
- The recorded `note` was `free-ai-unavailable` (free mode was a stub; no OpenCode adapter yet).
- The intent whitelist contains 9 intents. `approval_reason`: heavy → `REASON_HEAVY` (handler `edit_image`); existing output → `REASON_OVERWRITE`; `system_status` (handler `status`) requires no approval.
- At approval time, the plan is revalidated with `validate_plan` and the handler is checked against the stored value (parameter-tampering protection).

## 6. Runtime prerequisites

- Ports: 47900 (Strata proxy), engine API from runtime status `api_url` (18502 when proxy-started, 18500/18501 when desktop-started), 8765 (Studio UI), 8188 (ComfyUI, on demand via `scripts\\comfyui.cmd`).
- Heavy jobs must run through `python core\\resource_manager.py run --profile heavy -- <command>`; the Resource Manager pauses/resumes Qwen4 automatically according to its protocol.
- HyperFrames must be invoked only through `scripts\\hf.cmd` (guard: `scripts\\hf_path_check.py`).
- All UI strings go through `tr(key)` (parallel ID+EN translations). The UI is built from `ui\\src\\*` using `scripts\\build_ui.py`; do not edit `ui\\index.html` manually.
