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
- `python core\auto_compile.py <video> [<video> ...] --target 60 --output output\highlight.mp4` - Kompilasi momen terbaik dari satu atau beberapa video menjadi satu klip (skor scene + aktivitas gerak, transisi, fade)

## Aturan

- Semua proses lokal, tanpa upload
- Output ke folder output\
- Benchmark dicatat (waktu, RAM, VRAM)
