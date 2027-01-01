# Hasil Uji dan Benchmark

Tanggal pembaruan: 2027-01-01
Semua angka di bawah adalah hasil pengukuran lokal di mesin: i5-12400F, RTX 4060 8 GB (8188 MiB), RAM 32 GB, Windows 11, driver NVIDIA 621.47 (CUDA UMD 13.5).

## 1. Resource Manager dan adaptasi Strata

Menggantikan tumpukan lama llama.cpp + llama-swap (sudah dihapus dari sistem).

| Uji | Hasil terukur |
|---|---|
| `pause` (runtime.stop) | 3-5 detik; VRAM 6859-7232 -> 544-834 MiB; proxy tetap UP |
| `status` saat paused | `proxy=UP engine=down runtime=stopped`, exit 1 |
| `resume` dari stopped | engine loaded 26-30 detik; VRAM kembali ke ±6,9-7,0 GB; warmup 2-4 detik |
| `run --profile heavy -- echo HeavyJobOK` | Lock -> pause -> job OK -> resume -> warmup -> lock dilepas, exit 0 |
| `run --profile heavy` kedua berturut-turut | Siklus ulang sukses, exit 0 |
| Lock ditahan manual (PID lain) | `run` ditolak, exit 1 |
| `pause` lalu `recover` | Engine dideteksi down, resume otomatis, exit 0 |
| `recover` saat sehat | "no recovery needed", exit 0 |
| `run --profile heavy` render HyperFrames 1080p 10 dtk | Wall total 46,7 dtk; VRAM min 447 MiB -> puncak 6943 MiB; GPU util puncak 59%; CPU puncak 97%; RAM puncak 30268/32600 MB; output h264 1920x1080 10,0 dtk valid |
| `run --profile heavy` start ComfyUI smoke | Lock acquired -> pause (VRAM 6889 -> 834 MiB) -> ComfyUI 0.50.0 UP dalam 16,7 dtk -> dimatikan -> resume (873 -> 7048 MiB, ±30 dtk) -> warmup 2,8 dtk -> lock dilepas; total ±56 dtk; exit 0 |

## 2. FFmpeg 9.1 dan HyperFrames 0.10.69

- NVENC vs software (klip 60 dtk 1080p30): `h264_nvenc` preset p5 7,17 dtk (8,55x realtime) vs `libx264` medium crf 23 10,06 dtk -> NVENC 1,4x lebih cepat. Pada klip 10 dtk software lebih cepat karena overhead inisialisasi GPU. Output NVENC valid h264 1920x1080.
- `clip` (re-encode libx264 veryfast crf 18, frame-accurate): 5,000 dtk / 150 frame; `concat` 2 klip 5,000 dtk -> 10,023 dtk, stream h264 + aac utuh.
- Analisis video: `analyze_video.py --verify` cocok dengan ffprobe (duration 60,0, size 63646432, fps 30,0, verify=True).
- Scene detection: video multi-scene 15 dtk terdeteksi scene change t=10,0 score 0,4 pada threshold 0,3.
- `select_highlights.py`: target 30 dtk dari video 60 dtk -> total 30,0 dtk (within_tolerance True, 3 entri); target 10 dtk dari video 15 dtk multi-scene -> total 10,0 dtk; target 30 dtk dari video 15 dtk -> total 15,0, within False, exit 2 (tidak memaksakan).
- Telemetry off permanen: `telemetryEnabled: false`, `telemetryConsent: "no"` di `core\hf-home\config.json`; `~\.hyperframes` tidak terbentuk ulang saat render lewat `hf.cmd`.
- Gate path (`hf_path_check.py`): proyek asing ditolak, junction/reparse point ditolak, opsi `-o` ke luar proyek ditolak; path internal dan subcommand render lolos (exit 0).

## 3. ComfyUI dan benchmark gambar (Qwen-Image-Edit-2511 Q3_K_S)

Workflow `image\workflows\qwen-edit-2511-gguf.json`, 40 step, cfg 4.0, seed 42, prompt "Change the background to a beach at sunset.", sumber `image\test-images\photo-1024.jpg`. Metodologi: `image\bench_run.py` cold-start ComfyUI per run, sampling 1 Hz, lewat RM heavy (Qwen4 di-pause dulu, VRAM ~0,6 GB saat job). Sumber penuh benchmark ini sebelumnya `image\bench-image.md` (sudah digabung ke dokumen ini).

| Metrik | run-768 | run-1024 |
|---|---|---|
| Status | success, exit 0 | success, exit 0 |
| Startup ComfyUI | 20,7 s | 13,1 s |
| Wall time sampling | 990,5 s | 1248,1 s |
| Detik per step | 24,8 | 31,2 |
| VRAM puncak | tidak tercatat (bug parser) | 6943 MiB |
| GPU util puncak | tidak tercatat | 100% |
| Suhu GPU puncak | tidak tercatat | 63,1 C |
| RAM puncak | 29054 MiB (89,1%) | 31160 MiB (95,6%) |
| CPU puncak | 55,8% | 65,4% |
| RSS ComfyUI puncak | 22220 MiB | 24559 MiB |
| Offload model ke RAM | 3453,99 MB | 3722,90 MB |
| OOM | tidak | tidak |
| Node ComfyUI | 1179 terdaftar, 0 hilang | 1179 terdaftar, 0 hilang |
| Output | 768x768 PNG 628401 B | 1024x1024 PNG 1118334 B |

Catatan:

- Bug parser nvidia-smi (`power.draw` mengembalikan `[N/A]`) ditemukan pada run-768 dan diperbaiki per-field; run-1024 mencatat metrik GPU lengkap. Nilai VRAM run-768 tidak tercatat; offload 3,45 GB mengindikasikan VRAM penuh (±7,9 GB).
- Log kedua run menampilkan `Using mmproj 'Qwen2.5-VL-7B-Instruct-mmproj-F16.gguf' for text encoder 'Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf'`.
- Kualitas visual: latar berubah penuh ke pantai sunset (matahari terbenam, ombak, pohon, perahu, lampu jauh, tekstur pasir), subjek payung merah utuh, komposisi dan pencahayaan konsisten, tepi bersih, tanpa artefak kasar; run-1024 lebih tajam. Layak pakai untuk kedua resolusi.
- Kecepatan aktual ±20-28 menit per MP (0,59 MP = 16,5 menit; 1,05 MP = 20,8 menit). Target ideal 1-5 menit per MP tidak tercapai; bottleneck utama RAM (offload paksa) ditambah GPU jenuh.
- Determinisme: dua cold start berturut-turut 20,7 s lalu 13,1 s (selisih wajar karena cache OS/disk). Set node identik (1179, 0 missing) di kedua run; pola load/offload konsisten (partial load + offload, tanpa lowvram patches). Perilaku start konsisten, bukan determinisme bit-level.

## 4. Mode cepat LoRA Lightning (8 step)

LoRA `lightx2v/Qwen-Image-Edit-2511-Lightning` (0,85 GB, Apache-2.0), file `Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors`, 8 step, cfg 1.0, shift 3.1 + CFGNorm, seed 42, foto sama. LoRA disisipkan lewat node `LoraLoaderModelOnly` (flag `--lora`); ComfyUI terverifikasi melihat file LoRA via `/object_info/LoraLoaderModelOnly`. cfg 1.0 karena preset LightX2V Edit-2511 Lightning mematikan CFG.

| Metrik | 40 step tanpa LoRA (768) | 8 step + LoRA (768) | 8 step + LoRA (1024, clean) |
|---|---|---|---|
| Wall time | 990,5 s | 147,3 s | 125,1 s |
| Detik per step | 24,8 | 18,4 | 15,6 |
| Speedup vs 40 step | — | 6,7x | 7,9x |
| Output | 768x768 PNG 628401 B | 768x768 PNG 596186 B | 1024x1024 PNG 1176402 B |
| Kualitas | detail halus lebih tajam (helai rambut, tekstur kain, ombak) | sangat mendekati, tekstur sedikit lebih lembut | sangat mendekati, tekstur sedikit lebih lembut |

Rekomendasi: 8 step LoRA untuk draft/iterasi (`--fast` preset di `run_workflow.py`), 40 step tanpa LoRA untuk hasil final. Benchmark `lora-1024-8step-clean.json` memakai gate `qwen4.hold` agar Qwen4 tidak auto-load saat job berat; wall 125,1 s (7,9x lebih cepat dari 40 step). Benchmark optimasi ComfyUI (`opt-1024-8step.json`, flag `--fast-disk --high-ram --fast`) mencatat startup 10,1 s (17% lebih cepat dari 12,2 s), wall 127,1 s, VRAM peak 7516 MB, kualitas setara (selisih ukuran output 0,2%).

## 5. Uji E2E (Tahap 7)

Media uji sementara (video 8 s 640x360 h264+audio dan gambar 1024x1024) sudah dihapus setelah pengujian; folder `projects\` kini kosong.

| Jalur | Hasil |
|---|---|
| `video_tools.py analyze` | exit 0; durasi 8,000000 s, 640x360, h264 High, 24 fps, 192 frame |
| `video_tools.py clip ... --start 1 --duration 3` | exit 0; klip 3,000000 s (72 frame) |
| `video_tools.py extract ... --fps 1` | exit 0; 3 frame PNG |
| Kriteria proses Strata | 1x `strata.exe` + 1x `serve.server` (plus supervisor `strata_control.runtime` dan `strata-vision.exe`) |
| HyperFrames render lewat RM heavy | Sukses; video 10,0 s (300 frame @30 fps); wall render 8,1 dtk; output `output\test-video\e2e-render.mp4` |
| Image edit pipeline lewat RM heavy | exit 0; 512x512, 8 step; wall 211,5 s termasuk load/unload; `scripts\comfyui.cmd` ready 14,1 s; output `output\test-image\2746251a-e2e_00001_.png` |

Semua jalur E2E lulus. Perbaikan yang lahir dari pengujian ini: parser nvidia-smi `bench_run.py`, penanganan `live managed runtime` di RM, timeout heavy 3600 s.

## 6. Verifikasi terakhir (2026-12-27)

### 6.1 Backend

Tiga suite memverifikasi fitur UI terhadap backend nyata (server uji terpisah; server 8765 tidak terganggu):

| Suite | Cakupan | Hasil |
|---|---|---|
| `scripts\verify_video_ops.py` | Video: Potong/Trim, Gabung, + Teks/Audio/Transisi/Speed/Warna/Rasio (registry op + CLI + HTTP), Hapus (`/api/delete`), `/api/stats`, `/api/status`, cache (`/api/cache-info` + `clearcache`) | **77/77 PASS** |
| `scripts\verify_motion_backend.py` | Motion: galeri template (registry + `/api/hf-catalog`), scaffold proyek (`/api/motion-scaffold`), wizard (wiring brief di `/api/render`, meta `{project,output,brief}`, fallback brief.json) | **55/55 PASS** |
| `scripts\verify_image_adjust.py` | Edit Gambar: 7 slider Penyesuaian (job PIL nyata), geometri crop/rotasi/flip (`/api/image-adjust` + `image_adjust.py`), riwayat hasil, pesan error Indonesia | **70/70 PASS** |

Total **202/202 PASS, exit 0**.

Self-test ringan (`scripts\selftest.cmd`, 2026-12-27): **13 PASS, 0 WARN, 0 FAIL, exit 0** — sintaks Python (17 file), JSON konfigurasi (6 file), registry path (16 path), aset lokal, 5 file model (16,42 GB), logika lock RM (14 kasus), logika tool video, gate path HyperFrames, `hf.cmd --help`, telemetry off, `--help` 6 tool, status runtime Qwen4 (`proxy=UP engine=loaded`), job ringan RM.

Smoke test live server 8765:

| Endpoint | Hasil |
|---|---|
| `GET /api/status` | 200 `{engine, exit, proxy, runtime, vram}`; `engine: loaded`, VRAM sesuai kondisi saat cek |
| `GET /api/stats` | 200; field CPU/RAM/GPU/VRAM/disk/OS/uptime terisi dari psutil + nvidia-smi; `cpu_temp: null` di Windows (tanpa driver sensor) |
| `GET /api/benchmarks` | 200, list 5 entri |
| `GET /api/hf-projects` | 200, list proyek HF |
| `GET /api/video-ops` | 200, list 8 operasi video |
| `GET /api/cache-info` | 200 `{bytes, categories, dirs, files, ok}` |
| `GET /api/hf-catalog` | 200 envelope `{catalog_total, items, total, ...}` |
| `GET /api/logs` | 200 `{lines: [...]}` (200 baris terakhir `logs\studio_ui.log`) |
| `POST /api/system` aksi tak dikenal | 400 `{"error": "Aksi tidak dikenal: ..."}` |
| `POST /api/system` `pause` -> `resume` | job `completed` keduanya; `engine: down` saat pause, `loaded` setelah resume |
| `GET /api/system` | 404 — memang POST-only |

Lapisan data Sistem (`core\studio_ui.py` + `ui\src\ext\system.js`) diperbarui:

- `/api/stats` memuat `cpu_name`, `cpu_physical`, `cpu_temp`, `mem_used_gb`, `mem_total_gb`, `gpu_name`, `gpu_mem_total`, `gpu_mem_pct`, `gpu_temp`, `gpu_power`, `gpu_power_limit`, `gpu_fan`, `disk_used_gb`, `disk_total_gb`, `disk_free_gb`, `disk_pct`, `uptime_sec`, `os_name`.
- UI Sistem menampilkan 4 kartu (CPU/RAM/GPU/VRAM), grup "Layanan AI" dan "Detail perangkat"; nilai `null` ditampilkan `—` atau barisnya disembunyikan, bukan 0.
- Eksperimen sensor suhu CPU (LibreHardwareMonitor + PawnIO) dibatalkan dan seluruh artefaknya dihapus: driver/layanan PawnIO, scheduled task, aturan firewall, file program, dan perubahan kode sudah bersih. `cpu_temp` kembali `null`.

### 6.2 UI

- **Audit UI penuh (`node scripts\audit_ui.mjs`):** 60 state (1920×1080, 960×900, 390×844 × dark/light × id/en × 5 tab) **PASS, exit 0** — 0 error console, 0 error halaman, 0 request gagal, 0 overflow horizontal, 0 dead button, 0 pelanggaran terminologi.
- **Build UI:** `python scripts\build_ui.py --check` lulus; `ui\index.html` sinkron dengan fragmen `ui\src`.
- **Penilaian rubrik UI** (5 dimensi skala 0–10, ambang ≥9): Dashboard 9,2; Edit Gambar 9,4; Video 9,2; Motion 9,4; Sistem 9,2.

### 6.3 Dokumentasi dan repo

- Dokumentasi dikonsolidasikan menjadi 3 dokumen aktif di `documentation\`: `README.md` (ikhtisar), `ARSITEKTUR-DAN-OPERASI.md` (arsitektur, operasi, desain UI, versi/lisensi), `HASIL-UJI-DAN-BENCHMARK.md` (semua hasil uji dan benchmark).
- Dokumen lama yang sudah tidak dipakai dihapus/digabung: `DESAIN-FITUR.md`, `DESAIN-MOCKUP-UI.md`, `PRINSIP-DESAIN.md`, `DESAIN-UI.md`, `VERSI-DAN-LISENSI.md`, `HANDOFF-UI.md`, `MOCKUP-BRIEF.md`, folder `documentation\design\`, dan `image\bench-image.md`.
- Riwayat git lama dihapus; repo diinisialisasi ulang dengan satu commit awal yang bersih (tanpa remote).

## 7. Verifikasi Kompilasi Momen (2026-12-28)

Dua peningkatan pada "Kompilasi momen": audio-aware scoring (`core\auto_compile.py`) dan eksposur parameter kompilasi ke Web UI (`segment`, `max_share`, `threshold` di `core\studio_ui.py` + `ui\src\*`).

| Checks | Hasil |
|---|---|
| `scripts\verify_auto_compile.py` (suite diperluas: unit audio scoring + fallback tanpa audio, CLI video tanpa audio, POST `segment`/`max_share` + validasi 400) | **39/39 PASS, exit 0** |
| Unit audio scoring | Jendela bising (sintetis -20 dB vs -45 dB) menang dengan skor 0,9 dan alasan "audio menonjol"; tanpa audio skor lama tetap 0 |
| `python scripts\build_ui.py --check` | OK (`ui\index.html` sinkron dengan `ui\src`) |
| `node scripts\audit_ui.mjs` | **PASS 60/60 state**, 0 overflow, 0 error konsol (chip mode tab System di-truncate agar lolos di 390×844 EN) |
| Smoke test server live 8765 | `POST /api/video action=compile` + `segment=2 max_share=0.6` -> job `b44a55c0` `completed`, params tersimpan di meta, hasil 3,000000 dtk (`output\ui\compile-ae4ed6.mp4`) |

Catatan: PySceneDetect belum terpasang di venv; deteksi scene tetap via FFmpeg `select`.

## 8. Speech E2E: subtitle otomatis + narasi TTS (Tahap 6+7, 2026-12-29)

Op baru di registry video: `transcribe` (video → SRT, faster-whisper large-v3-turbo) dan `narrate` (teks → WAV, Supertonic 3). Satu payung RM heavy (`scripts\bench_speech.py --tag bench-4`): klip uji 6 s (testsrc2+sine) → narasi → mix op `audio` → transkripsi.

| Langkah | Wall (s) | VRAM puncak (MiB) | GPU util puncak (%) | RAM puncak (MB) | CPU puncak (%) | RSS target (MB) |
|---|---|---|---|---|---|---|
| setup klip | 0,9 | 969 | 14 | 7690 | 0 | 129 |
| narrate (Supertonic 3, CPU ONNX) | 3,3 | 948 | 20 | 8013 | 94 | 513 |
| mix (ffmpeg op `audio`) | 0,3 | 948 | 18 | 7520 | 0 | 19 |
| transcribe (faster-whisper, CUDA fp16) | 4,0 | 2601 | 21 | 8781 | 18 | 1310 |

GPU RTX 4060 8 GB. RM pause Qwen4 (VRAM 7300 → 969 MiB) selama job, resume + warmup 2,2 s sesudah. Model: whisper 1,62 GB (SHA256 terverifikasi) + supertonic-3 401 MB (16 file).

Kualitas:

- **narrate**: WAV 8,92 s @44,1 kHz, audio stream ada, wall 3,3 s (CPU).
- **transcribe**: SRT 2 segmen; timestamp valid, monotonis, di dalam durasi video; word recall 0,667 — kata hilang ("secara lokal di komputer Anda") karena ekor narasi 8,9 s terpotong `-shortest` mix 6 s, bukan kegagalan model; segmen sine murni sempat halusinasi ("Sistem ini berjalan seperti...") — perilaku normal Whisper pada nada tanpa ucapan.
- **verify_video_ops.py**: **103/103 PASS, exit 0** (termasuk eksekusi nyata narrate/transcribe + endpoint HTTP `min_inputs: 0`).
- **selftest**: 13/13 PASS (26 file model, 18,44 GB).

Perbaikan yang lahir dari pengujian ini: downloader memangkas `.part` lengkap jadi 0 byte saat resume dapat 416 (`core\download_models.py`); durasi Supertonic berupa array numpy (`core\speech.py`); PyAV 19 menghapus `metadata_errors` yang dipakai faster-whisper 1.2.1 → pin `av==18.1.0`; build torch venv = cu13 tanpa `cublas64_12.dll` → `nvidia-cublas-cu12` + `nvidia-cudnn-cu12` + `_ensure_cuda_dlls()` di `core\speech.py`; sampler `nvidia_smi` bench jadi parse per-field (`power.draw` `[N/A]` tidak lagi men-nol-kan seluruh sampel GPU).

## 9. UI Agent Task & Approval (Tahap 6, 2026-12-31)

Tab **Agent** ditambahkan ke Web UI (`ui\src\screens\agent.html` + `ui\src\ext\agent.js`) dengan endpoint read-only pendukung `GET /api/agent/profiles` (metadata registry tanpa `system_prompt_ref`) dan `GET /api/agent/approvals` (ledger approval agent tanpa `nonce`).

| Checks | Hasil |
|---|---|
| `ai\venv\Scripts\python.exe scripts\verify_agent_task_api.py` | **19/19 PASS** (termasuk profiles, approvals tanpa nonce, policy draft-only) |
| `ai\venv\Scripts\python.exe scripts\verify_agent_task_executor.py` | **5/5 PASS** (approval tertunda, parameter berubah ditolak, sekali pakai, agent salah ditolak) |
| `ai\venv\Scripts\python.exe core\selftest.py --ci` | **8 PASS, 0 WARN, 0 FAIL** |
| `python scripts\build_ui.py --check` | OK (`ui\index.html` sinkron dengan `ui\src`) |
| `node scripts\audit_ui.mjs` (penuh) | **PASS 72/72 state**, 0 error konsol/halaman, 0 request gagal, 0 overflow, 0 dead button, 0 pelanggaran terminologi |
| `scripts\verify_agent_policy.py`, `verify_agent_registry.py`, `verify_tool_gateway.py`, `verify_task_manager.py`, `verify_orchestrator.py` | PASS |
| Smoke server live `GET /api/agent/profiles` & `GET /api/agent/approvals` | 200 JSON |

Alur terawasi di UI: task `image` berstatus `ready` + `input_ref` → panel 7 slider/geometri/format → permintaan approval (202) → approval tertunda ditampilkan → "Setujui & jalankan" memakai `approval_id` yang sama → hasil `output_ref` dipratinjau. UI hanya menampilkan state backend; enforcement tetap di Policy Gate/Tool Gateway.

Catatan: `scripts\gen_ui_css.py --check` masih gagal karena kelas komponen baseline yang ditata inline di `ui\src\shell_head.html` (bukan bagian CI); kelas `agent-*` baru sudah dipetakan di `gen_ui_css.py` dan `ui\static\app.css` sudah diregenerasi.

## 10. Verifikasi alur Motion (2027-01-01)

Perbaikan menyeluruh alur Motion: template starter ditulis ulang sebagai komposisi GSAP 3.14.2 dengan timeline `paused` (`window.__timelines[comp] = tl`), placeholder durasi/gaya/subtitle/materi brand; backend menyimpan `duration`/`style`/`subtitle`/`brief`/`assets` di `brief.json`, menyuntikkan logo/media/musik ke komposisi, dan menyediakan `POST /api/motion-preflight` (`lint`/`check`) serta gate lint sinkron di `POST /api/render` (422 tanpa job); UI menyusun ulang wizard 5 langkah, peringatan konfigurasi berubah, pratinjau terikat proyek, panel job render, dan panel katalog blok.

| Verifikasi | Hasil |
|---|---|
| `scripts\verify_motion_backend.py` | **74/74 PASS, exit 0** — placeholder + penanda GSAP 4 template, durasi/gaya/brief tersimpan, clamp durasi, markup logo/media/musik, preflight `lint`/`check`/mode invalid, proyek rusak, gate render 422 tanpa job, kontrak cmd/meta RM heavy, tanpa job RM nyata |
| Template starter (4) | `hf lint --json` 0 error/0 warning/0 info; `hf check --json` `ok: true` dengan 0 error/0 warning di lint/runtime/layout/motion/contrast/craft (audio `infoCount` 1); layout `sosial` masuk safe area 9:16 |
| API live (`127.0.0.1:8765`) | Scaffold `duration=7.5`, `style="3D Brand"` -> `data-duration="7.5"`, `data-style="3D Brand"`, timeline & field `brief.json` benar; unggah logo/media/musik -> scaffold menyuntikkan `asset-logo`, `asset-media`, `<audio src="assets/...">`, ketiga file pindah ke `assets/`; preflight `lint` `ok:true` 0/0/0, `check` `ok:true` 0/0 (sections lint/runtime/layout/motion/contrast/craft/audio) |
| Render nyata via RM heavy | Proyek `promo` 3 dtk + logo + media + MP3 440 Hz nyata: render **8,0 dtk**; output 1920x1080 30 fps H.264 + **AAC 48 kHz stereo**, durasi 3,000 dtk, 781.919 byte; audio terukur mean -24,1 dB / max -19,7 dB (tidak hening); frame 0,4/1,5/2,7 dtk menampilkan logo, media, dan subtitle; Qwen4 di-resume + warmup; artefak uji dibersihkan |
| UI live (CDP headless Edge) | Wizard Brief tanpa tombol buat proyek; 4 kartu template + auto-pilih; scaffold dari UI membuat 1 proyek; buat ulang tanpa perubahan tidak menambah proyek; perubahan konfigurasi memunculkan peringatan; katalog 24 item dari 452; preflight `lint`/`check` dari UI; Pratinjau proyek baru menampilkan status kosong, proyek `animasi-10-detik` menampilkan job `bda30cde`; klik riwayat menyinkronkan proyek; rasio video intrinsik (`aspect-ratio: auto`); 0 error CDP |
| Audit UI penuh (`node scripts\audit_ui.mjs`) | **72/72 state PASS, exit 0** — 0 error console/halaman, 0 request gagal, 0 overflow, 0 state error, 0 dead button, 0 pelanggaran terminologi (info report-only: 32 ellipsis, 32 clipped text) |
| Build & self-test | `scripts\build_ui.py --check` OK (365.510 byte); `core\selftest.py --ci` **8 PASS, 0 WARN, 0 FAIL** |

## 11. Batasan saat pengujian

Lihat [status fitur](STATUS-FITUR.md) untuk kemampuan yang tersedia saat ini.

1. Kecepatan gambar ±20-28 menit per MP, jauh di atas target ideal 1-5 menit. Batasan RAM 32 GB (offload paksa) dan GPU 8 GB.
2. `power.draw` nvidia-smi mengembalikan `[N/A]` di GPU ini; parser metrik sudah diperbaiki per-field.
3. Pause Qwen4 hanya bertahan selama tidak ada request inferensi; proxy Strata me-restart engine otomatis saat ada request. Job berat memakai gate `qwen4.hold` untuk mencegah auto-load paralel.
4. Saat job berat mem-pause Qwen4, sesi chat di atas Qwen4 bisa terganggu; mitigasi: jalankan job di background dan jangan polling chat selama pause.
5. Suhu CPU di Windows tidak tersedia tanpa driver sensor tambahan; API mengembalikan `null` dan UI menampilkan `—`. Tidak ada driver sensor pihak ketiga yang dipasang.
6. Lock RM berbasis PID + umur: proses mati mendadak dibersihkan saat `run` berikutnya. Sisa risiko hanya PID reuse dalam jendela umur lock (maks 3900 s untuk heavy) atau lock milik proses hidup yang macet sampai batas umur.
7. Belum ada bukti capture paket jaringan HyperFrames tanpa firewall Windows (telemetry off sudah terpasang dan terverifikasi di config).
8. Syarat pemakaian model gratis di mode OpenCode Free mengikuti kebijakan provider eksternal.
9. Subtitle otomatis Whisper tersedia (op `transcribe`, 31 bahasa incl. `id`). Batasan: word recall pada audio narasi TTS ±67% bila mix `-shortest` memotong ekor narasi; nada tanpa ucapan bisa memunculkan segmen halusinasi; `vad_filter` aktif reducing false positives. Dependensi ter-pin: `av==18.1.0` (PyAV 19 menghapus `metadata_errors` yang dipakai faster-whisper 1.2.1) dan `nvidia-cublas-cu12`/`nvidia-cudnn-cu12` untuk jalur CUDA (torch venv build cu13).

## 12. Riwayat singkat

- 2026-12-25: audit stack lama + backup; fondasi proyek + Resource Manager awal.
- 2026-12-26: adaptasi Strata (menggantikan llama.cpp/llama-swap); FFmpeg + HyperFrames; ComfyUI + model + benchmark; integrasi OpenCode dan tiga mode model; E2E; LoRA Lightning; audit final dan hardening Resource Manager (abort pause gagal, kill process tree, lock atomik PID); self-test `scripts\selftest.cmd`.
- 2026-12-26 (lanjutan): inisialisasi git lokal + `.gitignore`; robustness `video_tools.py`/`analyze_video.py`/`select_highlights.py`/`run_workflow.py`; gate Qwen4 `qwen4.hold`; preset `--fast`; optimasi ComfyUI `--fast-disk --high-ram --fast`.
- 2026-12-26: Web UI lokal pertarna (Edit Gambar, Video, Motion, Sistem) + perbaikan quoting argumen RM, auto-start ComfyUI, penanganan state `stale`, glob output gambar.
- 2026-12-27: `core\image_adjust.py` + `/api/image-adjust` (crop/rotasi/flip + 7 slider Pillow); UI 5 layar dengan palet lime, topbar dwibahasa/tema, galeri template + alur Buat video Motion, operasi video lanjutan, Sistem 4 kartu + detail perangkat + Lihat log; hapus shortcut keyboard; audit UI 60 state PASS; suite backend 202/202 PASS.
- 2026-12-27: eksperimen sensor suhu CPU dibatalkan dan dibersihkan total; dokumentasi dikonsolidasikan menjadi 3 dokumen; repo git di-reset menjadi satu commit awal yang bersih.
- 2026-12-28: Adaptive AI Orchestrator (`core\orchestrator.py`) + mode AI (Local AI/OpenCode Free/Manual) di panel Home/Sistem; sistem proyek video + filter Media/Hasil; audio-aware scoring + parameter kompilasi (`segment`, `max_share`, `threshold`) di Web UI; verify_auto_compile 39/39 PASS; audit UI 60/60 PASS.
- 2026-12-28: paket referensi audit + kartu agregat Home + Katalog Model di System; perbaikan race thumbnail job (commit `8824062`, `a9b1d7b`).
- 2026-12-29: Tahap 6+7 — op `transcribe` (Whisper large-v3-turbo → SRT) + `narrate` (Supertonic 3 → WAV) di registry video, panel Web UI i18n ID+EN, RM heavy wrap jalur UI; benchmark E2E `bench-4` (§8): narrate 3,3 s CPU, transcribe CUDA 4,0 s, VRAM puncak 2,6 GB; verify_video_ops 103/103 PASS; selftest 13/13; fix downloader 416-truncate, pin `av==18.1.0`, DLL cu12 untuk ctranslate2.
- 2026-12-31: Tahap 6 UI Agent (tab Agent: papan task, pusat persetujuan, eksekusi `image.adjust` terawasi, inspector profil) + endpoint `GET /api/agent/profiles` & `/api/agent/approvals`; verify_agent_task_api 19/19 PASS; audit UI 72/72 state PASS; selftest 8 PASS.
- 2027-01-01: Perbaikan menyeluruh alur Motion — 4 template GSAP siap render, durasi/gaya/subtitle/materi brand tersimpan dan tersuntik, preflight `lint`/`check` + gate render 422, wizard 5 langkah dengan peringatan konfigurasi berubah, pratinjau terikat proyek, panel job render, katalog blok; verify_motion_backend 74/74 PASS; render RM heavy 3 dtk dengan musik+logo+media terverifikasi; audit UI 72/72 PASS; selftest 8 PASS.

## 13. Generasi gambar dan video lokal (2027-01-01)

Pengujian cold-start memakai [CLI generasi](ARSITEKTUR-DAN-OPERASI.md#generasi-gambar-dan-video-lokal-web-ui-dan-cli), ComfyUI 0.50.0 dan Resource Manager heavy. Waktu generasi diukur dari submit prompt hingga encoding selesai; waktu startup ComfyUI terpisah, dan pause serta warmup Qwen4 tidak dihitung. Puncak RAM, VRAM, CPU dan GPU adalah pemakaian mesin saat job, dengan sampel sekitar sekali per detik.

| Jalur | Resolusi, frame, step | Startup / generasi | RAM / VRAM puncak | CPU / GPU puncak | Hasil |
|---|---|---:|---:|---:|---|
| Z-Image-Turbo teks ke gambar | 768 × 768, 9 step | 9,2 / 26,2 dtk | 25.968 / 6.797 MiB | 61% / 98% | PNG RGB, 632.827 byte. Pemeriksaan visual cocok dengan prompt: cangkir merah, meja kayu, dan tanaman di latar. |
| Wan 2.2 teks ke video (uji cepat) | 384 × 224, 9 frame, 8 step | 12,2 / 42,4 dtk | 26.959 / 7.307 MiB | 72,2% / 100% | WebM VP9 24 fps, 0,375 dtk, 75.010 byte. Warna dan gerak terlihat, tetapi objek masih abstrak. |
| Wan 2.2 teks ke video (preset bawaan) | 832 × 480, 41 frame, 30 step | 10,2 / 171,5 dtk | 28.878 / 7.492 MiB | 76,2% / 100% | WebM VP9 24 fps, 1,709 dtk, 106.511 byte. Cangkir dan meja tetap jelas pada awal, tengah, dan akhir; kamera bergerak mendekat. |
| Wan 2.2 gambar ke video | 512 × 320, 17 frame, 20 step | 12,3 / 62,8 dtk | 27.312 / 7.442 MiB | 74,5% / 100% | WebM VP9 24 fps, 0,709 dtk, 127.775 byte. Frame pertama konsisten dengan foto sumber (korelasi RGB 0,993); frame terakhir berubah jauh (0,454). |

Seed 42. Z-Image memakai CFG 1, Wan memakai CFG 5, dan uji gambar ke video memakai `image\test-images\photo-768.jpg`. Format, resolusi dan jumlah frame video diverifikasi dengan `ffprobe`.

Keenam bobot cocok dengan SHA-256 penerbit. Unduh ulang bobot difusi Z-Image-Turbo (3,85 GB) dengan enam koneksi mencapai rata-rata 10,8 MB/s.

`core\selftest.py --ci` lulus 8/8; `scripts\build_ui.py --check` lulus. Resource Manager menyalakan kembali dan melakukan warmup Qwen4 seusai setiap job yang berhasil.
