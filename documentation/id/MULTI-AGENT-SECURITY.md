# Keamanan dan Batas Otonomi Multi-Agent

## Model ancaman

Sumber risiko utama:
- prompt injection pada prompt pengguna, dokumen, media metadata, atau hasil tool;
- hallucination/parameter salah dari Lead atau worker;
- worker mencoba memanggil tool di luar peran;
- path traversal, overwrite, atau delete yang tidak disengaja;
- pengiriman file/konteks ke provider eksternal;
- task replay, retry ganda, atau approval kedaluwarsa;
- job berat berjalan bersamaan dan menghabiskan RAM/VRAM;
- perubahan konfigurasi atau runtime yang tidak diminta.

## Batas otoritas

Model hanya mengusulkan rencana. Policy evaluator dan tool gateway deterministik yang memutuskan apakah aksi diizinkan. Tidak ada worker yang mendapat akses shell umum, akses filesystem tanpa batas, atau kredensial langsung.

Hak worker merupakan irisan:
`user_grants ∩ lead_grants ∩ agent_profile_grants ∩ task_scope`.

Delegasi tidak boleh memperluas hak. Worker hanya boleh membuat subtask dalam ruang lingkup task induk.

## Kelas risiko

| Kelas | Contoh | Perilaku default |
|---|---|---|
| R0 Read-only | status, daftar aset, baca metadata | Boleh otomatis dalam scope |
| R1 Draft | riset, naskah, storyboard sementara | Boleh otomatis; tidak overwrite |
| R2 Workspace write | membuat file baru di output proyek | Konfirmasi sesuai lokasi dan jenis file |
| R3 Heavy compute | ComfyUI, render, transcribe GPU | Approval dan Resource Manager |
| R4 Destructive | overwrite, delete, cleanup | Approval eksplisit untuk target/parameter persis |
| R5 External egress | kirim prompt, dokumen, gambar ke provider online | Consent eksplisit sebelum request |
| R6 Configuration | ubah provider, runtime, PATH, model, permission | Persetujuan eksplisit terpisah |

## Approval yang aman

Approval harus mengikat:
- ID task dan workflow;
- revisi task/plan;
- nama tool/handler;
- parameter lengkap yang telah dinormalisasi;
- target path/resource;
- kelas risiko dan policy version;
- timestamp, expiry, nonce/idempotency key.

Tepat sebelum dispatch, validasi ulang seluruh ikatan tersebut. Approval lama harus ditolak jika parameter, target, atau revisi task berubah. Deny/expiry tidak boleh memicu fallback yang mengeksekusi aksi lain.

## Privasi dan provider eksternal

- Local AI adalah default.
- Tidak ada prompt, dokumen, path privat, atau media yang keluar tanpa consent yang jelas.
- Consent harus menjelaskan provider, kategori data, tujuan, dan cakupan task.
- Consent satu tugas tidak otomatis menjadi izin permanen untuk seluruh proyek.
- Redaksi secrets dan data yang tidak diperlukan sebelum konteks dikirim.
- Simpan metadata egress (provider, waktu, kategori data, consent ID), bukan salinan data sensitif.

## Filesystem dan tool safety

- Gunakan root allowlist yang sudah ada dan perluas hanya melalui review.
- Resolve path dan cek symlink setelah normalisasi; tolak traversal dan path absolut yang tidak diizinkan.
- File sumber tidak ditimpa. Output baru ke folder output/proyek.
- Delete/overwrite dipisahkan sebagai capability khusus.
- Tool gateway memvalidasi schema, ukuran file, ekstensi, batas durasi/resolusi, dan parameter numerik.
- Hasil tool dan konten dokumen diperlakukan sebagai data tidak tepercaya, bukan instruksi sistem.

## Resource safety

- Default satu LLM aktif; tidak ada enam model lokal paralel.
- Semua job GPU berat melalui Resource Manager.
- Jangan mengirim perintah pause/resume/restart Qwen4 dari worker atau planner.
- Scheduler menghormati lock/gate dan batas RAM/VRAM.
- Cancel workflow harus terkoordinasi; jangan mematikan proses model yang sedang dipakai pengguna.
- Retry hanya untuk operasi idempotent atau yang memiliki idempotency key.

## Audit log

Catat event append-only secara logis:
- workflow/task/parent IDs;
- agent profile + versi prompt;
- provider/model dan fallback reason;
- tool proposal dan hasil policy decision;
- approval/consent ID;
- tool invocation, status, durasi, resource ringkas;
- output reference, error, retry, cancellation, recovery.

Jangan log API key, token, base64 media, atau isi penuh file pribadi.

## Kill switch dan pemulihan

Sediakan penghentian penerimaan task baru, cancel workflow yang aman, dan status recovery. Kill switch tidak boleh melakukan restart paksa terhadap Qwen4. Task yang status eksekusinya tidak pasti harus masuk status `needs_reconciliation`, bukan diulang otomatis.

## Referensi prinsip

Rancangan mengikuti pola coordinator + worker dengan human approval untuk tool call berisiko, pembatasan least privilege, persistensi checkpoint, dan audit trail. Lihat IBM Cloud multi-agent orchestration, Microsoft Azure Agentic Behavior Engineering, dan Microsoft AI Agent Design Patterns.
