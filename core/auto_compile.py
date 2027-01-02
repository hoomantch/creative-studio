#!/usr/bin/env python3
"""Auto-compile a highlight reel from several videos.

Pipeline (all local, FFmpeg only):
1. Probe every input with FFprobe and scan frame scene scores with FFmpeg in
   one pass (high scores = scene cuts, low scores = motion/activity). A second
   single pass measures momentary loudness (EBU R128) when the video has audio.
2. Build scored candidate windows: each scene-bounded span is split into even
   windows of at most --segment seconds; a window is scored by its strongest
   scene cut, its relative motion activity, or its relative loudness
   (cheers, applause, speech peaks) -- whichever term dominates wins.
3. Greedily pick the highest-scoring windows across all inputs until the
   content budget is filled, capped per input (--max-share) so one long video
   cannot dominate a multi-video reel. Ties are spread across the timeline.
4. Merge adjacent picks, then extend picks into the unused gaps so the final
   reel (after transition overlaps) lands on the requested duration.
5. Normalize every pick to one canvas / fps / audio format, then join them
   with crossfade transitions and short fade-in / fade-out.

Works for one long video (e.g. 20 minutes -> 60 seconds) as well as many
shorter clips. Output is a single MP4 (default output/auto-compile-<hex>.mp4)
plus a JSON report on stdout. Logs go to stderr and logs/auto_compile.log.

Usage:
  auto_compile.py <video> [<video> ...] --target 30
                  [--threshold 0.3] [--segment 10] [--min-clip 1.0]
                  [--max-share 0.6] [--order score|source]
                  [--ratio auto|16:9|9:16|1:1]
                  [--transition fade|slide|...|none]
                  [--transition-duration 0.4] [--no-fades]
                  [--output out.mp4] [--edl edl.json] [--keep-work]
"""

import argparse
import json
import math
import re
import subprocess
import sys
import uuid
from bisect import bisect_right
from datetime import datetime
from pathlib import Path

CORE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CORE_DIR.parent
sys.path.insert(0, str(CORE_DIR))

import analyze_video  # noqa: E402
import video_tools as vt  # noqa: E402

LOG_FILE = PROJECT_ROOT / "logs" / "auto_compile.log"
TOLERANCE = 0.5
RENDER_TIMEOUT = 3600
MIN_WINDOW = 0.5       # shortest candidate window (matches select_highlights)
MOTION_WEIGHT = 0.85   # motion-only windows rank below a strong scene cut
AUDIO_WEIGHT = 0.9     # loud-audio windows (cheers, applause) rank above motion-only
AUDIO_FLOOR_DB = -95   # ebur128 reports ~-120 while warming up / unmeasured
TRANSITIONS = ["fade", "slide", "slideleft", "slideright", "slideup", "slidedown", "none"]
AUDIO_NORM = "loudnorm=I=-16:TP=-1.5:LRA=11"


def log(msg, level="INFO"):
    line = f"{datetime.now().isoformat()} [{level}] {msg}"
    print(line, file=sys.stderr)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


# --------------------------------------------------------------- planning --

def scan_frame_scores(ffmpeg, input_path):
    """Return [(time, score), ...] for every frame with a non-zero scene score.

    One FFmpeg pass: high scores mark scene cuts, low scores mark motion.
    """
    cmd = [
        ffmpeg, "-hide_banner", "-nostdin", "-i", str(input_path),
        "-vf", "select='gt(scene,0)',metadata=print:file=-",
        "-an", "-sn", "-f", "null", "-",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=RENDER_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"ffmpeg scene scan timeout after {RENDER_TIMEOUT}s") from exc
    if result.returncode != 0:
        detail = (result.stderr or "").strip()[-300:]
        raise RuntimeError(f"ffmpeg scene scan failed (exit {result.returncode}): {detail}")
    frames = []
    current_time = None
    for text in (result.stdout, result.stderr):
        for line in text.splitlines():
            line = line.strip()
            if "pts_time:" in line:
                try:
                    current_time = float(line.split("pts_time:")[1].split()[0])
                except (ValueError, IndexError):
                    current_time = None
            elif "lavfi.scene_score=" in line and current_time is not None:
                try:
                    frames.append((current_time,
                                   float(line.split("lavfi.scene_score=")[1].split()[0])))
                except (ValueError, IndexError):
                    pass
                current_time = None
    frames.sort(key=lambda x: x[0])
    return frames


def scan_audio_energy(ffmpeg, input_path):
    """Return [(time, lufs), ...] momentary loudness samples for one input.

    One FFmpeg pass: ebur128=metadata=1 attaches lavfi.r128.M to every audio
    frame and ametadata prints it. Samples at/below AUDIO_FLOOR_DB are filter
    warm-up or true silence and are dropped. Returns [] when the file has no
    audio stream or the pass fails, so scoring falls back to motion only.
    """
    cmd = [
        ffmpeg, "-hide_banner", "-nostdin", "-i", str(input_path),
        "-vn", "-sn", "-dn",
        "-af", "ebur128=metadata=1,ametadata=print:file=-",
        "-f", "null", "-",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=RENDER_TIMEOUT)
    except subprocess.TimeoutExpired:
        log(f"Audio scan timeout: {Path(input_path).name}", "WARN")
        return []
    except OSError as exc:
        log(f"Audio scan failed: {exc}", "WARN")
        return []
    if result.returncode != 0:
        detail = (result.stderr or "").strip()[-300:]
        log(f"Audio scan exit {result.returncode} ({Path(input_path).name}): {detail}",
            "WARN")
        return []
    samples = []
    current_time = None
    for text in (result.stdout, result.stderr):
        for line in text.splitlines():
            line = line.strip()
            if "pts_time:" in line:
                try:
                    current_time = float(line.split("pts_time:")[1].split()[0])
                except (ValueError, IndexError):
                    current_time = None
            elif "lavfi.r128.M=" in line and current_time is not None:
                try:
                    value = float(line.split("lavfi.r128.M=")[1].split()[0])
                except (ValueError, IndexError):
                    value = float("-inf")
                if math.isfinite(value) and value > AUDIO_FLOOR_DB:
                    samples.append((current_time, value))
                current_time = None
    return samples


def _even_windows(a, b, segment_size):
    """Split [a, b] into equal windows no longer than segment_size."""
    span = b - a
    n = max(1, math.ceil(span / segment_size - 1e-9))
    step = span / n
    out = []
    for k in range(n):
        start = a + step * k
        end = b if k == n - 1 else a + step * (k + 1)
        if end - start < MIN_WINDOW - 1e-9:
            continue
        out.append((round(start, 3), round(end, 3)))
    return out


def build_candidates(duration, frames, threshold, segment_size, audio=None):
    """Build scored windows from per-frame scene scores (+ optional loudness).

    windows follow scene cuts (splitting any long span into <= segment_size
    pieces) so both heavily edited and one-take footage yield pickable
    candidates. Each window's score = max(strongest cut inside,
    MOTION_WEIGHT * relative motion, AUDIO_WEIGHT * relative loudness).
    `audio` is an optional [(time, lufs), ...] list; loudness is normalised
    per source so loud moments (cheers, applause) can win windows on their own.
    """
    cuts = [(t, s) for t, s in frames if s >= threshold and 0.0 < t < duration]
    boundaries = sorted(set([0.0] + [t for t, _ in cuts] + [duration]))
    windows = []
    for a, b in zip(boundaries, boundaries[1:]):
        windows.extend(_even_windows(a, b, segment_size))
    if not windows:
        windows = _even_windows(0.0, duration, segment_size)
    if not windows:
        raise RuntimeError("video too short: no candidate windows")

    # frames and windows are both time-ordered: bucket frame scores per window
    motion = [0.0] * len(windows)
    fi = 0
    n_frames = len(frames)
    for wi, (start, end) in enumerate(windows):
        while fi < n_frames and frames[fi][0] < start:
            fi += 1
        j = fi
        total = 0.0
        count = 0
        while j < n_frames and frames[j][0] < end:
            total += frames[j][1]
            count += 1
            j += 1
        motion[wi] = total / count if count else 0.0

    # same bucketing for loudness: mean acoustic power per window (None = no data)
    n_windows = len(windows)
    power = [None] * n_windows
    if audio:
        samples = sorted(audio)
        sums = [0.0] * n_windows
        counts = [0] * n_windows
        si = 0
        n_audio = len(samples)
        for wi, (start, end) in enumerate(windows):
            while si < n_audio and samples[si][0] < start:
                si += 1
            j = si
            while j < n_audio and samples[j][0] < end:
                sums[wi] += 10.0 ** (samples[j][1] / 10.0)
                counts[wi] += 1
                j += 1
            if counts[wi]:
                power[wi] = sums[wi] / counts[wi]
        # samples beyond the last window boundary still belong to it
        last_end = windows[-1][1]
        k = 0
        while k < n_audio and samples[k][0] < last_end:
            k += 1
        for j2 in range(k, n_audio):
            counts[n_windows - 1] += 1
            sums[n_windows - 1] += 10.0 ** (samples[j2][1] / 10.0)
        if counts[n_windows - 1]:
            power[n_windows - 1] = sums[n_windows - 1] / counts[n_windows - 1]
    measured = [p for p in power if p is not None]
    p_min = min(measured) if measured else 0.0
    p_max = max(measured) if measured else 0.0

    max_motion = max(motion) if motion else 0.0
    candidates = []
    for wi, (start, end) in enumerate(windows):
        cut_score = 0.0
        for t, s in cuts:
            if start - 1e-9 <= t < end - 1e-9 and s > cut_score:
                cut_score = s
        m_rel = (motion[wi] / max_motion) if max_motion > 1e-9 else 0.0
        a_rel = 0.0
        if power[wi] is not None and p_max - p_min > 1e-12:
            a_rel = (power[wi] - p_min) / (p_max - p_min)
        score = round(max(cut_score, MOTION_WEIGHT * m_rel,
                          AUDIO_WEIGHT * a_rel), 4)
        audio_dominant = (AUDIO_WEIGHT * a_rel > cut_score
                          and AUDIO_WEIGHT * a_rel > MOTION_WEIGHT * m_rel
                          and a_rel > 0.05)
        if audio_dominant:
            reason = (f"audio menonjol relatif {a_rel:.2f} "
                      f"pada {start:.2f}-{end:.2f} dtk")
        elif cut_score > 0:
            reason = f"scene cut score {cut_score:.3f} pada {start:.2f}-{end:.2f} dtk"
        elif m_rel > 0:
            reason = f"aktivitas gerak relatif {m_rel:.2f} pada {start:.2f}-{end:.2f} dtk"
        else:
            reason = f"sampling seragam {start:.2f}-{end:.2f} dtk"
        candidates.append({
            "start": start,
            "end": end,
            "score": score,
            "reason": reason,
        })
    return candidates, [{"time": t, "score": s} for t, s in cuts]


def analyze_sources(inputs, threshold=0.3, segment_size=10.0):
    """Probe + score scenes/motion for every input and return source dicts."""
    paths = analyze_video.load_paths()
    ffmpeg, ffprobe = analyze_video.find_binaries(paths)
    sources = []
    for index, raw in enumerate(inputs):
        path = Path(raw).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Input not found: {raw}")
        log(f"Analyzing source {index + 1}/{len(inputs)}: {path}")
        summary = analyze_video.probe_video(ffprobe, path)
        frames = scan_frame_scores(ffmpeg, path)
        audio = scan_audio_energy(ffmpeg, path)
        candidates, scenes = build_candidates(
            summary["duration_seconds"], frames, threshold, segment_size,
            audio=audio)
        for cand in candidates:
            cand["source_index"] = index
            cand["source"] = str(path)
        sources.append({
            "index": index,
            "input": str(path),
            "summary": summary,
            "scenes": scenes,
            "candidates": candidates,
            "audio_samples": len(audio),
        })
        log(f"  duration={summary['duration_seconds']:.2f}s "
            f"cuts={len(scenes)} candidates={len(candidates)}")
    return sources


def _key(cand):
    return (cand["source_index"], round(cand["start"], 3))


def _spread_rank(pool):
    """Assign each candidate a tie-break rank spread across its source timeline.

    Equal-score picks (e.g. uniform/no-cut footage) are then taken from all
    over the video instead of only from the beginning (golden-ratio sequence).
    """
    by_source = {}
    for item in pool:
        by_source.setdefault(item["source_index"], []).append(item)
    golden = 0.6180339887498949
    for arr in by_source.values():
        arr.sort(key=lambda c: c["start"])
        m = len(arr)
        used = set()
        k = 0
        rank = 0
        while rank < m:
            pos = int(((k * golden) % 1.0) * m)
            while pos in used:
                pos = (pos + 1) % m
            used.add(pos)
            arr[pos]["_spread"] = rank
            rank += 1
            k += 1


def pick_candidates(sources, budget, max_share=0.6, min_clip=1.0):
    """Greedy pick of candidates fitting `budget`, capped per source.

    Pass 1 enforces the per-source share cap and min clip length; pass 2
    drops the cap; pass 3 also drops min length. Returns a new list.
    """
    pool = []
    for src in sources:
        for cand in src["candidates"]:
            dur = cand["end"] - cand["start"]
            if dur <= 0:
                continue
            item = dict(cand)
            item["duration"] = round(dur, 3)
            pool.append(item)
    _spread_rank(pool)
    ordered = sorted(pool, key=lambda c: (
        -c["score"], c.get("_spread", 0), c["source_index"], c["start"]))

    picked = []
    picked_keys = set()
    taken_per_source = {}
    total = 0.0
    n_sources = len(sources)
    cap = budget * max_share if n_sources > 1 and max_share < 1.0 else None

    def try_add(cand):
        nonlocal total
        k = _key(cand)
        if k in picked_keys:
            return False
        dur = cand["duration"]
        if total + dur > budget + 1e-6:
            return False
        picked.append(dict(cand))
        picked_keys.add(k)
        taken_per_source[cand["source_index"]] = (
            taken_per_source.get(cand["source_index"], 0.0) + dur)
        total += dur
        return True

    for cand in ordered:
        if cand["duration"] < min_clip - 1e-9:
            continue
        if cap is not None:
            used = taken_per_source.get(cand["source_index"], 0.0)
            if used + cand["duration"] > cap + 1e-6:
                continue
        try_add(cand)

    for cand in ordered:
        if total >= budget - 1e-6:
            break
        if cand["duration"] < min_clip - 1e-9:
            continue
        try_add(cand)

    for cand in ordered:
        if total >= budget - 1e-6:
            break
        try_add(cand)

    # Budget left over (e.g. target shorter than one window, or smaller than
    # every remaining window): trim the best unpicked window down to fit.
    remaining = budget - total
    if remaining > 0.25 and ordered:
        for cand in ordered:
            k = _key(cand)
            if k in picked_keys or cand["duration"] <= remaining + 1e-9:
                continue
            trimmed = dict(cand)
            trimmed["end"] = round(cand["start"] + remaining, 3)
            trimmed["duration"] = round(trimmed["end"] - trimmed["start"], 3)
            trimmed["reason"] = (f"{cand.get('reason', '')} "
                                 f"(dipotong {remaining:.2f} dtk)").strip()
            picked.append(trimmed)
            picked_keys.add(k)
            total += remaining
            break

    picked.sort(key=lambda c: (c["source_index"], c["start"]))
    return picked


def merge_adjacent(picked, eps=0.05):
    """Merge touching picks from the same source into one continuous clip."""
    groups = {}
    for cand in picked:
        groups.setdefault(cand["source_index"], []).append(dict(cand))
    merged = []
    for si in sorted(groups):
        segs = sorted(groups[si], key=lambda c: c["start"])
        cur = None
        for seg in segs:
            if cur is not None and abs(seg["start"] - cur["end"]) <= eps:
                cur["end"] = max(cur["end"], seg["end"])
                if seg["score"] > cur["score"]:
                    cur["score"] = seg["score"]
                    cur["reason"] = seg["reason"]
                continue
            if cur is not None:
                merged.append(cur)
            cur = seg
        if cur is not None:
            merged.append(cur)
    for seg in merged:
        seg["duration"] = round(seg["end"] - seg["start"], 3)
    return merged


def extend_picked(picked, target_total, sources):
    """Extend picks into unused gaps (never overlapping) up to target_total.

    Grows clip ends forward first, then clip starts backward into the gap
    before each pick, so clips at the end of a source can still grow.
    """
    total = sum(c["end"] - c["start"] for c in picked)
    need = target_total - total
    if need <= 1e-9 or not picked:
        return total
    by_source = {}
    for cand in picked:
        by_source.setdefault(cand["source_index"], []).append(cand)
    for direction in ("end", "start"):
        for si in sorted(by_source):
            if need <= 1e-9:
                break
            segs = sorted(by_source[si], key=lambda c: c["start"])
            src_dur = sources[si]["summary"]["duration_seconds"]
            for i, seg in enumerate(segs):
                if need <= 1e-9:
                    break
                if direction == "end":
                    limit = segs[i + 1]["start"] if i + 1 < len(segs) else src_dur
                    room = limit - seg["end"]
                    if room <= 1e-9:
                        continue
                    add = min(need, room)
                    seg["end"] = round(seg["end"] + add, 3)
                else:
                    limit = segs[i - 1]["end"] if i > 0 else 0.0
                    room = seg["start"] - limit
                    if room <= 1e-9:
                        continue
                    add = min(need, room)
                    seg["start"] = round(seg["start"] - add, 3)
                seg["duration"] = round(seg["end"] - seg["start"], 3)
                need -= add
    return sum(c["end"] - c["start"] for c in picked)


def plan_reel(sources, target, threshold=0.3, transition="fade",
              transition_duration=0.4, max_share=0.6, min_clip=1.0,
              order="score", tolerance=TOLERANCE):
    """Select, merge and extend picks so the final reel targets `target` seconds.

    Transition overlaps shorten the output by transition_duration per join,
    so the content budget is extended by that overlap before rendering.
    """
    picked = pick_candidates(sources, target, max_share, min_clip)
    if not picked:
        raise RuntimeError("No candidate segments could be built")
    picked = merge_adjacent(picked)

    # Match render_reel: a transition can never exceed half of the shortest clip.
    min_dur = min(c["end"] - c["start"] for c in picked)
    t = (min(transition_duration, max(0.0, min_dur / 2 - 0.05))
         if transition != "none" and len(picked) > 1 else 0.0)
    if t < 0.05:
        t = 0.0
    overlap = t * (len(picked) - 1)
    content_total = extend_picked(picked, target + overlap, sources)
    expected = content_total - overlap

    if order == "source":
        picked.sort(key=lambda c: (c["source_index"], c["start"]))
    else:
        picked.sort(key=lambda c: (-c["score"], c["source_index"], c["start"]))

    entries = []
    for i, seg in enumerate(picked, 1):
        entries.append({
            "index": i,
            "source_index": seg["source_index"],
            "source": seg["source"],
            "source_start": round(seg["start"], 3),
            "source_end": round(seg["end"], 3),
            "duration": round(seg["end"] - seg["start"], 3),
            "score": seg["score"],
            "reason": seg.get("reason", ""),
        })
    return {
        "entries": entries,
        "content_duration": round(content_total, 3),
        "overlap_duration": round(overlap, 3),
        "expected_duration": round(expected, 3),
        "within_tolerance": abs(expected - target) <= tolerance,
    }


# --------------------------------------------------------------- rendering --

def _canvas(sources, entries, ratio):
    if ratio != "auto":
        w, h = vt.RATIO_TARGETS[ratio]
    else:
        first = entries[0]["source_index"]
        v = sources[first]["summary"].get("video") or {}
        w, h = int(v.get("width") or 0), int(v.get("height") or 0)
        if w <= 0 or h <= 0:
            w, h = 1280, 720
    w -= w % 2
    h -= h % 2
    fps = (sources[entries[0]["source_index"]]["summary"].get("video") or {}).get("fps")
    try:
        fps = float(fps)
    except (TypeError, ValueError):
        fps = 0.0
    if not (1.0 <= fps <= 120.0):
        fps = 30.0
    return w, h, round(fps, 3)


def _normalize_cmd(ffmpeg, src, start, end, out, w, h, fps, has_audio):
    dur = max(0.05, end - start)
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=increase,"
          f"crop={w}:{h},setsar=1,fps={fps:g},format=yuv420p")
    cmd = [ffmpeg, "-y", "-ss", f"{start:.3f}", "-i", str(src)]
    if has_audio:
        cmd += ["-map", "0:v:0", "-map", "0:a:0"]
    else:
        cmd += ["-f", "lavfi", "-i",
                "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-map", "0:v:0", "-map", "1:a:0"]
    cmd += ["-af", f"{AUDIO_NORM},apad", "-t", f"{dur:.3f}", "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(out)]
    return cmd


def _run(cmd, what):
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=RENDER_TIMEOUT)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").splitlines()[-12:])
        raise RuntimeError(f"ffmpeg gagal ({what}):\n{tail}")


def _build_join_command(ffmpeg, clips, clip_durs, output, transition, t,
                        fade_in, fade_out):
    n = len(clips)
    if isinstance(transition, (list, tuple)):
        trans = [("slideleft" if x == "slide" else x) for x in transition]
        trans = [(x if x in TRANSITIONS else "fade") for x in trans]
        while len(trans) < n - 1:
            trans.append("fade")
        trans = trans[:max(0, n - 1)]
        any_x = any(x != "none" for x in trans)
    else:
        trans = [transition] * max(0, n - 1)
        any_x = transition != "none"
    total = sum(clip_durs) - (t * (n - 1) if any_x and n > 1 else 0.0)
    out_start = max(0.0, total - fade_out)
    fade_v = (f"fade=t=in:st=0:d={fade_in:g},fade=t=out:st={out_start:.3f}:d={fade_out:g}"
              if fade_in > 0 or fade_out > 0 else None)
    fade_a = (f"afade=t=in:st=0:d={fade_in:g},afade=t=out:st={out_start:.3f}:d={fade_out:g}"
              if fade_in > 0 or fade_out > 0 else None)

    fc = []
    cmd = [ffmpeg, "-y"]
    for c in clips:
        cmd += ["-i", str(c)]

    if any_x and n > 1:
        for i in range(n):
            fc.append(f"[{i}:v]settb=AVTB,format=yuv420p[v{i}]")
            fc.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}]")
        offsets = []
        acc = clip_durs[0]
        for k in range(1, n):
            offsets.append(acc - t)
            acc = acc - t + clip_durs[k]
        vchain = "[v0]"
        achain = "[a0]"
        for k in range(1, n):
            last = (k == n - 1)
            vout = "vx" if last else f"vx{k}"
            aout = "ax" if last else f"ax{k}"
            fc.append(f"{vchain}[v{k}]xfade=transition={trans[k - 1]}"
                      f":duration={t:.3f}:offset={offsets[k - 1]:.3f}[{vout}]")
            fc.append(f"{achain}[a{k}]acrossfade=d={t:.3f}[{aout}]")
            vchain = f"[{vout}]"
            achain = f"[{aout}]"
        tail = []
        if fade_v:
            tail.append(f"{vchain}{fade_v}[vout]")
            tail.append(f"{achain}{fade_a}[aout]")
        else:
            tail.append(f"{vchain}null[vout]")
            tail.append(f"{achain}anull[aout]")
        fc += tail
    elif n > 1:
        pairs = "".join(f"[{i}:v][{i}:a]" for i in range(n))
        fc.append(f"{pairs}concat=n={n}:v=1:a=1[vc][ac]")
        if fade_v:
            fc.append(f"[vc]{fade_v}[vout]")
            fc.append(f"[ac]{fade_a}[aout]")
        else:
            fc.append("[vc]null[vout]")
            fc.append("[ac]anull[aout]")
    else:
        if fade_v:
            fc.append(f"[0:v]{fade_v}[vout]")
            fc.append(f"[0:a]{fade_a}[aout]")
        else:
            fc.append("[0:v]null[vout]")
            fc.append("[0:a]anull[aout]")

    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(output)]
    return cmd


def render_reel(sources, entries, output_path, transition="fade",
                transition_duration=0.4, ratio="auto", fades=True,
                keep_work=False):
    """Normalize each entry, join with transitions/fades, return duration."""
    paths = analyze_video.load_paths()
    ffmpeg, ffprobe = analyze_video.find_binaries(paths)
    trans_list = None
    if isinstance(transition, (list, tuple)):
        trans_list = [("slideleft" if x == "slide" else x) for x in transition]
        for x in trans_list:
            if x not in TRANSITIONS:
                raise ValueError(f"transisi tidak dikenal: {x} (pakai {TRANSITIONS})")
        transition = next((x for x in trans_list if x != "none"), "fade")
    else:
        if transition not in TRANSITIONS:
            raise ValueError(f"transisi tidak dikenal: {transition} (pakai {TRANSITIONS})")
        if transition == "slide":
            transition = "slideleft"
    # 'slide'/'slideleft' etc. are kept as given; 'slide' alias handled above.

    w, h, fps = _canvas(sources, entries, ratio)
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    work_dir = (PROJECT_ROOT / "output" / ".work" /
                f"compile-{uuid.uuid4().hex[:8]}")
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        clips = []
        clip_durs = []
        for i, entry in enumerate(entries, 1):
            src = sources[entry["source_index"]]
            has_audio = bool((src["summary"].get("audio") or {}).get("codec"))
            out = work_dir / f"seg-{i:03d}.mp4"
            cmd = _normalize_cmd(
                ffmpeg, entry["source"], entry["source_start"], entry["source_end"],
                out, w, h, fps, has_audio)
            _run(cmd, f"normalisasi segmen {i}")
            dur, _, _, _ = vt._probe_media(out, paths)
            if dur <= 0:
                raise RuntimeError(f"segmen {i} kosong setelah normalisasi")
            clips.append(out)
            clip_durs.append(dur)

        n = len(clips)
        t = min(transition_duration, max(0.0, min(clip_durs) / 2 - 0.05)) \
            if transition != "none" and n > 1 else 0.0
        if t < 0.05:
            t = 0.0
            transition = "none"
        total = sum(clip_durs) - t * (n - 1)
        fade_in = min(0.3, total * 0.08) if fades else 0.0
        fade_out = min(0.4, total * 0.10) if fades else 0.0
        if t > 0:
            join_trans = trans_list if trans_list else transition
        else:
            join_trans = (["none"] * max(0, n - 1)) if trans_list else "none"
        join_cmd = _build_join_command(
            ffmpeg, clips, clip_durs, output_path,
            join_trans, t, fade_in, fade_out)
        _run(join_cmd, "penggabungan akhir")
        if not output_path.is_file() or output_path.stat().st_size < 1024:
            raise RuntimeError("output akhir kosong atau terlalu kecil")
        dur, _, out_w, out_h = vt._probe_media(output_path, paths)
        return {
            "duration": round(dur, 3),
            "width": out_w,
            "height": out_h,
            "transition": transition,
            "transition_duration": round(t, 3),
            "clips": n,
        }
    finally:
        if not keep_work:
            import shutil
            shutil.rmtree(work_dir, ignore_errors=True)


# -------------------------------------------------------------------- CLI --

def compile_reel(inputs, target=30.0, threshold=0.3, segment_size=10.0,
                 min_clip=1.0, max_share=0.6, order="score", ratio="auto",
                 transition="fade", transition_duration=0.4, fades=True,
                 output=None, edl_path=None, keep_work=False, plan_only=False):
    if not inputs:
        raise ValueError("butuh minimal satu input video")
    if target <= 0:
        raise ValueError("target harus lebih dari 0 detik")
    if not (0.0 <= threshold <= 1.0):
        raise ValueError("threshold harus di antara 0 dan 1")
    if segment_size < 0.5:
        raise ValueError("segment minimal 0.5 detik")
    if not (0.2 <= min_clip <= 60.0):
        raise ValueError("min-clip harus di antara 0.2 dan 60 detik")
    if not (0.05 <= max_share <= 1.0):
        raise ValueError("max-share harus di antara 0.05 dan 1")
    trans_check = transition if isinstance(transition, (list, tuple)) else [transition]
    for _x in trans_check:
        if _x not in TRANSITIONS:
            raise ValueError(f"transisi tidak dikenal: {_x}")
    if transition != "none" and not (0.05 <= transition_duration <= 2.0):
        raise ValueError("transition-duration harus di antara 0.05 dan 2 detik")
    if ratio not in ("auto", "16:9", "9:16", "1:1"):
        raise ValueError("ratio harus auto, 16:9, 9:16, atau 1:1")
    if order not in ("score", "source"):
        raise ValueError("order harus score atau source")

    sources = analyze_sources(inputs, threshold, segment_size)
    if plan_only:
        plan = plan_reel(sources, target, transition="none",
                         max_share=max_share, min_clip=min_clip, order=order)
        return {**plan, "target_duration": target, "tolerance": TOLERANCE,
                "source_count": len(sources)}
    plan = plan_reel(sources, target, threshold=threshold, transition=transition,
                     transition_duration=transition_duration, max_share=max_share,
                     min_clip=min_clip, order=order)
    output_path = (Path(output).resolve() if output else
                   PROJECT_ROOT / "output" / f"auto-compile-{uuid.uuid4().hex[:8]}.mp4")
    log(f"Rendering {len(plan['entries'])} highlight(s) -> {output_path}")
    info = render_reel(sources, plan["entries"], output_path,
                       transition=transition,
                       transition_duration=transition_duration,
                       ratio=ratio, fades=fades, keep_work=keep_work)

    result = {
        "output": str(output_path),
        "source_count": len(sources),
        "target_duration": target,
        "duration": info["duration"],
        "expected_duration": plan["expected_duration"],
        "content_duration": plan["content_duration"],
        "overlap_duration": plan["overlap_duration"],
        "within_tolerance": abs(info["duration"] - target) <= TOLERANCE,
        "tolerance": TOLERANCE,
        "width": info["width"],
        "height": info["height"],
        "transition": info["transition"],
        "transition_duration": info["transition_duration"],
        "clips": info["clips"],
        "entries": plan["entries"],
    }
    if edl_path:
        edl = Path(edl_path)
        edl.parent.mkdir(parents=True, exist_ok=True)
        edl.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        result["edl"] = str(edl)
    if not result["within_tolerance"]:
        log(f"Durasi akhir {info['duration']:.2f}s di luar target "
            f"{target}+/-{TOLERANCE}s (sumber mungkin kurang panjang)", "WARN")
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Pilih momen terbaik dari beberapa video dan gabung jadi satu klip.")
    parser.add_argument("inputs", nargs="+", help="Video sumber (lebih dari satu diperbolehkan)")
    parser.add_argument("--target", type=float, default=30.0,
                        help="Durasi akhir yang diinginkan dalam detik (default 30)")
    parser.add_argument("--threshold", type=float, default=0.3,
                        help="Ambang deteksi scene 0-1 (default 0.3)")
    parser.add_argument("--segment", type=float, default=10.0,
                        help="Ukuran segmen seragam bila tak ada scene (default 10)")
    parser.add_argument("--min-clip", type=float, default=1.0,
                        help="Panjang minimal satu potongan (default 1.0 detik)")
    parser.add_argument("--max-share", type=float, default=0.6,
                        help="Porsi maksimal satu video terhadap target (default 0.6)")
    parser.add_argument("--order", choices=["score", "source"], default="score",
                        help="Urutan hasil: skor tertinggi dulu atau urut sumber (default score)")
    parser.add_argument("--ratio", choices=["auto", "16:9", "9:16", "1:1"], default="auto",
                        help="Rasio kanvas hasil; auto = ikut video pertama terpilih")
    parser.add_argument("--transition", choices=TRANSITIONS, default="fade",
                        help="Transisi antar potongan (default fade; none = potong langsung)")
    parser.add_argument("--transitions", default="",
                        help="Transisi per-join dipisah koma, mis. fade,slide,none")
    parser.add_argument("--transition-duration", type=float, default=0.4,
                        help="Durasi transisi dalam detik (default 0.4)")
    parser.add_argument("--no-fades", action="store_true",
                        help="Matikan fade-in di awal dan fade-out di akhir")
    parser.add_argument("--output", help="File hasil (default output/auto-compile-<hex>.mp4)")
    parser.add_argument("--plan-only", action="store_true",
                        help="Tulis rancangan potongan ke stdout tanpa merender video")
    parser.add_argument("--edl", help="Simpan laporan EDL JSON ke path ini")
    parser.add_argument("--keep-work", action="store_true",
                        help="Jangan hapus folder kerja output/.work/compile-*")
    args = parser.parse_args()

    try:
        result = compile_reel(
            args.inputs, target=args.target, threshold=args.threshold,
            segment_size=args.segment, min_clip=args.min_clip,
            max_share=args.max_share, order=args.order, ratio=args.ratio,
            transition=([x.strip() for x in args.transitions.split(",") if x.strip()]
                        if args.transitions else args.transition),
            transition_duration=args.transition_duration,
            fades=not args.no_fades, output=args.output, edl_path=args.edl,
            keep_work=args.keep_work, plan_only=args.plan_only)
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        log(str(exc), "ERROR")
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
