# Arsitektur Multi-Agent Creative Studio

**Status:** Rancangan target; bukan klaim bahwa seluruh fitur sudah tersedia.

## Tujuan

Menjadikan Creative Studio sebagai harness Multi-Agent untuk produksi media lokal, dengan satu Lead yang mengatur pekerjaan spesialis. Sistem harus mengutamakan pemrosesan lokal, hemat sumber daya, dapat diawasi, dan kompatibel dengan tool serta API yang sudah ada.

## Prinsip desain

1. **Satu Lead:** Qwen4 bertindak sebagai Creative Director / Lead Planner.
2. **Worker sebagai profil logis:** Research, Script, Image, Video, Audio, dan Quality Control memiliki instruksi, schema, serta izin berbeda. Ini tidak berarti enam model berjalan bersamaan.
3. **Satu gerbang eksekusi:** worker hanya mengusulkan pemanggilan tool. Executor deterministik memvalidasi dan menjalankan aksi.
4. **Otonomi dengan pengawasan:** pekerjaan read-only dan drafting dapat berjalan otomatis dalam batas. Aksi berisiko, overwrite, render berat, pengiriman eksternal, dan perubahan konfigurasi memerlukan persetujuan.
5. **Local-first:** Qwen4 lokal diprioritaskan. Provider eksternal hanya digunakan setelah consent eksplisit.
6. **Sadar sumber daya:** default satu inferensi LLM aktif pada satu waktu; job media dikelola Resource Manager.
7. **Dapat dipulihkan:** task, dependency, approval, dan hasil dicatat agar workflow dapat dilanjutkan setelah restart.

## Topologi

```
User
  |
Creative Studio UI
  |
Lead / Orchestrator (Qwen4)
  |-- Task Planner + Dependency Graph
  |-- Agent Registry + Permission Policy
  |-- Approval / Consent Gate
  |-- Event & Audit Log
  |
  +--> Research Agent profile
  +--> Script Agent profile
  +--> Image Agent profile
  +--> Video Agent profile
  +--> Audio Agent profile
  +--> Quality Agent profile
          |
    Task Scheduler (default: one LLM slot)
          |
    Tool Gateway / Existing Handlers
       |-- ComfyUI image workflow
       |-- FFmpeg video operations
       |-- HyperFrames render
       |-- Whisper transcription
       |-- Supertonic narration
       |-- project / asset operations
          |
    Resource Manager + Job Runner
          |
    Result Store / Project Assets
```

Profil worker tidak memanggil satu sama lain secara langsung. Semua delegasi direpresentasikan sebagai edge task dalam graph. Hanya Lead yang boleh membuat atau merevisi rencana tingkat atas; policy tetap memeriksa setiap task dan pemanggilan tool.

## Kontrak profil agent

Setiap profil minimal memiliki:
- id, name, role, description;
- system_prompt_ref (prompt berversi, bukan kredensial);
- provider_policy (local-only atau external-allowed-with-consent);
- allowed_tools dan allowed_intents;
- input_schema dan output_schema;
- risk_class, timeout_seconds, max_retries;
- max_concurrency dan enabled.

Izin worker tidak boleh lebih luas daripada izin Lead atau pengguna. Delegasi hanya boleh mempertahankan atau mempersempit izin.

## Spesialis awal

| Profil | Tanggung jawab | Output utama | Batas |
|---|---|---|---|
| Research | Riset topik, sumber, fakta, referensi | Research brief + citations | Tidak mengubah file/media |
| Script | Struktur edukasi, naskah, storyboard | Script + scene outline | Tidak menjalankan render |
| Image | Brief visual, prompt, pemilihan gambar | Image task specification | Generate/edit melalui tool gateway |
| Video | Susunan klip, transisi, timing | Edit decision list / video plan | FFmpeg hanya melalui job runner |
| Audio | Narasi, subtitle, timing audio | Audio/subtitle plan | Whisper/TTS melalui handler resmi |
| Quality | Fakta, konsistensi, kualitas hasil | QA report + pass/revise | Tidak mengubah output tanpa task baru |

Profil dapat dijalankan bergantian menggunakan model yang sama. Tahap pertama tidak memerlukan model tambahan.

## Task graph dan lifecycle

Status task yang disarankan: draft → ready → running → waiting_approval → completed, dengan cabang blocked, failed, cancelled, dan needs_revision.

Setiap task menyimpan task_id, workflow_id, parent_task_id, depends_on, agent_id, provider_id, model_id, referensi input/output, status, timestamp, jumlah percobaan, usulan tool, keputusan policy, referensi approval, alasan error/fallback, dan correlation ID.

Hasil task tidak langsung dipercaya. Schema, path, dan izin divalidasi sebelum hasil menjadi input task berikutnya.

## Eksekusi dan konkurensi

- Satu scheduler menjadi pemilik antrean; jangan membuat thread bebas untuk setiap agent.
- Default max_active_llm=1 untuk mesin target. Paralelisme hanya untuk operasi non-LLM yang aman dan sadar sumber daya.
- Job berat masuk ke handler/job runner dan Resource Manager.
- Jangan menjalankan job GPU berat saat Qwen4 masih memakai VRAM; ikuti protokol Resource Manager.
- Timeout/retry spesifik per tool. Jangan retry aksi non-idempotent tanpa idempotency key.
- Pembatalan workflow menghentikan task turunan dengan status yang dapat diaudit, tanpa mematikan Qwen4 secara paksa.

## Routing provider

Buat interface minimal yang kompatibel dengan QwenClient: preflight() → (ready, reason), chat(messages, ...), serta metadata provider/model/capabilities.

Tahap pertama hanya membungkus QwenClient tanpa mengubah perilaku orchestrate(). Adapter OpenCode Free dibuat setelah consent gate dan protokol OpenCode lokal diverifikasi. Jangan mengubah opencode.json, konfigurasi global, Strata, atau llama.cpp tanpa persetujuan terpisah.

## Kebijakan approval

| Kelas | Contoh | Kebijakan |
|---|---|---|
| Read | Status, baca metadata, inspect hasil | Otomatis dalam scope |
| Draft | Riset/naskah/plan tanpa menulis file final | Otomatis; hasil ditampilkan |
| Local write | Membuat file baru di workspace/output | Approval sesuai lokasi dan dampak |
| Heavy | ComfyUI, render, transcribe GPU | Approval + Resource Manager |
| Destructive | Overwrite, delete, cleanup | Persetujuan eksplisit untuk aksi persis |
| External | Mengirim prompt/file ke provider online | Consent eksplisit sebelum data keluar |
| Config/security | Mengubah provider, permission, runtime | Persetujuan eksplisit terpisah |

Approval terikat pada action, parameter, target, versi task/policy, memiliki TTL, hanya dapat digunakan sekali, dan divalidasi ulang tepat sebelum dispatch.

## Target UI

1. **Office:** ruang kerja visual dan status role agent.
2. **Task Board:** dependency, status, retry, blocked, waiting approval.
3. **Activity Feed:** event task/tool/provider secara kronologis.
4. **Approval Center:** detail aksi, parameter, risiko, dan data yang akan dikirim keluar.
5. **Agent Inspector:** profil, provider, izin, resource, histori.
6. **Project Timeline:** hubungan artefak, scene, media, dan task.
7. **Error Monitor:** fallback, timeout, tekanan resource, dan recovery.

UI hanya merepresentasikan status backend; UI bukan sumber otoritas izin.

## Keputusan implementasi awal

- Tidak menambahkan framework Multi-Agent besar pada tahap fondasi.
- Tidak menjalankan banyak LLM lokal secara bersamaan.
- Tidak memberi worker akses shell bebas.
- Menggunakan ulang orchestrator, ApprovalStore, Resource Manager, handler, dan test harness yang ada.
- Mulai dari kontrak + registry + scheduler minimal; UI Office menyusul setelah state backend stabil.
