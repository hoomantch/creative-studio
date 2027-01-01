# Arsitektur dan Operasi

Tanggal: 2026-12-27

Dokumen ini menggabungkan arsitektur, operasi, Web UI + desain UI, serta versi/lisensi. Hasil uji dan benchmark ada di `HASIL-UJI-DAN-BENCHMARK.md`; ringkasan proyek ada di `README.md`.

## 1. Hardware dan sistem operasi

| Komponen | Nilai |
|---|---|
| CPU | Intel i5-12400F |
| GPU | NVIDIA GeForce RTX 4060, VRAM 8188 MiB |
| RAM | 32 GB (terukur ±32600 MB) |
| Disk | NVMe 1 TB |
| OS | Windows 11 |
| Driver | NVIDIA 621.47 (CUDA UMD 13.5) |

## 2. Komponen dan lokasi

| Komponen | Versi | Lokasi / akses |
|---|---|---|
| Qwen4-35B-A3B abliterated (UD-IQ4_XS) | Strata 0.1.93 | Model di `C:\AI\Models`; proxy OpenAI-compatible `http://127.0.0.1:47900` (dikelola aplikasi Strata); API engine dari `api_url` runtime status (18502 saat engine di-start proxy, 18500/18501 saat desktop); management bridge `C:\AI\Strata\control\python\python.exe -m strata_control.management` (cwd `C:\AI\Strata\control`, profil bersama `app-1`) |
| OpenCode | — | Pengendali; config lokal `opencode.json` dari template bersama `opencode.example.json` (provider `strata`, model `qwen4-35b`) |
| ComfyUI | 0.50.0 (commit `934c2c68a64a`) + ComfyUI-GGUF (commit `6ea2651e7df6`) | `ai\ComfyUI`, dijalankan hanya via `scripts\comfyui.cmd` di `http://127.0.0.1:8188` |
| Model gambar | Qwen-Image-Edit-2511 Q3_K_S + Qwen2.5-VL-7B-Instruct Q4_K_M + mmproj F16 + VAE + LoRA Lightning 8step | `models\` (dipetakan ke ComfyUI lewat `ai\ComfyUI\extra_model_paths.yaml`) |
| FFmpeg | 9.1-essentials_build (gyan.dev) | `core\ffmpeg\ffmpeg-9.1-essentials_build\bin\` |
| HyperFrames | 0.10.69 | `core\hyperframes`, hanya via `scripts\hf.cmd` (gate `scripts\hf_path_check.py`, telemetry off, config home `core\hf-home`) |
| Python proyek | 3.12.16 (uv managed) + uv 0.14.0 | `ai\python\cpython-3.12.16-windows-x86_64-none\python.exe`, `ai\uv\uv.exe`; venv ComfyUI `ai\venv` |
| Resource Manager | — | `core\resource_manager.py`, kebijakan `core\resource_policy.json`, registry path `core\paths.json` |
| Web UI | — | `core\studio_ui.py`, `ui\index.html`, `ui\static\app.css`; server lokal `http://127.0.0.1:8765` |

Riwayat: tumpukan lama llama.cpp + llama-swap (`C:\AI\Qwen4-App`, `C:\AI\llama.cpp`, port 8080) sudah dihapus dari sistem dan digantikan Strata. Tidak ada lagi komponen llama-swap yang aktif. Penambahan sensor suhu CPU pihak ketiga (LibreHardwareMonitor/PawnIO) sudah dibatalkan dan seluruh artefaknya dihapus.

## 3. Struktur folder proyek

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
  workflows\     queue\.gitkeep  (lock/gate runtime Resource Manager)
  logs\          model-downloads.json  resource_manager.log  studio_ui.log  video_tools.log
  models\        diffusion_models\  text_encoders\  vae\  loras\
  output\        hasil job UI/test (test-image\, test-video\, ui\, ...)
  projects\      proyek pengguna/uji
```

Catatan:

- `workflows\queue\` milik Resource Manager (berisi `.gitkeep`; lock/gate runtime dibuat otomatis saat dibutuhkan). `image\workflows\` menyimpan workflow API ComfyUI. Keduanya terpisah dan tidak bentrok.
- `ai\python\cpython-3.12-windows-x86_64-none` adalah junction alias ke `cpython-3.12.16-windows-x86_64-none`. Ini disengaja; `hf.cmd` memakai path asli.
- `core\paths.json` berisi registry path (semua entri terverifikasi ada). Key `strata_models_dir` menunjuk `C:\AI\Models` (store model Qwen4/Strata), sedangkan model difusi proyek ada di `models\` dan dipetakan lewat `extra_model_paths.yaml`.
- `core\mode.json` mencatat mode model aktif (saat ini `local-ai`), dikelola `scripts\mode.cmd`.
- Repo git lokal tanpa remote; berisi satu commit awal yang bersih. `.gitignore` mengecualikan `ai\ComfyUI`, `ai\venv`, `ai\python`, `ai\uv`, `core\ffmpeg`, `core\hyperframes`, `core\hf-home`, `models`, `output`, `projects`, `logs`, `workflows\queue` runtime, serta cache/lock; yang di-version hanya kode, konfigurasi, dokumentasi, dan aset kecil.

## 4. Aturan operasi

1. Gratis dan lokal. Tanpa API berbayar, langganan, kredit, atau upload media ke cloud.
2. Job berat wajib lewat satu pemanggilan sinkron:
   `python core\resource_manager.py run --profile heavy -- <perintah>`
   RM mem-pause Qwen4, menjalankan job, me-resume Qwen4, dan warmup chat. Qwen4 wajib kembali setelah job selesai atau gagal.
3. HyperFrames hanya lewat `scripts\hf.cmd` (telemetry off, gate path: semua path harus di dalam proyek, menolak junction/reparse point dan path luar proyek).
4. ComfyUI hanya lewat `scripts\comfyui.cmd` (`127.0.0.1:8188`).
5. File sumber tidak ditimpa. Hasil dicetak ke `output\`. Benchmark mencatat waktu, RAM, VRAM, CPU, GPU, dan kualitas.
6. Tidak diubah tanpa izin eksplisit: config Strata (`C:\AI\Strata`), config global OpenCode, PATH, ExecutionPolicy, model Qwen4 dan mmproj.
7. Job berat memegang gate `workflows\queue\qwen4.hold` selama Qwen4 di-pause sampai siap kembali: proxy autoload menolak request `/v1/*` non-GET dengan HTTP 503 cepat (`Qwen4 sedang di-pause untuk job berat Creative Studio`) sehingga Qwen4 tidak auto-load dan tidak ada inferensi Qwen4 paralel dengan job berat. Request chat saat job berat akan gagal 503 dan bisa diulang setelah job selesai.

## 5. Resource Manager (`core\resource_manager.py`)

Perintah:

| Perintah | Fungsi |
|---|---|
| `run --profile heavy -- <cmd>` | Siklus penuh: acquire lock `workflows\queue\heavy.lock` -> pause Qwen4 (`runtime.stop`) -> jalankan job -> resume (`runtime.start` + tunggu `/health` loaded) -> warmup -> lepas lock. Bila pause gagal, job dibatalkan sebelum jalan (lock dilepas, Qwen4 dicoba dipulihkan). Bila resume gagal, perintah tetap exit 1 walau job sukses. |
| `run --profile light -- <cmd>` | Jalankan job ringan tanpa pause Qwen4 (timeout 300 s, log stderr, timeout mematikan process tree) |
| `status` / `check` | Laporan status proxy/engine/runtime/VRAM; exit 0 bila proxy UP dan engine loaded |
| `pause` (alias `quiesce`) | Hentikan engine Qwen4 (`runtime.stop`) |
| `resume` | Nyalakan engine + tunggu loaded + warmup |
| `recover` | Cek kesehatan; bila proxy mati laporkan (tidak bisa memulihkan proxy); bila engine mati coba resume |

Timeout job (heavy/light) memanggil `taskkill /F /T /PID` di Windows (fallback `os.killpg` di POSIX) sehingga `cmd.exe`, ComfyUI, atau Node beserta keturunannya ikut mati dan tidak menyisakan proses pemegang VRAM.

Kebijakan (`core\resource_policy.json`):

- `heavy_profile`: `pause_qwen4: true`, `resume_after_job: true`, `timeout_seconds: 3600`, `lock_file: workflows\queue\heavy.lock`, `gate_file: workflows\queue\qwen4.hold`, `watchdog_min_free_gib: 2`, `watchdog_interval_seconds: 30`.
- Watchdog RAM job berat: thread daemon mengambil contoh RAM tersedia tiap `watchdog_interval_seconds` via ctypes `GlobalMemoryStatusEx` (tanpa dependensi baru). Bila RAM tersedia turun di bawah `watchdog_min_free_gib` tercatat WARN (maksimal sekali per penurunan, lagi setelah RAM pulih), dan di akhir job satu baris INFO merangkum RAM minimum serta jumlah peringatan. Job berat juga jalan di prioritas di bawah normal (bendera Windows `CREATE_BELOW_NORMAL_PRIORITY_CLASS` = `0x4000`) agar aplikasi interaktif tidak kelabakan; job ringan tetap prioritas normal.
- `light_profile`: `timeout_seconds: 300`, tanpa pause.
- Lock `heavy.lock` dibuat atomik (`O_CREAT|O_EXCL`) berisi JSON `{"pid", "created", "created_iso"}`. Lock dianggap basi/yatim bila PID pemiliknya sudah tidak hidup (dibersihkan langsung) atau umurnya melewati `timeout_seconds + 300` (= 3900 s untuk heavy). Lock milik PID hidup dalam batas umur selalu ditolak. File lock kosong berumur < 5 s dianggap sedang dibuat proses lain. Release hanya menghapus lock milik PID sendiri.
- Gate `qwen4.hold` ditulis dengan JSON `{"pid", "created"}` (PID hidup, umur < 7200 s) untuk menandai Qwen4 sedang di-pause. Proxy autoload membaca gate ini dan menolak request `/v1/*` non-GET dengan HTTP 503 + pesan "Qwen4 sedang di-pause untuk job berat Creative Studio" selama gate aktif. Gate dibersihkan sebelum warmup (di `do_resume`) dan di `finally` job berat.
- `stop_wait_seconds: 180`, `start_wait_seconds: 600`, `shutdown_timeout_seconds: 30`.
- `strata_profile: app-1` (slot bersama proxy autoload dan Strata desktop). URL health engine diambil dari `api_url` runtime status; `strata_control_api` (18502) hanya fallback. State `stale` (host mati tanpa stop bersih) tidak dianggap selesai: `do_pause` memanggil `runtime.stop` tanpa preconditions untuk mengakhiri sisa engine sebelum job berat berjalan.

Perilaku Strata yang perlu diketahui:

- Profil bersama `app-1` dipakai proxy dan desktop (satu engine pada satu waktu); port API engine mengikuti siapa yang menyalakannya.
- Proxy `strata-autoload` di port 47900 me-restart engine otomatis bila ada request inferensi saat engine mati.
- Proxy dikelola aplikasi Strata sendiri; RM hanya bisa mengontrol engine lewat bridge.
- Bila `runtime.start` mengembalikan "already has a live managed runtime", RM memperlakukannya sebagai WARN dan memverifikasi engine lewat `/health`.

## 6. Mode model

| Mode | Model | Syarat |
|---|---|---|
| Local AI (default) | Qwen4 via proxy Strata 47900 | Tanpa internet untuk inferensi; tidak ada data keluar |
| OpenCode Free | Model gratis yang tersedia saat dipakai | Butuh internet; setiap pengiriman data pengguna ke provider eksternal wajib persetujuan eksplisit |
| Manual | Pilihan lewat `/models` | Hanya berlaku untuk sesi aktif |

Mode dicatat di `core\mode.json` lewat `scripts\mode.cmd local-ai | free | manual`. Config global OpenCode tidak diubah; setelan bersama ada di `opencode.example.json`, konfigurasi provider pribadi ada di `opencode.json` lokal yang tidak di-upload.

## 7. Alur kerja dan perintah

### 7.1 Edit gambar

```
rem 1. Start ComfyUI (bila perlu)
scripts\comfyui.cmd

rem 2a. Draft cepat 8 step + LoRA Lightning (768x768)
python core\resource_manager.py run --profile heavy -- python image\run_workflow.py --image <foto> --prompt "<instruksi edit>" --width 768 --height 768 --seed 42 --steps 8 --cfg 1.0 --lora Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors

rem 2b. Mode cepat sekali jalan (preset: Lightning LoRA 8 step, cfg 1.0)
python core\resource_manager.py run --profile heavy -- python image\run_workflow.py --image <foto> --prompt "<instruksi edit>" --width 1024 --height 1024 --fast

rem 3. Final 40 step tanpa LoRA (1024x1024)
python core\resource_manager.py run --profile heavy -- python image\run_workflow.py --image <foto> --prompt "<instruksi edit>" --width 1024 --height 1024
```

Aturan resolusi di `image\run_workflow.py`: 1024×1024 mempertahankan node `FluxKontextImageScale`; resolusi lain membuang node itu dan foto di-pre-resize dengan Pillow. Workflow API: `image\workflows\qwen-edit-2511-gguf.json` (40 step, cfg 4.0, shift 3.1, CFGNorm 1.0, sampler euler/simple). LoRA disisipkan lewat node `LoraLoaderModelOnly` dengan flag `--lora`. Flag `--fast` preset: Lightning LoRA 8 step, cfg 1.0 (`--steps`/`--cfg`/`--lora` eksplisit tetap dihormati).

`scripts\comfyui.cmd` menjalankan ComfyUI dengan `--windows-standalone-build --disable-auto-launch --fast-disk --high-ram --fast` agar tidak membuka browser saat start dan mengoptimalkan performa: `--fast-disk` disk-backed dynamic loading (NVMe), `--high-ram` untuk RAM 32 GB, `--fast` fitur performa (fp16 accumulation, fp8 matrix mult, cuBLAS ops, autotune, diffusion graphs). `run_workflow.py` gagal cepat exit 1 bila ComfyUI tidak terjangkau saat submit atau 5 kali cek `/history` berturut-turut gagal (±8 detik).

Penyesuaian gambar lokal (tanpa ComfyUI/RM): `core\image_adjust.py` + `POST /api/image-adjust` menjalankan 7 slider (-100..100: brightness, contrast, saturation, warmth, sharpness, shadow, highlight) dan geometri (crop rasio terpusat, rotasi 90/180/270° CW, flip H/V) memakai Pillow. Benchmark `image\bench_run.py` melakukan cold-start ComfyUI sendiri per run dengan sampling metrik 1 Hz lalu mematikan ComfyUI sebelum keluar. Hasil lengkap ada di `HASIL-UJI-DAN-BENCHMARK.md` §3-§4.

### 7.2 Video (FFmpeg)

`core\video_tools.py`:
- Perintah CLI: `analyze`, `extract --fps N`, `clip --start S --duration D` (re-encode libx264 veryfast crf 18 agar frame-accurate), `concat`, `scenes --threshold T`, `run <op> --params-json ...`.
- Registry operasi `VIDEO_OPS`: `concat`, `speed` (`factor`, opsional `ramp` + `factor_end`), `transition` (fade/wipe/slide dll + durasi), `color` (brightness, contrast, saturation, warmth), `volume` (level, mix), `ratio` (16:9/9:16/1:1/dll), `subtitle` (teks atau SRT + posisi/fontsize), `audio` (ganti/mix audio).
- Semua panggilan FFprobe/FFmpeg memakai timeout (`FFPROBE_TIMEOUT=60` s, `FFMPEG_TIMEOUT=3600` s); file sementara `concat_list.txt` dihapus lewat `finally`.
- `core\analyze_video.py`: gabungan ffprobe + deteksi scene, opsi `--verify`.
- `core\select_highlights.py`: pilih segmen highlight, keluaran EDL JSON dengan toleransi total target ±0,5 s; `extend_picked` hanya memperpanjang segmen sampai awal segmen terpilih berikutnya/akhir sumber agar tidak menyusut atau tumpang tindih.
- `core\auto_compile.py`: kompilasi highlight reel dari satu atau beberapa video (`--target` detik, default 30). Penilaian momen multi-sinyal: satu pass FFmpeg menilai skor scene per frame (cut ≥ `--threshold`, aktivitas gerak untuk video one-take) dan satu pass `ebur128=metadata=1,ametadata=print` membaca loudness momentary (EBU R128, rata-rata per 0,1 s, lantai -95 dB) untuk skor audio; skor jendela = `max(cut, 0,85×gerak, 0,9×audio)` dengan daya akustik dinormalisasi per sumber, sehingga momen bising (tepuk tangan/teriakan/speech peak) bisa menang meski tanpa cut/gerak mencolok (alasan kandidat menyebut "audio menonjol" bila audio mendominasi); video tanpa audio/scan gagal fallback mulus ke skor scene+gerak. Jendela kandidat ≤ `--segment` detik; pemilihan greedy lintas sumber dengan batas porsi per video (`--max-share`, default 0,6) dan sebaran tie-break; penggabungan potongan bersebelahan lalu perluasan ke celah kosong agar durasi akhir (setelah overlap transisi) mendekati target ±0,5 s. Render: normalisasi kanvas/FPS/audio (loudnorm), transisi xfade+acrossfade, fade-in/out, keluaran MP4 + laporan JSON (`--edl`). Tersedia di Web UI lewat chip "Kompilasi momen" (`POST /api/video` action `compile`) dengan parameter `target`, `threshold`, `segment` (0,5–300 dtk, default 10), `max_share` (0,05–1, default 0,6), `transition`, `transition_duration`; semuanya divalidasi server dan tersimpan di meta job. Verifikasi: `scripts\verify_auto_compile.py` (unit + CLI + HTTP, 39 cek).

### 7.3 HyperFrames

Hanya lewat `scripts\hf.cmd <args>`, misalnya `scripts\hf.cmd render <proyek> -o output\...`. Job render 1080p dibungkus RM heavy. Telemetry off permanen (`HYPERFRAMES_NO_TELEMETRY=1`, `DO_NOT_TRACK=1`), config home di `core\hf-home`, FFmpeg/FFprobe menunjuk `core\ffmpeg`.

Template starter Motion ada di `motion\templates\<id>\` (`judul`, `kutipan`, `promo`, `sosial`) berisi `index.html` + `template.json`. Keempatnya komposisi GSAP 3.14.2 dengan timeline `paused` yang didaftarkan ke `window.__timelines[comp]` dan placeholder `{{TITLE}}`, `{{SUBTITLE}}`, `{{ACCENT}}`, `{{COMP_ID}}`, `{{DURATION}}`, `{{STYLE}}`, `{{LOGO}}`, `{{MEDIA}}`, `{{AUDIO}}`. UI membuat proyek starter lewat `POST /api/motion-scaffold`: validasi `duration` (3-120 dtk, default template bila kosong), `style` (maks 120 karakter), `subtitle` (maks 300), `brief` (opsional, maks 4000), `accent` (`#RRGGBB`), dan `assets` JSON `[{kind,file}]`; materi brand (logo/gambar-video/musik) dipindah dari staging ke `<proyek>\assets\` lalu disuntikkan ke komposisi sebagai `img.asset-logo`, `img.asset-media`/`video.asset-media`, dan `<audio id="bgm">` dengan atribut waktu (`data-start`, `data-duration`, `data-volume`, `data-fade-in`, `data-fade-out`). `brief.json` mencatat `template`, `title`, `subtitle`, `brief`, `style`, `duration`, `width`, `height`, `accent`, `composition_id`, `assets[]`, dan `created_at`.

`POST /api/motion-preflight` menjalankan `scripts\hf.cmd lint --json` (`mode=lint`) atau `scripts\hf.cmd check --json --no-cache --budget 60s --no-browser-gpu --no-faces --no-craft` (`mode=check`) secara sinkron dan mengembalikan `{ok, mode, errorCount, warningCount, infoCount, findings, sections?, elapsed_ms}` (`toolError` -> 502). `POST /api/render` menjalankan gate lint sinkron lebih dulu: error lint -> 422 berisi `lint` tanpa membuat job; kegagalan tool -> 502; proyek valid -> job render via RM heavy seperti biasa.

### 7.4 Web UI (`core\studio_ui.py` + `ui\`)

HTTP server tanpa dependensi eksternal (stdlib `http.server`) di `http://127.0.0.1:8765`, dijalankan lewat `scripts\studio-ui.cmd` atau `python core\studio_ui.py`. Alpine.js dan seluruh aset disajikan lokal; CSS dihasilkan dari `scripts\gen_ui_css.py`.

Layar:

- **Beranda**: 4 kartu fitur, prompt global + chip parameter, grid proyek terbaru.
- **Edit Gambar**: pilih/unggah foto, prompt, resolusi 768/1024, mode cepat, riwayat hasil, sebelum/sesudah, panel sempurnakan (geometri + 7 slider Pillow), unduh hasil.
- **Video** (editor ala CapCut): sistem proyek sederhana — buat/pilih/ubah nama/hapus proyek di header, media yang diimpor dan hasil job dicatat per proyek (folder `projects/<id>/`, metadata `projects/projects.json`); panel Media dengan satu kontrol impor (klik/tarik-lepas, banyak file), filter sumber (Semua/Proyek/Hasil) + pencarian, pengelompokan per proyek atau Proyek vs Hasil render, riwayat tab Hasil ikut difilter sesuai proyek terpilih, multi-pilih untuk kompilasi/gabung/transisi, pratinjau dengan kontrol putar/jeda, timecode, seek, lompat ±5 detik, layar penuh, serta toggle Sumber/Hasil; timeline dengan playhead yang bisa diklik untuk seek + susun-urutan klip interaktif (tambah/hapus/geser/drag & drop) yang dikompilasi sesuai urutan, preset ekspor per proyek (rasio/target/transisi), dan pratinjau storyboard urutan dengan transisi per-klip; inspector bertab kontekstual (Klip, Momen, Transisi, Warna, Teks, Audio) untuk aksi analisis/clip/extract/scenes + operasi registry (`concat`, `speed`, `transition`, `color`, `volume`, `ratio`, `subtitle`, `audio`, `watermark`) dan kompilasi momen (durasi akhir, ambang deteksi, ukuran segmen, porsi maks per video, transisi); riwayat/Hasil dan ekspor MP4.
- **Motion Graphics**: galeri 4 template + pencarian/filter, alur Buat video 5 langkah (Brief → Arah cerita → Susun → Pratinjau → Render). Brief opsional; template terpilih otomatis; proyek starter baru dibuat di langkah Susun (bukan saat pindah dari Brief), dengan ringkasan konfigurasi, peringatan konfigurasi berubah + tombol "Buat proyek baru", salinan prompt Agent, tautan papan Agent, dan panel katalog blok (`/api/hf-catalog`, 24 item default, pencarian/filter tipe/salin). Durasi, gaya, subtitle, dan materi brand (logo/media/musik) tersimpan di `brief.json` dan tersuntik ke komposisi. Langkah Pratinjau terikat proyek terpilih (job render dicocokkan dengan `meta.project`), menampilkan status kosong bila belum ada render; langkah Render memuat preflight `lint`/`check`, render 1080p via RM heavy, dan panel job (status, elapsed, error/retry/cancel, tautan hasil). Riwayat render dan klik job menyinkronkan proyek terpilih.
- **Agent**: papan task (buat task, transisi aman `ready`/`blocked`/`cancelled`, dependency, detail + riwayat event), pusat persetujuan (approval ledger tanpa `nonce`, setujui/tolak, setujui & jalankan), eksekusi `image.adjust` terawasi (7 slider + geometri + format; minta approval lalu jalankan dengan approval tertunda dan pratinjau hasil), serta inspector profil registry read-only (tool/intent/risiko/provider). UI hanya menampilkan state backend; enforcement tetap di Policy Gate/Tool Gateway.
- **Sistem**: kartu CPU/RAM/GPU/VRAM, kontrol Qwen4 (jeda/lanjut, uji cepat/lengkap), status layanan AI, detail perangkat, bersihkan cache, lihat log, benchmark gambar beserta bar perbandingan. Nilai `null` dari API ditampilkan `—`/baris disembunyikan (bukan 0).

API:

- GET: `/api/test-images`, `/api/videos`, `/api/frames`, `/api/hf-projects`, `/api/hf-catalog`, `/api/motion-templates`, `/api/status`, `/api/stats`, `/api/logs`, `/api/log`, `/api/video-ops`, `/api/cache-info`, `/api/jobs`, `/api/job/<id>`, `/api/benchmarks`, `/api/models`, `/api/agent/tasks`, `/api/agent/task/<id>`, `/api/agent/profiles`, `/api/agent/approvals`; file hasil lewat `/output/<file>` (folder `output/test-image`), `/output-root/<file>` (akar `output/`, termasuk video CLI) dan `/ui-output/<file>` (`output/ui/`). Penyajian file mendukung `Range` (206 Partial Content) dan streaming per 64 KB agar pratinjau/seeking video besar tidak memuat seluruh file ke memori.
- POST: `/api/edit-image`, `/api/image-adjust`, `/api/video`, `/api/upload-video`, `/api/upload-aux`, `/api/upload-motion-asset?kind=logo|media|music`, `/api/render`, `/api/motion-scaffold`, `/api/motion-preflight`, `/api/system` (aksi `pause`, `resume`, `selftest`, `selftest-heavy`, `clearcache`, `benchmark`), `/api/cancel`, `/api/delete`, `/api/agent/tasks`, `/api/agent/task/<id>/status`, `/api/agent/task/<id>/dependencies`, `/api/agent/task/<id>/execute-image-adjust`, `/api/agent/approval`.
- Job berjalan di background thread; UI mem-poll `/api/jobs` tiap ±2 detik. `run_workflow.py` otomatis menyalakan ComfyUI bila belum serving (`ensure_comfyui`).
- `/api/stats` mengembalikan CPU (`cpu`, `cpu_cores`, `cpu_physical`, `cpu_name`, `cpu_temp`), RAM (`mem`, `mem_used_gb`, `mem_total_gb`), GPU (`gpu`, `gpu_mem`, `gpu_mem_total`, `gpu_mem_pct`, `gpu_temp`, `gpu_power`, `gpu_power_limit`, `gpu_fan`, `gpu_name`), disk (`disk_*`), `uptime_sec`, `os_name`. `cpu_temp` hanya terisi bila sensor OS tersedia; di Windows tanpa driver sensor nilainya `null`.

Build dan verifikasi UI:

```
python scripts\build_ui.py            # rakit ui\index.html dari ui\src
python scripts\build_ui.py --check    # gagal bila ui\index.html basi
python scripts\gen_ui_css.py          # hasilkan ui\static\app.css setelah token/kelas berubah
node scripts\audit_ui.mjs             # audit UI 72 state via headless Edge (butuh server hidup)
```

Jangan edit `ui\index.html` atau `ui\static\app.css` langsung. Ubah fragmen `ui\src\*` / `scripts\gen_ui_css.py`, lalu build ulang.

### 7.5 Utilitas

- `core\download_models.py`: unduh model resumable + verifikasi ukuran/SHA256/header GGUF, log `logs\model-downloads.json`.
- `core\check_local_assets.py`: cek keberadaan FFmpeg, HyperFrames, Python, uv.
- `scripts\mode.cmd`: pilih/catat mode model.
- `scripts\selftest.cmd` (`core\selftest.py`): self-test ringan tanpa pause Qwen4 (13 cek: sintaks Python, JSON, registry path, aset, 5 file model + ukuran, unit test lock di folder sementara, logika tool video, gate path HyperFrames, `hf.cmd --help`, telemetry, `--help` 6 tool, status runtime, job ringan RM). Status runtime yang belum siap hanya WARN kecuali `--require-runtime`. Opsi `--heavy` menambah cek ke-14: siklus heavy nyata (pause -> echo -> resume -> warmup) dan memerlukan Qwen4 di-pause sesaat.
- Suite verifikasi backend: `scripts\verify_video_ops.py`, `scripts\verify_motion_backend.py`, `scripts\verify_image_adjust.py`.
- `scripts\audit_ui.mjs`: audit UI otomatis via Edge headless + CDP (lihat §8.6).

## 8. Desain UI, fitur, dan i18n

### 8.1 Prinsip desain

- **Studio Neutral** — palet netral gelap/terang; warna aksen hanya untuk aksi utama, status, dan item aktif.
- **Adaptive Dark/Light** — dark default, light override, auto mengikuti sistem. Tema disimpan di `localStorage` (`cs-settings`).
- **Balanced Density** — padat tetapi terbaca; kontrol dan tipografi cukup besar untuk dipakai nyaman tanpa memenuhi layar.
- **Local-first** — UI hanya bergantung pada layanan lokal (Strata, ComfyUI, FFmpeg, HyperFrames, Resource Manager) dan tidak memuat aset dari CDN.
- **Workspace sebagai protagonis** — kanvas/preview besar di tengah atau atas; kontrol dan inspector berada di dekat area kerja.
- **Status job eksplisit** — setiap operasi media berjalan sebagai job: `queued → running → completed/failed/cancelled`, dengan tombol batal/ulangi dan riwayat.
- **Bahasa manusia** — label dan pesan memakai kata sehari-hari, bukan jargon teknis atau log mentah.

### 8.2 Token dan implementasi

- Sumber token dan utility CSS: `scripts\gen_ui_css.py` yang menghasilkan `ui\static\app.css`. Jangan edit `app.css` langsung.
- Sumber tampilan: fragmen di `ui\src\` dirakit menjadi `ui\index.html` oleh `scripts\build_ui.py`. Jangan edit `ui\index.html` langsung.
- Palet aksen: lime `#D1FE17` (dark) / `#4D6600` (light), dengan token `--on-accent` untuk teks di atas aksen.
- Token status: `--ok`, `--warn`, `--err`; permukaan: `--bg`, `--panel`, `--border`, `--text`, `--muted`.
- Breakpoint: desktop ≥768px (rail ikon + label; panel dua kolom Video pada ≥1280px), mobile ≤767px (rail ikon, bottom nav 6 tab).
- Ikon: SVG inline stroke 1.6, kelas `.ic` ukuran 16×16.
- Alpine.js disajikan lokal dari `ui\static\alpine.min.js`; tidak ada dependensi npm untuk UI.

### 8.3 Shell global

| Elemen | Perilaku |
|---|---|
| Topbar | Logo + "Creative Studio" + judul layar aktif; toggle ID/EN; toggle tema (label menunjukkan tema tujuan: Terang/Gelap/Auto) |
| Sidebar rail | 6 item ikon: Beranda, Gambar, Video, Motion, Agent, Sistem. Item aktif disorot aksen; tombol collapse ke ikon-saja |
| Status bar bawah (desktop) | Server online/offline, status Qwen4, VRAM terpakai, alamat lokal `127.0.0.1` |
| Bottom nav (≤767px) | 6 tab dengan ikon + label; item aktif disorot aksen |
| Notifikasi | Toast ringan untuk sukses/gagal; modal konfirmasi untuk aksi destruktif (hapus, bersihkan cache, uji lengkap) |
| Shortcut keyboard | Tidak ada; dialog bantuan pintasan sudah dihapus |

### 8.4 Layar dan fitur aktual

**Beranda**
- 4 kartu fitur ber-thumbnail: Edit Gambar (kartu unggulan), Video, Motion, Sistem.
- Bar prompt global untuk memulai edit gambar + chip parameter nyata (unggah gambar, resolusi 768/1024, mode cepat) dan tombol **Buat**.
- Grid "Proyek terbaru" dengan thumbnail dan jumlah job; tombol "Lihat semua" bila proyek lebih dari 8.

**Edit Gambar**
- Pilih foto dari test image, unggah, atau drag-drop; prompt edit; parameter resolusi 768×768 / 1024×1024 dan mode cepat (LoRA Lightning 8 step).
- Hasil tampil di kanvas dengan perbandingan sebelum/sesudah dan unduhan; riwayat hasil per proyek.
- Panel "Sempurnakan gambar": crop rasio terpusat, rotasi 90/180/270° CW, flip horizontal/vertikal, serta tujuh slider nyata (kecerahan, kontras, kehangatan, saturasi, ketajaman, bayangan, sorotan) lewat `POST /api/image-adjust` (Pillow, tanpa Resource Manager).
- Job gambar lewat ComfyUI + Resource Manager heavy; status antrean, progress, batal, gagal, dan ulangi ditampilkan di UI.

**Video**
- Pilih/unggah video; player preview dan aksi cepat di bawah player.
- Operasi: analisis, potong (clip), simpan frame, deteksi scene/highlight, serta operasi lanjutan: gabung klip, kecepatan (termasuk ubah kecepatan bertahap), transisi, warna (kecerahan, kontras, saturasi, suhu warna), volume, rasio, subtitle (teks/SRT), dan audio.
- Inspector kanan untuk parameter operasi; timeline/segmen dan riwayat job dengan status, ulangi, dan hapus.
- Panel dua kolom pada layar ≥1280px.

**Motion Graphics**
- Galeri template dari `motion\templates\` (4 template: Kartu Judul, Kartu Kutipan, Promo Produk, Kartu Sosial 9:16) dengan filter kategori dan pencarian.
- Alur **Buat video** 5 langkah: Brief (tanpa membuat proyek) → Arah cerita (pilih template, otomatis) → Susun (buat/scaffold proyek via `POST /api/motion-scaffold`, ringkasan konfigurasi, peringatan konfigurasi berubah + "Buat proyek baru", salinan prompt Agent, tautan papan Agent, katalog blok) → Pratinjau (terikat proyek terpilih, status kosong bila belum ada render) → Render (preflight `lint`/`check` via `/api/motion-preflight`, render, panel job).
- Konfigurasi persisten: durasi 3-120 dtk, gaya (maks 120 karakter), subtitle (maks 300), brief opsional, dan warna aksen tersimpan di `brief.json` serta menggerakkan `data-duration`/timeline GSAP dan `data-style`.
- Materi brand opsional: logo, gambar/footage, musik (unggah ke staging lalu dipindah ke `<proyek>\assets\` saat scaffold dan disuntikkan ke komposisi sebagai `asset-logo`, `asset-media`, `<audio id="bgm">`).
- Render 1080p lewat HyperFrames + Resource Manager heavy; gate lint server menolak render (422) bila komposisi error; riwayat render dengan status, elapsed, error/retry/cancel, tautan hasil, dan sinkronisasi proyek terpilih.

**Agent**
- Ringkasan jumlah task, task aktif, approval tertunda, dan task selesai; tombol muat ulang memanggil `/api/agent/tasks`, `/api/agent/profiles`, dan `/api/agent/approvals`.
- Formulir **Buat task agent** (pilih profil, judul, workflow opsional, referensi input opsional) membuat task `draft`; papan task menampilkan chip status, agent, workflow, input/output, serta aksi transisi aman (`Siapkan`, `Blokir`, `Batalkan`) dan detail + riwayat event per task.
- Panel detail mengizinkan tambah dependency saat `draft`; untuk task `image` berstatus `ready` dengan `input_ref`, panel **Jalankan `image.adjust` (terawasi)** menyediakan 7 slider, rotasi, crop, flip, format, lalu meminta approval (202) dan menampilkan approval tertunda untuk disetujui dan dijalankan ulang dengan `approval_id`, berakhir dengan pratinjau `output_ref`.
- **Pusat persetujuan** mencantumkan approval terbaru (intent, status, target, risiko, kedaluwarsa) dengan tombol setujui/tolak dan setujui & jalankan untuk approval tertunda milik task aktif; **Inspector agent** menampilkan profil registry read-only (tool/intent yang diizinkan, risiko, provider).

**Sistem**
- Empat kartu statistik: CPU, RAM, GPU, VRAM, masing-masing persen + bar; nilai `null` dari API ditampilkan `—` (bukan 0) dan bar kosong.
- Panel **Kontrol Qwen4**: status Resource Manager, tombol Jeda Qwen4 / Lanjutkan, Uji cepat, Uji lengkap; baris layanan AI (koneksi, status engine, layanan lokal, VRAM terpakai) dan **Detail perangkat** (prosesor, GPU, suhu GPU, kipas, daya/batas daya, OS, disk proyek, waktu aktif). Baris detail yang datanya tidak tersedia disembunyikan.
- Tombol **Bersihkan cache…** (konfirmasi, hitung file/MB yang dibebaskan) dan **Lihat log** (menampilkan 200 baris terakhir log server + error job terakhir).
- Panel **Benchmark gambar**: daftar hasil (resolusi · langkah · LoRA → durasi) dengan bar relatif, pengaturan lebar/tinggi/step/CFG/LoRA, dan tombol jalankan benchmark.
- Suhu CPU di Windows tidak tersedia tanpa driver sensor; API mengembalikan `cpu_temp: null` dan UI menampilkan `—`.

### 8.5 i18n dan terminologi

- Bahasa default Indonesia; EN adalah terjemahan setara. Semua string lewat `tr(key)` dengan key ID/EN selalu paralel.
- Label ID dan EN boleh berbeda panjang; audit UI memeriksa overflow pada kedua bahasa.
- Istilah baku UI:

| Hindari / jargon | Pakai (ID) | EN |
|---|---|---|
| `1024²` | `1024×1024 px` | `1024×1024 px` |
| "Cepat, 8 langkah" | "Mode cepat" | "Fast mode" |
| "Antre ke-2" | "Antrean posisi 2" | "Queue position 2" |
| "sisa ~48 dtk" | "sisa ~48 detik" | "~48s left" |
| "Riwayat versi" | "Riwayat hasil" | "Result history" |
| "Highlight" (video) | "Momen terbaik" | "Highlights" |
| "Ekstrak frame" | "Simpan frame jadi gambar" | "Save frames as images" |
| "Speed ramp" | "Ubah kecepatan bertahap" | "Speed ramp" |
| "Eksposur" | "Kecerahan" | "Brightness" |
| "Self-test ringan/berat" | "Uji cepat / Uji lengkap" | "Quick test / Full test" |
| "Memproses" | "Memproses" | "Processing" |

### 8.6 Kriteria audit UI

`scripts\audit_ui.mjs` menjalankan UI nyata di headless Microsoft Edge lewat CDP tanpa dependensi npm:

- **Penuh:** 3 viewport (1920×1080, 960×900, 390×844) × 2 tema (dark/light) × 2 bahasa (id/en) × 6 tab = 72 state.
- **Cepat (`--quick`):** 1920×1080 dark/id + 390×844 dark/id = 12 state.
- Lulus bila: 0 error console, 0 error halaman, 0 request gagal (status ≥400), 0 overflow horizontal, dan 0 kegagalan state harness. Pemeriksaan info (teks terpotong, tombol mati, terminologi) masuk laporan.
- Hasil terbaru dan verifikasi backend ada di `HASIL-UJI-DAN-BENCHMARK.md` §6.

### 8.7 Batasan UI yang diketahui

- Subtitle otomatis berbasis audio (Whisper) belum diimplementasikan; subtitle manual teks/SRT sudah tersedia.
- Timeline video belum multi-track penuh; track video mengikuti hasil klip/scene yang tersedia.
- Wizard Motion membuat proyek starter siap render (timeline GSAP, durasi/gaya/subtitle, materi brand, brief); penyusunan adegan lanjutan tetap manual di HyperFrames.
- Tidak ada fitur pencarian global atau undo/redo gambar; navigasi memakai riwayat hasil.
- Data yang tidak tersedia dari mesin (mis. suhu CPU di Windows tanpa driver sensor) ditampilkan `—` atau disembunyikan, tidak pernah dikarang menjadi 0.

## 9. Versi, lock dependensi, dan lisensi

### 9.1 Pin versi

| Komponen | Versi / commit | Bukti |
|---|---|---|
| ComfyUI | 0.50.0, commit `934c2c68a64a` | `ai\ComfyUI\comfyui_version.py` dan `git rev-parse HEAD` saat pemasangan |
| ComfyUI-GGUF | commit `6ea2651e7df6` | `ai\ComfyUI\custom_nodes\ComfyUI-GGUF` |
| Python venv / proyek | 3.12.16 (uv managed) | `ai\python\cpython-3.12.16-windows-x86_64-none\python.exe --version` |
| uv | 0.14.0 | `ai\uv\uv.exe --version` |
| torch | 2.14.1+cu130 | `ai\requirements.lock.txt`; SHA256 `0a09031e93632d14ef49553acd6211ece3ae9cdc0969a369b8c24e3cc4d15be9` |
| torchvision | 0.29.1+cu130 | `ai\requirements.lock.txt`; SHA256 `14d3195e5e657fef46d08de0d3470da03a983fa383d8aa279e36e47e95d991c6` |
| FFmpeg | 9.1-essentials_build-www.gyan.dev | `core\ffmpeg\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe -version` |
| HyperFrames | 0.10.69 | `core\hyperframes\package.json`, `scripts\hf.cmd --help` |
| Strata | 0.1.93 | `C:\AI\Strata` |
| Web UI | stdlib Python + Alpine.js lokal | `core\studio_ui.py`, `ui\static\alpine.min.js`, `ui\static\app.css` (dihasilkan `scripts\gen_ui_css.py`) |
| Pillow (penyesuaian gambar) | terpasang di `ai\venv` lewat `ai\requirements.lock.txt` | `core\image_adjust.py` |

### 9.2 Lock dependensi Python

- File: `ai\requirements.in` dan `ai\requirements.lock.txt` (91 paket dengan hash).
- `uv pip sync` polos GAGAL dengan `No solution found ... torch==2.14.1+cu130` karena PyPI default tidak punya wheel `+cu130`.
- Perintah sync yang benar (juga tercatat di header `ai\requirements.lock.txt`):

```
uv pip sync ai\requirements.lock.txt --python ai\venv\Scripts\python.exe --index-strategy unsafe-best-match --index-url https://download.pytorch.org/whl/cu130 --extra-index-url https://pypi.org/simple
```

- Lock dibuat ulang hanya dengan persetujuan baru: `uv pip compile --generate-hashes` dari `ai\requirements.in`.

Hasil verifikasi terakhir:

- `uv pip sync` dengan flag indeks: exit 0.
- `uv pip freeze` vs lock: 91 = 91 paket, 0 missing, 0 extra.
- `torch.__version__` = 2.14.1+cu130; `torchvision.__version__` = 0.29.1+cu130; `torch.version.cuda` = 13.0.
- `torch.cuda.is_available()` = True; `torch.cuda.get_device_name(0)` = NVIDIA GeForce RTX 4060; matmul 2048x2048 di GPU OK.
- Tidak ada fallback otomatis ke cu128. Driver 621.47 melaporkan CUDA UMD 13.5 (lebih baru dari build CUDA 13.0 torch, kompatibel).

### 9.3 Model terpasang dan hash

Unduhan lewat `core\download_models.py` (resumable, verifikasi ukuran + SHA256 + header GGUF), tercatat di `logs\model-downloads.json`.

| File | Repo HF | Ukuran (byte) | SHA256 |
|---|---|---|---|
| `models\diffusion_models\qwen-image-edit-2511-Q3_K_S.gguf` | `unsloth/Qwen-Image-Edit-2511-GGUF` | 9 274 468 960 | `09c10b8bc3fb24dbcd0b30a058f2d1bbbb4fda28241160552ad8f71101b182d7` |
| `models\text_encoders\Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf` | `unsloth/Qwen2.5-VL-7B-Instruct-GGUF` | 4 683 072 384 | `d16776dcd9a28d42758c2958ed3a752aabf20a305252cd64ff2be72b4a78c503` |
| `models\text_encoders\Qwen2.5-VL-7B-Instruct-mmproj-F16.gguf` | `unsloth/Qwen2.5-VL-7B-Instruct-GGUF` | 1 354 163 040 | `987dd0733033fb5dd9b124d1ca926ae865572e432384eee7618b2eec3e735e17` |
| `models\vae\qwen_image_vae.safetensors` | `Comfy-Org/Qwen-Image_ComfyUI` | 253 806 246 | `a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f` |
| `models\loras\Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors` | `lightx2v/Qwen-Image-Edit-2511-Lightning` | 849 608 296 | `a9e81a58a78f260f67b337a6f615e8fa4cd3bc79847c77b7d61a581b789b1ba8` |
| `models\whisper\faster-whisper-large-v3-turbo\` (bundle 5 file) | `dropbox-dash/faster-whisper-large-v3-turbo` | 1 621 665 983 | per file; total terverifikasi via ukuran |
| `models\tts\supertonic-3\` (bundle 16 file) | `Supertone/supertonic-3` | 401 276 744 | per file; total terverifikasi via ukuran |

Total model gambar 15,55 GB + LoRA 0,85 GB; bundle audio (Whisper 1,62 GB + Supertonic-3 0,40 GB) terverifikasi per file. Nama file dan ukuran di `models\` terverifikasi ulang lewat `scripts\selftest.cmd` (2026-12-27; bundle diverifikasi 2026-12-31).

Qwen4 (pengendali) berada di `C:\AI\Models` (store Strata, ±32,9 GB) dan tidak disentuh.

### 9.4 Lisensi

Semua komponen dipakai lokal di mesin ini; tidak ada distribusi binary keluar.

| Komponen | Lisensi | Bukti |
|---|---|---|
| ComfyUI 0.50.0 | GPL-3.0 | `ai\ComfyUI\LICENSE` |
| ComfyUI-GGUF 2.0.0 | Apache-2.0 | `custom_nodes\ComfyUI-GGUF\LICENSE` dan `pyproject.toml` |
| Python 3.12.16 | PSF | build resmi python-build-standalone |
| torch / torchvision | BSD-3-Clause | metadata wheel PyTorch index |
| FFmpeg 9.1 Essentials | LGPL/GPL build | binari essentials gyan.dev |
| HyperFrames 0.10.69 | sesuai paket npm | paket lokal `core\hyperframes` |
| Alpine.js | MIT | `ui\static\alpine.min.js` (disajikan lokal) |
| Semua model (Qwen-Image-Edit-2511, Qwen2.5-VL-7B-Instruct, VAE, LoRA Lightning) | Apache-2.0 | diverifikasi via HF API (`cardData.license` / tag `license:apache-2.0`); LoRA via frontmatter README `lightx2v/Qwen-Image-Edit-2511-Lightning` |
| 91 paket Python lain di lock | mayoritas MIT/BSD/Apache-2.0 | hash terkunci di `ai\requirements.lock.txt` |

Kesimpulan:

- Semua komponen gratis untuk dipakai lokal; tidak ada API berbayar, kredit, atau langganan.
- ComfyUI GPL-3.0 tidak menjadi masalah karena tidak ada distribusi binary ke pihak lain; modifikasi internal boleh.
- Tidak ada media pengguna yang diunggah ke cloud saat job gambar/video berjalan (semua inference dan proses lokal).

## 10. Troubleshooting singkat

| Gejala | Penyebab umum | Tindakan |
|---|---|---|
| `run` ditolak karena lock | Job berat lain masih berjalan (PID di lock hidup) atau lock yatim | Tunggu job selesai; lock yatim (PID mati) otomatis dibersihkan saat `run` berikutnya; lock berumur > 3900 s dianggap basi; cek isi `workflows\queue\heavy.lock` |
| `status` exit 1, engine down | Qwen4 di-pause atau engine mati | `python core\resource_manager.py resume` atau `recover` |
| Proxy mati | Aplikasi Strata tidak berjalan | Buka aplikasi Strata (RM tidak mengelola proxy) |
| Path ditolak `hf.cmd` | Path di luar proyek, junction, atau argumen path asing | Pindahkan proyek/path ke dalam `C:\AI\Creative-Studio` tanpa junction |
| ComfyUI tidak merespons 8188 | Belum dijalankan | Jalankan `scripts\comfyui.cmd` |
| Model tidak ditemukan ComfyUI | Mapping salah | Cek `ai\ComfyUI\extra_model_paths.yaml` dan file di `models\` |
| Chat dapat HTTP 503 saat job berat | Qwen4 di-pause oleh job berat (gate `qwen4.hold` aktif) | Tunggu job selesai; gate dibersihkan otomatis setelah warmup. Cek isi `workflows\queue\qwen4.hold` bila curiga gate yatim |
| Sesi chat terganggu saat job berat | Qwen4 sedang di-pause | Jalankan job di background dan jangan polling chat selama pause |
| Web UI tidak menjawab 8765 | Server UI belum berjalan | Jalankan `scripts\studio-ui.cmd` atau `python core\studio_ui.py` |
| `ui\index.html` basi setelah edit `ui\src` | Belum build ulang | `python scripts\build_ui.py` |
| Nilai suhu CPU tampil `—` | Windows tidak menyediakan sensor suhu tanpa driver tambahan | Normal; API mengembalikan `cpu_temp: null` |

## 11. Keamanan dan privasi

- Inferensi gambar, video, dan model lokal tidak mengirim media ke cloud.
- HyperFrames berjalan dengan telemetry dimatikan dan config home di dalam proyek.
- Gate `hf_path_check.py` menolak path di luar proyek dan reparse point/junction.
- Mode OpenCode Free ke provider eksternal memerlukan persetujuan eksplisit pengguna sebelum data dikirim.
- Tidak ada driver atau layanan sensor suhu pihak ketiga yang terpasang (scheduled task/firewall rule dari eksperimen sensor CPU sudah dihapus).
