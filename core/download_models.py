#!/usr/bin/env python3
"""Download the studio model files, resumable, with verification.

Each file is downloaded to <target>.part, resumed via HTTP Range when the
part file already exists, renamed into place once complete, and verified
against the expected byte size from the Hugging Face tree API. GGUF files
get a magic-header check. SHA256 and sizes are recorded in
logs\\model-downloads.json.

Entries with a "files" list are bundles (multi-file repos, e.g. a
CTranslate2 model directory or an ONNX TTS bundle): every file is fetched
into the target directory with the same resume + verify rules.

Usage:
  download_models.py [--only NAME] [--skip-sha256]
"""

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT_ROOT / "logs" / "model-downloads.json"

MODELS = [
    {
        "name": "qwen-image-edit-2511-q3kS",
        "repo": "unsloth/Qwen-Image-Edit-2511-GGUF",
        "path": "qwen-image-edit-2511-Q3_K_S.gguf",
        "target": PROJECT_ROOT / "models" / "diffusion_models" / "qwen-image-edit-2511-Q3_K_S.gguf",
        "size": 9274468960,
        "kind": "gguf",
    },
    {
        "name": "qwen2.5-vl-7b-q4km",
        "repo": "unsloth/Qwen2.5-VL-7B-Instruct-GGUF",
        "path": "Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf",
        "target": PROJECT_ROOT / "models" / "text_encoders" / "Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf",
        "size": 4683072384,
        "kind": "gguf",
    },
    {
        "name": "mmproj-f16",
        "repo": "unsloth/Qwen2.5-VL-7B-Instruct-GGUF",
        "path": "mmproj-F16.gguf",
        "target": PROJECT_ROOT / "models" / "text_encoders" / "Qwen2.5-VL-7B-Instruct-mmproj-F16.gguf",
        "size": 1354163040,
        "kind": "gguf",
    },
    {
        "name": "qwen-image-vae",
        "repo": "Comfy-Org/Qwen-Image_ComfyUI",
        "path": "split_files/vae/qwen_image_vae.safetensors",
        "target": PROJECT_ROOT / "models" / "vae" / "qwen_image_vae.safetensors",
        "size": 253806246,
        "kind": "safetensors",
    },
    {
        "name": "lightning-8steps-bf16",
        "repo": "lightx2v/Qwen-Image-Edit-2511-Lightning",
        "path": "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors",
        "target": PROJECT_ROOT / "models" / "loras" / "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors",
        "size": 849608296,
        "kind": "safetensors",
    },
    # Tahap 6: Whisper CTranslate2 untuk subtitle otomatis (GPU RTX 4060 8 GB).
    # Mirror dropbox-dash (MIT) karena repo resmi Systran tidak lagi host
    # varian turbo; isi file identik dengan konversi faster-whisper resmi.
    {
        "name": "faster-whisper-large-v3-turbo",
        "repo": "dropbox-dash/faster-whisper-large-v3-turbo",
        "target": PROJECT_ROOT / "models" / "whisper" / "faster-whisper-large-v3-turbo",
        "size": 1621665983,
        "kind": "ctranslate2",
        "files": [
            {"path": "config.json", "size": 2263},
            {"path": "model.bin", "size": 1617884929},
            {"path": "preprocessor_config.json", "size": 340},
            {"path": "tokenizer.json", "size": 2710337},
            {"path": "vocabulary.json", "size": 1068114},
        ],
    },
    # Tahap 7: Supertonic 3 TTS lokal (ONNX Runtime, CPU). Hanya file model +
    # voice styles (tanpa audio_samples/img dari repo).
    {
        "name": "supertonic-3",
        "repo": "Supertone/supertonic-3",
        "target": PROJECT_ROOT / "models" / "tts" / "supertonic-3",
        "size": 401276744,
        "kind": "onnx",
        "files": [
            {"path": "onnx/duration_predictor.onnx", "size": 3700147},
            {"path": "onnx/text_encoder.onnx", "size": 36416150},
            {"path": "onnx/tts.json", "size": 8253},
            {"path": "onnx/unicode_indexer.json", "size": 277676},
            {"path": "onnx/vector_estimator.onnx", "size": 256534781},
            {"path": "onnx/vocoder.onnx", "size": 101424195},
            {"path": "voice_styles/F1.json", "size": 292046},
            {"path": "voice_styles/F2.json", "size": 292423},
            {"path": "voice_styles/F3.json", "size": 290794},
            {"path": "voice_styles/F4.json", "size": 291808},
            {"path": "voice_styles/F5.json", "size": 291479},
            {"path": "voice_styles/M1.json", "size": 291748},
            {"path": "voice_styles/M2.json", "size": 292055},
            {"path": "voice_styles/M3.json", "size": 290198},
            {"path": "voice_styles/M4.json", "size": 291522},
            {"path": "voice_styles/M5.json", "size": 291469},
        ],
    },
    # Tahap 8: Z-Image-Turbo untuk text-to-image cepat (RTX 4060 8 GB).
    # Diffusion GGUF + text encoder Qwen3 4B FP4 + VAE dari repackage ComfyUI.
    {
        "name": "z-image-turbo-q4km",
        "repo": "unsloth/Z-Image-Turbo-GGUF",
        "path": "z-image-turbo-Q4_K_M.gguf",
        "target": PROJECT_ROOT / "models" / "diffusion_models" / "z-image-turbo-Q4_K_M.gguf",
        "size": 3850130496,
        "kind": "gguf",
        "sha256": "4ab6bceb1f0b82c9e725f123848018eac662a6fc1d467c019e13e701afb7b55c",
    },
    {
        "name": "z-image-turbo-text-encoder",
        "repo": "Comfy-Org/Z-Image-Turbo",
        "path": "split_files/text_encoders/qwen_3_4b_fp4_mixed.safetensors",
        "target": PROJECT_ROOT / "models" / "text_encoders" / "qwen_3_4b_fp4_mixed.safetensors",
        "size": 3479416193,
        "kind": "safetensors",
        "sha256": "7ca32dcf07dfe7692945d80fff86e3a74cb83c6206b9b223ac6836b939bb85d6",
    },
    {
        "name": "z-image-turbo-vae",
        "repo": "Comfy-Org/Z-Image-Turbo",
        "path": "split_files/vae/ae.safetensors",
        "target": PROJECT_ROOT / "models" / "vae" / "z-image-turbo-ae.safetensors",
        "size": 335304388,
        "kind": "safetensors",
        "sha256": "afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38",
    },
    # Tahap 9: Wan 2.2 TI2V 5B untuk text-to-video dan image-to-video.
    # Diffusion GGUF + UMT5 XXL encoder + VAE khusus Wan 2.2.
    {
        "name": "wan2.2-ti2v-5b-q4km",
        "repo": "QuantStack/Wan2.2-TI2V-5B-GGUF",
        "path": "Wan2.2-TI2V-5B-Q4_K_M.gguf",
        "target": PROJECT_ROOT / "models" / "diffusion_models" / "wan2.2-ti2v-5b-Q4_K_M.gguf",
        "size": 3433116000,
        "kind": "gguf",
        "sha256": "95b19697b7f98e65b0a543640e9ca7b4dfec32e2a6e3731e8e10708be52655e2",
    },
    {
        "name": "wan2.2-umt5-encoder-q4km",
        "repo": "city96/umt5-xxl-encoder-gguf",
        "path": "umt5-xxl-encoder-Q4_K_M.gguf",
        "target": PROJECT_ROOT / "models" / "text_encoders" / "umt5-xxl-encoder-Q4_K_M.gguf",
        "size": 3655145312,
        "kind": "gguf",
        "sha256": "17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40",
    },
    {
        "name": "wan2.2-vae",
        "repo": "QuantStack/Wan2.2-TI2V-5B-GGUF",
        "path": "VAE/Wan2.2_VAE.safetensors",
        "target": PROJECT_ROOT / "models" / "vae" / "wan2.2-vae.safetensors",
        "size": 1409400960,
        "kind": "safetensors",
        "sha256": "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156",
    },
]


def log(msg):
    stamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{stamp}] {msg}", flush=True)


def sha256_of(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def check_guf_header(path):
    with open(path, "rb") as f:
        magic = f.read(4)
    return magic == b"GGUF"


def _download_one(name, url, target, size, quiet=False, expected_sha256=None):
    """Download one file to target (.part + resume + size check). Returns target."""
    target = Path(target)
    part = target.with_suffix(target.suffix + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists() and target.stat().st_size == size:
        if not quiet:
            log(f"{name}: already complete, skipping download")
        return target

    existing = part.stat().st_size if part.exists() else 0
    headers = {}
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"
        log(f"{name}: resuming from {existing / 1e9:.2f} GB")
    req = urllib.request.Request(url, headers=headers)
    try:
        resp = urllib.request.urlopen(req, timeout=60)
    except urllib.error.HTTPError as exc:
        if exc.code == 416 and existing > 0:
            resp = None
        else:
            raise
    # existing > 0 => selalu append. Jangan pakai "wb" walau 416: itu
    # happening saat .part SUDAH lengkap (range tak satisfiable) dan akan
    # memangkas file lengkap jadi 0 byte.
    mode = "ab" if existing > 0 else "wb"
    done = existing
    with open(part, mode) as f:
        if resp is not None:
            total = int(resp.headers.get("Content-Length", 0)) + done
            last_report = 0.0
            while True:
                block = resp.read(1 << 22)
                if not block:
                    break
                f.write(block)
                done += len(block)
                now = time.time()
                if now - last_report >= 10:
                    pct = done / total * 100 if total else 0
                    log(f"{name}: {done / 1e9:.2f}/{total / 1e9:.2f} GB ({pct:.1f}%)")
                    last_report = now
    got = part.stat().st_size
    if got != size:
        raise RuntimeError(f"{name}: size {got} != expected {size}")
    if expected_sha256 and sha256_of(part) != expected_sha256:
        raise RuntimeError(f"{name}: SHA-256 mismatch; check or replace {part}")
    part.rename(target)
    log(f"{name}: downloaded {got} bytes")
    return target


def download(model, skip_sha256=False):
    repo = model["repo"]
    files = model.get("files")

    if files:
        # Bundle: every repo file lands inside the target directory.
        target_dir = Path(model["target"])
        records = []
        total = 0
        for spec in files:
            rel = spec["path"]
            url = f"https://huggingface.co/{repo}/resolve/main/{rel}"
            tgt = _download_one(f"{model['name']}/{rel}", url,
                                target_dir / rel, spec["size"])
            digest = None if skip_sha256 else sha256_of(tgt)
            records.append({
                "path": rel,
                "size_bytes": spec["size"],
                "sha256": digest,
                "verified_at": datetime.now().isoformat(),
            })
            total += spec["size"]
        log(f"{model['name']}: bundle verified "
            f"({len(files)} files, {total} bytes)")
        return {
            "name": model["name"],
            "repo": repo,
            "target": str(target_dir),
            "size_bytes": total,
            "files": records,
            "verified_at": datetime.now().isoformat(),
        }

    url = f"https://huggingface.co/{repo}/resolve/main/{model['path']}"
    expected = model.get("sha256")
    target = _download_one(model["name"], url, model["target"], model["size"],
                           expected_sha256=expected)

    # verification
    if model["kind"] == "gguf" and not check_guf_header(target):
        raise RuntimeError(f"{model['name']}: bad GGUF header")
    digest = sha256_of(target) if expected or not skip_sha256 else None
    if expected and digest != expected:
        raise RuntimeError(f"{model['name']}: SHA-256 mismatch; check or replace {target}")
    log(f"{model['name']}: verified size={target.stat().st_size} sha256={digest}")
    return {
        "name": model["name"],
        "repo": repo,
        "repo_path": model["path"],
        "target": str(target),
        "size_bytes": model["size"],
        "sha256": digest,
        "verified_at": datetime.now().isoformat(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="Download only this model name")
    parser.add_argument("--skip-sha256", action="store_true")
    args = parser.parse_args()

    records = {}
    if LOG_FILE.exists():
        records = json.loads(LOG_FILE.read_text(encoding="utf-8"))

    for model in MODELS:
        if args.only and model["name"] != args.only:
            continue
        try:
            records[model["name"]] = download(model, args.skip_sha256)
        except Exception as exc:
            log(f"{model['name']}: FAILED {exc}")
            records[model["name"]] = {"error": str(exc), "at": datetime.now().isoformat()}
        LOG_FILE.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    failed = [k for k, v in records.items() if isinstance(v, dict) and "error" in v]
    if failed:
        log(f"failures: {failed}")
        return 1
    log("all models complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
