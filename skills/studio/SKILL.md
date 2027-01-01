---
name: Studio
description: "Pengendali Creative Studio: mode model, job berat lewat Resource Manager, edit gambar ComfyUI, video, HyperFrames, dan aturan output."
---

# Studio Skill

Pengendali Free Local AI Creative Studio. Semua perintah dijalankan dari root proyek `C:\AI\Creative-Studio`.

## Mode model

- Cek mode aktif: `type core\mode.json`
- Ganti mode: `scripts\mode.cmd local-ai` | `scripts\mode.cmd free` | `scripts\mode.cmd manual`
- Local AI (default): Qwen4 via proxy Strata 47900. Tanpa internet untuk inferensi.
- Free: model gratis OpenCode. Mintai persetujuan eksplisit sebelum data pengguna keluar.
- Manual: pilih lewat `/models`, hanya untuk sesi aktif.

## Job berat (wajib lewat Resource Manager)

Satu pemanggilan sinkron. RM me-pause Qwen4, menjalankan job, resume Qwen4, warmup chat.

```
python core\resource_manager.py run --profile heavy -- <perintah>
python core\resource_manager.py status
python core\resource_manager.py check
```

Job berat = ComfyUI inference, render HyperFrames 1080p, benchmark besar.

## Edit gambar (ComfyUI + Qwen-Image-Edit-2511 GGUF)

1. Pastikan ComfyUI hidup: `scripts\comfyui.cmd` (127.0.0.1:8188). Cek `http://127.0.0.1:8188/system_stats`.
2. Jalankan edit:

```
python image\run_workflow.py --image <foto> --prompt "<instruksi edit>" --width 1024 --height 1024 --seed 42
```

- Width/height selain 1024 otomatis melepas node FluxKontextImageScale dan me-resize foto.
- Hasil disalin ke `output\test-image\` dengan prefix tag unik.
- Log ComfyUI wajib menampilkan `Using mmproj 'Qwen2.5-VL-7B-Instruct-mmproj-F16.gguf' ...` saat text encoder GGUF dimuat.

### Mode cepat (draft, LoRA Lightning)

Untuk iterasi cepat, pakai LoRA Lightning 8 step. Gambar 768 turun dari ~16,5 menit ke ~2,5 menit.

```
python core\resource_manager.py run --profile heavy -- python image\run_workflow.py --image <foto> --prompt "<instruksi edit>" --width 768 --height 768 --seed 42 --steps 8 --cfg 1.0 --lora Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors
```

- Wajib lewat RM heavy (ComfyUI inference).
- 8 step + cfg 1.0 + LoRA. Jangan pakai cfg tinggi dengan LoRA ini (preset LightX2V mematikan CFG).
- Untuk hasil final, ulangi tanpa `--lora` dan tanpa `--steps 8 --cfg 1.0` (default 40 step, cfg 4.0).
- Bukti banding: `documentation\id\HASIL-UJI-DAN-BENCHMARK.md` §4 "Mode cepat LoRA Lightning".

## Hemat RAM (mesin 32 GB)

Puncak RAM saat job gambar ~29-31 GB (89-96%). Penyebab: bobot model 15.55 GB + buffer ComfyUI. Lever gratis tanpa turunkan kualitas:
1. Tutup browser dan aplikasi berat sebelum heavy job (~0.5-1.5 GB kembali).
2. Draft pakai 768x768, bukan 1024x1024 (puncak ~29 vs ~31 GB).
3. Jangan jalankan dua heavy job sekaligus (lock RM sudah menegakkan).
Catatan: RM me-pause Qwen4 selama job, jadi RAM ~17 GB milik Qwen4 tidak rebutan dengan ComfyUI.

## Benchmark

Setiap run resmi dicatat ke `documentation\id\HASIL-UJI-DAN-BENCHMARK.md`: waktu wall, RAM, VRAM, CPU, GPU puncak, ukuran output, catatan kualitas. Target 1-5 menit per gambar ~1 MP adalah sasaran, bukan jaminan.

## Video

- Analisis: `python core\video_tools.py analyze <input>`
- Clip: `python core\video_tools.py clip <input> <output> --start 0 --duration 10`
- Gabung: `python core\video_tools.py concat <clips> <output>`
- Scene: `python core\video_tools.py scenes <input> --threshold 0.3`
- Highlight: `python core\select_highlights.py`
- NVENC: tambah `--codec h264_nvenc` bila tersedia.

## HyperFrames

Hanya lewat `scripts\hf.cmd`. Gate path menolak path di luar proyek. Telemetry off permanen.

## Aturan

- Output ke `output\`, tidak menimpa file sumber.
- Tidak ada upload media ke cloud.
- Bahasa laporan: Indonesia.
- Perubahan di luar folder proyek butuh izin eksplisit.
