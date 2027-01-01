#!/usr/bin/env python3
"""Generate a PNG or silent WebM locally. Run under Resource Manager's heavy profile."""

import argparse
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
from collections import deque
from pathlib import Path

from bench_run import Sampler, kill_tree
from run_workflow import PROJECT, api, wait

PORT = 8190
SERVER = f"http://127.0.0.1:{PORT}"
WORKFLOWS = {
    "z-image": "z-image-turbo-gguf.json",
    "wan": "wan2.2-ti2v-5b-gguf.json",
}


def build_workflow(args, parser):
    workflow = PROJECT / "image" / "workflows" / WORKFLOWS[args.model]
    graph = json.loads(workflow.read_text(encoding="utf-8"))
    latent, sampler = graph["7"]["inputs"], graph["8"]["inputs"]
    is_video = args.model == "wan"
    if not is_video and (args.image is not None or args.frames is not None):
        parser.error("--image and --frames are available only for wan")

    multiple = 32 if is_video else 16
    for axis in ("width", "height"):
        value = getattr(args, axis)
        if value is not None:
            if value < multiple or value % multiple:
                parser.error(f"--{axis} must be a positive multiple of {multiple}")
            latent[axis] = value
    if args.frames is not None:
        if args.frames < 1 or (args.frames - 1) % 4:
            parser.error("--frames must follow 4n+1 (e.g. 17, 41, 121)")
        latent["length"] = args.frames
    if not args.prompt.strip():
        parser.error("--prompt must not be blank")
    if args.image is not None:
        if not args.image.is_file():
            parser.error(f"source image not found: {args.image}")
        graph["11"] = {"class_type": "LoadImage", "inputs": {"image": "source.png"}}
        latent["start_image"] = ["11", 0]
    graph["5"]["inputs"]["text"] = args.prompt
    if args.negative is not None:
        graph["6"]["inputs"]["text"] = args.negative
    for key in ("seed", "steps", "cfg"):
        value = getattr(args, key)
        if value is not None:
            sampler[key] = value
    return graph


def run_comfy(graph, workspace, benchmark):
    input_dir, output_dir = workspace / "input", workspace / "output"
    user_dir = workspace / "user"
    output_dir.mkdir()
    user_dir.mkdir()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", PORT))
    command = [
        "cmd.exe", "/d", "/c", r"scripts\comfyui.cmd", "--port", str(PORT),
        # Fused FP16 accumulation expects unpacked weights; Wan uses packed GGUF weights.
        "--fast", "cublas_ops",
        "--offline", "--disable-assets", "--user-directory", str(user_dir),
        "--input-directory", str(input_dir), "--output-directory", str(output_dir),
        "--temp-directory", str(workspace / "temp"),
    ]
    log_path = workspace / "comfy.log"
    with log_path.open("wb") as log:
        started = time.monotonic()
        proc = subprocess.Popen(command, cwd=PROJECT, stdout=log, stderr=subprocess.STDOUT)
        metrics = None
        try:
            if benchmark:
                metrics = Sampler([proc.pid])
                metrics.start()
            while time.monotonic() - started < 180:
                if proc.poll() is not None:
                    raise RuntimeError(f"ComfyUI exited during startup (code {proc.returncode})")
                try:
                    api("/system_stats", timeout=3, server=SERVER)
                    break
                except (OSError, TimeoutError):
                    time.sleep(1)
            else:
                raise RuntimeError("ComfyUI did not start within 180 seconds")

            submitted = time.monotonic()
            try:
                submission = api("/prompt", {"prompt": graph}, server=SERVER)
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"ComfyUI rejected the workflow ({exc.code}): {detail}") from exc
            prompt_id = submission["prompt_id"]
            entry = wait(prompt_id, server=SERVER)
            finished = time.monotonic()
            status = entry["status"]
            if status["status_str"] != "success":
                for event, detail in status.get("messages", []):
                    if event == "execution_error":
                        raise RuntimeError(f"{detail['node_type']}: {detail['exception_message'].strip()}")
                raise RuntimeError(f"ComfyUI execution ended with status {status['status_str']}")
        finally:
            if metrics:
                metrics.stop_evt.set()
                metrics.join()
            kill_tree(proc)
    result = {
        "prompt_id": prompt_id,
        "startup_seconds": round(submitted - started, 1),
        "generation_seconds": round(finished - submitted, 1),
    }
    if metrics:
        result.update(metrics.peaks())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=WORKFLOWS)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--negative")
    parser.add_argument("--image", type=Path, help="Wan start image; omit for text-to-video")
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--frames", type=int, help="Wan frame count (24 fps)")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--steps", type=int)
    parser.add_argument("--cfg", type=float)
    parser.add_argument("--output-scope", choices=("generated", "ui"), default="generated")
    parser.add_argument("--benchmark", action="store_true", help="record peak RAM, CPU, VRAM and GPU use")
    args = parser.parse_args()
    graph = build_workflow(args, parser)
    destination = PROJECT / "output" / args.output_scope
    destination.mkdir(parents=True, exist_ok=True)
    scratch = PROJECT / "output" / ".work"
    scratch.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=f"{args.model}-", dir=scratch) as temp:
        workspace = Path(temp)
        try:
            input_dir = workspace / "input"
            input_dir.mkdir()
            if args.image is not None:
                from PIL import Image, ImageOps

                with Image.open(args.image) as source:
                    image = ImageOps.exif_transpose(source).convert("RGB")
                    image.info.clear()
                    image.save(input_dir / "source.png")
            report = run_comfy(graph, workspace, args.benchmark)
            extension = ".webm" if args.model == "wan" else ".png"
            outputs = list((workspace / "output").glob(f"*{extension}"))
            if len(outputs) != 1 or outputs[0].stat().st_size == 0:
                raise RuntimeError("ComfyUI finished without a complete output")
            if args.output_scope == "ui":
                saved = outputs[0].rename(destination / f"{workspace.name}-{outputs[0].name}")
            else:
                run_dir = destination / workspace.name
                run_dir.mkdir(parents=True)
                saved = outputs[0].rename(run_dir / outputs[0].name)
        except (OSError, RuntimeError, ValueError) as exc:
            log = workspace / "comfy.log"
            if log.is_file():
                with log.open(encoding="utf-8", errors="replace") as lines:
                    print("".join(deque(lines, maxlen=24)), file=sys.stderr)
            print(f"Generation failed: {exc}", file=sys.stderr)
            return 1

    latent, sampler = graph["7"]["inputs"], graph["8"]["inputs"]
    print(json.dumps({
        "model": args.model,
        "mode": "image-to-video" if args.image else ("text-to-video" if args.model == "wan" else "text-to-image"),
        "width": latent["width"],
        "height": latent["height"],
        "frames": latent.get("length"),
        "seed": sampler["seed"],
        "steps": sampler["steps"],
        "cfg": sampler["cfg"],
        "output": str(saved),
        "bytes": saved.stat().st_size,
        **report,
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
