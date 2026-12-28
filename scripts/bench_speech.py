#!/usr/bin/env python3
"""Benchmark Tahap 6+7: narasi Supertonic 3 (CPU) + transkripsi Whisper (GPU).

Alur E2E (sama persis dengan jalur CLI/UI, tanpa jalan pintas):
  1. klip uji sintetis dibuat (ffmpeg, 6 dtk, ada audio nada)
  2. op `narrate`  : teks -> WAV          (Supertonic 3, ONNX CPU)
  3. op `audio`    : WAV dicampur ke klip (ffmpeg, ganti audio)
  4. op `transcribe`: klip -> SRT         (faster-whisper large-v3-turbo, GPU)

Langkah 4 adalah job GPU: jalankan skrip ini di bawah Resource Manager heavy
supaya Qwen4 di-pause selama inferensi (pola wajib proyek):

  ai\\venv\\Scripts\\python.exe core\\resource_manager.py run --profile heavy -- ^
      ai\\venv\\Scripts\\python.exe scripts\\bench_speech.py --tag bench-1

Artefak media -> output\\bench-speech\\<tag>\\ (tidak menimpa; tag harus baru).
Hasil pengukuran  -> logs\\bench-speech\\<tag>.json + ringkasan markdown di stdout.

Pengukuran per langkah: waktu dinding (wall), RAM/CPU sistem, VRAM/GPU
(nvidia-smi, sampling 1 dtk), RSS proses target. Kualitas: durasi/format WAV,
validitas timestamp SRT, dan recall kata teks sumber vs hasil transkripsi.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CORE = PROJECT_ROOT / "core"
VENV_PY = str(PROJECT_ROOT / "ai" / "venv" / "Scripts" / "python.exe")
OUT_DIR = PROJECT_ROOT / "output" / "bench-speech"
LOG_DIR = PROJECT_ROOT / "logs" / "bench-speech"

sys.path.insert(0, str(CORE))
import video_tools as vt  # noqa: E402

_PATHS = vt.load_paths()
FFMPEG = vt.get_ffmpeg_path(_PATHS)
FFPROBE = vt.get_ffprobe_path(_PATHS)

DEFAULT_TEXT = ("Halo, ini uji narasi otomatis Creative Studio. "
                "Sistem ini berjalan sepenuhnya secara lokal di komputer Anda.")

TS_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})")


# --------------------------------------------------------------------------
# sampling sumber daya (pola image\bench_run.py)
# --------------------------------------------------------------------------

def nvidia_smi():
    try:
        out = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=memory.used,utilization.gpu,power.draw,temperature.gpu,name",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        parts = [x.strip() for x in out.split(",")]

        def _f(x):
            # power.draw = [N/A] di GPU ini; parse per-field (pola bench_run.py)
            try:
                return float(x)
            except ValueError:
                return None

        mem, util, power, temp = (_f(x) for x in parts[:4])
        name = parts[4] if len(parts) > 4 else None
        return mem, util, power, temp, name
    except Exception:
        return None, None, None, None, None


class Sampler(threading.Thread):
    """Sampling 1 dtk: VRAM/GPU/RAM/CPU sistem + RSS proses target (tree)."""

    def __init__(self, target_pids=(), interval=1.0):
        super().__init__(daemon=True)
        self.interval = interval
        self.target_pids = list(target_pids)
        self.stop_evt = threading.Event()
        self.samples = []
        self._lock = threading.Lock()
        import psutil
        self._psutil = psutil
        try:
            psutil.cpu_percent(interval=None)
        except Exception:
            pass
        for pid in self.target_pids:
            try:
                psutil.Process(pid).cpu_percent(interval=None)
            except Exception:
                pass

    def _target_rss_mb(self):
        total = 0.0
        for pid in self.target_pids:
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
            vram, util, power, temp, _ = nvidia_smi()
            vm = self._psutil.virtual_memory()
            with self._lock:
                self.samples.append({
                    "vram_mb": vram, "gpu_util": util, "power_w": power,
                    "temp_c": temp,
                    "ram_mb": vm.used / (1024 * 1024), "ram_pct": vm.percent,
                    "cpu_pct": psutil.cpu_percent(interval=None),
                    "target_rss_mb": self._target_rss_mb(),
                })
            self.stop_evt.wait(self.interval)

    def peaks(self):
        with self._lock:
            s = list(self.samples)
        if not s:
            return {"n_samples": 0}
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
            "target_rss_peak_mb": mx("target_rss_mb"),
        }


def timed_run(cmd, timeout, label):
    """Jalankan cmd sebagai subprocess dengan sampler aktif. Returns dict."""
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", errors="replace",
                            cwd=str(PROJECT_ROOT))
    sampler = Sampler([proc.pid])
    sampler.start()
    err_tail = ""
    rc = None
    try:
        out, err = proc.communicate(timeout=timeout)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        rc = -9
        err_tail = f"TIMEOUT {timeout}s"
    finally:
        sampler.stop_evt.set()
        sampler.join(timeout=5)
    wall = time.time() - t0
    peaks = sampler.peaks()
    if err and not err_tail:
        err_tail = err.strip()[-300:]
    return {"label": label, "cmd": [Path(c).name if c.endswith(".py") else c
                                    for c in cmd], "rc": rc,
            "wall_seconds": round(wall, 1), "peaks": peaks,
            "stdout": (out or "").strip(), "stderr_tail": err_tail}


# --------------------------------------------------------------------------
# util
# --------------------------------------------------------------------------

def ffprobe_duration(path):
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=30).stdout.strip()
        return float(out)
    except Exception:
        return None


def has_audio_stream(path):
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "a",
             "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=30).stdout.strip()
        return bool(out)
    except Exception:
        return False


def norm_words(text):
    text = text.lower()
    text = re.sub(r"[.,;:!?\"'`()\[\]{}<>|/\\]", " ", text)
    return [w for w in text.split() if w]


def parse_srt(path):
    txt = path.read_text(encoding="utf-8")
    events = []
    for m in TS_RE.finditer(txt):
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        events.append((start, end))
    body = [ln.strip() for ln in txt.splitlines()
            if ln.strip() and not ln.strip().isdigit() and "-->" not in ln]
    return txt, events, " ".join(body)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", default=None,
                    help="Nama tag (default: bench-<timestamp>). Folder harus baru.")
    ap.add_argument("--text", default=DEFAULT_TEXT, help="Teks narasi uji")
    ap.add_argument("--voice", default="M1")
    ap.add_argument("--lang", default="id")
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--clip-duration", type=int, default=6,
                    help="Durasi klip uji (detik)")
    ap.add_argument("--force", action="store_true",
                    help="Lewati guard VRAM (Qwen4 masih loaded)")
    args = ap.parse_args()

    tag = args.tag or ("bench-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    work = OUT_DIR / tag
    if work.exists() and any(work.iterdir()):
        print(f"ERROR: {work} sudah ada dan tidak kosong; pakai --tag baru "
              f"(file sumber/hasil tidak ditimpa).", file=sys.stderr)
        return 2
    work.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # guard: step transcribe butuh VRAM bebas (pola RM heavy)
    vram_used, _, _, _, gpu_name = nvidia_smi()
    if not args.force and vram_used is not None and vram_used > 4000:
        print(f"ERROR: VRAM terpakai {vram_used:.0f} MiB (>4000) — Qwen4 masih "
              f"loaded. Bungkus dengan Resource Manager heavy:\n"
              f"  {VENV_PY} core\\resource_manager.py run --profile heavy -- "
              f"{VENV_PY} scripts\\bench_speech.py --tag {tag}", file=sys.stderr)
        return 3

    result = {
        "tag": tag,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "gpu": gpu_name,
        "vram_used_at_start_mb": vram_used,
        "config": {"text": args.text, "voice": args.voice, "lang": args.lang,
                   "steps": args.steps, "clip_duration": args.clip_duration},
        "artifacts": {"workdir": str(work)},
    }
    rc = 1
    steps = {}
    try:
        # ---- 1. klip uji sintetis (ffmpeg) --------------------------------
        base = work / "klip-uji.mp4"
        r = timed_run(
            [FFMPEG, "-y",
             "-f", "lavfi", "-i",
             f"testsrc2=size=1280x720:rate=30:duration={args.clip_duration}",
             "-f", "lavfi", "-i", f"sine=frequency=440:duration={args.clip_duration}",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
             "-shortest", str(base)],
            timeout=120, label="setup klip uji")
        steps["setup"] = r
        if r["rc"] != 0 or not base.is_file():
            raise RuntimeError(f"klip uji gagal dibuat: {r['stderr_tail'][:200]}")
        base_dur = ffprobe_duration(base)
        result["artifacts"]["base_clip"] = str(base)
        print(f"[1/4] klip uji OK ({base_dur:.1f}s)")

        # ---- 2. narrate: teks -> WAV (Supertonic, CPU) ---------------------
        nar_wav = work / "narasi-uji.wav"
        r = timed_run(
            [VENV_PY, str(CORE / "video_tools.py"), "run", "narrate",
             "--output", str(nar_wav),
             "--param", f"text={args.text}",
             "--param", f"voice={args.voice}",
             "--param", f"lang={args.lang}",
             "--param", f"speed=1.0",
             "--param", f"steps={args.steps}"],
            timeout=900, label="narrate (Supertonic 3, CPU)")
        steps["narrate"] = r
        if r["rc"] != 0 or not nar_wav.is_file():
            raise RuntimeError(f"narrate gagal: {r['stderr_tail'][:200]}")
        wav_dur = ffprobe_duration(nar_wav)
        r["quality"] = {
            "wav_size_bytes": nar_wav.stat().st_size,
            "wav_duration_s": round(wav_dur, 2) if wav_dur else None,
            "has_audio_stream": has_audio_stream(nar_wav),
        }
        result["artifacts"]["narration_wav"] = str(nar_wav)
        # payload JSON speech.py ada di stdout (baris terakhir blok JSON)
        try:
            idx = r["stdout"].rfind("{")
            r["payload"] = json.loads(r["stdout"][idx:]) if idx >= 0 else None
        except json.JSONDecodeError:
            r["payload"] = None
        print(f"[2/4] narrate OK (WAV {wav_dur:.1f}s, wall {r['wall_seconds']}s)")

        # ---- 3. op audio: mix narasi ke klip -------------------------------
        spoke = work / "video-narasi.mp4"
        r = timed_run(
            [VENV_PY, str(CORE / "video_tools.py"), "run", "audio",
             str(base), "--output", str(spoke),
             "--param", f"audio={nar_wav}", "--param", "mix=false"],
            timeout=300, label="audio mix (ffmpeg)")
        steps["mix"] = r
        if r["rc"] != 0 or not spoke.is_file():
            raise RuntimeError(f"mix gagal: {r['stderr_tail'][:200]}")
        spoke_dur = ffprobe_duration(spoke)
        r["quality"] = {
            "duration_s": round(spoke_dur, 2) if spoke_dur else None,
            "has_audio_stream": has_audio_stream(spoke),
            "duration_ok": bool(spoke_dur and abs(spoke_dur - wav_dur) < 1.0),
        }
        result["artifacts"]["narrated_video"] = str(spoke)
        print(f"[3/4] mix OK (video {spoke_dur:.1f}s, wall {r['wall_seconds']}s)")

        # ---- 4. transcribe: klip -> SRT (Whisper, GPU) ---------------------
        srt = work / "subtitle-uji.srt"
        r = timed_run(
            [VENV_PY, str(CORE / "video_tools.py"), "run", "transcribe",
             str(spoke), "--output", str(srt),
             "--param", f"language={args.lang}", "--param", "beam=5"],
            timeout=1800, label="transcribe (faster-whisper, GPU)")
        steps["transcribe"] = r
        if r["rc"] != 0 or not srt.is_file():
            raise RuntimeError(f"transcribe gagal: {r['stderr_tail'][:200]}")
        txt, events, body = parse_srt(srt)
        valid_ts = bool(events) and all(e > s for s, e in events)
        monotonic = (all(s2 >= e for (s, e), (s2, f2) in zip(events, events[1:]))
                     if len(events) > 1 else True)
        in_range = all(f <= (spoke_dur or 0) + 0.5 for s, f in events) if events else False
        src_words = set(norm_words(args.text))
        got_words = set(norm_words(body))
        recall = round(len(src_words & got_words) / len(src_words), 3) if src_words else 0.0
        r["quality"] = {
            "srt_size_bytes": srt.stat().st_size,
            "segments": len(events),
            "timestamps_valid": bool(events) and all(e > s for s, e in events),
            "monotonic": monotonic,
            "within_video_duration": in_range,
            "word_recall": recall,
            "missing_words": sorted(src_words - got_words),
            "transcribed_text": body[:300],
        }
        try:
            idx = r["stdout"].rfind("{")
            r["payload"] = json.loads(r["stdout"][idx:]) if idx >= 0 else None
        except json.JSONDecodeError:
            r["payload"] = None
        result["artifacts"]["srt"] = str(srt)
        print(f"[4/4] transcribe OK ({len(events)} segmen, recall {recall:.0%}, "
              f"wall {r['wall_seconds']}s)")

        result["exit_code"] = 0
        rc = 0
    except Exception as e:
        result["error"] = str(e)
        result["exit_code"] = 1
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    finally:
        result["steps"] = steps
        result["finished_at"] = datetime.now(timezone.utc).isoformat()
        out_json = LOG_DIR / f"{tag}.json"
        out_json.write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(f"\nhasil: {out_json}")
        print_markdown(result)
    return result.get("exit_code", rc)


def print_markdown(result):
    """Cetak baris tabel markdown siap tempel ke HASIL-UJI-DAN-BENCHMARK.md."""
    steps = result.get("steps", {})
    print("\n" + "=" * 72)
    print(f"Benchmark speech [{result['tag']}]  GPU: {result.get('gpu')}")
    hdr = ("| Langkah | Wall (s) | VRAM puncak (MiB) | GPU util puncak (%) | "
           "RAM puncak (MB) | CPU puncak (%) | RSS target puncak (MB) |")
    sep = "|---|---|---|---|---|---|---|"
    rows = [hdr, sep]
    for name in ("narrate", "mix", "transcribe"):
        s = steps.get(name)
        if not s:
            continue
        p = s.get("peaks", {})
        rows.append(
            f"| {name} | {s.get('wall_seconds')} | {p.get('vram_peak_mb')} | "
            f"{p.get('gpu_util_peak')} | {p.get('ram_peak_mb')} | "
            f"{p.get('cpu_peak_pct')} | {p.get('target_rss_peak_mb')} |")
    print("\n".join(rows))
    for name in ("narrate", "transcribe"):
        q = steps.get(name, {}).get("quality")
        if q:
            print(f"\nKualitas {name}: " + ", ".join(
                f"{k}={v}" for k, v in q.items()
                if k not in ("transcribed_text", "missing_words")))
            if q.get("missing_words"):
                print(f"  kata hilang: {q['missing_words']}")
    print("=" * 72)


if __name__ == "__main__":
    sys.exit(main())
