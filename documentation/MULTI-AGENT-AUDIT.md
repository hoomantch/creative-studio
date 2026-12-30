# Audit Fondasi Multi-Agent

Tanggal pemeriksaan: 2026-12-31  
Repository: `hoomantch/creative-studio`  
Branch dasar: `main`  
Commit yang diperiksa: `1b0a91b1e2810d98360814f24d2f0adf52faea01`

## Ruang lingkup dan batas pemeriksaan

Audit dilakukan secara read-only terhadap snapshot GitHub pada commit di atas. File yang diperiksa mencakup `AGENTS.md`, `README.md`, `core/orchestrator.py`, `core/studio_ui.py`, `core/resource_manager.py`, `core/resource_policy.json`, `core/mode.json`, `opencode.json`, kontrak API, roadmap, skrip verifikasi orkestrator, self-test, UI Home, dan workflow CI.

Tidak dilakukan:
- perubahan source aplikasi atau konfigurasi;
- instalasi, unduhan model, benchmark, atau inferensi;
- pause/resume/restart Qwen4 atau Strata;
- tes yang memerlukan ComfyUI, FFmpeg, HyperFrames, atau job media nyata.

Audit GitHub tidak dapat melihat working tree lokal pengguna. Status file lokal yang belum di-commit harus diperiksa di mesin pengguna sebelum pekerjaan implementasi lokal.

## Baseline repository

- Branch default: `main`; commit HEAD yang diperiksa adalah `1b0a91b1e2810d98360814f24d2f0adf52faea01`.
- Branch `main` dilindungi dan mensyaratkan status check `Self-test portabel + cek build UI`.
- Pada snapshot saat audit hanya branch `main` yang terdaftar; belum ada branch fitur Multi-Agent.
- Pull Request #1 telah merged.
- GitHub Actions terbaru pada HEAD tersebut berstatus **success** (run #5, 2026-12-29).
- Workflow CI menjalankan `python core/selftest.py --ci` dan `python scripts/build_ui.py --check`. Ini bukan bukti bahwa seluruh suite verifikasi dan integrasi runtime telah dijalankan pada commit terbaru.
- `core/mode.json` di snapshot GitHub menyatakan mode `free`; kode saat ini tetap memperlakukan mode itu sebagai fallback deterministik.

## Temuan terverifikasi

### 1. Orkestrator masih single-provider

`core/orchestrator.py` memiliki `QwenClient` konkret yang mengakses Strata melalui endpoint yang dibaca dari `core/resource_policy.json`. Kontrak praktisnya sudah mendekati `preflight()` dan `chat()`, tetapi pemilihan provider masih tertanam di `orchestrate()`.

Mode yang ditemukan:
- `local-ai`: Qwen4 melalui Strata, dengan fallback deterministik bila preflight/chat/JSON gagal.
- `free`: belum memanggil provider eksternal; mengembalikan fallback dengan `note="free-ai-unavailable"`.
- `manual`: fallback deterministik tanpa panggilan AI.

Belum ada registry provider atau routing lintas-provider. Karena itu, istilah “Adaptive” pada kode saat ini berarti fallback lokal, bukan pemilihan otomatis antara beberapa AI.

### 2. Planner dan executor sudah dipisahkan sebagian

`orchestrate()` hanya membuat rencana tervalidasi dan record approval; ia tidak membuat job media. Eksekusi terjadi kemudian melalui `POST /api/approval`, yang:
1. memutuskan record pending;
2. memvalidasi ulang parameter tersimpan;
3. mencocokkan handler dengan intent;
4. meneruskan ke handler yang diizinkan.

Intent dibatasi oleh whitelist. Validasi path dan parameter dilakukan sebelum approval. Ini fondasi yang baik untuk mempertahankan satu pintu eksekusi saat worker agents ditambahkan.

### 3. Approval sudah ada, tetapi belum menjadi policy engine umum

`ApprovalStore` menyimpan aksi dan parameter yang disanitasi, menggunakan TTL, keputusan sekali pakai, dan status deny/expire. UI membedakan aksi ringan (konfirmasi Jalankan) dari aksi yang memerlukan approval tambahan.

Saat ini kebijakan approval berada di logika orkestrator dan handler. Belum ada model izin per-agent/per-tool yang terpisah. Multi-Agent tidak boleh memberi worker akses eksekusi langsung atau memperluas hak melalui delegasi.

### 4. Job pipeline belum menjadi task queue persisten

`studio_ui.py` menyimpan job dalam dictionary proses dan history JSON, lalu menjalankan thread + subprocess. Ada timeout, cancel, lock job gambar, dan recovery Resource Manager untuk kondisi tertentu. Namun antrean job yang tahan restart, retry terkontrol, provenance, dependency graph, dan checkpoint workflow belum menjadi fondasi terpadu.

File `workflows/queue/` saat ini digunakan Resource Manager untuk lock/gate runtime, bukan sebagai antrean task Multi-Agent.

### 5. Resource Manager adalah batas operasional penting

Job GPU berat menggunakan `resource_manager.py run --profile heavy`. Jalur ini mengelola lock, gate Qwen4, pause/resume, watchdog RAM, timeout, dan cleanup. Integrasi Multi-Agent wajib memanggil tool media melalui handler/job pipeline yang sudah ada; agent tidak boleh menjalankan ComfyUI atau render berat secara langsung.

Tidak ada pengujian heavy dijalankan dalam audit ini.

### 6. Test harness tersedia dan dapat diperluas

`scripts/verify_orchestrator.py` sudah memakai FakeQwen, temporary files, server HTTP pada port bebas, dan mock handler untuk menghindari job berat. Cakupan mencakup whitelist intent, traversal, validasi parameter, approval, fallback, dan kontrak HTTP.

`core/selftest.py --ci` menjalankan pemeriksaan portabel; pemeriksaan runtime/model/aset lokal dilewati dalam mode CI. Ini cocok sebagai baseline CI, tetapi belum cukup untuk menguji task graph dan koordinasi multi-agent.

### 7. Batas hardware dan privasi menentukan topologi

Target mesin adalah i5-12400F, RAM 32 GB, RTX 4060 8 GB. Qwen4 adalah model lokal utama dan dapat memakai hampir seluruh VRAM. Arsitektur awal sebaiknya menggunakan **satu model LLM aktif dengan beberapa profil agent logis yang dijalankan bergantian**, bukan enam model lokal serentak.

Provider online gratis bersifat opsional. Tidak boleh ada prompt, file, atau konteks proyek yang dikirim keluar sebelum persetujuan eksplisit pengguna.

## Risiko utama sebelum implementasi

| Prioritas | Risiko / gap | Dampak | Arah mitigasi |
|---|---|---|---|
| P0 | Worker dapat memperoleh akses tool terlalu luas | Aksi tak sah / eskalasi hak | Semua tool lewat executor terpusat + izin minimum |
| P0 | Data lokal terkirim ke provider eksternal tanpa consent | Kebocoran data | Consent eksplisit per sesi/tugas dan indikator data keluar |
| P1 | Tidak ada task graph/checkpoint persisten | Workflow hilang saat restart | Task state atomik, checkpoint, pemulihan aman |
| P1 | Tidak ada provenance agent/tool | Sulit audit dan debug | Catat agent, task, provider, tool, hasil, approval |
| P1 | Job queue dan worker concurrency belum terpadu | Konflik resource / job ganda | Scheduler tunggal dan batas konkurensi |
| P2 | Kontrak output agent belum distandardisasi | Hasil sulit digabung | Schema output terversi dan validasi deterministik |
| P2 | UI belum punya tampilan operasi multi-agent | Status dan approval sulit diawasi | Activity feed, task board, approval center |

## Kesimpulan

Repository memiliki fondasi yang layak dipertahankan: intent whitelist, validasi parameter/path, approval store, pemisahan planner-eksekutor, Resource Manager, job history, dan test harness berbasis mock.

Belum ada sistem Multi-Agent yang sebenarnya. Langkah aman berikutnya adalah membangun kontrak provider, agent profile, task graph, policy gate, dan event log secara bertahap. Jangan mulai dengan menjalankan banyak model atau memberi agent akses shell/tool bebas.
