# Keamanan dan Batas Otonomi Multi-Agent

## Model ancaman

Sumber risiko utama:
- prompt injection pada prompt pengguna, dokumen, metadata media, atau hasil tool;
- hallucination atau parameter salah dari Lead/worker;
- worker mencoba memanggil tool di luar perannya;
- path traversal, overwrite, atau delete yang tidak disengaja;
- pengiriman file/konteks ke provider eksternal;
- replay task, retry ganda, atau approval kedaluwarsa;
- job berat berjalan bersamaan dan menghabiskan RAM/VRAM;
- perubahan konfigurasi/runtime yang tidak diminta.

## Batas otoritas

Model hanya mengusulkan rencana. Policy evaluator dan Tool Gateway deterministik memutuskan apakah aksi diizinkan. Worker tidak mendapat akses shell umum, filesystem tanpa batas, atau kredensial langsung.

Hak worker merupakan irisan:

user_grants ∩ lead_grants ∩ agent_profile_grants ∩ task_scope

Delegasi tidak boleh memperluas hak. Worker hanya boleh membuat subtask dalam ruang lingkup task induk.

## Kelas risiko

| Kelas | Contoh | Perilaku default |
|---|---|---|
| R0 Read-only | Status, daftar aset, baca metadata | Otomatis dalam scope |
| R1 Draft | Riset, naskah, storyboard sementara | Otomatis; tidak overwrite |
| R2 Workspace write | Membuat file baru di output proyek | Konfirmasi sesuai lokasi/jenis file |
| R3 Heavy compute | ComfyUI, render, transcribe GPU | Approval + Resource Manager |
| R4 Destructive | Overwrite, delete, cleanup | Approval eksplisit untuk target/parameter persis |
| R5 External egress | Mengirim prompt, dokumen, gambar ke provider online | Consent eksplisit sebelum request |
| R6 Configuration | Mengubah provider, runtime, PATH, model, permission | Persetujuan eksplisit terpisah |

## Approval yang aman

Approval harus mengikat:
- ID task dan workflow;
- revisi task/plan;
- nama tool/handler;
- parameter lengkap yang telah dinormalisasi;
- target path/resource;
- kelas risiko dan policy version;
- timestamp, expiry, nonce/idempotency key.

Tepat sebelum dispatch, seluruh ikatan divalidasi ulang. Approval lama ditolak jika parameter, target, atau revisi task berubah. Deny/expiry tidak boleh memicu fallback yang menjalankan aksi lain.

## Privasi dan provider eksternal

- Local AI adalah default.
- Prompt, dokumen, path privat, atau media tidak boleh keluar tanpa consent yang jelas.
- Consent menjelaskan provider, kategori data, tujuan, dan cakupan task.
- Consent satu tugas bukan izin permanen untuk seluruh proyek.
- Redaksi secret dan data yang tidak diperlukan sebelum mengirim konteks.
- Simpan metadata egress (provider, waktu, kategori data, consent ID), bukan salinan data sensitif.

## Keamanan filesystem dan tool

- Gunakan root allowlist yang ada; perluasan harus melalui review.
- Resolve path dan periksa symlink setelah normalisasi; tolak traversal dan path absolut yang tidak diizinkan.
- File sumber tidak ditimpa. Output baru masuk folder output/proyek.
- Delete/overwrite adalah capability khusus.
- Tool Gateway memvalidasi schema, ukuran file, ekstensi, batas durasi/resolusi, dan parameter numerik.
- Hasil tool dan isi dokumen diperlakukan sebagai data tidak tepercaya, bukan instruksi sistem.

## Keamanan resource

- Default satu LLM aktif; jangan menjalankan enam model lokal paralel.
- Semua job GPU berat melalui Resource Manager.
- Worker/planner tidak boleh memerintahkan pause/resume/restart Qwen4.
- Scheduler menghormati lock/gate dan batas RAM/VRAM.
- Cancel workflow harus terkoordinasi; jangan mematikan proses model yang sedang digunakan pengguna.
- Retry hanya untuk operasi idempotent atau yang memiliki idempotency key.

## Audit log

Catat event append-only secara logis:
- workflow/task/parent IDs;
- agent profile + versi prompt;
- provider/model dan fallback reason;
- usulan tool dan hasil policy decision;
- approval/consent ID;
- pemanggilan tool, status, durasi, ringkasan resource;
- referensi output, error, retry, cancellation, recovery.

Jangan mencatat API key, token, base64 media, atau isi penuh file privat.

## Kill switch dan pemulihan

Sediakan penghentian penerimaan task baru, cancel workflow yang aman, dan status recovery. Kill switch tidak boleh memaksa restart Qwen4. Task dengan status eksekusi tidak pasti harus masuk needs_reconciliation, bukan dijalankan ulang otomatis.

## Referensi prinsip

Rancangan mengikuti pola coordinator + worker dengan human approval untuk tool call berisiko, least privilege, persistensi checkpoint, dan audit trail. Referensi yang dicantumkan pada dokumen sumber: IBM Cloud multi-agent orchestration, Microsoft Azure Agentic Behavior Engineering, dan Microsoft AI Agent Design Patterns.
