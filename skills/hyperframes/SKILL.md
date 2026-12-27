---
name: HyperFrames
description: "Render komposisi HTML HyperFrames ke MP4 lewat hf.cmd, preview, aturan path proyek, dan job berat lewat Resource Manager."
---

# HyperFrames Skill

Komposisi HTML ke MP4, animasi, teks, transisi.

## Perintah

- `hf.cmd render <input.html> <output.mp4>` - Render komposisi HTML ke MP4
- `hf.cmd preview <input.html>` - Preview komposisi HTML
- `hf.cmd --version` - Cek versi HyperFrames

## Aturan

- Telemetry off (sudah diset di hf.cmd)
- Hanya template proyek yang disetujui
- Path di dalam proyek saja
- Tidak pakai perintah jaringan, Pro, login, cloud
- Render 1080p dan job berat lain lewat `python core\resource_manager.py run --profile heavy -- scripts\hf.cmd render ...`
