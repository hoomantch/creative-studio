# Rencana pengembangan

[English summary](../en/RENCANA-PENGEMBANGAN.md) · [Status fitur saat ini](STATUS-FITUR.md)

Dokumen ini memuat pekerjaan yang masih terbuka. Urutan implementasi mengikuti ketergantungan dan hasil uji.

| Pekerjaan | Kriteria sebelum tersedia di UI |
|---|---|
| Edit gambar dengan beberapa referensi | Runner menerima gambar kedua dan meneruskannya ke node workflow yang tepat. Uji jalur satu gambar, termasuk skala pada 1024 dan resolusi lain. |
| Gambar 2048 × 2048 | Jalankan benchmark resmi lewat Resource Manager. Catat waktu, RAM, VRAM, CPU, GPU, dan kualitas sebelum menawarkan preset. |
| Reel dari hasil Deteksi scene | Gunakan daftar keputusan edit (EDL) untuk merangkai klip menjadi MP4. Uji durasi dan urutan hasil. Pertahankan jalur Kompilasi momen yang sudah tersedia. |
| Agent untuk Video dan Motion | Tambahkan handler yang diizinkan per tindakan. Uji parameter, status, persetujuan, pembatalan, dan pemulihan dengan mock sebelum menjalankan job nyata. |
| Antrean job persisten | Catat sumber, proyek, dan kebijakan retry per job. Uji restart dan pembatalan tanpa menjalankan ulang aksi yang statusnya belum pasti. Pertahankan kontrak `/api/jobs`. |
| Pustaka aset lintas layar | Indeks keluaran job dengan referensi file. Uji pemakaian aset di Gambar, Video, dan Motion serta retensi aset yang masih dirujuk proyek. Bergantung pada pencatatan job. |
| OpenCode Free dan pemilihan provider otomatis | Verifikasi protokol lokal dan kontrak provider. Uji persetujuan sebelum data keluar, cakupan data minimal, dan fallback saat provider tidak siap. Pemilihan otomatis menunggu adapter dan consent gate. |
| Kontrol generasi gambar dan video di Web UI | Workflow Z-Image-Turbo dan Wan 2.2 tersedia melalui CLI. Sebelum menambahkan preset UI, ukur kapasitas pada resolusi dan durasi yang akan ditawarkan. |
| Video edukasi bertahap | Susun naskah, adegan, narasi, visual, subtitle, dan render dengan persetujuan yang sesuai. Uji kelanjutan setelah gagal tanpa menggandakan hasil. Bergantung pada antrean, aset, dan handler yang dipakai. |

Integrasi blok katalog ke komposisi Motion masih perlu desain. Katalog dan template proyek punya kontrak berbeda. Perbaikan sensor suhu CPU Windows ditunda sampai ada sumber data yang dapat dipakai.

## Gerbang verifikasi

- Ikuti [aturan workspace](../../AGENTS.md) dan [panduan operasi](ARSITEKTUR-DAN-OPERASI.md).
- Untuk UI, rakit fragmen dengan `scripts/build_ui.py`, jalankan `--check`, dan uji audit Edge. Pertahankan pasangan terjemahan ID dan EN.
- Jalankan `core/selftest.py --ci` dan suite yang mencakup area perubahan. Job berat lewat Resource Manager.
- Catat fitur yang sudah tersedia di [status fitur](STATUS-FITUR.md). Simpan pengukuran terverifikasi di [hasil uji](HASIL-UJI-DAN-BENCHMARK.md).

Rencana ini menggabungkan roadmap produk dan multi-agent lama. Riwayat audit, usulan terperinci, dan keputusan lama tetap tersedia di Git.
