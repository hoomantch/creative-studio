# Inventaris Model AI

Tanggal pembaruan: 2027-01-01

Dokumen ini merangkum model AI yang benar-benar tercatat dalam konfigurasi, downloader, workflow, dan hasil uji Creative Studio. Status mengacu pada bukti repository terakhir yang tersedia; status file di komputer pengguna tidak dapat dipastikan hanya dari GitHub.

## Ringkasan

| Model / komponen | Peran | Status | Bukti utama |
|---|---|---|---|
| Qwen4-35B-A3B | Model bahasa utama untuk orkestrasi lokal melalui Strata | Digunakan | `core/resource_policy.json`, `core/orchestrator.py`, audit |
| Qwen-Image-Edit-2511 Q3_K_S | Editing gambar berbasis instruksi | Terintegrasi dan diuji | Downloader, workflow, benchmark |
| Qwen2.5-VL-7B-Instruct Q4_K_M | Text encoder untuk workflow Qwen Image Edit | Terpakai sebagai text encoder | Downloader, log benchmark |
| Z-Image-Turbo Q4_K_M | Generasi PNG dari teks | Tersedia di Web UI dan CLI | `ui/src/screens/image.html`, `core/studio_ui.py`, `image/workflows/z-image-turbo-gguf.json` |
| Wan 2.2 TI2V 5B Q4_K_M | Generasi WebM dari teks atau gambar awal | Tersedia di Web UI dan CLI | `ui/src/screens/video.html`, `core/studio_ui.py`, `image/workflows/wan2.2-ti2v-5b-gguf.json` |
| Whisper large-v3-turbo (faster-whisper) | Transkripsi audio/video menjadi subtitle SRT | Terintegrasi dan diuji | Downloader, `core/speech.py`, `core/video_tools.py` |
| Supertonic 3 | Text-to-speech untuk narasi WAV | Terintegrasi dan diuji | Downloader, `core/speech.py`, `core/video_tools.py` |

## 1. Model yang digunakan

### Qwen4-35B-A3B — model bahasa utama

- Fungsi: memahami instruksi, membantu perencanaan, dan menjalankan orkestrasi lokal.
- Runtime: Strata.
- Alias runtime di konfigurasi proyek: `qwen4-35b`.
- Konfigurasi mesin yang menjadi acuan pengembangan: Qwen4-35B-A3B Abliterated UD-IQ4_XS. Artefak model berada di penyimpanan Strata di luar repository dan tidak dipin atau diunduh oleh `core/download_models.py`.
- Batasan: Qwen4 adalah model utama bersama, bukan satu salinan model untuk setiap spesialis/agent.

### Qwen-Image-Edit-2511 Q3_K_S — editing gambar

- Fungsi: mengubah gambar berdasarkan instruksi.
- Format: GGUF, quantization Q3_K_S.
- Sumber: `unsloth/Qwen-Image-Edit-2511-GGUF`.
- Berkas: `models/diffusion_models/qwen-image-edit-2511-Q3_K_S.gguf`.
- Ukuran tercatat: sekitar 9,27 GB.
- Workflow: `image/workflows/qwen-edit-2511-gguf.json`.
- Status: sudah dijalankan dan diukur melalui benchmark lokal.

Komponen pendukung workflow ini:

| Komponen | Fungsi | Status |
|---|---|---|
| Qwen2.5-VL-7B-Instruct Q4_K_M | Text encoder GGUF | Digunakan oleh workflow |
| mmproj-F16 Qwen2.5-VL | Komponen multimodal/vision | Berkas tercatat di downloader, tetapi audit menyatakan belum memiliki konsumen aktif |
| Qwen Image VAE | VAE untuk pipeline gambar | Digunakan sebagai komponen workflow |
| Qwen-Image-Edit-2511 Lightning 8-step BF16 | LoRA untuk iterasi lebih cepat | Digunakan pada preset cepat |

Catatan penting: Qwen2.5-VL saat ini tercatat sebagai text encoder ComfyUI. Jangan menganggap kemampuan analisis gambar/video berbasis mmproj sudah terintegrasi hanya karena file mmproj tersedia.

### Z-Image-Turbo dan Wan 2.2 TI2V 5B — generasi lokal

| Model | Difusi (`models/diffusion_models/`) | Encoder (`models/text_encoders/`) | VAE (`models/vae/`) |
|---|---|---|---|
| Z-Image-Turbo | `z-image-turbo-Q4_K_M.gguf` | `qwen_3_4b_fp4_mixed.safetensors` | `z-image-turbo-ae.safetensors` |
| Wan 2.2 TI2V 5B | `wan2.2-ti2v-5b-Q4_K_M.gguf` | `umt5-xxl-encoder-Q4_K_M.gguf` | `wan2.2-vae.safetensors` |

Keenam berkas menggunakan SHA-256 penerbit yang dipin di `core/download_models.py`. Jalankan `ai\venv\Scripts\python.exe scripts\fast_download.py` untuk mengunduh keenam berkas dengan koneksi paralel. Lihat [cara memakai UI dan CLI](ARSITEKTUR-DAN-OPERASI.md#generasi-gambar-dan-video-lokal-web-ui-dan-cli).

### Whisper large-v3-turbo — transkripsi

- Implementasi: faster-whisper dengan model CTranslate2.
- Sumber berkas: `dropbox-dash/faster-whisper-large-v3-turbo`.
- Fungsi: transkripsi audio video menjadi file SRT.
- Operasi aplikasi: `transcribe`.
- Status: terintegrasi dan telah diuji lokal; hasil dan batasan akurasi tercatat di hasil benchmark.

### Supertonic 3 — text-to-speech

- Sumber: `Supertone/supertonic-3`.
- Format: ONNX; dijalankan melalui ONNX Runtime pada CPU.
- Fungsi: mengubah teks menjadi narasi WAV.
- Operasi aplikasi: `narrate`.
- Status: terintegrasi dan telah diuji lokal.

## 2. Model yang direncanakan

Lihat [rencana pengembangan](RENCANA-PENGEMBANGAN.md) untuk kandidat model dan syarat rilis.

## 3. Bukan model AI

Komponen berikut adalah perangkat lunak atau infrastruktur, bukan model:

- Strata: runtime/engine untuk model bahasa.
- ComfyUI: eksekusi workflow generasi/edit gambar.
- FFmpeg: pemrosesan audio dan video.
- HyperFrames: rendering motion graphics/video.
- Resource Manager: pengaturan sumber daya dan koordinasi job.

VAE, LoRA, mmproj, tokenizer, dan file konfigurasi adalah komponen pendukung model/workflow; jangan dihitung sebagai model spesialis mandiri.

## 4. Aturan penggunaan dan sumber kebenaran

1. Gunakan satu model bahasa utama Qwen4 melalui Strata. Agent spesialis adalah profil/peran kerja, bukan berarti masing-masing menjalankan model bahasa lokal sendiri.
2. Panggil model khusus hanya saat workflow membutuhkannya. Hindari menjalankan beberapa model berat secara bersamaan pada perangkat dengan VRAM 8 GB dan RAM 32 GB.
3. Bedakan status **digunakan**, **terintegrasi dan diuji**, **tersedia tanpa konsumen**, dan **direncanakan**.
4. `core/download_models.py` adalah daftar sumber unduhan dan target file proyek; `core/resource_policy.json` mencatat alias model Strata.
5. Hasil benchmark adalah bukti pengujian historis, bukan jaminan bahwa model sedang aktif pada mesin saat ini.
6. Saat model ditambah, dihapus, atau diganti, perbarui dokumen ini bersama downloader/konfigurasi/workflow terkait. Jangan menambah model hanya untuk mengisi daftar agent.

## 5. Referensi repository

- `core/download_models.py`
- `core/resource_policy.json`
- `core/speech.py`
- `core/video_tools.py`
- `image/workflows/qwen-edit-2511-gguf.json`
- `documentation/id/HASIL-UJI-DAN-BENCHMARK.md`
