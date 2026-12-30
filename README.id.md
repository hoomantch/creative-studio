# Creative Studio — Workspace Media AI Lokal Gratis

[English](README.md) | [Bahasa Indonesia](README.id.md)

[![CI](https://github.com/hoomantch/creative-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/hoomantch/creative-studio/actions/workflows/ci.yml)

Creative Studio adalah workspace berbasis Windows dan mengutamakan pemrosesan lokal untuk membantu penyuntingan gambar, pemrosesan video, dan motion graphics dengan AI. Proyek ini menggabungkan antarmuka web lokal dengan berbagai alat media dan pengelola sumber daya.

> **Status proyek:** Repository ini masih aktif dikembangkan. Sebagian komponen sudah diterapkan, sebagian merupakan fondasi untuk workflow yang direncanakan, dan sebagian item roadmap belum tersedia. Periksa dokumentasi dan kode terbaru sebelum mengandalkan suatu kemampuan.

## Isi proyek

- **Edit gambar:** Workflow ComfyUI berbasis Qwen-Image-Edit, ditambah penyesuaian gambar lokal.
- **Alat video:** Operasi berbasis FFmpeg untuk klip, deteksi scene, transisi, audio, subtitle, dan pemrosesan terkait.
- **Motion graphics:** Pembuatan kerangka proyek dan rendering berbasis HyperFrames.
- **Web UI lokal:** Antarmuka browser di `127.0.0.1:8765`, dengan teks UI Bahasa Indonesia dan Inggris.
- **Resource Manager:** Jalur terkontrol untuk pekerjaan berat yang dirancang agar terkoordinasi dengan runtime AI lokal.
- **Fondasi agent:** Komponen registry, task, policy, dan tool gateway sedang dikembangkan menuju workflow multi-agent dengan pengawasan. Jangan menganggap pipeline otonom lengkap sudah tersedia.

## Persyaratan dan lingkungan

Proyek ini menargetkan **Windows 11**. Python dan Node.js digunakan oleh bagian proyek yang berbeda. Versi persis, lokasi aset lokal, dan persyaratan runtime opsional dapat berubah; lihat [Arsitektur dan Operasi](documentation/ARSITEKTUR-DAN-OPERASI.md) serta script setup terkait.

Aset runtime berukuran besar—seperti bobot model, lingkungan ComfyUI, distribusi FFmpeg, dependensi HyperFrames, media hasil, dan proyek pengguna—tidak ditujukan untuk disimpan di Git.

## Mulai cepat

Jalankan dari root repository:

```bat
:: Jalankan self-test proyek yang ringan
scripts\selftest.cmd

:: Jalankan web UI Studio lokal
scripts\studio-ui.cmd
```

Kemudian buka:

```
http://127.0.0.1:8765
```

Perintah tersebut tidak menginstal model atau dependensi runtime yang belum tersedia. Baca dokumentasi setup dan operasional sebelum menjalankan pekerjaan yang membutuhkan banyak sumber daya.

## Dokumentasi

| Topik | English | Bahasa Indonesia |
|---|---|---|
| Indeks dokumentasi | [Documentation](documentation/README.md) | [Indeks dokumentasi](documentation/README.id.md) |
| Arsitektur dan operasi | [English](documentation/ARSITEKTUR-DAN-OPERASI.en.md) | [Arsitektur dan operasi](documentation/ARSITEKTUR-DAN-OPERASI.md) |
| API dan kontrak data | [English](documentation/API-DAN-KONTRAK-DATA.en.md) | [Bahasa Indonesia](documentation/API-DAN-KONTRAK-DATA.md) |
| Hasil uji dan benchmark | [English](documentation/HASIL-UJI-DAN-BENCHMARK.en.md) | [Hasil uji dan benchmark](documentation/HASIL-UJI-DAN-BENCHMARK.md) |
| Rencana pengembangan | [English](documentation/RENCANA-PENGEMBANGAN.en.md) | [Bahasa Indonesia](documentation/RENCANA-PENGEMBANGAN.md) |
| Master audit dan roadmap | [English](documentation/Master-Audit-dan-Roadmap.en.md) | [Master audit dan roadmap](documentation/Master-Audit-dan-Roadmap.md) |
| Referensi visual | [English](documentation/REFERENSI-VISUAL.en.md) | [Bahasa Indonesia](documentation/REFERENSI-VISUAL.md) |
| Arsitektur multi-agent | [English](documentation/MULTI-AGENT-ARCHITECTURE.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-ARCHITECTURE.id.md) |
| Audit multi-agent | [English](documentation/MULTI-AGENT-AUDIT.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-AUDIT.id.md) |
| Roadmap multi-agent | [English](documentation/MULTI-AGENT-ROADMAP.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-ROADMAP.id.md) |
| Keamanan multi-agent | [English](documentation/MULTI-AGENT-SECURITY.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-SECURITY.id.md) |
| Rencana tes multi-agent | [English](documentation/MULTI-AGENT-TEST-PLAN.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-TEST-PLAN.id.md) |

Label bahasa menunjukkan kondisi dokumen saat ini, bukan klaim bahwa terjemahan yang belum selesai sudah tersedia. Indeks dokumentasi akan melacak pekerjaan terjemahan.

## Prinsip keselamatan dan privasi

- Pemrosesan lokal menjadi jalur utama.
- Jangan mengirim prompt, file, atau konteks proyek ke provider eksternal tanpa persetujuan eksplisit pengguna atas pengiriman data tersebut.
- Pekerjaan berat wajib mengikuti workflow Resource Manager.
- Jangan menghentikan, me-restart, menjeda, atau meng-unload model lokal yang sedang berjalan sebagai bagian sampingan dari pengujian.
- Secara default, jangan menimpa media sumber; pisahkan hasil generasi.
- Perlakukan agent policy dan tool gateway sebagai batas enforcement. Rencana yang dibuat model bukan izin untuk mengeksekusi aksi.

Lihat [Keamanan Multi-Agent](documentation/MULTI-AGENT-SECURITY.md) untuk rancangan keselamatan agent.

## Pengembangan

- Buat perubahan kecil dan mudah direview.
- Verifikasi perilaku terhadap source code saat ini; jangan menganggap mockup atau item roadmap sebagai fitur yang sudah diterapkan.
- Utamakan pemeriksaan statis dan tes terisolasi sebelum tes integrasi runtime.
- Jangan menjalankan benchmark GPU berat atau mengganggu model lokal yang aktif tanpa persetujuan eksplisit.
- Ajukan perubahan melalui branch dan pull request. Jangan melewati perlindungan branch repository.

## Lisensi

Proyek ini menggunakan [Lisensi MIT](LICENSE).
