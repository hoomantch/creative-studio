# Arsitektur Multi-Agent Creative Studio

Status: rancangan target, bukan klaim fitur yang sudah tersedia.

## Tujuan

Menjadikan Creative Studio sebagai harness Multi-Agent untuk produksi media lokal dengan satu Lead yang mengatur pekerjaan spesialis. Sistem harus local-first, hemat resource, dapat diawasi, dan kompatibel dengan tool serta API yang sudah ada.

## Prinsip desain

1. **Lead tunggal**: Qwen4 bertindak sebagai Creative Director / Lead Planner.
2. **Worker sebagai profil logis**: Research, Script, Image, Video, Audio, dan Quality Control adalah role dengan instruksi, schema, dan izin berbeda; bukan berarti enam model harus berjalan bersamaan.
3. **Satu gerbang eksekusi**: worker hanya mengusulkan tool call. Executor deterministik memvalidasi dan menjalankan aksi.
4. **Supervised autonomy**: pekerjaan read-only dan drafting dapat berjalan otomatis dalam batas; aksi berisiko, overwrite, render berat, pengiriman eksternal, atau perubahan konfigurasi memerlukan persetujuan.
5. **Local-first**: Qwen4 lokal diprioritaskan. Provider eksternal hanya digunakan setelah consent eksplisit.
6. **Resource-aware**: default satu inferensi LLM aktif pada satu waktu; job media diatur Resource Manager.
7. **Recoverable**: task, dependency, approval, dan hasil dicatat sehingga workflow dapat dilanjutkan setelah restart.

## Topologi

```text
User
  |
  v
Creative Studio UI
  |
  v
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
          v
    Task Scheduler (single LLM slot by default)
          |
          v
    Tool Gateway / Existing Handlers
       |-- ComfyUI image workflow
       |-- FFmpeg video operations
       |-- HyperFrames render
       |-- Whisper transcription
       |-- Supertonic narration
       |-- project / asset operations
          |
          v
    Resource Manager + Job Runner
          |
          v
    Result Store / Project Assets
```

Worker profiles do not call one another directly. All delegation is represented as task edges in the graph. Only the Lead may create or revise the top-level plan; policy checks still apply to every task and tool call.

## Agent profile contract

Setiap profile minimal memiliki:
- `id`, `name`, `role`, `description`;
- `system_prompt_ref` (prompt berversi, bukan kredensial);
- `provider_policy` (local-only atau external-allowed-with-consent);
- `allowed_tools` dan `allowed_intents`;
- `input_schema` dan `output_schema`;
- `risk_class`, `timeout_seconds`, `max_retries`;
- `max_concurrency` dan `enabled`.

Izin worker tidak boleh lebih luas daripada izin Lead atau pengguna. Delegasi hanya boleh mempertahankan atau mempersempit izin.

## Spesialis awal

| Profile | Tanggung jawab | Output utama | Batas |
|---|---|---|---|
| Research | Riset topik, sumber, fakta, referensi | Research brief + citations | Tidak mengubah file/media |
| Script | Struktur edukasi, naskah, storyboard | Script + scene outline | Tidak menjalankan render |
| Image | Brief visual, prompt, pemilihan gambar | Image task specification | Generate/edit lewat tool gateway |
| Video | Susunan klip, transisi, timing | Edit decision list / video plan | FFmpeg hanya lewat job runner |
| Audio | Narasi, subtitle, timing audio | Audio/subtitle plan | Whisper/TTS melalui handler resmi |
| Quality | Pemeriksaan fakta, konsistensi, kualitas hasil | QA report + pass/revise | Tidak mengubah output tanpa task baru |

Profil dapat dijalankan bergantian dengan model yang sama. Tahap pertama tidak memerlukan model tambahan.

## Task graph dan lifecycle

Task state yang disarankan:
`draft -> ready -> running -> waiting_approval -> completed`
dengan cabang `blocked`, `failed`, `cancelled`, dan `needs_revision`.

Setiap task menyimpan:
- `task_id`, `workflow_id`, `parent_task_id`, `depends_on`;
- `agent_id`, `provider_id`, `model_id`;
- input/output reference (bukan salinan media besar);
- status, timestamps, attempt count;
- tool proposal, policy decision, approval reference;
- error/fallback reason dan correlation ID.

Hasil task tidak langsung dianggap tepercaya. Validasi schema, path, dan izin dilakukan sebelum hasil menjadi input task berikutnya.

## Eksekusi dan concurrency

- Satu scheduler menjadi pemilik antrean; jangan membuat thread bebas dari setiap agent.
- Default `max_active_llm=1` untuk mesin target. Parallelism hanya untuk operasi non-LLM yang aman dan resource-aware.
- Job berat masuk ke handler/job runner dan Resource Manager yang ada.
- Jangan menjalankan job GPU berat ketika Qwen4 masih memakai VRAM; ikuti protokol Resource Manager yang sudah ada.
- Timeout/retry harus spesifik per tool. Jangan retry aksi non-idempotent tanpa idempotency key.
- Pembatalan workflow harus menghentikan task turunan dengan status yang dapat diaudit, tanpa mematikan Qwen4 secara paksa.

## Provider routing

Buat interface minimal yang kompatibel dengan `QwenClient`:
- `preflight() -> (ready, reason)`
- `chat(messages, ...)`
- metadata provider/model/capabilities.

Tahap pertama hanya membungkus QwenClient tanpa mengubah perilaku `orchestrate()`. Adapter OpenCode Free dibuat setelah consent gate dan protokol lokal OpenCode diverifikasi. Tidak boleh mengubah `opencode.json`, konfigurasi global, Strata, atau llama.cpp tanpa persetujuan terpisah.

## Approval policy

| Kelas | Contoh | Kebijakan |
|---|---|---|
| Read | status, membaca metadata, inspect hasil | Otomatis dalam scope |
| Draft | riset/naskah/plan tanpa menulis file final | Otomatis, hasil ditampilkan |
| Local write | membuat file baru di workspace/output | Persetujuan sesuai lokasi dan dampak |
| Heavy | ComfyUI, render, transcribe GPU | Persetujuan + Resource Manager |
| Destructive | overwrite, delete, cleanup | Persetujuan eksplisit untuk aksi persis |
| External | mengirim prompt/file ke provider online | Consent eksplisit sebelum data keluar |
| Config/security | ubah provider, permission, runtime | Persetujuan eksplisit terpisah |

Approval harus terikat ke action + parameter + target + versi task/policy, memiliki TTL, sekali pakai, dan divalidasi ulang tepat sebelum dispatch.

## UI target

1. **Office**: visual ruang kerja dan status role agent.
2. **Task Board**: dependency, status, retry, blocked, waiting approval.
3. **Activity Feed**: event task/tool/provider secara kronologis.
4. **Approval Center**: detail aksi, parameter, risiko, data yang akan keluar.
5. **Agent Inspector**: profile, provider, izin, resource, histori.
6. **Project Timeline**: hubungan artefak, scene, media, dan task.
7. **Error Monitor**: fallback, timeout, resource pressure, dan recovery.

UI adalah representasi status backend, bukan sumber otoritas izin.

## Keputusan implementasi awal

- Tidak menambah framework multi-agent besar pada tahap fondasi.
- Tidak menjalankan banyak LLM lokal serentak.
- Tidak memberi worker shell bebas.
- Reuse orchestrator, ApprovalStore, Resource Manager, handlers, dan test harness yang ada.
- Implementasi dimulai dengan kontrak + registry + scheduler minimal; UI office menyusul setelah state backend stabil.
