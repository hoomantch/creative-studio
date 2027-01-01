# Rencana Pengujian Multi-Agent

## Prinsip

Utamakan tes deterministik, static checks, unit test, dan mock. Jangan mensyaratkan Qwen4 dihentikan, di-unload, di-pause, atau di-restart untuk menguji fitur Multi-Agent. Jangan menjalankan benchmark atau job GPU berat sebagai bagian dari tes rutin.

## Level pengujian

### L0 — Static / schema

- lint/syntax Python;
- validasi schema agent profile, task, event, policy;
- validasi referensi prompt dan tool ID;
- deteksi duplicate ID, permission tidak dikenal, dan dependency cycle;
- cek bahwa konfigurasi global dan file runtime tidak disentuh.

### L1 — Unit tests

- provider selection dengan FakeProvider;
- agent registry (unknown/disabled/permission mismatch);
- task state machine dan transisi ilegal;
- dependency graph, cycle detection, deterministic scheduling;
- policy allow/deny/approval;
- approval expiry, single-use, binding terhadap revision/hash;
- idempotency dan retry safety;
- path allowlist dan output schema;
- event log dan correlation IDs.

### L2 — Integration tests dengan mock

- Lead membuat task graph;
- worker profiles menerima input terbatas;
- worker mengembalikan output sesuai schema;
- Tool Gateway memvalidasi proposal;
- approval menahan dispatch sampai keputusan;
- mock handler memverifikasi dispatch tanpa menjalankan ComfyUI/FFmpeg/HyperFrames;
- crash/restart disimulasikan pada temporary directory;
- retry dan recovery tidak menggandakan job.

### L3 — API/UI contract

- endpoint task/agent/events/approvals;
- response backward-compatible untuk endpoint lama;
- i18n ID/EN;
- UI state: ready, running, waiting approval, blocked, failed, cancelled, needs revision;
- build UI check dan audit state tanpa menjalankan model.

### L4 — Runtime integration (manual, terjadwal, opt-in)

Hanya setelah L0-L3 hijau dan pengguna menyetujui:
- probe read-only Qwen4/Strata;
- satu workflow ringan dengan mock/dummy input;
- satu job media melalui Resource Manager;
- verifikasi hasil dan recovery;
- pengukuran RAM/VRAM/waktu.

L4 bukan bagian dari CI dan tidak dijalankan otomatis.

## Matrix keselamatan

| Kondisi | Hasil yang diharapkan |
|---|---|
| Agent tidak dikenal | Ditolak sebelum inference/tool dispatch |
| Tool tidak ada di allowlist | Denied + audit event |
| Path traversal / symlink escape | Ditolak |
| Provider eksternal tanpa consent | Tidak ada network request |
| Approval expired / replay | Ditolak |
| Task revision berubah setelah approval | Approval invalid |
| Worker mencoba memperluas izin | Ditolak |
| Task parent gagal | Child task mengikuti policy stop/block |
| Restart ketika job berjalan | Status uncertain/reconciliation; tidak replay otomatis |
| Resource Manager lock aktif | Heavy task menunggu/ditolak sesuai policy |
| Qwen4 tidak sehat/hold | Tidak dipaksa start; fallback/blocked sesuai mode |

## Regression suite yang ada

Pertahankan dan jalankan dalam lingkungan pengembangan yang sesuai:
- `scripts/verify_orchestrator.py` — FakeQwen, approval, validasi, HTTP mock.
- `scripts/verify_task_manager.py` — lifecycle, dependency/cycle, persistence, approval gate, dan recovery tanpa replay.
- `scripts/verify_agent_policy.py` — izin irisan, risk gate, approval binding, expiry, dan replay protection.
- `scripts/verify_tool_gateway.py` — allowlist tool, validasi parameter, approval sebelum dispatch, dan replay protection dengan callback mock.
- `scripts/verify_video_ops.py`
- `scripts/verify_auto_compile.py`
- `scripts/verify_motion_backend.py`
- `scripts/verify_image_adjust.py`
- `core/selftest.py --ci`
- `python scripts/build_ui.py --check`
- `node scripts/audit_ui.mjs` bila server/UI test harness tersedia.

Audit 2026-12-31 tidak menjalankan suite lokal atau tes runtime. Status CI terbaru pada HEAD yang diperiksa adalah success untuk dua langkah workflow CI saja.

## Acceptance untuk fondasi Multi-Agent

1. Semua agent profile tervalidasi dan permission-bound.
2. Satu scheduler mengendalikan konkurensi LLM.
3. Task graph persisten dan recoverable dalam mock tests.
4. Tidak ada tool call langsung dari worker.
5. Approval dan consent mengikat task revision serta action persis.
6. Tidak ada data eksternal tanpa consent.
7. Semua keputusan/tool calls memiliki audit event.
8. Endpoint lama dan workflow lama tetap kompatibel.
9. Semua tes L0-L3 hijau; L4 dicatat terpisah dan hanya bila disetujui.
