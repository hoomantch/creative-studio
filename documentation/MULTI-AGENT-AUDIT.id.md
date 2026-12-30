# Audit Fondasi Multi-Agent

**Tanggal pemeriksaan:** 2026-12-31  
**Repository:** hoomantch/creative-studio  
**Branch dasar:** main  
**Commit yang diperiksa:** 1b0a91b1e2810d98360814f24d2f0adf52faea01

## Ruang lingkup dan batas pemeriksaan

Audit dilakukan secara read-only terhadap snapshot GitHub pada commit tersebut. File yang diperiksa mencakup AGENTS.md, README.md, core/orchestrator.py, core/studio_ui.py, core/resource_manager.py, core/resource_policy.json, core/mode.json, opencode.json, kontrak API, roadmap, skrip verifikasi orchestrator, self-test, UI Home, dan workflow CI.

Tidak dilakukan:
- perubahan source aplikasi atau konfigurasi;
- instalasi, unduhan model, benchmark, atau inferensi;
- pause/resume/restart Qwen4 atau Strata;
- tes yang memerlukan ComfyUI, FFmpeg, HyperFrames, atau job media nyata.

Audit GitHub tidak dapat melihat working tree lokal pengguna. Status file lokal yang belum di-commit harus diperiksa di mesin pengguna sebelum implementasi lokal.

## Baseline repository

- Branch default: main; HEAD yang diperiksa adalah 1b0a91b1e2810d98360814f24d2f0adf52faea01.
- Branch main dilindungi dan mensyaratkan status check Self-test portabel + cek build UI.
- Pada snapshot audit hanya branch main yang terdaftar; belum ada branch fitur Multi-Agent.
- PR #1 telah merged.
- GitHub Actions terbaru pada HEAD tersebut berstatus success (run #5, 2026-12-29).
- CI menjalankan python core/selftest.py --ci dan python scripts/build_ui.py --check. Ini bukan bukti bahwa seluruh suite verifikasi dan integrasi runtime dijalankan pada commit terbaru.
- core/mode.json pada snapshot GitHub menyatakan mode free; kode memperlakukan mode tersebut sebagai fallback deterministik.

## Temuan terverifikasi

### 1. Orchestrator masih single-provider

core/orchestrator.py memiliki QwenClient konkret yang mengakses Strata melalui endpoint dari core/resource_policy.json. Kontrak praktisnya mendekati preflight() dan chat(), tetapi pemilihan provider masih tertanam di orchestrate().

Mode yang ditemukan:
- local-ai: Qwen4 melalui Strata, dengan fallback deterministik bila preflight/chat/JSON gagal.
- free: belum memanggil provider eksternal; mengembalikan fallback dengan note=free-ai-unavailable.
- manual: fallback deterministik tanpa panggilan AI.

Belum ada registry provider atau routing lintas-provider. Istilah Adaptive pada kode saat itu berarti fallback lokal, bukan pemilihan otomatis beberapa AI.

### 2. Planner dan executor sudah dipisahkan sebagian

orchestrate() hanya membuat rencana tervalidasi dan record approval; ia tidak membuat job media. Eksekusi terjadi kemudian melalui POST /api/approval, yang memutuskan record pending, memvalidasi ulang parameter tersimpan, mencocokkan handler dengan intent, lalu meneruskan ke handler yang diizinkan.

Intent dibatasi whitelist. Validasi path dan parameter dilakukan sebelum approval. Ini fondasi yang baik untuk mempertahankan satu gerbang eksekusi saat worker ditambahkan.

### 3. Approval ada, tetapi belum menjadi policy engine umum

ApprovalStore menyimpan aksi dan parameter yang disanitasi, menggunakan TTL, keputusan sekali pakai, dan status deny/expire. UI membedakan aksi ringan dari aksi yang memerlukan approval tambahan.

Kebijakan approval masih berada di logika orchestrator dan handler. Belum ada model izin per-agent/per-tool terpisah. Worker tidak boleh mendapat akses eksekusi langsung atau memperluas hak melalui delegasi.

### 4. Job pipeline belum menjadi task queue persisten

studio_ui.py menyimpan job dalam dictionary proses dan history JSON, lalu menjalankan thread + subprocess. Ada timeout, cancel, lock job gambar, dan recovery Resource Manager untuk kondisi tertentu. Namun antrean tahan-restart, retry terkontrol, provenance, dependency graph, dan checkpoint workflow belum terpadu.

Folder workflows/queue/ digunakan Resource Manager untuk lock/gate runtime, bukan antrean task Multi-Agent.

### 5. Resource Manager adalah batas operasional penting

Job GPU berat menggunakan resource_manager.py run --profile heavy. Jalur ini mengelola lock, gate Qwen4, pause/resume, watchdog RAM, timeout, dan cleanup. Multi-Agent wajib memanggil tool media melalui handler/job pipeline yang ada; agent tidak boleh menjalankan ComfyUI atau render berat langsung.

Tidak ada tes heavy yang dijalankan dalam audit.

### 6. Test harness tersedia dan dapat diperluas

scripts/verify_orchestrator.py menggunakan FakeQwen, temporary files, server HTTP port bebas, dan mock handler untuk menghindari job berat. Cakupannya meliputi whitelist intent, traversal, validasi parameter, approval, fallback, dan kontrak HTTP.

core/selftest.py --ci menjalankan pemeriksaan portabel; pemeriksaan runtime/model/aset lokal dilewati di CI. Ini baseline CI yang cocok, tetapi belum menguji task graph dan koordinasi Multi-Agent.

### 7. Hardware dan privasi menentukan topologi

Target mesin: i5-12400F, RAM 32 GB, RTX 4060 8 GB. Qwen4 adalah model lokal utama dan dapat menggunakan hampir seluruh VRAM. Arsitektur awal sebaiknya memakai **satu model LLM aktif dengan beberapa profil agent logis yang berjalan bergantian**, bukan enam model lokal bersamaan.

Provider online gratis bersifat opsional. Prompt, file, atau konteks proyek tidak boleh dikirim keluar sebelum persetujuan eksplisit.

## Risiko utama sebelum implementasi

| Prioritas | Risiko / gap | Dampak | Mitigasi |
|---|---|---|---|
| P0 | Worker mendapat akses tool terlalu luas | Aksi tidak sah / eskalasi hak | Executor terpusat + least privilege |
| P0 | Data lokal terkirim tanpa consent | Kebocoran data | Consent eksplisit per sesi/tugas dan indikator data keluar |
| P1 | Tidak ada task graph/checkpoint persisten | Workflow hilang saat restart | State atomik, checkpoint, pemulihan aman |
| P1 | Tidak ada provenance agent/tool | Sulit audit/debug | Catat agent, task, provider, tool, hasil, approval |
| P1 | Queue dan concurrency worker belum terpadu | Konflik resource / job ganda | Scheduler tunggal dan batas concurrency |
| P2 | Kontrak output agent belum standar | Hasil sulit digabung | Schema output terversi dan validasi deterministik |
| P2 | UI belum punya tampilan operasi Multi-Agent | Status/approval sulit diawasi | Activity feed, task board, approval center |

## Kesimpulan

Repository memiliki fondasi yang layak dipertahankan: whitelist intent, validasi parameter/path, ApprovalStore, pemisahan planner-executor, Resource Manager, job history, dan test harness mock.

Belum ada sistem Multi-Agent lengkap pada snapshot audit. Langkah aman adalah membangun kontrak provider, agent profile, task graph, policy gate, dan event log secara bertahap. Jangan mulai dengan banyak model atau akses shell/tool bebas.
