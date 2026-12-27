#!/usr/bin/env python3
"""Select highlights from a reference video and emit an EDL.

Strategy:
- Detect scene changes with FFmpeg (see analyze_video.py).
- Build candidate segments: scene-bounded segments scored by the highest
  scene score inside them, or uniform segments when the video has no
  detectable scene changes.
- Greedily pick the highest-scoring segments that fit the target duration.
- Adjust the last picked segment so the total lands inside
  target +/- 0.5 seconds.

Output: EDL JSON with per-entry timestamps, duration, score and reason.
All processing is local.

Usage:
  select_highlights.py <input> [--target 30.0] [--threshold 0.3]
                       [--segment 10.0] [--output edl.json]
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_video  # noqa: E402

TOLERANCE = 0.5
MIN_SEGMENT = 0.5


def build_candidates(duration, scenes, segment_size):
    """Return list of {start, end, score, reason}."""
    if scenes:
        boundaries = [0.0] + [s["time"] for s in scenes if 0.0 < s["time"] < duration] + [duration]
        boundaries = sorted(set(boundaries))
        candidates = []
        for i in range(len(boundaries) - 1):
            start, end = boundaries[i], boundaries[i + 1]
            if end - start < MIN_SEGMENT:
                continue
            inside = [s["score"] for s in scenes if start < s["time"] <= end]
            score = max(inside) if inside else 0.0
            candidates.append({
                "start": round(start, 3),
                "end": round(end, 3),
                "score": round(score, 4),
                "reason": f"scene change score {score:.3f} pada {start:.2f}-{end:.2f} dtk",
            })
        if candidates:
            return candidates
    # uniform fallback
    candidates = []
    start = 0.0
    while start < duration - MIN_SEGMENT:
        end = min(start + segment_size, duration)
        if end - start < MIN_SEGMENT:
            break
        candidates.append({
            "start": round(start, 3),
            "end": round(end, 3),
            "score": 0.0,
            "reason": f"tidak ada scene change terdeteksi, sampling seragam {start:.2f}-{end:.2f} dtk",
        })
        start = end
    return candidates


def extend_picked(picked, target, duration, tolerance=TOLERANCE):
    """Extend picked segments chronologically into free gaps to reach target.

    Segments are sorted in place by start time. Each segment may only grow up
    to the next picked segment's start (or source duration for the last one),
    so segments never overlap and no picked segment gets shorter.
    Returns (picked, total_duration).
    """
    if not picked:
        return picked, 0.0
    picked.sort(key=lambda c: c["start"])
    total = sum(c["end"] - c["start"] for c in picked)
    need = target - total
    if need <= tolerance:
        return picked, total
    for i, seg in enumerate(picked):
        if need <= 1e-9:
            break
        next_start = picked[i + 1]["start"] if i + 1 < len(picked) else duration
        room = next_start - seg["end"]
        if room <= 1e-9:
            continue
        add = min(need, room)
        seg["end"] = round(seg["end"] + add, 3)
        need -= add
    total = sum(c["end"] - c["start"] for c in picked)
    return picked, total


def select_highlights(input_path, target=30.0, threshold=0.3, segment_size=10.0):
    paths = analyze_video.load_paths()
    ffmpeg, ffprobe = analyze_video.find_binaries(paths)
    input_path = Path(input_path).resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input not found: {input_path}")

    analyze_video.log(f"Selecting highlights from {input_path} targeting {target}s")
    summary = analyze_video.probe_video(ffprobe, input_path)
    duration = summary["duration_seconds"]
    scenes = analyze_video.detect_scenes(ffmpeg, input_path, threshold)

    candidates = build_candidates(duration, scenes, segment_size)
    if not candidates:
        raise RuntimeError("No candidate segments could be built")

    # greedy pick, highest score first, stable for equal scores
    ordered = sorted(candidates, key=lambda c: -c["score"])
    picked = []
    total = 0.0
    for cand in ordered:
        if total + (cand["end"] - cand["start"]) <= target + 1e-6:
            picked.append(dict(cand))
            total += cand["end"] - cand["start"]

    picked.sort(key=lambda c: c["start"])
    picked, total = extend_picked(picked, target, duration)
    entries = []
    for i, seg in enumerate(picked, 1):
        entries.append({
            "index": i,
            "source_start": seg["start"],
            "source_end": seg["end"],
            "duration": round(seg["end"] - seg["start"], 3),
            "score": seg["score"],
            "reason": seg["reason"],
        })

    in_window = abs(total - target) <= TOLERANCE
    edl = {
        "generated_at": datetime.now().isoformat(),
        "source": str(input_path),
        "source_duration": duration,
        "target_duration": target,
        "total_duration": round(total, 3),
        "tolerance": TOLERANCE,
        "within_tolerance": in_window,
        "scene_changes_detected": len(scenes),
        "entries": entries,
    }
    if not in_window:
        analyze_video.log(
            f"Total {total:.3f}s outside {target}+/-{TOLERANCE}s window", "WARN")
    return edl


def main():
    parser = argparse.ArgumentParser(description="Select highlights and emit EDL")
    parser.add_argument("input", help="Video file")
    parser.add_argument("--target", type=float, default=30.0,
                        help="Target total duration in seconds (default 30.0)")
    parser.add_argument("--threshold", type=float, default=0.3,
                        help="Scene change threshold (default 0.3)")
    parser.add_argument("--segment", type=float, default=10.0,
                        help="Uniform segment size when no scenes detected (default 10.0)")
    parser.add_argument("--output", help="Write EDL JSON to this path")
    args = parser.parse_args()

    try:
        edl = select_highlights(args.input, args.target, args.threshold, args.segment)
    except (FileNotFoundError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1

    payload = json.dumps(edl, indent=2)
    print(payload)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
        analyze_video.log(f"EDL written to {out}")
    return 0 if edl["within_tolerance"] else 2


if __name__ == "__main__":
    sys.exit(main())
