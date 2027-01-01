# AI Model Inventory

Last updated: 2027-01-01

This document summarizes AI models recorded in Creative Studio configuration, download manifests, workflows, and test results. Status reflects the latest repository evidence available; GitHub alone cannot confirm whether files are currently present on the user's computer.

## Summary

| Model / component | Role | Status | Main evidence |
|---|---|---|---|
| Qwen4-35B-A3B | Main language model for local orchestration through Strata | In use | `core/resource_policy.json`, `core/orchestrator.py`, audit |
| Qwen-Image-Edit-2511 Q3_K_S | Instruction-based image editing | Integrated and tested | Downloader, workflow, benchmark |
| Qwen2.5-VL-7B-Instruct Q4_K_M | Text encoder for the Qwen Image Edit workflow | Used as text encoder | Downloader, benchmark logs |
| Z-Image-Turbo Q4_K_M | Generate PNG images from text | Available in the Web UI and CLI | `ui/src/screens/image.html`, `core/studio_ui.py`, `image/workflows/z-image-turbo-gguf.json` |
| Wan 2.2 TI2V 5B Q4_K_M | Generate WebM video from text or a starting image | Available in the Web UI and CLI | `ui/src/screens/video.html`, `core/studio_ui.py`, `image/workflows/wan2.2-ti2v-5b-gguf.json` |
| Whisper large-v3-turbo (faster-whisper) | Audio/video transcription to SRT subtitles | Integrated and tested | Downloader, `core/speech.py`, `core/video_tools.py` |
| Supertonic 3 | Text-to-speech narration to WAV | Integrated and tested | Downloader, `core/speech.py`, `core/video_tools.py` |

## 1. Models in use

### Qwen4-35B-A3B — main language model

- Purpose: instruction understanding, planning assistance, and local orchestration.
- Runtime: Strata.
- Project runtime alias: `qwen4-35b`.
- Workstation configuration used as the development reference: Qwen4-35B-A3B Abliterated UD-IQ4_XS. Its model artifact lives in the Strata model store outside this repository and is not pinned or downloaded by `core/download_models.py`.
- Constraint: Qwen4 is shared as the main model; each specialist/agent does not get a separate local copy.

### Qwen-Image-Edit-2511 Q3_K_S — image editing

- Purpose: edit images from instructions.
- Format: GGUF, Q3_K_S quantization.
- Source: `unsloth/Qwen-Image-Edit-2511-GGUF`.
- File: `models/diffusion_models/qwen-image-edit-2511-Q3_K_S.gguf`.
- Recorded size: approximately 9.27 GB.
- Workflow: `image/workflows/qwen-edit-2511-gguf.json`.
- Status: executed and measured in local benchmarks.

Supporting components:

| Component | Purpose | Status |
|---|---|---|
| Qwen2.5-VL-7B-Instruct Q4_K_M | GGUF text encoder | Used by the workflow |
| Qwen2.5-VL mmproj-F16 | Multimodal/vision component | Listed by the downloader, but the audit found no active consumer |
| Qwen Image VAE | VAE for the image pipeline | Used as a workflow component |
| Qwen-Image-Edit-2511 Lightning 8-step BF16 | LoRA for faster iterations | Used by the fast preset |

Important: Qwen2.5-VL is currently recorded as a ComfyUI text encoder. The presence of the mmproj file does not mean image/video analysis through that component is integrated.

### Z-Image-Turbo and Wan 2.2 TI2V 5B — local generation

| Model | Diffusion (`models/diffusion_models/`) | Encoder (`models/text_encoders/`) | VAE (`models/vae/`) |
|---|---|---|---|
| Z-Image-Turbo | `z-image-turbo-Q4_K_M.gguf` | `qwen_3_4b_fp4_mixed.safetensors` | `z-image-turbo-ae.safetensors` |
| Wan 2.2 TI2V 5B | `wan2.2-ti2v-5b-Q4_K_M.gguf` | `umt5-xxl-encoder-Q4_K_M.gguf` | `wan2.2-vae.safetensors` |

Publisher SHA-256 values are pinned in `core/download_models.py`. Run `ai\venv\Scripts\python.exe scripts\fast_download.py` to download these six files using parallel connections. See the [UI and CLI guide](../id/ARSITEKTUR-DAN-OPERASI.md#generasi-gambar-dan-video-lokal-web-ui-dan-cli).

### Whisper large-v3-turbo — transcription

- Implementation: faster-whisper with a CTranslate2 model.
- Model source: `dropbox-dash/faster-whisper-large-v3-turbo`.
- Purpose: transcribe video audio into SRT subtitles.
- Application operation: `transcribe`.
- Status: integrated and locally tested; results and accuracy limitations are recorded in the benchmark document.

### Supertonic 3 — text-to-speech

- Source: `Supertone/supertonic-3`.
- Format: ONNX, run through ONNX Runtime on CPU.
- Purpose: convert text into WAV narration.
- Application operation: `narrate`.
- Status: integrated and locally tested.

## 2. Planned models

See the [development plan](RENCANA-PENGEMBANGAN.md) for model candidates and release requirements.

## 3. Not AI models

These are software or infrastructure components, not models:

- Strata: runtime/engine for language models.
- ComfyUI: image generation/editing workflow execution.
- FFmpeg: audio and video processing.
- HyperFrames: motion graphics/video rendering.
- Resource Manager: resource and job coordination.

VAE, LoRA, mmproj, tokenizers, and configuration files are supporting model/workflow components; they should not be counted as independent specialist models.

## 4. Usage rules and sources of truth

1. Use one main Qwen4 language model through Strata. Specialist agents are work profiles/roles, not separate local language-model instances.
2. Invoke specialized models only when a workflow needs them. Avoid running multiple heavy models simultaneously on hardware with 8 GB VRAM and 32 GB RAM.
3. Distinguish **in use**, **integrated and tested**, **available without a consumer**, and **planned**.
4. `core/download_models.py` is the source for project download sources and target files; `core/resource_policy.json` records the Strata model alias.
5. Benchmark results are historical test evidence, not proof that a model is currently active on the machine.
6. When a model is added, removed, or replaced, update this inventory together with its downloader/configuration/workflow. Do not add models just to populate the agent list.

## 5. Repository references

- `core/download_models.py`
- `core/resource_policy.json`
- `core/speech.py`
- `core/video_tools.py`
- `image/workflows/qwen-edit-2511-gguf.json`
- `documentation/en/HASIL-UJI-DAN-BENCHMARK.md`
