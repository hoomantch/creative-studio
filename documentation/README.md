# Dokumentasi Free Local AI Creative Studio

Tanggal pembaruan: 2026-12-28
Lokasi proyek: `C:\AI\Creative-Studio`

Dokumentasi aktif hanya ada di folder ini (7 dokumen, termasuk README ini). Dokumen lama, arsip mockup, catatan per tahap, dan `image\bench-image.md` sudah dihapus setelah isinya digabung ke dokumen di bawah.

## Isi dokumentasi

| Dokumen | Isi |
|---|---|
| `ARSITEKTUR-DAN-OPERASI.md` | Hardware, komponen, struktur folder, aturan, Resource Manager, mode model, alur kerja, Web UI + API, desain UI + fitur + i18n, versi/lock/lisensi, troubleshooting, privasi |
| `HASIL-UJI-DAN-BENCHMARK.md` | Angka uji terukur (RM, video, HyperFrames, gambar, LoRA, E2E), verifikasi terakhir, batasan, riwayat singkat |
| `RENCANA-PENGEMBANGAN.md` | Rencana pengembangan bertahap P1-P4 (rename chip "Deteksi scene", watermark, multi-reference edit gambar, benchmark 2048x2048, highlight reel), tabel GAP final, gerbang kualitas |
| `Master-Audit-dan-Roadmap.md` | Master audit 2026-12-28: hasil verifikasi ulang, 8 temuan kunci, tabel GAP 27 area, roadmap Tahap 0-11 (14 field per tahap) |
| `REFERENSI-VISUAL.md` | Perbandingan mockup referensi vs UI aktual per halaman, keputusan desain, hal yang perlu dikonfirmasi |
| `API-DAN-KONTRAK-DATA.md` | Semua endpoint GET/POST, bentuk data job, file data persisten, kontrak orkestrator, prasyarat runtime |

## Ringkasan proyek

Studio kreatif AI yang berjalan 100% lokal dan gratis di satu mesin Windows. Tanpa API berbayar, langganan, kredit, atau upload media ke cloud.

Kemampuan utama:

1. **Edit gambar** berbasis teks: ComfyUI 0.50.0 + Qwen-Image-Edit-2511 Q3_K_S (GGUF), opsional LoRA Lightning 8 step untuk draft cepat; ditambah penyesuaian gambar nyata (crop/rotasi/flip + 7 slider Pillow).
2. **Pemrosesan video**: FFmpeg 9.1 Essentials untuk analisis, clip, extract frame, scene detection, highlight, serta operasi concat, speed, transisi, warna, volume, rasio, subtitle, dan audio.
3. **Motion graphics**: HyperFrames 0.10.69 untuk render komposisi HTML ke MP4 1080p, dengan empat template starter dan alur brief di UI.
4. **Web UI lokal**: `http://127.0.0.1:8765`, lima layar (Beranda, Edit Gambar, Video, Motion Graphics, Sistem), dwibahasa ID/EN, tema dark/light/auto.
5. **Resource Manager**: menjeda Qwen4 selama job berat agar VRAM penuh, lalu selalu menyalakannya kembali; job berat juga menulis gate agar Qwen4 tidak auto-load selama di-pause.
6. **Pengendali**: OpenCode + Qwen4-35B-A3B lokal via Strata, dengan tiga mode model (Local AI, OpenCode Free, Manual).

Status terkini (2026-12-27):

- Self-test ringan 13/13 PASS; suite verifikasi backend 202/202 PASS; audit UI penuh 60 state PASS tanpa error console/halaman/request maupun overflow.
- Perangkat lunak sensor suhu CPU pihak ketiga tidak dipasang. Di Windows `cpu_temp` dari `/api/stats` bernilai `null` dan UI menampilkan `—`.
- Repo git lokal di-reset menjadi satu commit awal yang bersih; aset besar dan runtime tetap diabaikan lewat `.gitignore`.

## Cek kesehatan cepat

```
scripts\selftest.cmd
scripts\selftest.cmd --require-runtime   (wajibkan Qwen4 siap)
scripts\selftest.cmd --heavy             (uji siklus pause/resume nyata; Qwen4 di-pause sesaat)
```

Verifikasi UI dan backend (server UI harus berjalan untuk audit):

```
python scripts\build_ui.py --check
node scripts\audit_ui.mjs
python scripts\verify_video_ops.py
python scripts\verify_motion_backend.py
python scripts\verify_image_adjust.py
```

## Fakta singkat

| Komponen | Nilai |
|---|---|
| Hardware | i5-12400F, RTX 4060 8 GB (8188 MiB), RAM 32 GB, NVMe 1 TB, Windows 11, driver NVIDIA 621.47 |
| Strata (Qwen4) | 0.1.93; proxy `http://127.0.0.1:47900`, control API `http://127.0.0.1:18500`, model di `C:\AI\Models` |
| ComfyUI | 0.50.0, `http://127.0.0.1:8188`, dijalankan via `scripts\comfyui.cmd` |
| HyperFrames | 0.10.69, hanya via `scripts\hf.cmd` (telemetry off, gate path) |
| FFmpeg | 9.1-essentials_build di `core\ffmpeg` |
| Web UI | `http://127.0.0.1:8765`, dijalankan via `scripts\studio-ui.cmd` atau `python core\studio_ui.py` |
| Model gambar | Qwen-Image-Edit-2511 Q3_K_S + Qwen2.5-VL-7B-Q4_K_M/mmproj F16 + VAE + LoRA Lightning (15,55 GB + 0,85 GB) |

## Aturan wajib (ringkas)

- Job berat (ComfyUI inference, render HyperFrames 1080p, benchmark) hanya lewat satu pemanggilan sinkron:
  `python core\resource_manager.py run --profile heavy -- <perintah>`
- HyperFrames hanya lewat `scripts\hf.cmd`. ComfyUI hanya lewat `scripts\comfyui.cmd`.
- File sumber tidak ditimpa; hasil ke `output\`. Tidak ada perubahan di luar folder proyek tanpa izin eksplisit.
- Mode model default Local AI (privat). Mode OpenCode Free wajib persetujuan eksplisit sebelum data pengguna dikirim ke provider eksternal.
- Jangan edit hasil build `ui\index.html` dan `ui\static\app.css` dengan tangan; ubah sumber di `ui\src` / `scripts\gen_ui_css.py` lalu build ulang.

Detail lengkap ada di `ARSITEKTUR-DAN-OPERASI.md`.
