---
name: Local Media
description: "Pemrosesan media lokal dengan FFmpeg: analisis, ekstrak frame, clip, gabung, deteksi scene, dan highlight."
---

# Local Media Skill

Pemrosesan media lokal menggunakan FFmpeg.

## Perintah

- `python core\video_tools.py analyze <input>` - Analisis file video
- `python core\video_tools.py extract <input> <output> --fps 1` - Ekstrak frame
- `python core\video_tools.py clip <input> <output> --start 0 --duration 10` - Buat clip
- `python core\video_tools.py concat <clips> <output>` - Gabung clips
- `python core\video_tools.py scenes <input> --threshold 0.3` - Deteksi scene

## Aturan

- Semua proses lokal, tanpa upload
- Output ke folder output\
- Benchmark dicatat (waktu, RAM, VRAM)
