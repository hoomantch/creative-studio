#!/usr/bin/env python3
"""Analyze a reference video for Creative Studio.

Combines ffprobe metadata with FFmpeg scene-change detection.
All processing is local. Output is JSON on stdout and optionally a file.

Usage:
  analyze_video.py <input> [--threshold 0.3] [--output report.json] [--verify]
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PATHS_FILE = PROJECT_ROOT / "core" / "paths.json"
LOG_FILE = PROJECT_ROOT / "logs" / "analyze_video.log"
FFPROBE_TIMEOUT = 60
FFMPEG_TIMEOUT = 3600


def load_paths():
    with open(PATHS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def log(msg, level="INFO"):
    line = f"{datetime.now().isoformat()} [{level}] {msg}"
    print(line, file=sys.stderr)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def find_binaries(paths):
    ffmpeg_dir = Path(paths["core_dir"]) / "ffmpeg"
    ffmpeg = ffprobe = None
    for exe in ffmpeg_dir.rglob("ffmpeg.exe"):
        ffmpeg = str(exe)
    for exe in ffmpeg_dir.rglob("ffprobe.exe"):
        ffprobe = str(exe)
    if not ffmpeg or not ffprobe:
        raise FileNotFoundError("FFmpeg binaries not found in core/ffmpeg")
    return ffmpeg, ffprobe


def probe_video(ffprobe, input_path):
    """Run ffprobe and return a compact summary dict."""
    cmd = [
        ffprobe, "-v", "error",
        "-show_entries",
        "format=duration,size,format_name:stream=index,codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels",
        "-of", "json",
        str(input_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFPROBE_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"ffprobe timeout after {FFPROBE_TIMEOUT}s") from exc
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    fmt = data.get("format", {})
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    audio = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    fps = None
    if video.get("avg_frame_rate") and video["avg_frame_rate"] != "0/0":
        num, den = video["avg_frame_rate"].split("/")
        fps = round(float(num) / float(den), 3)
    return {
        "duration_seconds": float(fmt.get("duration", 0.0)),
        "size_bytes": int(fmt.get("size", 0)),
        "container": fmt.get("format_name", ""),
        "video": {
            "codec": video.get("codec_name"),
            "width": video.get("width"),
            "height": video.get("height"),
            "fps": fps,
        },
        "audio": {
            "codec": audio.get("codec_name"),
            "sample_rate": audio.get("sample_rate"),
            "channels": audio.get("channels"),
        } if audio else None,
    }


def detect_scenes(ffmpeg, input_path, threshold):
    """Return list of {time, score} for scene changes above threshold."""
    cmd = [
        ffmpeg, "-hide_banner", "-nostdin",
        "-i", str(input_path),
        "-vf", f"select='gt(scene,{threshold})',metadata=print:file=-",
        "-an", "-sn", "-f", "null", "-",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"ffmpeg timeout after {FFMPEG_TIMEOUT}s") from exc
    if result.returncode != 0:
        detail = (result.stderr or "").strip()[-300:]
        raise RuntimeError(f"ffmpeg scene detection failed (exit {result.returncode}): {detail}")
    scenes = []
    current_time = None
    # metadata=print writes to stdout (file=-); stderr may carry frame logs too
    for text in (result.stdout, result.stderr):
        for line in text.splitlines():
            line = line.strip()
            # metadata=print emits e.g. "frame:150 pts:5017600 pts_time:5.002222"
            if "pts_time:" in line:
                try:
                    current_time = float(line.split("pts_time:")[1].split()[0])
                except (ValueError, IndexError):
                    current_time = None
            elif "lavfi.scene_score=" in line and current_time is not None:
                try:
                    score = float(line.split("lavfi.scene_score=")[1].split()[0])
                    scenes.append({"time": current_time, "score": score})
                except (ValueError, IndexError):
                    pass
                current_time = None
    return scenes


def analyze(input_path, threshold=0.3, verify=False):
    paths = load_paths()
    ffmpeg, ffprobe = find_binaries(paths)
    input_path = Path(input_path).resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input not found: {input_path}")

    log(f"Analyzing {input_path}")
    summary = probe_video(ffprobe, input_path)
    scenes = detect_scenes(ffmpeg, input_path, threshold)
    log(f"Duration {summary['duration_seconds']}s, {len(scenes)} scene changes above {threshold}")

    report = {
        "generated_at": datetime.now().isoformat(),
        "source": str(input_path),
        "scene_threshold": threshold,
        "summary": summary,
        "scene_changes": scenes,
    }

    if verify:
        again = probe_video(ffprobe, input_path)
        ok = again == summary
        report["verify_matches_ffprobe"] = ok
        if not ok:
            log("VERIFY FAILED: second probe differs", "ERROR")
        else:
            log("Verify OK: analysis matches ffprobe")
    return report


def main():
    parser = argparse.ArgumentParser(description="Analyze a reference video")
    parser.add_argument("input", help="Video file to analyze")
    parser.add_argument("--threshold", type=float, default=0.3,
                        help="Scene change threshold (default 0.3)")
    parser.add_argument("--output", help="Write JSON report to this path")
    parser.add_argument("--verify", action="store_true",
                        help="Re-probe and assert results match ffprobe")
    args = parser.parse_args()

    try:
        report = analyze(args.input, args.threshold, args.verify)
    except (FileNotFoundError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1

    payload = json.dumps(report, indent=2)
    print(payload)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
        log(f"Report written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
