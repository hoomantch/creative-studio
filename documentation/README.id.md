# Dokumentasi Creative Studio

[English](README.md) | [Bahasa Indonesia](README.id.md)

Folder ini berisi dokumentasi teknis proyek. Dokumen harus membedakan implementasi yang sudah diverifikasi dari rancangan arsitektur dan item roadmap. Proposal desain atau mockup bukan bukti bahwa suatu fitur sudah tersedia.

## Peta dokumentasi

| Dokumen | Bahasa saat ini | Cakupan |
|---|---|---|
| [Arsitektur dan Operasi](ARSITEKTUR-DAN-OPERASI.md) / [English](ARSITEKTUR-DAN-OPERASI.en.md) | Indonesia + Inggris | Arsitektur runtime, setup lokal, aturan operasi, Resource Manager, workflow, UI, troubleshooting |
| [Hasil Uji dan Benchmark](HASIL-UJI-DAN-BENCHMARK.md) / [English](HASIL-UJI-DAN-BENCHMARK.en.md) | Indonesia + Inggris | Hasil tes tercatat, bukti benchmark, batasan, riwayat verifikasi |
| [API dan Kontrak Data](API-DAN-KONTRAK-DATA.md) / [English](API-DAN-KONTRAK-DATA.en.md) | Indonesia + Inggris | Endpoint HTTP, skema job, data persisten, kontrak orchestrator |
| [Rencana Pengembangan](RENCANA-PENGEMBANGAN.md) / [English](RENCANA-PENGEMBANGAN.en.md) | Indonesia + Inggris | Tahap pengembangan produk, kesenjangan fitur, gerbang kualitas |
| [Master Audit dan Roadmap](Master-Audit-dan-Roadmap.md) / [English](Master-Audit-dan-Roadmap.en.md) | Indonesia + Inggris | Audit repository, gap terverifikasi, roadmap bertahap |
| [Inventaris Model AI](MODEL-INVENTORY.md) / [English](MODEL-INVENTORY.en.md) | Indonesia + Inggris | Peran model, format, status integrasi, komponen pendukung, dan model rencana |
| [Referensi Visual](REFERENSI-VISUAL.md) / [English](REFERENSI-VISUAL.en.md) | Indonesia + Inggris | Perbandingan mockup referensi dengan UI yang diterapkan |
| [Arsitektur Multi-Agent](MULTI-AGENT-ARCHITECTURE.id.md) / [English](MULTI-AGENT-ARCHITECTURE.md) | Indonesia + Inggris | Arsitektur target; bukan klaim bahwa implementasi lengkap sudah tersedia |
| [Audit Multi-Agent](MULTI-AGENT-AUDIT.id.md) / [English](MULTI-AGENT-AUDIT.md) | Indonesia + Inggris | Audit baseline fondasi multi-agent |
| [Roadmap Multi-Agent](MULTI-AGENT-ROADMAP.id.md) / [English](MULTI-AGENT-ROADMAP.md) | Indonesia + Inggris | Tahap implementasi inkremental dan acceptance criteria |
| [Keamanan Multi-Agent](MULTI-AGENT-SECURITY.id.md) / [English](MULTI-AGENT-SECURITY.md) | Indonesia + Inggris | Least privilege, approval, consent, keamanan tool dan sumber daya |
| [Rencana Tes Multi-Agent](MULTI-AGENT-TEST-PLAN.id.md) / [English](MULTI-AGENT-TEST-PLAN.md) | Indonesia + Inggris | Level tes statis, unit, mock integration, API/UI, dan runtime opt-in |
| [Reference Pack](references/PACK-README.md) | Inggris | Isi dan penggunaan paket referensi desain |
| [Panduan Referensi Visual](references/VISUAL_REFERENCE_GUIDE.md) | Inggris | Prinsip visual dan cara membaca mockup |

## Konvensi terjemahan

- `README.md` di root dan indeks ini dipelihara dalam bahasa Inggris.
- Versi Indonesia menggunakan akhiran `.id.md`, misalnya `README.id.md`.
- Untuk dokumen teknis, pertahankan nama file yang sudah ada lalu tambahkan pasangan Inggris dengan akhiran `.en.md`. Cara ini mencegah tautan lama rusak selama proses penerjemahan.
- Kedua versi bahasa harus setara secara makna. Jangan menerjemahkan identifier kode, perintah CLI, path endpoint, key JSON, nama file, atau pesan error literal.
- Pertahankan peringatan, batasan, tanggal, dan status implementasi. Jika suatu fakta belum pasti atau sudah usang, tandai untuk diverifikasi; jangan mengubahnya diam-diam.
- Perbarui kedua indeks setiap kali terjemahan ditambahkan.
- Dokumen Inggris dan Indonesia sama-sama menjadi rujukan resmi. Bahasa sumber dokumen tidak membuat versi lain menjadi kurang otoritatif.

## Urutan membaca yang disarankan

1. Mulai dari [README utama](../README.md) atau [README Bahasa Indonesia](../README.id.md).
2. Baca Arsitektur dan Operasi untuk memahami lingkungan dan batasan operasional.
3. Baca API dan Kontrak Data sebelum mengubah integrasi server atau UI.
4. Baca Hasil Uji dan Benchmark sebelum membuat klaim performa.
5. Baca Arsitektur, Keamanan, Roadmap, dan Rencana Tes Multi-Agent sebelum memperluas eksekusi agent.

## Aturan kualitas dokumentasi

- Bedakan kemampuan yang **sudah diterapkan**, **diterapkan sebagian**, **direncanakan**, dan **belum diterapkan**.
- Sertakan path bukti atau nama tes untuk klaim implementasi jika memungkinkan.
- Jangan pernah menyebut mockup, prompt, entri roadmap, atau desain sebagai fitur yang sudah berfungsi.
- Hindari path mesin dan detail hardware tertentu dalam petunjuk setup umum. Tempatkan observasi mesin pengembang yang sudah diverifikasi dalam catatan audit berlabel jelas.
- Beri tanggal pada klaim benchmark dan audit. Jangan menyajikan hasil tes historis sebagai status CI terkini.
- Jangan mengklaim tes runtime telah dilakukan jika kenyataannya belum.
