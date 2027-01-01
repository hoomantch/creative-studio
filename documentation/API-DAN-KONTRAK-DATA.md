# API & Kontrak Data

Semua kontrak di bawah dibaca langsung dari `core\studio_ui.py`, `core\orchestrator.py`, dan file data aktual — bukan dari dokumen lama. Server: `http://127.0.0.1:8765` (`core\studio_ui.py`). Detail operasional (cara menjalankan, troubleshooting) ada di `ARSITEKTUR-DAN-OPERASI.md` §7.4.

---

## 1. Endpoint GET (read-only)

| Endpoint | Handler | Mengembalikan |
|---|---|---|
| `/api/test-images` | `handle_test_images` | Daftar file gambar di `image\test-images\` |
| `/api/videos` | — | Daftar video di folder media yang dipindai |
| `/api/projects` | — | Metadata proyek video dari `projects\projects.json` |
| `/api/hf-projects` | — | Proyek HyperFrames hasil scaffold (folder proyek motion) |
| `/api/hf-catalog` | — | Katalog blok HyperFrames (browse-only; hasil bisa kosong `[]`, bukan error) |
| `/api/motion-templates` | — | Template registry motion (`motion\templates\`, minimal 3; id unik, nama ID+EN) |
| `/api/status` | — | Kesehatan runtime: proxy Strata (47900), engine, VRAM, port |
| `/api/logs`, `/api/log` | — | Isi log server |
| `/api/stats` | — | Statistik ringkas |
| `/api/video-ops` | — | Registry op video (9 op: concat, speed, transition, color, volume, ratio, subtitle, audio, watermark) |
| `/api/cache-info` | — | Info cache |
| `/api/jobs` | `handle_list_jobs` | Array job (bentuk §2.1), urut `started_at` descending |
| `/api/job/<id>` | `handle_job_status` | Satu job (bentuk §2.2); 404 bila tidak ada |
| `/api/benchmarks` | `handle_benchmarks` | Hasil `image\bench-results\*.json` |
| `/api/models` | `handle_models` | `{loras, diffusion, catalog}` — daftar file terpasang + katalog 7 model `download_models.MODELS` dengan `installed` (cek filesystem; entri bundle diarahkan ke direktori dan dicek per file), `sha256`/`verified_at` dari `logs\model-downloads.json`, `size_bytes`, `folder`, `target`. Kunci lama `loras`/`diffusion` tetap (kompatibel balik). |
| `/api/mode` | — | `{mode, modes[]}` — mode aktif + daftar mode tersedia |
| `/api/approvals` | — | Approval aktif (`ApprovalStore`, TTL 300 s) |
| `/api/frames` | — | Frame tangan untuk analisis |
| `/api/agent/tasks?workflow_id=` | `handle_agent_task_list` | Daftar task agent (`output\ui\tasks.json`), urut `updated_at` terbaru; filter workflow opsional |
| `/api/agent/task/<id>` | `handle_agent_task_detail` | `{task, events}`; 404 bila task tidak ada |
| `/api/agent/profiles` | `handle_agent_profiles` | Metadata profil registry (`id`, `name`, `role`, `description`, `allowed_tools`, `allowed_intents`, `risk_class`, `provider_policy`, `timeout_seconds`, `enabled`); `system_prompt_ref` tidak diekspos |
| `/api/agent/approvals?limit=` | `handle_agent_approvals` | Approval ledger agent (`output\ui\agent-approvals.json`), terbaru dulu; field internal `nonce` tidak pernah dikirim ke UI |

## 2. Bentuk data job

### 2.1 Item `/api/jobs`
```json
{
  "job_id": "...", "type": "...", "status": "queued|running|completed|failed|cancelled",
  "meta": { "...konteks per tipe..." }, "output_path": "output/ui/...",
  "thumb_url": "/output/thumbs/...|null", "error": ""|null,
  "started_at": 0.0, "completed_at": 0.0
}
```

### 2.2 `/api/job/<id>` (tambahan)
`"result"` (string JSON hasil per tipe: `output`, `width`, `height`, `sliders` untuk adjust), `"recovery"` (info pemulihan orphan).

Aturan lifecycle (terverifikasi): job dibuat via `create_job` → thread → `subprocess.Popen` (timeout 3600 s); job berat dibungkus `resource_manager.py run --profile heavy --`; history persisten ke `output\ui\history.json` (atomik, dipangkas ke `HISTORY_MAX`); job `running` yatim diselesaikan sebagai `cancelled` saat restart; job adjust tidak spawns subprocess (`cmd=null`, Qwen4 tidak dijeda).

## 3. Endpoint POST (aksi)

| Endpoint | Handler | Efek |
|---|---|---|
| `/api/edit-image` | `handle_edit_image` | Job berat ComfyUI (RM heavy, lock `_image_job_lock`) |
| `/api/image-adjust` | `handle_image_adjust` | Slider/geometri lokal via `core\image_adjust.py`; tanpa RM |
| `/api/video` | `handle_video` | Job op FFmpeg (opsi RM heavy) |
| `/api/upload-video`, `/api/upload-aux`, `/api/upload-motion-asset` | — | Upload media/aset proyek |
| `/api/projects` | — | Buat/rename/hapus proyek video |
| `/api/render` | `handle_render` | Render proyek HyperFrames via `scripts\hf.cmd` (RM heavy); validasi: proyek wajib ada (400/404), gate `hf lint` sinkron (error -> 422 `{error, lint}` tanpa job; tool error -> 502), output polos -> `output\ui\<nama>.mp4`; respons sukses selalu `{job_id, status:"queued"}` |
| `/api/motion-scaffold` | `handle_motion_scaffold` | Scaffold proyek motion + `brief.json`; validasi `duration` (3-120), `style` (maks 120), `subtitle` (maks 300), `brief` (opsional, maks 4000), `accent` (`#RRGGBB`), dan `assets` JSON `[{kind,file}]`; materi brand dipindah ke `<proyek>\assets\` dan disuntikkan ke `index.html`; respons `{project, slug, template, composition_id, default_output, width, height, duration, style, assets, files}` |
| `/api/motion-preflight` | `handle_motion_preflight` | Preflight sinkron proyek motion: `mode=lint` (`hf lint --json`, timeout 30 dtk) atau `mode=check` (`hf check --json --no-cache --budget 60s --no-browser-gpu --no-faces --no-craft`, timeout 100 dtk); respons `{ok, mode, errorCount, warningCount, infoCount, findings, sections?, elapsed_ms}`; mode lain 400, proyek tidak ada 404, tool error 502 |
| `/api/system` | — | Aksi sistem (status/pause/resume/recover RM, selftest, `benchmark` → `image\bench_run.py`) |
| `/api/cancel` | — | Batalkan job berjalan |
| `/api/delete` | — | Hapus file/hasil (+ tandai job di history, atomik) |
| `/api/orchestrate` | — | Prompt → rencana tervalidasi (`orch.orchestrate`); **tidak membuat job** |
| `/api/approval` | `handle_approval` | Putuskan approval: validasi ulang params tersimpan (`validate_plan` + kecocokan handler) → dispatch `edit_image`/`image_adjust`/`video`/`motion_scaffold` |
| `/api/agent/tasks` | `handle_agent_task_create` | Buat task agent berstatus `draft`; field client dibatasi (`agent_id`, `title`, `workflow_id`, `parent_task_id`, `depends_on`, `input_ref`); provider selalu dipatok `strata` |
| `/api/agent/task/<id>/status` | `handle_agent_task_transition` | Transisi aman oleh pengguna: `ready`, `blocked`, atau `cancelled` |
| `/api/agent/task/<id>/dependencies` | `handle_agent_task_dependency` | Tambah dependency (`dependency_id`), tolak siklus |
| `/api/agent/task/<id>/execute-image-adjust` | `handle_agent_task_execute` | Jalankan `image.adjust` terawasi untuk task `image` berstatus `ready`; body JSON `{params, approval_id?}`. Respons 202 `{decision:"requires_approval", approval_id}` bila butuh approval, 200 `{decision:"executed", result:{output_ref,...}}` setelah approval valid, 403 bila ditolak |
| `/api/agent/approval` | `handle_agent_approval` | Putuskan approval agent (`approval_id`, `decision`: `approve`/`deny`) pada ledger yang sama dengan Policy Gate |
| `/api/mode` | — | Ganti mode AI (`local-ai`/`free`/`manual`; tulis `core\mode.json`) |

## 4. File data persisten

| File | Pemilik | Bentuk/ringkas |
|---|---|---|
| `output\ui\history.json` | `studio_ui.py` | Riwayat job (dipangkas `HISTORY_MAX`), tulis atomik `_atomic_write_json` |
| `output\ui\approvals.json` | `orch.ApprovalStore` | Approval pending; TTL 300 s, sekali pakai |
| `output\ui\tasks.json` | `task_manager.TaskStore` | Task agent + event log (state machine, dependency graph, tulis atomik) |
| `output\ui\agent-approvals.json` | `agent_policy.AgentApprovalLedger` | Ledger approval agent terikat task/params/target; TTL 300 s, sekali pakai; `nonce` internal tidak diekspos |
| `core\mode.json` | `orch.load_mode/save_mode` | `{mode, updated}`; saat audit = `free` |
| `projects\projects.json` | `studio_ui.py` | Metadata proyek video; proyek bawaan selalu dipulihkan |
| `projects\<id>\` | — | Media per proyek video |
| `output\ui\motion\<proyek>\brief.json` | scaffold | `{template, title, subtitle, brief, style, duration, width, height, accent, composition_id, assets:[{kind,path}], created_at}` |
| `image\bench-results\*.json` | `bench_run.py` | Hasil benchmark (waktu/RAM/VRAM) |
| `logs\model-downloads.json` | `download_models.py` | Inventaris model + SHA256 |
| `workflows\queue\` | RM | Lock runtime saja: `heavy.lock`, `qwen4.hold(.tmp)` — **belum ada antrean job persisten** (gap #16; Tahap 4 roadmap) |

## 5. Kontrak orkestrator (`core\orchestrator.py`)

- `orchestrate(prompt, store, client=None, mode=None, media=None, templates=None)` → `{ok, source, intent, needs_approval, plan, fallback_reason, note, ...}`. Hanya merencanakan; eksekusi terpisah via `/api/approval`.
- `source`: `qwen4` | `fallback` (deterministik) — probe hidup 2026-12-28: `qwen4`/`video_clip` benar.
- `note` saat ini: `free-ai-unavailable` (mode free = stub, belum ada adapter OpenCode).
- Intent whitelist 9 intent; `approval_reason`: heavy → `REASON_HEAVY` (handler `edit_image`), output ada → `REASON_OVERWRITE`; `system_status` (handler `status`) tanpa approval.
- Validasi ulang saat approval: `validate_plan` + kecocokan handler vs tersimpan (anti-modifikasi params).

## 6. Prasyarat runtime

- Port: 47900 (proxy Strata), API engine dari `api_url` runtime status (18502 saat proxy start, 18500/18501 saat desktop), 8765 (Studio UI), 8188 (ComfyUI — on-demand via `scripts\comfyui.cmd`).
- Job berat selalu lewat `python core\resource_manager.py run --profile heavy -- <perintah>`; RM pause/resume Qwen4 otomatis.
- HyperFrames hanya via `scripts\hf.cmd` (gate `scripts\hf_path_check.py`).
- Semua string UI lewat `tr(key)` (ID+EN paralel); UI built dari `ui\src\*` via `scripts\build_ui.py` — `ui\index.html` jangan diedit tangan.