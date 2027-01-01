# AGENTS.md - Free Local AI Creative Studio

Folder ini adalah studio kreatif lokal. Semua pekerjaan berat berjalan di mesin ini, tanpa API berbayar, tanpa kredit, tanpa upload media ke cloud.

## Mode model pengendali

Tiga mode. Default **Local AI**. Mode aktif tercatat di `core\mode.json` (dikelola `scripts\mode.cmd`).

| Mode | Model | Syarat |
|---|---|---|
| Local AI | Qwen4 via proxy Strata `http://127.0.0.1:47900` (provider `strata` di `opencode.json` lokal) | Tanpa internet untuk inferensi. Tidak ada data keluar |
| OpenCode Free | Model gratis yang tersedia saat dipakai | Internet. Setiap pengiriman data pengguna ke provider eksternal wajib persetujuan eksplisit user |
| Manual | Pilihan lewat `/models` di sesi aktif | Hanya berlaku untuk sesi itu |

Config global OpenCode tidak diubah. `opencode.example.json` hanya berisi setelan bersama proyek (skills); `opencode.json` lokal bersifat pribadi dan tidak di-upload.

## Aturan tetap

1. Gratis dan lokal. Inferensi selalu lokal (Qwen4 via Strata). Internet boleh dipakai, asal tidak berbayar: tanpa langganan, tanpa kredit, tanpa API berbayar. Tool/MCP/skills yang butuh akun atau key gratis boleh aktif; yang butuh bayar wajib izin eksplisit user dulu.
2. Job berat (ComfyUI, render HyperFrames 1080p, benchmark) wajib lewat satu pemanggilan sinkron:
   `python core\resource_manager.py run --profile heavy -- <perintah>`
   RM me-pause Qwen4, menjalankan job, me-resume Qwen4, dan warmup chat. Qwen4 wajib kembali setelah job selesai atau gagal.
3. HyperFrames hanya lewat `scripts\hf.cmd` (telemetry off, gate `scripts\hf_path_check.py`).
4. ComfyUI hanya lewat `scripts\comfyui.cmd` (127.0.0.1:8188).
5. File sumber tidak ditimpa. Hasil ke `output\`. Benchmark dicatat (waktu, RAM, VRAM, CPU, GPU, kualitas).
6. Tidak diubah tanpa izin eksplisit user: config Strata `C:\AI\Strata`, config global OpenCode, PATH, ExecutionPolicy, model Qwen4 dan mmproj.
7. Privasi: di mode OpenCode Free, minta persetujuan sebelum data pengguna keluar ke provider eksternal.
8. UI: jangan edit `ui\index.html` atau `ui\static\app.css` dengan tangan. Ubah `ui\src\*` lalu `python scripts\build_ui.py`; ubah token/kelas di `scripts\gen_ui_css.py` lalu `python scripts\gen_ui_css.py`. Semua string lewat `tr(key)` (ID + EN paralel).

## Peta komponen

| Komponen | Lokasi |
|---|---|
| Resource Manager | `core\resource_manager.py` (`run`, `check`, `status`, `pause`, `resume`, `recover`), kebijakan `core\resource_policy.json`; lock/gate runtime di `workflows\queue\` |
| Task Store | `core\task_manager.py` (state machine, dependency graph, atomic persistence, recovery) |
| Agent Policy Gate | `core\agent_policy.py` (least-privilege evaluator + task-bound approval ledger) |
| Tool Gateway | `core\tool_gateway.py` (intent/tool allowlist, host validation callback, policy-gated dispatch) |
| Registry path | `core\paths.json` |
| Tool video FFmpeg | `core\video_tools.py` (+ registry op), `core\analyze_video.py`, `core\select_highlights.py` |
| Penyesuaian gambar | `core\image_adjust.py` (Pillow, 7 slider + geometri) |
| HyperFrames | `core\hyperframes`, gate `scripts\hf_path_check.py`, home `core\hf-home` |
| ComfyUI 0.50.0 | `ai\ComfyUI` (+ custom node ComfyUI-GGUF) |
| Venv Python | `ai\venv` (Python 3.12.16) |
| Model gambar | `models\diffusion_models`, `models\text_encoders`, `models\vae`, `models\loras` (dipetakan via `ai\ComfyUI\extra_model_paths.yaml`) |
| Workflow gambar | `image\workflows\qwen-edit-2511-gguf.json`, runner `image\run_workflow.py`, benchmark `image\bench_run.py` |
| Template Motion | `motion\templates\{judul,kutipan,promo,sosial}\` |
| Web UI | `core\studio_ui.py` + `ui\src\*` -> `ui\index.html`; CSS `ui\static\app.css`; server `http://127.0.0.1:8765` |
| Skrip UI/verifikasi | `scripts\build_ui.py`, `scripts\gen_ui_css.py`, `scripts\audit_ui.mjs`, `scripts\verify_video_ops.py`, `scripts\verify_motion_backend.py`, `scripts\verify_image_adjust.py` |
| Unduhan model | `core\download_models.py`, log `logs\model-downloads.json` |
| Dokumentasi | [Indeks](documentation/id/README.md) dan [status fitur](documentation/id/STATUS-FITUR.md) |

## Alur kerja standar

- Edit gambar: start ComfyUI bila perlu (`scripts\comfyui.cmd`), lalu `python image\run_workflow.py --image <foto> --prompt "<edit>" --width N --height N` (opsional `--fast`). Untuk job resmi benchmark, bungkus dengan `resource_manager.py run --profile heavy --`.
- Penyesuaian gambar lokal (tanpa ComfyUI/RM): `core\image_adjust.py` atau `POST /api/image-adjust` lewat Web UI.
- Video: `core\video_tools.py` (termasuk `run <op>`) dan skill `skills\local-media`.
- Motion graphics / render: `scripts\hf.cmd`, template di `motion\templates`, dan skill `skills\hyperframes`.
- Web UI: `scripts\studio-ui.cmd` (atau `python core\studio_ui.py`), lalu buka `http://127.0.0.1:8765`.
- Status mesin: `python core\resource_manager.py status`; cek kesehatan ringan: `scripts\selftest.cmd`.
- Setelah mengubah UI: `python scripts\build_ui.py`, `python scripts\build_ui.py --check`, lalu `node scripts\audit_ui.mjs` (server harus hidup).

## GitHub (repo & alur PR)

Repo: `https://github.com/hoomantch/creative-studio` (public, lisensi MIT). GitHub CLI terpasang di `C:\Program Files\GitHub CLI\gh.exe` (akun `hoomantch`).

- Branch `main` diproteksi: push langsung ditolak (`GH006`). Semua perubahan wajib lewat pull request.
- Status check wajib: **"Self-test portabel + cek build UI"** (`.github\workflows\ci.yml` menjalankan `python core\selftest.py --ci` + `python scripts\build_ui.py --check`). Tidak ada approval yang dibutuhkan; merge setelah CI hijau.
- Alur perubahan: `git checkout -b <branch>` -> commit -> `git push -u origin <branch>` -> `gh pr create` -> tunggu CI (`gh pr checks <no> --watch`) -> `gh pr merge --squash --delete-branch` -> `git checkout main` + `git pull`.
- Cek cepat lokal sebelum push (stdlib saja, tanpa aset berat): `scripts\selftest.cmd --ci` dan `python scripts\build_ui.py --check`.
- Aset besar (ComfyUI, venv, model, FFmpeg, HyperFrames, `output\`, `projects\`, `logs\`) tidak masuk repo — lihat `.gitignore`.

Bahasa default percakapan dan laporan: Indonesia.
