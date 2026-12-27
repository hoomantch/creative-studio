#!/usr/bin/env python3
"""Download the four Tahap 5 model files, resumable, with verification.

Each file is downloaded to <target>.part, resumed via HTTP Range when the
part file already exists, renamed into place once complete, and verified
against the expected byte size from the Hugging Face tree API. GGUF files
get a magic-header check. SHA256 and sizes are recorded in
logs\\model-downloads.json.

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


def download(model, skip_sha256=False):
    url = f"https://huggingface.co/{model['repo']}/resolve/main/{model['path']}"
    target = Path(model["target"])
    part = target.with_suffix(target.suffix + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists() and target.stat().st_size == model["size"]:
        log(f"{model['name']}: already complete, skipping download")
    else:
        existing = part.stat().st_size if part.exists() else 0
        headers = {}
        if existing > 0:
            headers["Range"] = f"bytes={existing}-"
            log(f"{model['name']}: resuming from {existing / 1e9:.2f} GB")
        req = urllib.request.Request(url, headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=60)
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and existing > 0:
                resp = None
            else:
                raise
        mode = "ab" if existing > 0 and resp is not None else "wb"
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
                        log(f"{model['name']}: {done / 1e9:.2f}/{total / 1e9:.2f} GB ({pct:.1f}%)")
                        last_report = now
        size = part.stat().st_size
        if size != model["size"]:
            raise RuntimeError(f"{model['name']}: size {size} != expected {model['size']}")
        part.rename(target)
        log(f"{model['name']}: downloaded {size} bytes")

    # verification
    if model["kind"] == "gguf" and not check_guf_header(target):
        raise RuntimeError(f"{model['name']}: bad GGUF header")
    digest = None if skip_sha256 else sha256_of(target)
    log(f"{model['name']}: verified size={target.stat().st_size} sha256={digest}")
    return {
        "name": model["name"],
        "repo": model["repo"],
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