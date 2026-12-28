# Master Audit Creative Studio & Roadmap Tahap 0–11

Tanggal audit: 2026-12-28. Metode: audit read-only — pembacaan source, konfigurasi, dan dokumen, plus verifikasi ulang nyata (suite + probe hidup). Tidak ada source yang diubah, instalasi, atau download model selama audit. Head commit saat audit: `f9938bf` (main).

Legenda status: **IV** = IMPLEMENTED & VERIFIED · **IBU** = IMPLEMENTED BUT UNVERIFIED · **PI** = PARTIALLY IMPLEMENTED · **NI** = NOT IMPLEMENTED · **BR** = BROKEN.

---

## 1. Verifikasi ulang (dijalankan 2026-12-28)

| Uji | Hasil |
|---|---|
| `scripts\selftest.cmd` | 13 PASS / 0 FAIL (Qwen4: proxy=UP, engine=loaded, vram≈7368 MiB) |
| `scripts\verify_orchestrator.py` | 104 PASS / 0 FAIL (exit 0) |
| `scripts\verify_video_ops.py` | 83 PASS / 0 FAIL |
| `scripts\verify_auto_compile.py` | 39 PASS / 0 FAIL |
| `scripts\verify_motion_backend.py` | 62/63 — 1 FAIL lingkungan: fixture `output\test-video\hf-project` tidak ada di disk (`handle_render` 404 → `created=None`) |
| `scripts\verify_image_adjust.py` | 68/69 — 1 FAIL race: `thumb_url=None` karena thumbnail dibuat *setelah* status `completed` (`core\studio_ui.py:1156` vs `:1164`) |
| `node scripts\audit_ui.mjs` | 60/60 state PASS; 0 console/page error; 0 overflow |
| `python scripts\build_ui.py --check` | **STALE** — `ui\index.html` belum rebuild dari `ui\src` terakhir |
| Probe hidup `orchestrate()` mode local-ai | `source="qwen4"`, `intent="video_clip"`, tanpa approval (job ringan) — jalur Qwen4 nyata terbukti end-to-end |
| Port runtime | 47900 UP, 18500 UP, 8765 UP, 8188 down (ComfyUI on-demand — normal) |

---

## 2. Temuan kunci

1. **Mode "OpenCode Free" belum ada adapter-nya.** Mode `free` hanya stub: `core\orchestrator.py:1085-1087` → `note="free-ai-unavailable"` → fallback deterministik. Tidak ada pemanggilan OpenCode di `core\` (grep "opencode" hanya mengenai `opencode.json`, dokumen, dan temp-dir verify). Teks UI jujur: "Mode free belum memanggil AI eksternal" (`ui\src\ext\system.js`).
2. **Tidak ada abstraksi provider.** `QwenClient` hard-coded; orkestrator = satu AI + fallback deterministik, bukan multi-AI.
3. **Mode "Adaptive" bukan mode lintas-provider.** Yang ada: fallback *di dalam* local-ai (preflight/bad-json/unavailable/error).
4. **2 dari 7 model vision belum ada**: Z-Image-Turbo, Wan 2.2 (tidak ada di `models\`, tidak di `core\download_models.py`, tanpa workflow/integrasi). Whisper (faster-whisper-large-v3-turbo) dan Supertonic 3 selesai 2026-12-29: op `transcribe`/`narrate` + panel UI + benchmark tercatat (Tahap 6+7). `mmproj-F16` Qwen2.5-VL (1,35 GB) sudah di-download tapi tanpa konsumen (tumpukan llama.cpp sudah dihapus) — peran vision Qwen2.5-VL belum terpasang; yang terpakai hanya sebagai text-encoder ComfyUI.
5. **Sistem bersama sudah nyata tapi terpisah**: job pipeline (thread + subprocess + history persisten, tanpa antrean persisten), RM (lengkap & teruji), approval (lengkap & teruji), aset (per-proyek, belum pustaka global).
6. **Pipa video edukasi belum ada**: compose motion = salin-instruksi manual ke "Claude atau opencode" (`mvComposeHint`); tanpa narasi (TTS), tanpa subtitle otomatis, tanpa generator video.
7. **Hygiene working tree saat audit**: 5 file uncommitted (ARSITEKTUR + 4 file UI), `build_ui.py --check` STALE, commit `f9938bf` terjadi saat audit berlangsung. `core\mode.json` saat audit = `free` → prompt orkestrator jatuh ke fallback deterministik tanpa memanggil Qwen4.
8. **Dua FAIL verify = cacat kecil nyata**: (a) fixture motion tidak dibuat otomatis oleh suite; (b) race thumbnail pada job adjust. Bukan regresi fitur besar.

---

## 3. Tabel perbandingan GAP

| # | Area | Kondisi Aktual | Target (vision) | Status | Kekurangan |
|---|---|---|---|---|---|
| 1 | Model 1 — Qwen4-35B (pengendali) | Strata 0.1.93, proxy 47900 UP, engine loaded; `orchestrate()` nyata `source=qwen4` | Pengendali utama lokal | **IV** | — |
| 2 | Model 2 — Qwen-Image-Edit-2511 | GGUF Q3_K_S + VAE + LoRA Lightning; workflow ComfyUI; bench 768/1024 tercatat | Edit gambar AI lokal | **IV** | Belum multi-reference (P2b); 2048 belum dibenchmark (P3) |
| 3 | Model 3 — Qwen2.5-VL-7B | Terpakai sebagai text-encoder ComfyUI (`CLIPLoaderGGUF`); mmproj-F16 ada tanpa konsumen | + analisis gambar/video (vision) | **PI** | Peran vision (mmproj) belum diintegrasikan ke alur apa pun |
| 4 | Model 4 — Z-Image-Turbo | Tidak ada file/workflow/entri downloader | Text-to-image cepat | **NI** | Total |
| 5 | Model 5 — Wan 2.2 | Tidak ada | Generasi video (t2v/i2v) | **NI** | Total |
| 6 | Model 6 — Whisper | faster-whisper-large-v3-turbo 1,62 GB; op `transcribe` → SRT; panel UI; benchmark `bench-4` tercatat | Subtitle otomatis | **IV** | — |
| 7 | Model 7 — Supertonic 3 | supertonic-3 ONNX 401 MB (16 file); op `narrate` → WAV; mix via op `audio`; benchmark `bench-4` tercatat | TTS narasi | **IV** | — |
| 8 | Mode Local AI | `local-ai` → Qwen4 via Strata; fallback deterministik saat tidak siap | Mode AI lokal | **IV** | — |
| 9 | Mode OpenCode Free | Stub `free-ai-unavailable` → fallback deterministik; tanpa adapter OpenCode | Pemanggilan AI gratis eksternal | **NI** | Adapter, preflight, alur persetujuan data keluar (AGENTS #7) |
| 10 | Mode Manual | `manual-no-ai` → fallback tanpa AI; teruji | Mode tanpa AI | **IV** | — |
| 11 | Mode Adaptive (lintas-provider) | Hanya fallback internal local-ai; tidak ada pemilihan provider | Auto-pilih provider sehat + alasan | **PI** | Butuh abstraksi provider (#13) + mode free nyata (#9) |
| 12 | Approval system | `ApprovalStore` lengkap; `handle_approval` validasi ulang + dispatch 4 handler; teruji TTL/deny/traversal/expire | Approval terpadu | **IV** | Baru satu pintu (orkestrator); aksi manual UI tidak lewat approval (by design) |
| 13 | Abstraksi provider / multi-AI | `QwenClient` hard-coded; tanpa interface provider | Multi-provider + adaptif | **NI** | Interface `preflight()/chat()` + registry provider |
| 14 | Halaman 5 (Home/Image/Video/Motion/System) | 5 layar lengkap; audit 60 state PASS; i18n ID+EN paralel | 5 halaman | **IV** | — |
| 15 | Panel orkestrator (Home) | Prompt → rencana → badge intent → approval → jalankan; klarifikasi whitelist; teruji 104/104 | Orkestrasi terpadu | **IV** | Baru 1 sumber AI (#13) |
| 16 | Job pipeline | Job nyata: thread+subprocess, history persisten, cancel, timeout 3600 s, recovery orphan, lock heavy RM | Job terpadu persisten | **PI** | Tanpa antrean persisten, tanpa retry, tanpa provenance, job bukan entitas lintas-halaman |
| 17 | Resource Manager | Lock/gate, pause/resume Strata, watchdog, recover; selftest + job ringan PASS; terukur (pause 3–5 s, resume 26–30 s) | Job berat selalu lewat RM | **IV** | — |
| 18 | Pustaka aset | Aset per-proyek (motion `brief.json assets`, `projects.json results`), `list_media()` sebatas glob mp4/gambar | Pustaka global + reusable | **PI** | Tanpa index global, tagging, reuse lintas modul |
| 19 | Video tools | 9 op registry (concat/speed/transition/color/volume/ratio/subtitle/audio/watermark) + analyze/scenes/extract/compile; 83/83 PASS | Editing FFmpeg | **IV** | — |
| 20 | Kompilasi momen (auto-compile) | Skoring scene+gerak+audio EBU R128, multi-video, crossfade; 39/39 PASS | Highlight reel | **IV** | Jalur EDL `select_highlights` → reel sekali-klik (P4) belum |
| 21 | Motion graphic | Scaffold 4 template registry + hf-catalog browse-only; render via RM; 62/63 | Motion scaffold | **IV** | Katalog blok di luar 4 template ditolak (by design, keputusan RENCANA) |
| 22 | Proyek video + timeline + preset ekspor | Komit 55c7b81/08c2d61/f9938bf (timeline interaktif, preset, storyboard) | Proyek + preset | **IBU** | Tanpa suite verify khusus; audit hanya cover state statis UI |
| 23 | Pipa video edukasi | Tidak ada; compose = salin-instruksi manual | Script→narasi→visual→subtitle→render | **NI** | Tergantung #4–7 + orkestrasi multi-langkah |
| 24 | HyperFrames | 0.10.69 via `hf.cmd`, gate path, telemetry off; render 1080p terukur | Render motion | **IV** | — |
| 25 | ComfyUI | 0.50.0 + hanya custom node GGUF; on-demand (8188 down saat idle) | Engine gambar/video | **IV** | Belum ada node/roadmap Wan/Z-Image |
| 26 | Dokumentasi | README/RENCANA/HASIL-UJI/ARSITEKTUR ada & relatif mutakhir | Docs hidup | **IBU** | Angka verify usang (55/55→63 cek; 70/70→69 cek); P2b/P3/P4 masih terbuka |
| 27 | Hygiene working tree | 5 file uncommitted; `build_ui --check` STALE; mode aktif = `free` | Tree bersih, build sinkron | **BR** (sementara) | Rebuild + commit/WIP tuntas |

---

## 4. Roadmap bertahap (Tahap 0–11)

Urutan ditentukan dependensi nyata dari temuan audit. Konteks hardware target: i5-12400F, 32 GB RAM, RTX 4060 8 GB VRAM, Windows 11.

### Tahap 0 — Higienis working tree & baseline verifikasi
- **Tujuan**: tree bersih, semua suite hijau, angka dokumentasi benar.
- **Masalah**: `build_ui --check` STALE, 5 file uncommitted, 2 FAIL verify (fixture + race thumbnail), jumlah cek di docs usang.
- **Fitur**: tidak ada fitur baru; perbaikan baseline.
- **Kondisi awal**: seperti §2 temuan 7–8.
- **File terlibat**: `ui\src\*` → `python scripts\build_ui.py`; `scripts\verify_motion_backend.py` (buat fixture `output\test-video\hf-project` bila hilang); `core\studio_ui.py:1156-1164` (panggil `make_thumbnail` sebelum set `completed`); `documentation\HASITEKTUR`, `RENCANA-PENGEMBANGAN.md`.
- **Ketergantungan**: tidak ada.
- **Langkah implementasi**: (1) selesaikan/commit WIP transisi per-klip; (2) rebuild UI + `--check`; (3) perbaiki race thumbnail; (4) buat fixture otomatis di verify_motion; (5) jalankan 5 suite + audit; (6) perbarui angka docs.
- **Risiko**: rendah; race thumbnail bisa memperburuk latensi status (thumbnail kecil, dapat diterima).
- **Pengujian**: `build_ui --check`, 5 verify suite, `audit_ui.mjs`, `selftest.cmd`.
- **Acceptance Criteria**: semua suite exit 0 tanpa FAIL lingkungan; audit 60/60; docs menyebut jumlah cek benar.
- **Definisi selesai**: `git status` bersih (atau WIP tercommit eksplisit) + laporan verifikasi baru di HASIL-UJI.
- **Fitur yang tidak boleh berubah**: perilaku API job; bentuk respons `/api/*`; alur approval.

### Tahap 1 — Abstraksi provider di orkestrator
- **Tujuan**: interface provider minimal sehingga >1 AI mungkin tanpa menulis ulang orkestrator.
- **Masalah**: `QwenClient` hard-coded (#13); mode free tak bisa dipasangkan provider.
- **Fitur**: `ProviderClient` protocol (`preflight() -> (ready, why)`, `chat(messages) -> text`); `QwenClient` jadi implementasi pertama; registry provider per mode.
- **Kondisi awal**: `orchestrator.py` cabang mode (#8–10).
- **File terlibat**: `core\orchestrator.py`; `scripts\verify_orchestrator.py` (fake client sudah ada — pakai sebagai contract test).
- **Ketergantungan**: Tahap 0.
- **Langkah implementasi**: (1) definisikan interface + tipe error yang sudah ada (`QwenUnavailable`); (2) refactor tanpa mengubah signature `orchestrate()`; (3) jalankan verify_orchestrator sebagai regression; (4) catat di ARSITEKTUR.
- **Risiko**: regresi diam-diam pada jalur local-ai; mitigasi = 104 cek verify_orchestrator wajib hijau tanpa perubahan.
- **Pengujian**: `verify_orchestrator.py`; probe hidup local-ai (`source=qwen4`).
- **Acceptance Criteria**: hasil `orchestrate()` identik untuk semua mode; `source`/`note`/`fallback_reason` tidak berubah.
- **Definisi selesai**: verify hijau + probe hidup identik + dokumen.
- **Fitur yang tidak boleh berubah**: whitelist intent, `validate_plan`, `ApprovalStore`, bentuk JSON respons API.

### Tahap 2 — Adapter OpenCode Free (mode free nyata)
- **Tujuan**: mode `free` benar-benar memanggil AI gratis via OpenCode, dengan persetujuan data keluar.
- **Masalah**: stub `free-ai-unavailable` (#9); AGENTS #7 mewajib persetujuan eksplisit sebelum data pengguna keluar.
- **Fitur**: `OpencodeClient` (provider adapter Tahap 1); preflight kesehatan; alur consent sekali-per-sesi/tercatat; fallback deterministik tetap saat provider gagal.
- **Kondisi awal**: mode free = fallback; `opencode.json` proyek sudah ada (provider strata) — jangan diubah.
- **File terlibat**: `core\orchestrator.py`; `core\mode.json`; `core\studio_ui.py` (endpoint bila perlu); `ui\src\ext\system.js` + `home.js` (teks jujur + indikator provider); `scripts\verify_orchestrator.py`.
- **Ketergantungan**: Tahap 1. **Probe dulu**: verifikasi protokol API OpenCode lokal secara read-only sebelum menulis kode (jangan asumsi).
- **Langkah implementasi**: (1) probe API OpenCode lokal; (2) implementasi adapter + preflight; (3) consent gate; (4) update teks UI ID+EN; (5) cek statis verify + audit.
- **Risiko**: ketersediaan model gratis berubah-ubah; latensi; kebocoran data bila consent dilupakan → consent eksplisit + badge "data keluar".
- **Pengujian**: verify_orchestrator diperluas (mock client free); audit 60 state; probe hidup dua mode.
- **Acceptance Criteria**: mode free → `source="opencode-free"` saat sehat, fallback jujur + `note` saat tidak; tidak ada request keluar tanpa consent.
- **Definisi selesai**: AC tercapai + teks UI jujur di kedua bahasa.
- **Fitur yang tidak boleh berubah**: perilaku local-ai & manual; approval; intent whitelist.

### Tahap 3 — Mode Adaptive nyata
- **Tujuan**: pemilihan provider otomatis berdasarkan kesehatan + alasan terlihat.
- **Masalah**: "adaptive" baru sebatas fallback internal (#11).
- **Fitur**: mode `adaptive`: prioritas deterministik (local-ai sehat → pakai; tidak sehat → free bila consent; keduanya gagal → fallback deterministik); alasan tercatat (`fallback_reason`/`note` sudah ada polanya).
- **Kondisi awal**: mode tersedia #8–10; adapter #1–2.
- **File terlibat**: `core\orchestrator.py` (cabang mode), `core\studio_ui.py` (`/api/mode` sudah mengembalikan `modes` list), `ui\src\ext\system.js`/`home.js` (opsi + badge alasan).
- **Ketergantungan**: Tahap 1–2.
- **Langkah implementasi**: (1) fungsi `choose_provider()` murni + teruji; (2) integrate ke `orchestrate()`; (3) UI opsi + badge; (4) verify.
- **Risiko**: pemilihan tak terduga → mitigasi prioritas kaku + badge transparan.
- **Pengujian**: verify_orchestrator kasus matriks (sehat/tidak/consent); probe hidup.
- **Acceptance Criteria**: matriks pemilihan sesuai dokumen; pengguna selalu melihat provider+alasan aktif.
- **Definisi selesai**: matriks hijau + UI i18n.
- **Fitur yang tidak boleh berubah**: contract `orchestrate()`, approval, fallback deterministik.

### Tahap 4 — Job pipeline terpadu & persisten
- **Tujuan**: job sebagai entitas lintas-halaman: antrean persisten, provenance, retry, tautan proyek.
- **Masalah**: #16 — jobs in-memory, restart = cancelled, tanpa retry, tanpa asal-usul.
- **Fitur**: antrean di `workflows\queue\` (pola atomik JSON sudah ada di ApprovalStore/RM), field `source` (orchestrator/manual/approval-id), `retry` kebijakan per tipe, tautan `project_id`, pemulihan job interrupted sebagai `queued` (bukan cancelled).
- **Kondisi awal**: `create_job/run_job` `core\studio_ui.py:1057-1136`; history `output\ui\history.json`; recovery orphan sudah ada (`_spawn_recovery`).
- **File terlibat**: `core\studio_ui.py`; `core\resource_manager.py` (lock heavy tetap satu pintu); UI job panel (`ui\src\app\core.js`).
- **Ketergantungan**: Tahap 0 (paralel dengan 1–3 boleh).
- **Langkah implementasi**: (1) skema antrean + migrasi history; (2) provenance dari approval (`handle_approval` sudah punya `rec.id`); (3) recovery; (4) UI indikator asal job.
- **Risiko**: korupsi antrean saat crash → tulis atomik + recover-on-start (pola sudah terbukti di RM); job ganda → idempotency key.
- **Pengujian**: suite verify baru `scripts\verify_jobs.py` (restart server, cancel, retry); audit UI.
- **Acceptance Criteria**: job selamat dari restart; setiap job punya `source`; RM tetap satu-satunya pintu job heavy.
- **Definisi selesai**: suite hijau + dokumen ARSITEKTUR §job.
- **Fitur yang tidak boleh berubah**: bentuk `/api/jobs` yang ada (additif saja); lock RM; timeout 3600 s.

### Tahap 5 — Pustaka aset global
- **Tujuan**: aset (gambar/video/audio) terindeks global, reusable lintas modul.
- **Masalah**: #18 — aset per-proyek saja; `list_media()` sebatas glob mp4/gambar.
- **Fitur**: registry aset (index JSON + thumbnail reuse `_ensure_thumbs`), tagging minimal (sumber job/proyek), picker reusable di Image/Video/Motion, `list_media()` orkestrator baca registry.
- **Kondisi awal**: `projects\projects.json`, `output\ui`, motion assets, `_prune_outputs` retensi.
- **File terlibat**: `core\studio_ui.py` (registry + endpoint `/api/assets`), `core\orchestrator.py` (`list_media`), `ui\src\ext\*.js` (picker), `ui\src\screens\*.html`.
- **Ketergantungan**: Tahap 4 (output job → registry otomatis).
- **Langkah implementasi**: (1) skema registry; (2) hook selesai-job → registrasi; (3) endpoint + picker UI; (4) orkestrator pakai registry.
- **Risiko**: pertumbuhan disk → integrasi `_prune_outputs` (aset ter-acuan tidak dipangkas); duplikasi file → referensi, bukan salin.
- **Pengujian**: verify baru/verify_image_adjust perluasan; audit state kosong/penuh.
- **Acceptance Criteria**: aset dari job apa pun muncul di pustaka; bisa dipakai sebagai source edit-image/clip/motion.
- **Definisi selesai**: AC + teks i18n.
- **Fitur yang tidak boleh berubah**: perilaku proyek lama; `projects.json` (additif).

### Tahap 6 — Whisper: subtitle otomatis
- **Status (2026-12-29): SELESAI.** Varian terpilih: faster-whisper-large-v3-turbo (1,62 GB fp16, muat 8 GB; peak VRAM terukur 2,6 GB). AC terpenuhi: SRT timestamp wajar + benchmark `bench-4` di HASIL-UJI §8; verify 103/103; 9 op lama + sinyal SRT manual tak berubah.
- **Tujuan**: subtitle otomatis dari audio video (menutup gap RENCANA §3).
- **Masalah**: #6 — op `subtitle` manual saja.
- **Fitur**: model Whisper (GGUF/local) via downloader baru; op `transcribe` → SRT; integrasi op `subtitle` (sumber SRT); panel UI.
- **Kondisi awal**: `core\video_tools.py` registry 9 op; RM heavy profile; `core\download_models.py` (pola SHA256 + log).
- **File terlibat**: `core\download_models.py`, `core\video_tools.py`, `core\studio_ui.py` (aksi `transcribe`), `ui\src\ext\video.js` + `screens\video.html`, `core\selftest.py` (daftar model), `scripts\verify_video_ops.py`.
- **Ketergantungan**: Tahap 0; job berat wajib lewat RM (VRAM 8 GB → Qwen4 dipause otomatis).
- **Langkah implementasi**: (1) pilih varian Whisper terkecil yang muat 8 GB + uji dulu; (2) downloader + entri selftest; (3) op transcribe; (4) UI + i18n; (5) verify.
- **Risiko**: akurasi ID; ukuran/VRAM → benchmark dulu sebelum janji UI; lisensi model.
- **Pengujian**: verify_video_ops perluasan; benchmark waktu+VRAM dicatat ke HASIL-UJI.
- **Acceptance Criteria**: SRT dari video uji dengan timestamp wajar; benchmark tercatat.
- **Definisi selesai**: AC + docs.
- **Fitur yang tidak boleh berubah**: 9 op lama; sinyal SRT manual tetap.

### Tahap 7 — Supertonic 3: narasi TTS
- **Status (2026-12-29): SELESAI.** supertonic 1.3.1 (ONNX, CPU) + repo `Supertone/supertonic-3` (openrail, 31 bahasa incl. `id`, suara M1–M5/F1–F5). AC terpenuhi: narasi ter-mix ke video uji (`bench-4`: narrate 3,3 s → mix 0,3 s → transcribe sinkron); op audio lama (mix, volume) tak berubah.
- **Tujuan**: narasi suara untuk video edukasi/motion.
- **Masalah**: #7 — belum ada audio buatan sama sekali (audio op hanya memproses footage).
- **Fitur**: TTS lokal → WAV/MP3; op `narrate`; gabung narasi + subtitle (Tahap 6) via op `audio`/`subtitle` yang ada.
- **Kondisi awal**: registry video; RM; downloader.
- **File terlibat**: `core\download_models.py`, modul TTS baru di `core\`, `core\video_tools.py` (op), `ui\src\ext\{video,motion}.js`, verify.
- **Ketergantungan**: Tahap 6 (pasangan subtitle) — boleh paralel dengan 6 bila model sudah teruji.
- **Langkah implementasi**: (1) uji model + lisensi; (2) downloader; (3) op `narrate` (teks→audio, path proyek); (4) mix dengan op audio ada; (5) UI + verify.
- **Risiko**: kualitas/lisensi suara Indonesia; VRAM saat Qwen4 loaded → RM heavy.
- **Pengujian**: verify op baru; benchmark; uji dengar manual terdokumentasi.
- **Acceptance Criteria**: narasi ter-mix ke video uji; subtitle sinkron.
- **Definisi selesai**: AC + docs.
- **Fitur yang tidak boleh berubah**: op audio lama (mix, volume).

### Tahap 8 — Z-Image-Turbo: text-to-image cepat
- **Tujuan**: gambar cepat dari teks untuk draft visual/materi motion.
- **Masalah**: #4 — image studio hanya edit (butuh foto sumber); t2i belum ada.
- **Fitur**: model Z-Image-Turbo + workflow ComfyUI baru; opsi "generate dari teks" di Image studio; benchmark resmi.
- **Kondisi awal**: ComfyUI 0.50.0 + node GGUF; `image\run_workflow.py` (pola satu workflow); bench `image\bench_run.py`.
- **File terlibat**: `core\download_models.py`, `image\workflows\<z-image>.json`, `image\run_workflow.py` (mode t2i), `core\studio_ui.py` (aksi), `ui\src\ext\image.js`, verify.
- **Ketergantungan**: Tahap 4 (job provenance); **cek dukungan ComfyUI/node untuk Z-Image sebelum janji** (jangan asumsi protokol).
- **Langkah implementasi**: (1) verifikasi dukungan engine + ukuran model muat 8 GB; (2) downloader; (3) workflow + runner; (4) benchmark via RM; (5) UI + selector model kecil; (6) verify.
- **Risiko**: dukungan node belum pasti → gerbang keputusan sebelum implementasi; VRAM bareng Qwen4 → RM.
- **Pengujian**: `bench_run.py` resmi (waktu/RAM/VRAM/kualitas) + verify.
- **Acceptance Criteria**: t2i menghasilkan gambar terukur di bawah ambang yang didokumentasikan; bench masuk HASIL-UJI.
- **Definisi selesai**: AC + docs.
- **Fitur yang tidak boleh berubah**: jalur edit Qwen-Image-Edit yang ada.

### Tahap 9 — Wan 2.2: generasi video
- **Tujuan**: clip video generatif (t2v/i2v) pendek untuk materi motion/edukasi.
- **Masalah**: #5 — video hanya editing footage; tidak ada generasi.
- **Fitur**: model Wan 2.2 (varian terkuantisasi muat 8 GB) + workflow ComfyUI; clip masuk Video studio & pustaka aset; benchmark.
- **Kondisi awal**: pola Tahap 8; `core\video_tools.py` (ingest clip hasil).
- **File terlibat**: `core\download_models.py`, `image\workflows\wan*.json` (atau folder `video\`), `core\studio_ui.py`, `ui\src\ext\video.js`, verify.
- **Ketergantungan**: Tahap 8 (pola t2i→bench→UI), Tahap 5 (clip → aset).
- **Langkah implementasi**: (1) verifikasi dukungan ComfyUI untuk Wan + varian terkecil; (2) downloader; (3) workflow + runner; (4) bench 480p/720p via RM; (5) UI + ingest ke timeline; (6) verify.
- **Risiko**: model terberat di 8 GB → offload, durasi pendek dulu; waktu render panjang → timeout job 3600 s perlu tinjauan.
- **Pengujian**: bench resmi; verify ingest; audit.
- **Acceptance Criteria**: clip generatif masuk timeline & terukur; batas kapasitas didokumentasikan jujur.
- **Definisi selesai**: AC + docs.
- **Fitur yang tidak boleh berubah**: 9 op editing; timeline interaktif.

### Tahap 10 — Pipa video edukasi end-to-end
- **Tujuan**: satu prompt → video edukasi jadi (naskah→adegan→narasi→visual→subtitle→render).
- **Masalah**: #23 — compose masih manual ("salin instruksi ke Claude/opencode").
- **Fitur**: intent orkestrator `video_edukasi`: rencana multi-langkah bertahap, approval per tahap (pola approval existing), artefak per langkah di folder proyek, resumable saat gagal.
- **Kondisi awal**: semua tahap sebelumnya; template motion 4 registry; proyek video; preset ekspor.
- **File terlibat**: `core\orchestrator.py` (intent + plan multi-langkah), `core\studio_ui.py` (eksekusi bertahap), `ui\src\ext\{home,motion}.js` (progres langkah), verify baru `verify_edukasi.py`.
- **Ketergantungan**: Tahap 3–9 (penuh).
- **Langkah implementasi**: (1) desain skema rencana multi-langkah (additif ke `validate_plan`); (2) runner tahap-per-tahap dengan approval; (3) UI progres; (4) uji end-to-end video 30–60 dtk; (5) docs.
- **Risiko**: rantai panjang gagal di tengah → setiap tahap idempotent + resumable; biaya waktu → estimate di UI.
- **Pengujian**: `verify_edukasi.py` (mock engine) + satu run end-to-end nyata terdokumentasi.
- **Acceptance Criteria**: prompt edukasi → video jadi dengan narasi+subtitle, semua langkah tercatat & bisa diulang.
- **Definisi selesai**: AC + run nyata di HASIL-UJI.
- **Fitur yang tidak boleh berubah**: intent lama; approval single-step; template motion.

### Tahap 11 — Konsolidasi & penutupan gap lama
- **Tujuan**: menutup P2b/P3/P4 RENCANA + dokumen final + regression penuh.
- **Masalah**: #2 multi-reference belum; 2048 belum terukur; reel EDL sekali-klik belum; docs usang.
- **Fitur**: (a) multi-reference edit (`run_workflow.py --image2` → node encode kedua, jaga jalur 1024); (b) benchmark 2048x2048 resmi; (c) perangkai EDL `select_highlights` → clip loop → concatenate (P4); (d) pembaruan RENCANA/HASIL-UJI/ARSITEKTUR/README; (e) regression seluruh suite.
- **Kondisi awal**: blueprint workflow sudah multi-reference; primitif EDL ada (RENCANA P4).
- **File terlibat**: `image\run_workflow.py`, `image\workflows\*.json`, `core\select_highlights.py`/`core\studio_ui.py` (perangkai), `documentation\*`, semua `scripts\verify_*.py`.
- **Ketergantungan**: Tahap 0–10.
- **Langkah implementasi**: (a)→(e) berurutan; tiap item = satu commit koheren.
- **Risiko**: rendah; semua primitif sudah teruji.
- **Pengujian**: verify_image_adjust perluasan; bench 2048 via RM; verify_video_ops perluasan; 5 suite + audit penuh.
- **Acceptance Criteria**: seluruh item RENCANA tertutup; docs cocok dengan kode; semua suite hijau.
- **Definisi selesai**: laporan audit ulang menunjukkan 0 gap terbuka di tabel §3.
- **Fitur yang tidak boleh berubah**: kontrak API publik; RM; approval.

---

## 5. Catatan operasional

- `core\mode.json` saat audit = **`free`** → setiap prompt orkestrator jatuh ke fallback deterministik sampai Tahap 2 selesai. Untuk pakai Qwen4 nyata: `scripts\mode.cmd local-ai`.
- Working tree saat audit tidak sinkron (lihat §2 temuan 7) — selesaikan via Tahap 0 sebelum tahap apa pun.
- ComfyUI (8188) sengaja mati saat idle; semua job gambar via `scripts\comfyui.cmd`/RM.

**Ringkasan skor vision**: 7 model → 3 ada (1 sebagian: vision Qwen2.5-VL) · 3 mode → 2 nyata, 1 stub · 5 halaman → lengkap & teruji · sistem bersama → RM+approval teruji, job & aset parsial, pipa edukasi belum ada. Fondasi kuat; gap terbesar ada di **adapter provider (multi-AI)** dan **4 model yang belum ada**.