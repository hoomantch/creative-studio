# Referensi Visual & Desain Halaman

Sumber: paket referensi eksternal (`Creative_Studio_Reference_Pack.zip`, diarsipkan di `documentation\references\` — 5 mockup SVG + panduan visual) dibandingkan dengan implementasi aktual (`ui\src\*`, token di `scripts\gen_ui_css.py`, hasil audit 2026-12-28). Mockup adalah konsep komposisi, bukan spesifikasi piksel; semua klaim fitur di bawah diverifikasi dari kode, bukan dari mockup.

Dokumen terkait (tidak diduplikasi di sini):
- Prinsip desain, token, shell, i18n, kriteria audit → `ARSITEKTUR-DAN-OPERASI.md` §8.
- Status fitur per area + gap → `Master-Audit-dan-Roadmap.md` §3.
- Kontrak API & data → `API-DAN-KONTRAK-DATA.md`.

---

## 1. Arah visual: mockup vs aktual

| Aspek | Mockup referensi | Aktual (`gen_ui_css.py`) | Keputusan |
|---|---|---|---|
| Dasar gelap | Neutral gelap kebiruan (`#0B1016`–`#171F29`) | Gelap netral (`--bg:#0A0B0C`, `--panel:#121416`, `--panel-2:#1B1E21`) | **Aktual dipertahankan.** Ada tema terang paralel (`html.light`) yang tidak ada di mockup |
| Aksen | Teal/cyan (`#37C6B0`→`#5CA9E8` gradient) | Lime (`--accent:#D1FE17`, `--accent-2:#E0FF5C`, teks aksen gelap `#0C0E08`) | **Aktual dipertahankan.** Lime adalah identitas studio; aksen mockup hanya memvalidasi prinsip "hemat, satu warna aksi" |
| Gradient aksen | Linear-gradient pada bar/panel | Flat token warna; tanpa gradient dekoratif | **Aktual lebih bersih** — selaras prinsip mockup ("hindari gradient berlebihan") |
| Status warna | Tidak dibakukan | `--ok:#3ECF8E`, `--warn:#E8B339`, `--err:#F47C7C` (paralel di tema terang) | Aktual sudah punya semantik status lengkap |
| Sidebar | Rail ikon 76 px, 5 item | Rail navigasi dengan 5 tab + label i18n | Setara; mockup mengonfirmasi pola 5 halaman |
| Tipografi | Arial, hierarki label/heading jelas | Sistem font + kelas `.label`/`.img-screen-title`; audit mengecek clipped/ellipsis | Aktual lolos audit 60 state |

Prinsip interaction dari paket yang **sudah sesuai** implementasi aktual (dibuktikan audit): status job/error tidak disembunyikan (panel job + badge), konfirmasi sebelum delete/overwrite (approval + `REASON_OVERWRITE`), edit non-destruktif (file sumber tidak ditimpa, hasil ke `output\`), empty state tersedia di semua layar (audit 60 state termasuk empty), responsif teruji 390×844 (drawer/tab, bukan tiga kolom sempit).

Prinsip yang **belum** ada di aktual (kandidat perbaikan, bukan janji):
- Track audio & subtitle terpisah di timeline Video (aktual: timeline klip + preset; track audio/subtitle menyatu dalam proses FFmpeg).
- Inspector properti layer di Motion (aktual: form brief + galeri proyek, bukan editor layer).
- Kartu "Model Catalog" dengan status terverifikasi per model di System → **sudah dibangun 2026-12-28**: kartu "Katalog model" di System menampilkan status terpasang per file (cek filesystem) + SHA256 dari `logs\model-downloads.json`; sumber daftar = `core\download_models.py` (lihat §2.5).

---

## 2. Referensi per halaman

Format: hierarki informasi → komponen utama → state → interaksi → responsif → selisih terhadap mockup.

### 2.1 Home (Dashboard)
- **Aktual**: panel orkestrator (prompt bar → rencana → badge intent → tombol setujui/tolak), panel proyek, status mesin ringan. Sumber: `ui\src\screens\home.html` + `ext\home.js`.
- **Mockup**: ringkasan angka (proyek aktif, job berjalan, aset, ekspor), daftar proyek terbaru, job queue dengan progress, quick actions, chip mode AI.
- **Selisih**: mockup punya kartu statistik agregat & job queue ber-progres; agregat angka sekarang **sudah dibangun 2026-12-28** (4 kartu: proyek aktif, job berjalan, aset media, ekspor selesai — dihitung di klien dari data yang sudah dimuat, tanpa endpoint baru). Job queue ber-progres tetap belum ada. Chip mode AI di mockup ≈ kartu mode di layar System (aktual), bukan Home.
- **Catatan**: angka "Assets 128" pada mockup mengandaikan pustaka aset global — dihitung dari `videos` (pustaka media lokal); gap #18 audit (pustaka aset lintas-tipe) tetap terbuka di Tahap 5.

### 2.2 Image Studio
- **Aktual**: pilih foto uji/upload → mode edit AI (ComfyUI/Qwen-Image-Edit) atau penyesuaian lokal (7 slider + geometri) → job → hasil + thumbnail. Pratinjau + perbandingan hasil/source.
- **Mockup**: tiga kolom — prompt & kontrol (kiri), kanvas (tengah), inspector aset + riwayat versi (kanan). Tombol "Generate" (t2i) terpisah dari "Edit image".
- **Selisih**: (a) mockup menampilkan text-to-image sebagai aksi pertama; aktual hanya edit (t2i = gap #4, Tahap 8); (b) inspector + riwayat versi per-aset belum ada — riwayat ada di level job/proyek; (c) komposisi aktual sudah sesuai pola "kontrol → kanvas → hasil" yang disarankan panduan.

### 2.3 Video Studio
- **Aktual** (paling kaya, 5 layar HTML terbesar): pemilihan/CRUD proyek video, pustaka media dengan filter (semua/proyek/hasil) + pencarian, preview dengan toggle sumber/hasil + seek + fullscreen, timeline klip interaktif (urutan, transisi per-klip, seek dari timeline), preset ekspor per proyek, panel inspector klip, 9 op editing, kompilasi momen.
- **Mockup**: media bin → preview 16:9 → timeline 3 track (video/audio/subtitle) → panel AI tools (smart highlights, auto storytelling, auto cut, auto subtitles, audio cleanup, auto reframe).
- **Selisih**: (a) track audio/subtitle terpisah belum ada; (b) panel "AI tools" ala mockup sebagian nyata sebagai op registry + auto-compile, tapi label "Auto subtitles" & "Auto storytelling" belum (gap #6, #23); (c) Timeline aktual justru melampaui mockup (transisi per-klip, preset — komit `f9938bf`/`08c2d61`).

### 2.4 Motion Graphic
- **Aktual**: dua tampilan (galeri proyek / buat baru); alur wizard 5 langkah (brief → cerita → compose-scaffold → render → hasil); template registry 4 (judul/kutipan/promo/sosial); upload aset per proyek; compose = salin-instruksi ke agen eksternal (`mvComposeHint`).
- **Mockup**: workspace scene/layer dengan stage preview + timeline keyframe + inspector properti layer (posisi, scale, opacity, duration, easing).
- **Selisih**: mockup menggambarkan editor layer/keyframe in-app; aktual adalah scaffold HyperFrames + render — pengeditan detail terjadi di kode proyek hasil scaffold. Ini keputusan desain eksisting (RENCANA: katalog blok di luar template ditolak, by design), bukan cacat.
- **Jangan disalin dari mockup**: layer panel & keyframe inspector tidak perlu dipaksakan selama alur scaffold+render sudah memenuhi use case.

### 2.5 System
- **Aktual**: kartu mode AI (GET/POST `/api/mode`, ID+EN, teks jujur status tiap mode), status Resource Manager (status/pause/resume/recover), kesehatan runtime, unduhan model (SHA256), benchmark, log.
- **Mockup**: AI controllers + routing, resource monitor (VRAM/RAM/CPU), model catalog dengan "Status: verify", jobs & diagnostics (termasuk status "Waiting for approval").
- **Selisih**: (a) kartu "Model Catalog" per-model berstatus eksplisit → **sudah dibangun 2026-12-28**: kartu "Katalog model" di System (lihat §1 dan `GET /api/models`); (b) status antrean "waiting for approval" di System belum (approval hanya terlihat di Home); (c) resource monitor aktual nyata via `/api/status` + selftest — selaras prinsip mockup "observe first; never interrupt" (RM memang tidak mengganggu sesi Qwen4 aktif).

---

## 3. Keputusan desain (dari paket + audit)

1. **Token & tema aktual menang atas palet mockup.** Lime + dark/light paralel sudah teruji audit; tidak ada alasan migrasi warna.
2. **Lima halaman tetap.** Mockup mengonfirmasi struktur 5 tab yang sudah ada; tidak ada halaman baru yang diminta.
3. **Jalur controller tetap dua + adaptive** (Qwen4/Strata; OpenCode Free; Adaptive sebagai pilihan otomatis) — sesuai ARSITEKTUR §6 dan roadmap Tahap 1–3. Mockup hanya menggambarkan target, belum kondisi kode (`free` masih stub).
4. **Mockup tidak boleh dipakai sebagai bukti fitur.** Semua label/angka pada SVG (mis. "Adaptive Mode" ter-badge aktif, "128 assets") adalah konsep; status aktual ada di `Master-Audit-dan-Roadmap.md` §3.
5. **Perbaikan UI berprioritas rendah–menengah**: agregat job/aset di Home, kartu status model di System, badge approval di System. Ketiganya kecil, bersifat additif, dan tidak mengubah kontrak API.

## 4. Keputusan pengguna (2026-12-28)

- **Agregat Home: DIBANGUN** — kartu ringkas (proyek aktif, job berjalan, aset, ekspor) di Home, additif dari endpoint yang sudah ada.
- **Kartu Model Catalog di System: DIBANGUN SEKARANG** — status per-model (terpasang/belum + hash) dari `/api/models` + `logs\model-downloads.json`.
- **Track audio/subtitle terpisah di timeline Video: SETELAH TAHAP 6–7** (menunggu Whisper/Supertonic).
- **Mockup pack: DIARSIPKAN** permanen di `documentation\references\` (5 SVG + panduan + prompt asli).

## 5. Ringkasan file

- Dibuat: `documentation\REFERENSI-VISUAL.md` (ini), `documentation\API-DAN-KONTRAK-DATA.md`, arsip `documentation\references\` (mockup pack).
- Diperbarui: `documentation\README.md` (indeks).
- Tidak diubah: source, UI, konfigurasi, runtime. Tidak ada tes berat yang dijalankan; Qwen4 tidak terganggu.