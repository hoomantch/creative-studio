# Rencana Pengembangan

Tanggal pembaruan: 2026-12-28
Dasar: kartu fakta kapabilitas engine yang diverifikasi langsung dari kode (baseline `ea5e9b7`, working tree bersih). Angka terukur mengacu ke `HASIL-UJI-DAN-BENCHMARK.md`. `DESAIN-FITUR.md` dan `DESAIN-MOCKUP-UI.md` tidak ada lagi di repo (dihapus/dikonsolidasi 2026-12-27, lihat HASIL-UJI §6.3); kandidat fitur di dokumen ini diturunkan dari brief operator + dokumentasi repo.

## 1. Keputusan yang sudah final

1. Chip video "Momen terbaik" di-rename labelnya dulu menjadi "Deteksi scene"; highlight reel sungguhan (rangkaian select_highlights -> create_clip -> concatenate) masuk tahap **P4**.
2. Watermark video dan multi-reference edit gambar **masuk rencana** dengan catatan "butuh engine kecil".
3. Dokumen ini (`documentation\RENCANA-PENGEMBANGAN.md`) adalah tempat penyimpanan rencana final.

## 2. Tahap pengembangan

### P1 — Rename chip menjadi "Deteksi scene" (hanya label)

| Aspek | Rincian |
|---|---|
| Scope | `ui\src\ext\video.js:8` (`chipMomen:'Momen terbaik'`) dan `:34` (`'Best moments'`) -> "Deteksi scene" / "Scene detection" |
| Engine | Tidak berubah. `POST /api/video` action=`scenes` sudah ada dan teruji (`core\studio_ui.py:1662-1667`, subprocess `core\select_highlights.py`) |
| Verifikasi | `python scripts\build_ui.py`, `python scripts\build_ui.py --check`, `node scripts\audit_ui.mjs` (server hidup) |
| Status | **SELESAI 2026-12-28** (commit `c383649`): label ID+EN diganti; build+check OK; audit 60/60 PASS |

Alasan: chip saat ini hanya menjalankan deteksi scene + EDL; label "Momen terbaik" menjanjikan reel yang belum ada. Rename dulu = kejujuran UI sebelum P4.

### P2 — Dua item engine kecil (masuk rencana, keputusan #2)

**a) Watermark video**

| Aspek | Rincian |
|---|---|
| Status engine | Belum ada (grep "watermark" nol di seluruh repo). Pola FFmpeg `drawtext` sudah dipakai `_op_subtitle` (`core\video_tools.py:287`) |
| Pekerjaan | Op registry baru di `VIDEO_OPS` (`core\video_tools.py:363-475`) memakai ulang pola drawtext; parameter: teks, posisi, ukuran, opasitas |
| UI | Panel baru di layar video; semua string lewat `tr()` ID+EN paralel |
| Verifikasi | Perluas `scripts\verify_video_ops.py`; baseline 77/77 harus tetap hijau |
| Status | **SELESAI 2026-12-28**: `_op_watermark` + entri registry `watermark` (teks/posisi/ukuran/opasitas), panel UI + i18n ID/EN; `verify_video_ops` 83/83 PASS (77 lama + 6 cek watermark baru), audit 60/60 PASS |

**b) Multi-reference edit gambar**

| Aspek | Rincian |
|---|---|
| Status engine | Blueprint workflow SUDAH multi-reference: 2x `TextEncodeQwenImageEditPlus` (`image\workflows\qwen-edit-2511-gguf.json:64,82`) + 2x `FluxKontextMultiReferenceLatentMethod` (`:74,92`). Tapi `image\run_workflow.py` hanya mengisi satu `LoadImage` (`--image` tunggal baris 203; override satu node di 147) |
| Pekerjaan | Input gambar ke-2 + wiring ke node encode kedua; jaga jalur 1024 (resolusi non-1024 menghapus `FluxKontextImageScale`) |
| UI | Layar image: input file kedua; string lewat `tr()` |
| Verifikasi | Perluas `scripts\verify_image_adjust.py` / cek workflow baru; baseline 70/70 tetap hijau |

### P3 — Benchmark 2048x2048 (sebelum resolusi tinggi dijanjikan)

| Aspek | Rincian |
|---|---|
| Status engine | Kode mengizinkan (tidak ada cap di `run_workflow.py`) tetapi BELUM terukur. Rekaman resmi hanya 768 dan 1024 (`image\bench-results\`) |
| Angka terukur pembanding | 1024x1024 @40 langkah: wall 1248,1 dtk, VRAM puncak 6943 MiB, RAM puncak 31160 MiB (95,6%, offload 3,7 GB). LoRA Lightning 8 langkah 1024: 125,1 dtk |
| Ekstrapolasi (bukan pengukuran) | 2048x2048 ~ 4,19 MP -> ~4x wall ~ 87 menit @40 langkah pada GPU 8 GB / RAM 32 GB |
| Pekerjaan | Satu run resmi: `python core\resource_manager.py run --profile heavy -- python image\bench_run.py` dengan target 2048x2048; catat ke `image\bench-results\` + HASIL-UJI (waktu, RAM, VRAM, CPU, GPU, kualitas) |
| Gerbang keputusan | 2048 baru dijanjikan di UI bila hasil terukur masuk toleransi; jika tidak, batasi dan dokumentasikan |

### P4 — Highlight reel sekali-klik

| Aspek | Rincian |
|---|---|
| Status engine | Tiga primitif ada dan terukur: `select_highlights()` (`core\select_highlights.py:100`, output EDL JSON; terukur: target 30 dtk dari video 60 dtk -> 30,0 dtk `within_tolerance` True; dari video 15 dtk -> 15,0 dtk, exit 2), clip (`core\studio_ui.py:1634-1656`), concat (`core\video_tools.py:364-371`). CELAH: tidak ada job yang merangkai EDL -> loop clip -> concatenate |
| Pekerjaan | Langkah engine baru yang mengonsumsi EDL dan menghasilkan satu reel; lalu tombol UI muncul setelah hasil "Deteksi scene" |
| Dependensi | P1 (label chip harus jujur "Deteksi scene" dulu) |
| Verifikasi | Cek baru di `scripts\verify_video_ops.py`; uji end-to-end dengan video uji yang sudah ada |

## 3. Di luar rencana (untuk saat ini)

| Item | Alasan |
|---|---|
| Subtitle otomatis Whisper | Belum ada (HASIL-UJI §7); op `subtitle` hanya srt/teks manual (`core\video_tools.py:445-460`) |
| Katalog blok HF di scaffold motion | `/api/hf-catalog` browse-only; `/api/motion-scaffold` menolak template di luar 4 registry (400, `core\studio_ui.py:1956`). Butuh engine lebih besar; evaluasi ulang setelah P2 |
| `cpu_temp` null di Windows | Kosmetik; perbaikan sumber sensor (HASIL-UJI §7) |
| Janji kecepatan gambar instan | Batas fisik 20-28 menit/MP (RAM/GPU-bound, HASIL-UJI §7) |

## 4. Gerbang kualitas tiap tahap

1. UI: edit hanya lewat `ui\src\*` lalu `python scripts\build_ui.py`; `--check` PASS; `node scripts\audit_ui.mjs` PASS (60 state).
2. Suite regresi tetap hijau: `verify_video_ops` 83/83, `verify_motion_backend` 55/55, `verify_image_adjust` 70/70 (total 208/208), `selftest` 13 PASS.
3. Job berat (benchmark 2048, render 1080p) wajib lewat `python core\resource_manager.py run --profile heavy -- <perintah>`.
4. Semua string UI ID+EN paralel lewat `tr(key)`.

## 5. Lampiran: tabel GAP final (kartu fakta)

| Kandidat fitur | Engine (bukti) | UI (bukti) | Gap / keputusan |
|---|---|---|---|
| Chip "Momen terbaik" | `select_highlights.py:100` ada; hanya CLI dari `scenes` (`studio_ui.py:1662-1667`) | Chip ada `ui\src\screens\video.html:53`; label `ui\src\ext\video.js:8` | Rename -> "Deteksi scene" (P1); reel = P4 |
| Highlight reel sekali-klik | Primitif lengkap, tidak ada perangkai EDL | Belum ada | Engine-sudah-ada / UI-belum; P4 |
| Watermark video | Tidak ada; pola drawtext `_op_subtitle` `video_tools.py:287` | Belum ada | MASUK rencana, engine kecil (P2a) |
| Multi-reference edit gambar | Blueprint 2x encode ada; runner 1 gambar (`run_workflow.py:203,147`) | Layar image 1 file | MASUK rencana, engine kecil (P2b) |
| Output 2048x2048 | Kode boleh, belum terukur; hanya 768/1024 | — | Benchmark dulu (P3) |
| Katalog blok di motion | hf-catalog browse-only; scaffold 400 utk tid asing (`studio_ui.py:1956`) | 4 template saja | Engine besar; tunda |
| Subtitle otomatis | Tidak ada | Manual saja | Di luar rencana |

Tiga pertanyaan validasi yang dijawab kartu fakta: (1) scaffold hanya menerima 4 template registry, bukan blok katalog apa pun; (2) `select_highlights` belum jadi reel sekali-klik — butuh perangkai; (3) tidak ada rekaman 2048x2048 — hanya ekstrapolasi.