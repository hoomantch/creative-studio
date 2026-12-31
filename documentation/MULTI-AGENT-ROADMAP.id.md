# Roadmap Implementasi Multi-Agent

Roadmap ini dibuat berdasarkan snapshot audit 2026-12-31. Setiap tahap harus menjadi PR terpisah, kecil, dan dapat dibatalkan. Jangan menggabungkan tahap berikutnya sebelum acceptance criteria tahap aktif terpenuhi.

## Tahap 0 — Audit baseline (selesai; PR #2 merged)

Scope hanya dokumentasi. Tidak ada perubahan runtime, UI, provider, atau konfigurasi.

Deliverables: MULTI-AGENT-AUDIT.md, MULTI-AGENT-ARCHITECTURE.md, MULTI-AGENT-ROADMAP.md, MULTI-AGENT-SECURITY.md, dan MULTI-AGENT-TEST-PLAN.md.

Acceptance: fakta repository dibedakan dari rancangan target; risiko, batas hardware, dan privasi didokumentasikan; branch kerja terpisah dari main.

## Tahap 1 — Contract dan Provider Boundary (selesai; PR #3 merged)

Kontrak AIProvider dan factory create_ai_provider() telah ditambahkan di core/orchestrator.py. Adapter tetap Qwen4 melalui Strata; metadata provider=strata ditambahkan secara aditif, sementara field source lama dipertahankan.

Tujuan: menghilangkan coupling langsung ke QwenClient tanpa mengubah perilaku yang terlihat.

Pekerjaan:
1. Definisikan interface provider minimal preflight() dan chat().
2. Jadikan QwenClient implementasi pertama; pertahankan endpoint dan payload default.
3. Tambahkan metadata provider/model dan alasan fallback secara aditif.
4. Uji menggunakan FakeQwen/FakeProvider.

Acceptance: perilaku local-ai/manual/free tetap identik; konfigurasi Strata/OpenCode tidak berubah; tes tidak membutuhkan Qwen4 aktif.

## Tahap 2 — Agent Registry dan Profile (fondasi awal dibuat)

Registry JSON berversi, validator, enam prompt spesialis, batas local-only, max_concurrency=1, dan pemeriksaan irisan izin telah disiapkan. Registry belum terhubung ke scheduler atau dispatch tool; allowed_tools masih kosong.

Pekerjaan:
1. Tambahkan schema agent profile berversi.
2. Muat profil Research, Script, Image, Video, Audio, dan Quality.
3. Validasi allowed_tools, allowed_intents, provider policy, timeout, dan output schema.
4. Semua profil memakai provider bersama secara serial pada tahap awal.

Acceptance: profil tidak dapat menambah hak sendiri; profil tidak dikenal/disabled ditolak; registry dapat diuji tanpa inferensi.

## Tahap 3 — Task Manager, Graph, dan Result Store (fondasi awal dibuat)

core/task_manager.py menyediakan penyimpanan JSON atomik, lifecycle state machine, dependency graph dengan deteksi siklus, event log, transisi approval, dan recovery running → needs_reconciliation. revision khusus perubahan rencana/dependency, sedangkan state_version berubah saat transisi status agar approval tidak invalid hanya karena task memasuki status menunggu persetujuan. Belum terhubung ke API/UI atau scheduler; belum ada auto-retry atau replay.

Pekerjaan: schema task dan lifecycle; dependency graph/cycle detection; penyimpanan atomik dan migrasi history tanpa menghapus data; correlation ID, provenance, idempotency key, retry policy; recovery restart tanpa menjalankan ulang task yang status eksekusinya tidak pasti.

Acceptance: graph deterministik; state bertahan melewati restart pada unit test; retry hanya untuk operasi aman; tidak ada job ganda setelah recovery.

## Tahap 4 — Policy Gate dan Approval terpadu (fondasi awal dibuat)

core/agent_policy.py menyediakan evaluator izin irisan, risk mapping, approval ledger persisten, fingerprint parameter, binding task revision/policy version, TTL, dan konsumsi sekali pakai. Belum terhubung ke Tool Gateway; policy_allowed bukan perintah eksekusi.

Pekerjaan: evaluator terpisah dari prompt model; permission = user scope ∩ Lead scope ∩ worker profile scope; approval mengikat action/params/target/task revision/policy revision; consent provider eksternal terpisah; catat deny/approve/expiry/dispatch.

Acceptance: worker tidak dapat memanggil tool di luar izin; approval lama invalid jika task berubah; tidak ada data eksternal tanpa consent.

## Tahap 5 — Tool Gateway dan Workflow pertama (gateway awal dibuat)

core/tool_gateway.py memetakan intent ke tool/handler terdaftar, memeriksa allowlist profil, memvalidasi parameter ulang melalui callback host, lalu meminta keputusan Policy Gate sebelum dispatch callback tepercaya. Belum terintegrasi ke endpoint studio_ui.py atau workflow UI; eksekusi nyata belum aktif.

Workflow awal: Research → Script → Quality Review → persetujuan pengguna → draft storyboard.

Pekerjaan: hubungkan gateway ke handler yang ada; validasi ulang tool call dan path allowlist; jalankan job media melalui handler + Resource Manager; simpan hasil sebagai referensi aset/proyek.

Acceptance: workflow dapat dijeda, dilanjutkan, dibatalkan, dan diaudit; planner tidak pernah mem-pause Qwen4, hanya Resource Manager yang mengatur job heavy.

## Tahap 6 — UI Operasional (Task Board, Activity Feed, Approval Center, Agent Inspector selesai; Office view belum)

Status: tab **Agent** di Web UI (`ui\src\screens\agent.html` + `ui\src\ext\agent.js`) menampilkan papan task, riwayat event per task, pusat persetujuan (tanpa `nonce`), eksekusi `image.adjust` terawasi dengan approval tertunda, dan inspector profil registry read-only lewat endpoint `/api/agent/*`. Office view belum dibuat.

Bangun Task Board, Activity Feed, Approval Center, Agent Inspector, dan Office view dari API state backend. UI bukan tempat enforcement policy.

Acceptance: status UI konsisten dengan backend; approval menampilkan aksi dan parameter persis; akses keyboard dan i18n ID/EN dipertahankan.

## Tahap 7 — Adapter OpenCode Free (opsional)

Hanya setelah provider boundary, consent, dan protokol OpenCode lokal diverifikasi.

Pekerjaan: probe API lokal read-only; adapter provider gratis dengan preflight; consent eksplisit sebelum prompt/konteks/file keluar; indikator provider dan data-egress pada UI; fallback deterministik saat provider gagal.

Acceptance: tanpa consent tidak ada request eksternal; data dibatasi pada konteks task; mode local-ai/manual tidak berubah.

## Tahap 8 — Adaptive Routing

Prioritas: Qwen4 lokal sehat → lokal; lokal tidak tersedia → tawarkan provider eksternal hanya jika consent aktif; tidak ada provider diizinkan → deterministic fallback atau minta klarifikasi.

Jangan otomatis mengirim data ke cloud hanya karena provider lokal lambat atau tidak tersedia.

## Urutan workflow produk setelah fondasi

1. Research → Script → QA (tanpa render).
2. Script → Storyboard → Image prompt → review pengguna.
3. Rencana edit video → FFmpeg job melalui RM bila heavy.
4. Narasi audio + subtitle (Whisper/Supertonic yang sudah tersedia).
5. Pipeline video edukasi end-to-end setelah setiap tahap stabil.

## Aturan rilis

- Satu PR untuk setiap tahap/sub-tahap yang dapat diuji.
- Jangan merge otomatis; tunggu CI hijau dan review pengguna.
- Jangan menghapus/mengganti file atau konfigurasi yang ada tanpa izin.
- Utamakan unit/mock test; integrasi runtime memerlukan persetujuan dan jadwal terpisah.
