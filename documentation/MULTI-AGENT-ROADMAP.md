# Roadmap Implementasi Multi-Agent

Roadmap ini dibuat berdasarkan snapshot audit 2026-12-31. Setiap tahap harus menjadi PR terpisah, kecil, dan dapat dibatalkan. Jangan menggabungkan tahap berikutnya sebelum acceptance criteria tahap aktif terpenuhi.

## Tahap 0 — Audit baseline (selesai; PR #2 merged)

**Scope:** dokumentasi saja. Tidak ada perubahan runtime, UI, provider, atau konfigurasi.

Deliverables:
- `MULTI-AGENT-AUDIT.md`
- `MULTI-AGENT-ARCHITECTURE.md`
- `MULTI-AGENT-ROADMAP.md`
- `MULTI-AGENT-SECURITY.md`
- `MULTI-AGENT-TEST-PLAN.md`

Acceptance:
- fakta repo dipisahkan dari target rancangan;
- risiko, batas hardware, dan aturan privasi terdokumentasi;
- branch kerja terpisah dari `main`.

## Tahap 1 — Contract dan Provider Boundary (selesai; PR #3 merged)

Status: kontrak `AIProvider` dan factory `create_ai_provider()` sudah ditambahkan di `core/orchestrator.py`. Adapter saat ini tetap Qwen4 melalui Strata; metadata `provider: strata` ditambahkan secara aditif, sementara field `source` lama dipertahankan untuk kompatibilitas.

Tujuan: menghilangkan coupling langsung ke QwenClient tanpa mengubah perilaku yang terlihat.

Pekerjaan:
1. Definisikan protocol/provider interface minimal `preflight()` dan `chat()`.
2. Jadikan QwenClient implementasi pertama; pertahankan default endpoint dan payload.
3. Tambahkan metadata provider/model dan alasan fallback secara additif.
4. Uji dengan FakeQwen/FakeProvider.

Acceptance:
- seluruh perilaku local-ai/manual/free lama tetap identik;
- tidak ada perubahan konfigurasi Strata/OpenCode;
- tes tidak memerlukan Qwen4 hidup.

## Tahap 2 — Agent Registry dan Profile (fondasi awal dibuat)

Status: registry JSON terversi, validator, enam prompt spesialis, batas `local-only`, `max_concurrency=1`, dan pemeriksaan irisan izin sudah disiapkan. Registry belum dihubungkan ke scheduler atau tool dispatch; seluruh `allowed_tools` masih kosong.

Tujuan: mendefinisikan spesialis sebagai profile terkontrol.

Pekerjaan:
1. Tambah schema agent profile berversi.
2. Registry memuat profile Research, Script, Image, Video, Audio, Quality.
3. Validasi `allowed_tools`, `allowed_intents`, provider policy, timeout, dan output schema.
4. Semua profile memakai provider bersama secara serial pada awalnya.

Acceptance:
- profile tidak dapat menambah hak sendiri;
- profile yang tidak dikenal/disabled ditolak;
- registry dapat diuji tanpa inferensi.

## Tahap 3 — Task Manager, Graph, dan Result Store (fondasi awal dibuat)

Status: `core/task_manager.py` menyediakan penyimpanan JSON atomik, lifecycle state machine, dependency graph dengan deteksi siklus, event log, approval transition, dan recovery `running` -> `needs_reconciliation`. `revision` kini khusus perubahan rencana/dependency, sedangkan `state_version` berubah pada transisi status agar approval tidak invalid hanya karena task memasuki status menunggu persetujuan. Belum terhubung ke API/UI atau scheduler; tidak ada auto-retry atau replay.

Tujuan: task dapat didelegasikan, dilacak, dan dilanjutkan.

Pekerjaan:
1. Task schema + lifecycle state machine.
2. Dependency graph dengan deteksi siklus.
3. Penyimpanan atomik dan migrasi aman dari history lama (tanpa menghapus history).
4. Correlation ID, provenance, idempotency key, retry policy.
5. Recovery saat restart; task yang tidak diketahui status eksekusinya tidak otomatis dijalankan ulang.

Acceptance:
- task graph deterministik;
- state survives restart pada unit test;
- retry hanya pada operasi yang aman;
- tidak ada job ganda setelah recovery.

## Tahap 4 — Policy Gate dan Approval terpadu (fondasi awal dibuat)

Status: `core/agent_policy.py` menyediakan evaluator izin irisan, risk mapping, approval ledger persisten, fingerprint parameter, binding task revision/policy version, TTL, dan konsumsi sekali pakai. Belum dihubungkan ke Tool Gateway; keputusan `policy_allowed` bukan perintah eksekusi.

Tujuan: seluruh aksi worker melewati pemeriksaan izin.

Pekerjaan:
1. Policy evaluator terpisah dari prompt model.
2. Permission dihitung dari user scope ∩ Lead scope ∩ worker profile scope.
3. Approval mengikat action, params, target, task revision, dan policy revision.
4. Consent provider eksternal terpisah dari approval aksi lokal.
5. Semua deny, approve, expiry, dan dispatch dicatat.

Acceptance:
- worker tidak bisa memanggil tool di luar izin;
- approval lama tidak dapat digunakan untuk task yang berubah;
- tidak ada data eksternal terkirim tanpa consent.

## Tahap 5 — Tool Gateway dan Workflow pertama (gateway awal dibuat)

Status: `core/tool_gateway.py` memetakan intent ke tool/handler yang terdaftar, memeriksa allowlist profile, memvalidasi ulang parameter melalui callback host, lalu meminta keputusan Policy Gate sebelum dispatch callback tepercaya. Belum ada integrasi ke endpoint `studio_ui.py` atau workflow UI; eksekusi nyata belum diaktifkan.

Tujuan: satu alur multi-agent end-to-end tanpa memberi worker eksekusi langsung.

Workflow awal: Research -> Script -> Quality Review -> user approval -> draft storyboard.

Pekerjaan:
1. Gateway menghubungkan task ke handler yang ada.
2. Tool call divalidasi ulang terhadap registry dan path allowlist.
3. Jalankan job media melalui handler + Resource Manager.
4. Simpan hasil sebagai referensi aset/proyek.

Acceptance:
- satu workflow dapat di-pause, dilanjutkan, dibatalkan, dan diaudit;
- Qwen4 tidak pernah di-pause oleh planner; hanya Resource Manager untuk job heavy.

## Tahap 6 — UI operasi (Task Board, Activity Feed, Approval Center, Agent Inspector selesai; Office view belum)

Status: tab **Agent** di Web UI (`ui\src\screens\agent.html` + `ui\src\ext\agent.js`) menampilkan papan task, riwayat event per task, pusat persetujuan (tanpa `nonce`), eksekusi `image.adjust` terawasi dengan approval tertunda, dan inspector profil registry read-only lewat endpoint `/api/agent/*`. Office view belum dibuat.

Bangun Task Board, Activity Feed, Approval Center, Agent Inspector, dan Office view dari API state backend. UI tidak boleh menjadi tempat enforcement policy.

Acceptance:
- status UI konsisten dengan backend;
- approval menampilkan aksi dan parameter persis;
- akses keyboard dan i18n ID/EN dipertahankan.

## Tahap 7 — Adapter OpenCode Free (opsional)

Hanya setelah provider boundary, consent, dan protokol OpenCode lokal diverifikasi.

Pekerjaan:
- probe API lokal read-only;
- adapter provider gratis dengan preflight;
- consent eksplisit sebelum prompt/konteks/file keluar;
- indikator provider dan data-egress pada UI;
- fallback deterministik saat provider gagal.

Acceptance:
- tanpa consent: tidak ada request eksternal;
- data yang dikirim dibatasi hanya konteks task;
- mode local-ai/manual tidak berubah.

## Tahap 8 — Adaptive routing

Pilih provider sesuai kebijakan yang terlihat:
1. local Qwen4 sehat -> local;
2. local tidak tersedia -> tawarkan provider eksternal hanya jika consent aktif;
3. jika tidak ada provider yang diizinkan -> deterministic fallback / minta klarifikasi.

Jangan otomatis mengirim data ke cloud hanya karena provider lokal lambat atau tidak tersedia.

## Urutan workflow produk setelah fondasi

1. Research -> Script -> QA (tanpa render).
2. Script -> Storyboard -> Image prompt -> user review.
3. Video edit plan -> FFmpeg job melalui RM jika heavy.
4. Audio narration + subtitle (Whisper/Supertonic yang sudah ada).
5. Educational video pipeline end-to-end setelah tiap tahap stabil.

## Aturan rilis

- Satu PR per tahap atau sub-tahap yang dapat diuji.
- Jangan merge otomatis; tunggu CI hijau dan review pengguna.
- Tidak menghapus/mengganti file atau konfigurasi yang sudah ada tanpa izin.
- Tes unit/mock dahulu; integrasi runtime hanya dengan persetujuan dan jadwal terpisah.
