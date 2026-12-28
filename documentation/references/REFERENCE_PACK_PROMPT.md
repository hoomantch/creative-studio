# PROMPT TAMBAHAN — CREATIVE STUDIO REFERENCE PACK

Gunakan prompt ini SETELAH audit awal dan dokumen `docs/CREATIVE_STUDIO_GAP_ANALYSIS_AND_ROADMAP.md` selesai dibuat. Jangan menjalankannya bersamaan dengan audit awal.

## Tujuan
Pelajari paket referensi ini untuk menyusun panduan visual dan teknis yang sesuai dengan kondisi proyek Creative Studio saat ini. Paket ini adalah referensi arah desain, bukan instruksi untuk menyalin UI secara persis.

## Instruksi
1. Baca seluruh dokumen di folder `docs/` dan lihat seluruh visual di folder `visuals/`.
2. Periksa implementasi proyek yang benar-benar ada. Jangan menganggap contoh visual sebagai bukti bahwa fitur sudah tersedia.
3. Bandingkan kondisi aktual dengan target produk dan gap analysis yang sudah dibuat.
4. Buat atau perbarui dokumentasi berikut hanya jika memang dibutuhkan:
   - `docs/VISUAL_DESIGN_GUIDE.md`
   - `docs/PAGE_DESIGN_REFERENCE.md`
   - `docs/ARCHITECTURE_OVERVIEW.md`
   - `docs/AI_IMPLEMENTATION_GUIDE.md`
   - `docs/MODEL_INTEGRATION_REFERENCE.md`
   - `docs/API_AND_DATA_CONTRACTS.md`
5. Hindari membuat dokumen duplikat. Jika dokumen setara sudah ada, perbarui dokumen tersebut atau catat lokasinya di indeks.
6. Gunakan Mermaid untuk diagram alur yang memang membantu.
7. Untuk setiap halaman, dokumentasikan hierarki informasi, komponen utama, keadaan kosong/loading/error, interaksi penting, dan perilaku responsif.
8. Visual harus tetap bersih, modern, artistik, dan mudah dibaca. Utamakan konsistensi, ruang kosong, tipografi jelas, kontras yang baik, serta aksen warna seperlunya. Hindari glow berlebihan, panel yang terlalu ramai, dan dekorasi yang mengganggu pekerjaan.
9. Pertahankan lima halaman utama:
   - Dashboard
   - Image Studio
   - Video Studio
   - Motion Graphic
   - System
10. Pertahankan dua jalur controller yang sudah direncanakan: Qwen4 melalui Strata dan integrasi OpenCode Free yang sudah ada pada tahap awal, dengan Adaptive Mode sebagai pilihan otomatis. Audit implementasi aktualnya; jangan membangun ulang integrasi yang sudah tersedia.
11. Dokumentasikan model spesialis sesuai gap analysis dan status aktual. Jangan mengklaim model sudah terpasang jika belum diverifikasi.
12. Catat dependensi, endpoint, format data, dan prasyarat hanya berdasarkan kode atau konfigurasi proyek yang benar-benar ditemukan.

## Batasan wajib
- Dokumentasi saja. Jangan mengubah source code, UI, konfigurasi aplikasi, atau struktur runtime.
- Jangan menginstal dependency, mengunduh model, atau menjalankan benchmark.
- Jangan mengubah konfigurasi global OpenCode, Strata, Qwen4, atau endpoint.
- Jangan menghentikan, me-restart, me-unload, me-pause, atau mengganggu sesi Qwen4 yang sedang berjalan.
- Jangan menjalankan tes integrasi yang mengubah state runtime atau membutuhkan model berat.
- Jangan menghapus atau menimpa aset pengguna.
- Jangan mulai implementasi fitur.

## Hasil akhir
- Dokumentasi referensi yang ringkas, tidak saling mengulang, dan sesuai kondisi kode aktual.
- Daftar keputusan desain dan hal yang masih perlu dikonfirmasi.
- Daftar perbedaan antara visual referensi dan UI aktual.
- Ringkasan file yang dibuat atau diperbarui.
- Setelah selesai, berhenti dan tunggu persetujuan pengguna sebelum implementasi.
