#!/usr/bin/env python3
"""Run the Qwen-Image-Edit-2511 GGUF workflow through ComfyUI and save output.

Reads image\\workflows\\qwen-edit-2511-gguf.json (API format), applies
overrides, submits to http://127.0.0.1:8188, waits for completion, and
copies the result into output\\test-image.

Resolution rules:
  * 1024x1024 keeps the FluxKontextImageScale node (the blueprint default).
  * Any other size drops that node so the output matches the input size,
    and the source photo is resized to the requested size with Pillow.

Usage:
  run_workflow.py [--prompt TEXT] [--negative TEXT] [--image PATH]
                  [--width N] [--height N] [--seed N] [--steps N]
                  [--cfg F] [--prefix NAME] [--no-scale] [--lora NAME]

Lightning fast mode: --lora with --steps 8 --cfg 1.0 (draft mode),
atau cukup --fast yang memakai preset Lightning LoRA 8 step cfg 1.0.
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SERVER = "http://127.0.0.1:8188"
WORKFLOW = PROJECT / "image" / "workflows" / "qwen-edit-2511-gguf.json"
COMFY_INPUT = PROJECT / "ai" / "ComfyUI" / "input"
COMFY_OUTPUT = PROJECT / "ai" / "ComfyUI" / "output"
OUT_DIR = PROJECT / "output" / "test-image"
COMFY_DIR = PROJECT / "ai" / "ComfyUI"
VENV_PY = PROJECT / "ai" / "venv" / "Scripts" / "python.exe"

SCALE_NODE = "7"          # FluxKontextImageScale
LOAD_IMAGE_NODE = "6"
NODES_USING_SCALE = ["8", "9", "11"]  # VAEEncode.pixels, pos.image1, neg.image1
FAST_LORA = "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors"
FAST_STEPS = 8
FAST_CFG = 1.0


def api(path, payload=None, timeout=60, *, server=SERVER):
    req = urllib.request.Request(
        server + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def wait(prompt_id, timeout=3600, *, server=SERVER):
    start = time.time()
    consecutive_errors = 0
    while time.time() - start < timeout:
        try:
            hist = api(f"/history/{prompt_id}", server=server)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            consecutive_errors += 1
            if consecutive_errors >= 5:
                raise RuntimeError(
                    f"ComfyUI unreachable while waiting for prompt {prompt_id}: {exc}"
                ) from exc
            time.sleep(2)
            continue
        consecutive_errors = 0
        entry = hist.get(prompt_id)
        if entry:
            return entry
        time.sleep(2)
    raise TimeoutError(f"prompt {prompt_id} not finished in {timeout}s")


def comfyui_ready():
    try:
        api("/system_stats", timeout=3)
        return True
    except Exception:
        return False


def ensure_comfyui(timeout=180):
    """Start ComfyUI if it is not already serving. Returns the Popen or None."""
    if comfyui_ready():
        return None
    print("ComfyUI not reachable; starting it...", file=sys.stderr)
    proc = subprocess.Popen(
        [str(VENV_PY), "main.py", "--listen", "127.0.0.1", "--port", "8188",
         "--windows-standalone-build", "--disable-auto-launch",
         "--fast-disk", "--high-ram", "--fast"],
        cwd=str(COMFY_DIR),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    start = time.time()
    while time.time() - start < timeout:
        if comfyui_ready():
            print(f"ComfyUI ready in {time.time() - start:.1f}s", file=sys.stderr)
            return proc
        time.sleep(2)
    raise RuntimeError(f"ComfyUI did not become ready within {timeout}s")


def prepare_image(src, width, height, tag):
    """Resize source photo and copy into ComfyUI input dir. Returns filename."""
    from PIL import Image
    COMFY_INPUT.mkdir(parents=True, exist_ok=True)
    img = Image.open(src).convert("RGB")
    if (img.width, img.height) != (width, height):
        img = img.resize((width, height), Image.LANCZOS)
    name = f"test-input-{tag}.png"
    img.save(COMFY_INPUT / name)
    return name


def build_workflow(src, width, height, prompt, negative, seed, steps, cfg,
                   prefix, tag, no_scale=False, lora=None):
    """Load the workflow JSON and apply all overrides. Returns (wf, image_name)."""
    wf = json.loads(WORKFLOW.read_text(encoding="utf-8"))

    # Lightning fast mode: model-only LoRA between the GGUF loader (node 1)
    # and ModelSamplingAuraFlow (node 2). Node id 16 is reserved for it.
    if lora:
        wf["16"] = {
            "class_type": "LoraLoaderModelOnly",
            "_meta": {"title": "Load LoRA (Model Only)"},
            "inputs": {
                "model": ["1", 0],
                "lora_name": lora,
                "strength_model": 1.0,
            },
        }
        wf["2"]["inputs"]["model"] = ["16", 0]

    # resolution handling: keep the scale node only for the 1024x1024 blueprint default
    keep_scale = (width == 1024 and height == 1024) and not no_scale
    image_name = prepare_image(src, width, height, tag)

    wf[LOAD_IMAGE_NODE]["inputs"]["image"] = image_name
    if not keep_scale:
        del wf[SCALE_NODE]
        for nid in NODES_USING_SCALE:
            for key, val in list(wf[nid]["inputs"].items()):
                if isinstance(val, list) and val[0] == SCALE_NODE:
                    wf[nid]["inputs"][key] = [LOAD_IMAGE_NODE, 0]

    wf["9"]["inputs"]["prompt"] = prompt
    wf["11"]["inputs"]["prompt"] = negative
    wf["13"]["inputs"]["seed"] = seed
    wf["13"]["inputs"]["steps"] = steps
    wf["13"]["inputs"]["cfg"] = cfg
    wf["15"]["inputs"]["filename_prefix"] = prefix
    return wf, image_name


def resolve_source_image(src=None):
    """Return a source photo path. Falls back to image\\test-images when unset."""
    if src:
        return src
    cands = sorted((PROJECT / "image" / "test-images").glob("*.jpg")) + \
            sorted((PROJECT / "image" / "test-images").glob("*.png"))
    if not cands:
        return None
    return str(cands[0])


def collect_output_files(entry, prefix, tag, out_dir=None):
    """Copy produced files from ComfyUI output into out_dir. Returns [(path, size)]."""
    out_dir = out_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    produced = []
    names = set()
    for node_out in entry.get("outputs", {}).values():
        for key in ("images", "gifs", "videos"):
            for item in node_out.get(key, []):
                names.add(item.get("filename"))
    for name in sorted(names):
        srcp = COMFY_OUTPUT / name
        if not srcp.exists():
            # SaveImage may write into a subfolder named by the prefix
            srcp = COMFY_OUTPUT / prefix / name
        if srcp.exists():
            dst = out_dir / f"{tag}-{name}"
            shutil.copy2(srcp, dst)
            produced.append((str(dst), dst.stat().st_size))
        else:
            print(f"NOT FOUND: {name}", file=sys.stderr)
    return produced


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="Change the background to a beach at sunset.")
    ap.add_argument("--negative", default="")
    ap.add_argument("--image", default=None, help="source photo; a generated one is used if absent")
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=1024)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=None,
                    help=f"sampling steps (default 40; {FAST_STEPS} with --fast)")
    ap.add_argument("--cfg", type=float, default=None,
                    help=f"cfg (default 4.0; {FAST_CFG} with --fast)")
    ap.add_argument("--prefix", default="qwen-edit-test")
    ap.add_argument("--no-scale", action="store_true")
    ap.add_argument("--lora", default=None,
                    help="LoRA file in models/loras; fast mode, e.g. "
                         "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors "
                         "with --steps 8 --cfg 1.0")
    ap.add_argument("--fast", action="store_true",
                    help=f"preset mode cepat: Lightning LoRA, {FAST_STEPS} step, cfg {FAST_CFG} "
                         "(--steps/--cfg/--lora eksplisit tetap dihormati)")
    args = ap.parse_args()

    if args.steps is None:
        args.steps = FAST_STEPS if args.fast else 40
    if args.cfg is None:
        args.cfg = FAST_CFG if args.fast else 4.0
    if args.fast and not args.lora:
        args.lora = FAST_LORA

    tag = uuid.uuid4().hex[:8]
    src = resolve_source_image(args.image)
    if src is None:
        print("no --image given and no image\\test-images\\*.jpg found", file=sys.stderr)
        return 2

    wf, image_name = build_workflow(
        src, args.width, args.height, args.prompt, args.negative,
        args.seed, args.steps, args.cfg, args.prefix, tag, args.no_scale,
        args.lora)

    before = {p.name for p in COMFY_OUTPUT.glob("*")} if COMFY_OUTPUT.exists() else set()

    try:
        ensure_comfyui()
    except (RuntimeError, OSError) as exc:
        print(f"ComfyUI start failed: {exc}", file=sys.stderr)
        return 1

    t0 = time.time()
    try:
        result = api("/prompt", {"prompt": wf, "client_id": f"creative-studio-{tag}"})
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"ComfyUI request failed: {exc}", file=sys.stderr)
        return 1
    if isinstance(result, dict) and result.get("error"):
        print(json.dumps(result, indent=2)[:4000], file=sys.stderr)
        return 1
    prompt_id = result["prompt_id"]
    print(f"prompt {prompt_id} submitted ({args.width}x{args.height}, {args.steps} steps, cfg {args.cfg})")

    try:
        entry = wait(prompt_id)
    except (TimeoutError, RuntimeError, OSError) as exc:
        print(f"wait failed: {exc}", file=sys.stderr)
        return 1
    wall = time.time() - t0

    status = entry.get("status", {})
    print(f"finished in {wall:.1f}s  status={status.get('status_str')} completed={status.get('completed')}")
    if status.get("status_str") == "error":
        print(json.dumps(entry.get("status", {}).get("messages", []), indent=2)[:4000], file=sys.stderr)
        return 1

    # collect new output files
    produced = collect_output_files(entry, args.prefix, tag)
    for p, size in produced:
        print(f"saved: {p} ({size} bytes)")

    print(json.dumps({
        "prompt_id": prompt_id,
        "wall_seconds": round(wall, 1),
        "width": args.width,
        "height": args.height,
        "steps": args.steps,
        "cfg": args.cfg,
        "seed": args.seed,
        "lora": args.lora,
        "outputs": [p for p, _ in produced],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
