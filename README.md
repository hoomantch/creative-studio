# Free Local AI Creative Studio

[![CI](https://github.com/hoomantch/creative-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/hoomantch/creative-studio/actions/workflows/ci.yml)

Studio kreatif AI yang berjalan **100% lokal dan gratis** di satu mesin Windows — tanpa API berbayar, tanpa langganan, tanpa kredit, tanpa upload media ke cloud.

## Kemampuan utama

1. **Edit gambar berbasis teks** — ComfyUI 0.50.0 + Qwen-Image-Edit-2511 (GGUF), opsional LoRA Lightning untuk draft cepat; ditambah penyesuaian gambar lokal (crop/rotasi/flip + 7 slider, Pillow).
2. **Pemrosesan video** — FFmpeg untuk analisis, clip, extract frame, deteksi scene, highlight, concat, speed, transisi, warna, volume, rasio, subtitle, dan audio.
3. **Motion graphics** — HyperFrames untuk render komposisi HTML ke MP4 1080p, dengan template starter (judul, kutipan, promo, sosial).
4. **Web UI lokal** — `http://127.0.0.1:8765`, lima layar (Beranda, Edit Gambar, Video, Motion Graphics, Sistem), dwibahasa ID/EN, tema dark/light/auto.
5. **Resource Manager** — menjeda model LLM selama job berat agar VRAM penuh, lalu menyalakannya kembali otomatis.
6. **Pengendali agent** — OpenCode + Qwen4-35B-A3B lokal via Strata, dengan tiga mode model (Local AI, OpenCode Free, Manual).

## Prasyarat

| Komponen | Nilai |
|---|---|
| OS | Windows 11 |
| Hardware | i5-12400F, RTX 4060 8 GB, RAM 32 GB, NVMe 1 TB (referensi mesin pengembang) |
| Python | 3.12 (venv di `ai\venv`) |
| Node.js | untuk build/audit UI |
| Strata | proxy model lokal `http://127.0.0.1:47900` |

> Aset besar (ComfyUI, venv, model diffusi ±16 GB, FFmpeg, HyperFrames, hasil render) **tidak ikut di repo** — dikecualikan lewat `.gitignore` dan disiapkan lokal di mesin masing-masing.

## Mulai cepat

```bat
:: cek kesehatan ringan
scripts\selftest.cmd

:: jalankan Web UI
scripts\studio-ui.cmd
:: buka http://127.0.0.1:8765
```

Job berat (inference ComfyUI, render 1080p, benchmark) wajib lewat Resource Manager:

```bat
python core\resource_manager.py run --profile heavy -- <perintah>
```

## Dokumentasi

Semua dokumentasi aktif ada di [`documentation/`](documentation/):

| Dokumen | Isi |
|---|---|
| `README.md` | Ringkasan dokumentasi + fakta singkat |
| `ARSITEKTUR-DAN-OPERASI.md` | Hardware, komponen, struktur folder, Resource Manager, alur kerja, Web UI + API, troubleshooting |
| `HASIL-UJI-DAN-BENCHMARK.md` | Angka uji terukur, verifikasi, batasan |
| `API-DAN-KONTRAK-DATA.md` | Endpoint, bentuk data job, kontrak orkestrator |
| `RENCANA-PENGEMBANGAN.md` | Rencana pengembangan bertahap |
| `Master-Audit-dan-Roadmap.md` | Master audit, tabel GAP, roadmap |

## Status

- Self-test ringan 13/13 PASS; suite verifikasi backend 202/202 PASS; audit UI penuh 60 state PASS.
- Repo ini memuat kode sumber, script, template, dan dokumentasi. Riwayat commit dimulai dari finalisasi Tahap 6+7 (subtitle Whisper + narasi Supertonic).

## Lisensi

[MIT](LICENSE) — bebas digunakan, dimodifikasi, dan didistribusikan.