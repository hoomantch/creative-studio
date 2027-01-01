# Status fitur Creative Studio

Tabel ini adalah rujukan utama untuk kemampuan yang tersedia di UI. Status mengacu pada implementasi repo. Kesiapan layanan dan file model di mesin tertentu diperiksa di layar **Sistem**.

| Layar | Tersedia | Batas saat ini | Sumber |
|---|---|---|---|
| Beranda | Pintasan, proyek terbaru, dan rencana pekerjaan yang bisa ditinjau sebelum dijalankan. | OpenCode Free memakai aturan bawaan. Adapter provider eksternal dan pemilihan provider otomatis belum tersedia. | [Orkestrator](../../core/orchestrator.py), [UI Beranda](../../ui/src/screens/home.html) |
| Gambar | Edit AI dengan foto sumber, mode cepat, penyesuaian manual, perbandingan, riwayat, unduhan, dan generasi teks-ke-gambar dengan Z-Image-Turbo. | Jalur edit memakai satu foto sumber. Belum ada undo/redo bertahap. | [UI Gambar](../../ui/src/screens/image.html), [Runner gambar](../../image/run_workflow.py), [Generasi lokal](../../image/generate.py) |
| Video | Proyek dan pustaka per proyek, penyusunan klip, deteksi scene, kompilasi momen, edit, watermark, subtitle manual dan otomatis, narasi WAV, ekspor MP4, serta generasi teks-ke-video/gambar-ke-video Wan 2.2 di tab **AI generation**. | Belum ada timeline multitrack penuh. Kompilasi momen tersedia. Pembuatan reel langsung dari daftar hasil Deteksi scene masih direncanakan. | [UI Video](../../ui/src/screens/video.html), [Handler UI/API](../../core/studio_ui.py), [Registry operasi](../../core/video_tools.py), [Uji subtitle dan narasi](HASIL-UJI-DAN-BENCHMARK.md#8-speech-e2e-subtitle-otomatis--narasi-tts-tahap-67-2026-12-29) |
| Motion | Template, brief, storyboard, aset proyek, cek komposisi, render 1080p, dan hasil per proyek. | Storyboard menjadi panduan penyusunan. Belum ada editor visual adegan. Katalog blok dapat dijelajahi, sementara pembuatan proyek memakai template terdaftar. | [UI Motion](../../ui/src/screens/motion.html), [Handler Motion](../../core/studio_ui.py) |
| Agent | Tugas, dependensi, riwayat, profil, persetujuan, dan penyesuaian gambar terawasi. Parameter persetujuan bisa dipulihkan dalam sesi tab yang sama. | Eksekusi terawasi Video dan Motion belum tersedia. Server memvalidasi persetujuan dan revisi tugas sebelum eksekusi. | [UI Agent](../../ui/src/screens/agent.html), [Executor Agent](../../core/agent_task_executor.py) |
| Sistem | Status layanan dan perangkat, mode model, katalog model, kontrol Qwen4, log, cache, uji kesehatan, dan benchmark gambar. | Kontrol dan metrik bergantung pada layanan atau sensor yang tersedia. | [UI Sistem](../../ui/src/screens/system.html), [Resource Manager](../../core/resource_manager.py) |

Antrean dan riwayat job tersedia. Pemulihan antrean lintas restart dan pustaka aset yang dipakai bersama lintas layar masih ada di [rencana pengembangan](RENCANA-PENGEMBANGAN.md).

Generasi gambar dari teks dan video dari teks atau gambar awal tersedia di UI maupun lewat [CLI lokal](ARSITEKTUR-DAN-OPERASI.md#generasi-gambar-dan-video-lokal-web-ui-dan-cli).

**Saat fitur berubah**, perbarui baris yang relevan di tabel ini. Tambahkan hasil uji baru ke [catatan benchmark](HASIL-UJI-DAN-BENCHMARK.md) jika ada. Catat perubahan endpoint di [kontrak API](API-DAN-KONTRAK-DATA.md).
