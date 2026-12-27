#!/usr/bin/env python3
"""Self-contained benchmark harness for Qwen-Image-Edit-2511 GGUF.

Starts a fresh ComfyUI, waits until ready, verifies the node registry,
submits the workflow, samples VRAM/GPU/RAM/CPU while it runs, shuts
ComfyUI down, and writes a JSON result to image\\bench-results\\<tag>.json.

Designed to run under the Resource Manager heavy profile so Qwen4 is
paused for the whole ComfyUI lifecycle and resumed afterwards:

  python core\\resource_manager.py run --profile heavy -- ^
      ai\\venv\\Scripts\\python.exe image\\bench_run.py ^
      --tag run-768 --width 768 --height 768

Each invocation is an independent cold start, so two runs double as the
determinism check (comparable startup seconds and idle VRAM/RAM).
"""

import argparse
import json
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_workflow as rw  # noqa: E402

PROJECT = rw.PROJECT
COMFY_DIR = PROJECT / "ai" / "ComfyUI"
VENV_PY = PROJECT / "ai" / "venv" / "Scripts" / "python.exe"
LOG_DIR = PROJECT / "logs"
RESULT_DIR = HERE / "bench-results"

REQUIRED_NODES = [
    "UnetLoaderGGUF", "CLIPLoaderGGUF", "VAELoader",
    "TextEncodeQwenImageEditPlus", "FluxKontextImageScale",
    "ModelSamplingAuraFlow", "CFGNorm", "KSampler", "VAEEncode",
    "VAEDecode", "SaveImage", "LoadImage",
    "FluxKontextMultiReferenceLatentMethod",
]


def nvidia_smi():
    """Return (vram_used_mb, gpu_util_pct, power_w, temp_c) or Nones."""
    try:
        out = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=memory.used,utilization.gpu,power.draw,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        def num(s):
            s = s.strip().replace(" W", "")
            try:
                return float(s)
            except ValueError:
                return None
        mem, util, power, temp = [num(x) for x in out.split(",")]
        return mem, util, power, temp
    except Exception:
        return None, None, None, None


def ram_used_mb():
    import psutil
    vm = psutil.virtual_memory()
    return vm.used / (1024 * 1024), vm.percent


class Sampler(threading.Thread):
    def __init__(self, comfy_pids, interval=1.0):
        super().__init__(daemon=True)
        self.interval = interval
        self.comfy_pids = comfy_pids
        self.stop_evt = threading.Event()
        self.samples = []
        self._lock = threading.Lock()
        import psutil
        self._psutil = psutil
        for pid in comfy_pids:
            try:
                psutil.Process(pid).cpu_percent(interval=None)
            except Exception:
                pass

    def _comfy_rss_mb(self):
        total = 0.0
        for pid in self.comfy_pids:
            try:
                p = self._psutil.Process(pid)
                rss = p.memory_info().rss
                for c in p.children(recursive=True):
                    try:
                        rss += c.memory_info().rss
                    except Exception:
                        pass
                total += rss
            except Exception:
                pass
        return total / (1024 * 1024)

    def run(self):
        import psutil
        while not self.stop_evt.is_set():
            vram, util, power, temp = nvidia_smi()
            ram_mb, ram_pct = ram_used_mb()
            cpu = psutil.cpu_percent(interval=None)
            with self._lock:
                self.samples.append({
                    "t": round(time.time() - self.t0, 1) if hasattr(self, "t0") else 0.0,
                    "vram_mb": vram, "gpu_util": util, "power_w": power,
                    "temp_c": temp, "ram_mb": ram_mb, "ram_pct": ram_pct,
                    "cpu_pct": cpu, "comfy_rss_mb": self._comfy_rss_mb(),
                })
            self.stop_evt.wait(self.interval)

    def peaks(self):
        with self._lock:
            s = self.samples
        if not s:
            return {}
        def mx(key):
            vals = [x[key] for x in s if x[key] is not None]
            return round(max(vals), 1) if vals else None
        return {
            "n_samples": len(s),
            "vram_peak_mb": mx("vram_mb"),
            "gpu_util_peak": mx("gpu_util"),
            "power_peak_w": mx("power_w"),
            "temp_peak_c": mx("temp_c"),
            "ram_peak_mb": mx("ram_mb"),
            "ram_peak_pct": mx("ram_pct"),
            "cpu_peak_pct": mx("cpu_pct"),
            "comfy_rss_peak_mb": mx("comfy_rss_mb"),
        }


def wait_ready(port, timeout=300):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/system_stats", timeout=3) as r:
                if r.status == 200:
                    return time.time() - t0
        except Exception:
            time.sleep(2)
    raise TimeoutError(f"ComfyUI not ready in {timeout}s")


def verify_nodes(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/object_info", timeout=30) as r:
        info = json.loads(r.read())
    missing = [n for n in REQUIRED_NODES if n not in info]
    return missing, sorted(info.keys())


def log_grep(log_path, needles):
    hits = []
    try:
        for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            for n in needles:
                if n.lower() in line.lower():
                    hits.append(line.strip())
                    break
    except Exception:
        pass
    return hits


def kill_tree(p, timeout=20):
    import psutil
    try:
        proc = psutil.Process(p.pid)
        kids = proc.children(recursive=True)
        for c in kids:
            try:
                c.terminate()
            except Exception:
                pass
        proc.terminate()
        _, alive = psutil.wait_procs([proc] + kids, timeout=timeout)
        for a in alive:
            try:
                a.kill()
            except Exception:
                pass
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=1024)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=40)
    ap.add_argument("--cfg", type=float, default=4.0)
    ap.add_argument("--prompt", default="Change the background to a beach at sunset.")
    ap.add_argument("--negative", default="")
    ap.add_argument("--image", default=None)
    ap.add_argument("--lora", default=None,
                    help="LoRA file in models/loras (e.g. Lightning 8steps with --steps 8 --cfg 1.0)")
    ap.add_argument("--port", type=int, default=8188)
    ap.add_argument("--no-shutdown", action="store_true")
    args = ap.parse_args()

    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"comfyui-{args.tag}.log"

    result = {
        "tag": args.tag,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "config": {
            "width": args.width, "height": args.height, "seed": args.seed,
            "steps": args.steps, "cfg": args.cfg, "prompt": args.prompt,
            "negative": args.negative, "image": args.image, "port": args.port,
            "lora": args.lora,
        },
    }

    src = rw.resolve_source_image(args.image)
    if src is None:
        print("no source image", file=sys.stderr)
        result["error"] = "no source image"
        (RESULT_DIR / f"{args.tag}.json").write_text(json.dumps(result, indent=2))
        return 2
    result["config"]["resolved_image"] = src

    # port must be free
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{args.port}/system_stats", timeout=2)
        print(f"port {args.port} already in use; aborting", file=sys.stderr)
        result["error"] = "port in use"
        (RESULT_DIR / f"{args.tag}.json").write_text(json.dumps(result, indent=2))
        return 3
    except Exception:
        pass  # good, nothing listening

    # launch ComfyUI
    logfh = open(log_path, "w", encoding="utf-8")
    t_launch = time.time()
    proc = subprocess.Popen(
        [str(VENV_PY), "main.py", "--listen", "127.0.0.1",
         "--port", str(args.port), "--windows-standalone-build",
         "--disable-auto-launch", "--fast-disk", "--high-ram", "--fast"],
        cwd=str(COMFY_DIR), stdout=logfh, stderr=subprocess.STDOUT,
    )
    result["comfy_pid"] = proc.pid

    sampler = None
    rc = 1
    try:
        ready_s = wait_ready(args.port, timeout=300)
        result["startup_seconds"] = round(ready_s, 1)
        print(f"ComfyUI ready in {ready_s:.1f}s (pid {proc.pid})")

        missing, all_nodes = verify_nodes(args.port)
        result["nodes_missing"] = missing
        result["nodes_total"] = len(all_nodes)
        if missing:
            print(f"missing nodes: {missing}", file=sys.stderr)
            result["error"] = f"missing nodes {missing}"
            return 1

        # idle metrics right after ready, before any model load
        vram, util, power, temp = nvidia_smi()
        ram_mb, ram_pct = ram_used_mb()
        result["idle"] = {"vram_mb": vram, "gpu_util": util, "power_w": power,
                          "temp_c": temp, "ram_mb": ram_mb, "ram_pct": ram_pct}
        print(f"idle vram={vram}MiB ram={ram_mb:.0f}MiB")

        # build + submit
        tag = args.tag
        wf, image_name = rw.build_workflow(
            src, args.width, args.height, args.prompt, args.negative,
            args.seed, args.steps, args.cfg, f"bench-{args.tag}", tag,
            lora=args.lora)

        sampler = Sampler([proc.pid])
        sampler.t0 = time.time()
        sampler.start()

        t0 = time.time()
        sub = rw.api("/prompt", {"prompt": wf, "client_id": f"bench-{tag}"}, timeout=60)
        if isinstance(sub, dict) and sub.get("error"):
            print(json.dumps(sub, indent=2)[:4000], file=sys.stderr)
            result["error"] = "prompt rejected"
            result["prompt_response"] = sub
            return 1
        prompt_id = sub["prompt_id"]
        result["prompt_id"] = prompt_id
        print(f"prompt {prompt_id} submitted ({args.width}x{args.height}, {args.steps} steps)")

        entry = rw.wait(prompt_id, timeout=1800)
        wall = time.time() - t0
        result["wall_seconds"] = round(wall, 1)
        result["total_seconds"] = round(time.time() - t_launch, 1)

        status = entry.get("status", {})
        result["status"] = status.get("status_str")
        result["completed"] = status.get("completed")
        print(f"finished in {wall:.1f}s status={status.get('status_str')}")

        if sampler:
            sampler.stop_evt.set()
            sampler.join(timeout=5)
        result["peaks"] = sampler.peaks() if sampler else {}

        produced = rw.collect_output_files(entry, f"bench-{args.tag}", tag)
        outs = []
        for p, size in produced:
            try:
                from PIL import Image
                with Image.open(p) as im:
                    w, h = im.size
            except Exception:
                w = h = None
            outs.append({"path": p, "size_bytes": size, "width": w, "height": h})
            print(f"saved: {p} ({size} bytes)")
        result["outputs"] = outs

        result["mmproj_lines"] = log_grep(log_path, ["Using mmproj", "mmproj"])
        result["model_load_lines"] = log_grep(log_path, ["Loaded diffusion", "loaded partially", "Requested search paths"])[:8]

        if status.get("status_str") == "error":
            result["messages"] = status.get("messages", [])[:20]
            rc = 1
        elif not outs:
            result["error"] = "no output produced"
            rc = 1
        else:
            rc = 0

    except Exception as e:
        result["error"] = str(e)
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        rc = 1
    finally:
        if sampler and sampler.is_alive():
            sampler.stop_evt.set()
            try:
                sampler.join(timeout=5)
            except Exception:
                pass
            result.setdefault("peaks", sampler.peaks())
        if not args.no_shutdown:
            kill_tree(proc)
        try:
            logfh.close()
        except Exception:
            pass
        result["finished_at"] = datetime.now(timezone.utc).isoformat()
        result["exit_code"] = rc
        (RESULT_DIR / f"{args.tag}.json").write_text(json.dumps(result, indent=2))
        print(f"result written: {RESULT_DIR / (args.tag + '.json')}")

    return rc


if __name__ == "__main__":
    sys.exit(main())
