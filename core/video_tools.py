#!/usr/bin/env python3
"""Video tools for Creative Studio using FFmpeg."""

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
PATHS_FILE = PROJECT_ROOT / "core" / "paths.json"
LOG_FILE = PROJECT_ROOT / "logs" / "video_tools.log"
FFPROBE_TIMEOUT = 60
FFMPEG_TIMEOUT = 3600
MANUAL_TIMELINE_FPS = 30
# 30 fps: 0 = hard cut; 9/15/24 frames = 0.3/0.5/0.8 s dissolves.
MANUAL_TRANSITION_FRAMES = (0, 9, 15, 24)
# xfade transition names verified against the bundled FFmpeg 9.1 build;
# "fade" is the default when transition_in_style is missing (backward compatible).
MANUAL_TRANSITION_STYLES = ("fade", "fadeblack", "fadewhite", "wipeleft", "slideleft", "circlecrop")

def load_paths():
    with open(PATHS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def log(msg, level="INFO"):
    timestamp = datetime.now().isoformat()
    line = f"{timestamp} [{level}] {msg}"
    print(line)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def get_ffmpeg_path(paths):
    """Find FFmpeg executable in the project."""
    ffmpeg_dir = Path(paths["core_dir"]) / "ffmpeg"
    for exe in ffmpeg_dir.rglob("ffmpeg.exe"):
        return str(exe)
    raise FileNotFoundError("FFmpeg not found in core/ffmpeg")

def get_ffprobe_path(paths):
    """Find FFprobe executable in the project."""
    ffmpeg_dir = Path(paths["core_dir"]) / "ffmpeg"
    for exe in ffmpeg_dir.rglob("ffprobe.exe"):
        return str(exe)
    raise FileNotFoundError("FFprobe not found in core/ffmpeg")

# ---------------------------------------------------------------------------
# Video op registry (backend engine capabilities for the Video UI screen)
# ---------------------------------------------------------------------------

# Re-encode settings for ops that rebuild the stream (matches create_clip).
ENC_ARGS = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k"]

# Explicit font: this FFmpeg build has broken fontconfig, so drawtext must
# receive a fontfile (verified empirically on FFmpeg 9.1 essentials).
DEFAULT_FONTFILE = "C:/Windows/Fonts/arial.ttf"

RATIO_TARGETS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}


def _probe_media(path, paths=None):
    """Return (duration_seconds, has_audio, width, height) for a media file."""
    paths = paths or load_paths()
    ffprobe = get_ffprobe_path(paths)
    cmd = [ffprobe, "-v", "quiet", "-print_format", "json",
           "-show_format", "-show_streams", str(path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=FFPROBE_TIMEOUT)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe gagal untuk {path}: {proc.stderr.strip()[:200]}")
    data = json.loads(proc.stdout)
    fmt = data.get("format", {})
    dur = float(fmt.get("duration", 0) or 0)
    streams = data.get("streams", [])
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    width = height = 0
    for s in streams:
        if s.get("codec_type") == "video":
            width = int(s.get("width", 0) or 0)
            height = int(s.get("height", 0) or 0)
            break
    return dur, has_audio, width, height


def _parse_transition_frames(value, index):
    if value is None or value == "":
        return 0
    if isinstance(value, bool):
        raise ValueError(f"Potongan {index}: transisi tidak didukung")
    if isinstance(value, int):
        frames = value
    elif isinstance(value, float) and value.is_integer():
        frames = int(value)
    elif isinstance(value, str) and value.strip().lstrip("-").isdigit():
        frames = int(value.strip())
    else:
        raise ValueError(f"Potongan {index}: transisi tidak didukung")
    if frames not in MANUAL_TRANSITION_FRAMES:
        raise ValueError(f"Potongan {index}: transisi tidak didukung")
    return frames


def _parse_transition_style(value, index):
    if value is None or value == "":
        return "fade"
    if not isinstance(value, str):
        raise ValueError(f"Potongan {index}: jenis transisi tidak didukung")
    style = value.strip().lower()
    if style not in MANUAL_TRANSITION_STYLES:
        raise ValueError(f"Potongan {index}: jenis transisi tidak didukung")
    return style


def _parse_text_tracks(raw, total_duration):
    """Normalize the optional 'text_tracks' overlay list: {text,start,end}
    on the export timeline. Empty list is omitted from the normalized EDL."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > 50:
        raise ValueError("EDL maksimal berisi 50 teks")
    tracks = []
    for index, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            raise ValueError(f"Teks {index}: format tidak valid")
        text = str(item.get("text") or "").strip()
        if not text or len(text) > 500:
            raise ValueError(f"Teks {index}: teks kosong atau terlalu panjang")
        try:
            start = float(item.get("start"))
            end = float(item.get("end"))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Teks {index}: waktu harus berupa angka") from exc
        if not (math.isfinite(start) and math.isfinite(end)) or start < 0 or end <= start:
            raise ValueError(f"Teks {index}: rentang waktu tidak valid")
        if total_duration > 0 and end > total_duration + 0.001:
            raise ValueError(f"Teks {index}: rentang melampaui durasi timeline")
        tracks.append({
            "text": text,
            "start": round(start, 3),
            "end": round(min(end, total_duration), 3),
        })
    return tracks


def _manual_timeline_plan(entries):
    # Each clip keeps at least one frame; a dissolve overlaps at most half of either neighbor.
    fps = MANUAL_TIMELINE_FPS
    frames = [
        max(1, int(math.floor(float(entry["duration"]) * fps + 0.5)))
        for entry in entries
    ]
    overlaps = [0]
    for index in range(1, len(entries)):
        requested = int(entries[index].get("transition_in_frames") or 0)
        overlap = min(requested, min(frames[index - 1], frames[index]) // 2)
        overlaps.append(overlap if requested else 0)
    return frames, overlaps


def validate_manual_edl(edl, project_root=None):
    """Validate and normalize a manual timeline EDL without starting FFmpeg."""
    if not isinstance(edl, dict) or edl.get("schema_version") != 1:
        raise ValueError("EDL harus berupa objek schema_version 1")
    if edl.get("type") != "manual_timeline":
        raise ValueError("Jenis EDL tidak didukung")
    raw_entries = edl.get("entries")
    if not isinstance(raw_entries, list) or not 1 <= len(raw_entries) <= 100:
        raise ValueError("EDL harus berisi 1–100 potongan")

    root = Path(project_root or PROJECT_ROOT).resolve()
    sources = []
    entries = []
    total_duration = 0.0
    for index, item in enumerate(raw_entries, 1):
        if not isinstance(item, dict):
            raise ValueError(f"Potongan {index}: format tidak valid")
        raw_source = str(item.get("source") or "").strip()
        if not raw_source or len(raw_source) > 4096:
            raise ValueError(f"Potongan {index}: sumber video tidak valid")
        candidate = Path(raw_source.replace("\\", "/"))
        candidate = (candidate if candidate.is_absolute() else root / candidate).resolve()
        try:
            source = candidate.relative_to(root).as_posix()
        except ValueError as exc:
            raise ValueError(f"Potongan {index}: sumber berada di luar proyek") from exc
        if not candidate.is_file():
            raise ValueError(f"Potongan {index}: video tidak ditemukan: {source}")
        if source not in sources:
            if len(sources) >= 20:
                raise ValueError("EDL maksimal memakai 20 video sumber")
            sources.append(source)
        try:
            start = float(item.get("source_start"))
            end = float(item.get("source_end"))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Potongan {index}: waktu In/Out harus berupa angka") from exc
        if not (math.isfinite(start) and math.isfinite(end)) or start < 0 or end <= start:
            raise ValueError(f"Potongan {index}: waktu In/Out tidak valid")
        duration = end - start
        total_duration += duration
        if duration > 7200 or total_duration > 7200:
            raise ValueError("Durasi total EDL maksimal 7200 detik")
        entries.append({
            "index": index,
            "order": index,
            "source_index": sources.index(source),
            "source": source,
            "source_start": round(start, 3),
            "source_end": round(end, 3),
            "duration": round(duration, 3),
            "transition_in_frames": _parse_transition_frames(
                item.get("transition_in_frames"), index
            ),
            "transition_in_style": _parse_transition_style(
                item.get("transition_in_style"), index
            ),
        })

    project = str(edl.get("project") or "umum").strip()[:100] or "umum"
    text_tracks = _parse_text_tracks(edl.get("text_tracks"), total_duration)
    normalized = {
        "schema_version": 1,
        "type": "manual_timeline",
        "project": project,
        "sources": sources,
        "entries": entries,
        "total_duration": round(total_duration, 3),
    }
    if text_tracks:
        normalized["text_tracks"] = text_tracks
    if len(sources) == 1:
        normalized["source"] = sources[0]
    return normalized


def build_manual_edl_command(edl, output_path, paths=None, project_root=None):
    """Build a deterministic FFmpeg command for validated manual EDL cuts."""
    paths = paths or load_paths()
    root = Path(project_root or PROJECT_ROOT).resolve()
    normalized = validate_manual_edl(edl, root)
    source_paths = [root / source for source in normalized["sources"]]
    probes = {}
    for source, path in zip(normalized["sources"], source_paths):
        duration, has_audio, width, height = _probe_media(path, paths)
        if width < 2 or height < 2 or not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"Video sumber tidak memiliki durasi/dimensi valid: {source}")
        probes[source] = (duration, has_audio, width, height)
    for entry in normalized["entries"]:
        duration, _, _, _ = probes[entry["source"]]
        if entry["source_end"] > duration + 0.05:
            raise ValueError(
                f"Potongan {entry['index']}: Out melebihi durasi sumber ({duration:.3f} detik)"
            )

    width = probes[normalized["entries"][0]["source"]][2] & ~1
    height = probes[normalized["entries"][0]["source"]][3] & ~1
    if width < 2 or height < 2:
        raise ValueError("Resolusi video sumber tidak valid untuk ekspor")

    inputs = []
    for path in source_paths:
        inputs.extend(["-i", str(path)])
    graph = []
    frames, overlaps = _manual_timeline_plan(normalized["entries"])
    has_transitions = any(overlaps[1:])
    fps = MANUAL_TIMELINE_FPS
    for index, entry in enumerate(normalized["entries"]):
        source_index = entry["source_index"]
        start = f"{entry['source_start']:.3f}".rstrip("0").rstrip(".")
        end = f"{entry['source_end']:.3f}".rstrip("0").rstrip(".")
        if not has_transitions:
            graph.append(
                f"[{source_index}:v:0]trim=start={start}:end={end},setpts=PTS-STARTPTS,"
                f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v{index}]"
            )
            if probes[entry["source"]][1]:
                graph.append(
                    f"[{source_index}:a:0]atrim=start={start}:end={end},"
                    f"asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo[a{index}]"
                )
            else:
                graph.append(
                    f"anullsrc=sample_rate=48000:channel_layout=stereo,"
                    f"atrim=duration={entry['duration']:.3f},asetpts=PTS-STARTPTS[a{index}]"
                )
            continue
        # xfade needs equal frame rate and timebase, so each clip is fixed at 30 fps
        # with a 1/30 timebase; tpad guarantees the requested frame count.
        sample_count = 48000 * frames[index] // fps
        graph.append(
            f"[{source_index}:v:0]trim=start={start}:end={end},setpts=PTS-STARTPTS,"
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},settb=1/{fps},"
            f"tpad=stop_mode=clone:stop_duration=2,trim=end_frame={frames[index]},"
            f"setpts=PTS-STARTPTS,format=yuv420p[v{index}]"
        )
        if probes[entry["source"]][1]:
            graph.append(
                f"[{source_index}:a:0]atrim=start={start}:end={end},"
                f"asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
                f"apad,atrim=end_sample={sample_count},asetpts=PTS-STARTPTS[a{index}]"
            )
        else:
            graph.append(
                f"anullsrc=sample_rate=48000:channel_layout=stereo,"
                f"atrim=end_sample={sample_count},asetpts=PTS-STARTPTS[a{index}]"
            )
    if len(normalized["entries"]) == 1:
        video_map, audio_map = "[v0]", "[a0]"
    elif not has_transitions:
        concat_inputs = "".join(f"[v{i}][a{i}]" for i in range(len(normalized["entries"])))
        graph.append(
            f"{concat_inputs}concat=n={len(normalized['entries'])}:v=1:a=1[vout][aout]"
        )
        video_map, audio_map = "[vout]", "[aout]"
    else:
        acc_video, acc_audio, acc_frames = "[v0]", "[a0]", frames[0]
        for index in range(1, len(normalized["entries"])):
            overlap = overlaps[index]
            if overlap:
                duration = f"{overlap / fps:.6f}"
                offset = f"{(acc_frames - overlap) / fps:.6f}"
                style = normalized["entries"][index].get("transition_in_style") or "fade"
                graph.append(
                    f"{acc_video}[v{index}]xfade=transition={style}:"
                    f"duration={duration}:offset={offset}[vx{index}]"
                )
                graph.append(
                    f"{acc_audio}[a{index}]acrossfade=d={duration}[ax{index}]"
                )
                acc_frames += frames[index] - overlap
            else:
                graph.append(f"{acc_video}[v{index}]concat=n=2:v=1:a=0[vx{index}]")
                graph.append(f"{acc_audio}[a{index}]concat=n=2:v=0:a=1[ax{index}]")
                acc_frames += frames[index]
            graph.append(
                f"[vx{index}]fps={fps},settb=1/{fps},setpts=PTS-STARTPTS[vn{index}]"
            )
            acc_video, acc_audio = f"[vn{index}]", f"[ax{index}]"
        video_map, audio_map = acc_video, acc_audio

    output = Path(output_path).resolve()
    output_root = (root / "output").resolve()
    try:
        output.relative_to(output_root)
    except ValueError as exc:
        raise ValueError("Output render EDL harus berada di folder output proyek") from exc
    if output.suffix.lower() != ".mp4":
        raise ValueError("Output render EDL harus berupa file .mp4")
    if output in source_paths:
        raise ValueError("Output render EDL tidak boleh menimpa video sumber")
    if output.exists():
        raise ValueError(f"Output render EDL sudah ada: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)

    # Burn text overlays: one drawtext per track, gated by enable=between().
    # The render subprocess inherits the caller's cwd (unlike ops which run
    # in .work), so textfile paths are absolute and escaped.
    text_tracks = normalized.get("text_tracks") or []
    if text_tracks:
        work_dir = output.parent / ".work"
        work_dir.mkdir(parents=True, exist_ok=True)
        fontsize = max(24, int(height * 0.05))
        margin = max(16, int(height * 0.04))
        prev = video_map
        for track_index, track in enumerate(text_tracks):
            txt = work_dir / f"vt-text-{uuid.uuid4().hex[:8]}.txt"
            txt.write_text(track["text"], encoding="utf-8")
            graph.append(
                f"{prev}drawtext=fontfile={_path_escape(DEFAULT_FONTFILE)}:"
                f"textfile={_path_escape(txt)}:expansion=none:fontsize={fontsize}"
                f":fontcolor=white:box=1:boxcolor=black@0.5"
                f":x=(w-text_w)/2:y=h-text_h-{margin}"
                f":enable='between(t,{track['start']:.3f},{track['end']:.3f})'"
                f"[vt{track_index}]"
            )
            prev = f"[vt{track_index}]"
        video_map = prev

    command = [
        get_ffmpeg_path(paths), "-n", *inputs,
        "-filter_complex", ";".join(graph),
        "-map", video_map, "-map", audio_map,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(output),
    ]
    return command


def render_manual_edl(manifest_path, output_path, paths=None):
    """Render one manual timeline EDL to an MP4; callers decide when to run it."""
    with open(manifest_path, "r", encoding="utf-8") as f:
        edl = json.load(f)
    command = build_manual_edl_command(edl, output_path, paths)
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"FFmpeg timeout setelah {FFMPEG_TIMEOUT} detik") from exc
    output = Path(output_path).resolve()
    if result.returncode != 0 or not output.is_file():
        tail = "\n".join((result.stderr or "").splitlines()[-12:])
        raise RuntimeError(f"Render EDL gagal:\n{tail or f'kode keluar {result.returncode}'}")
    try:
        duration = _probe_media(output, paths)[0]
    except Exception:
        duration = 0.0
    return {"output": str(output), "duration": duration, "entries": len(edl.get("entries", []))}


def _atempo_chain(factor):
    """Chain atempo filters covering [0.5, 100]; split factors below 0.5."""
    filters = []
    f = float(factor)
    while f < 0.5:
        filters.append("atempo=0.5")
        f /= 0.5
    if abs(f - 1.0) > 1e-6:
        filters.append(f"atempo={f:g}")
    if not filters:
        filters.append("atempo=1")
    return ",".join(filters)


def _graph_escape(s):
    """Escape a value for use as an ffmpeg filter-graph option value.

    Rules verified on FFmpeg 9.1: wrap in single quotes; inside, '\\' -> '\\\\',
    ':' -> '\\:', quote close-reopen '\\'', '{' -> '\\{', '}' -> '\\}'."""
    out = []
    for ch in str(s):
        if ch == "\\":
            out.append("\\\\")
        elif ch == "'":
            out.append("'\\''")
        elif ch == ":":
            out.append("\\:")
        elif ch == "{":
            out.append("\\{")
        elif ch == "}":
            out.append("\\}")
        else:
            out.append(ch)
    return "'" + "".join(out) + "'"


def _path_escape(p):
    """Escape a filesystem path for filter-graph option values: 'C\\:/dir/file'.

    The single quotes are required: an unquoted 'C\\:/...' makes FFmpeg's
    filter option parser split at the wrong place (verified on FFmpeg 9.1)."""
    return "'" + str(Path(p).as_posix()).replace(":", "\\:") + "'"


# --- op builders -------------------------------------------------------------
# Each builder returns (cmd_args, temp_files) where cmd_args is the full argv
# (ffmpeg first) and temp_files are paths to delete afterwards.


def _op_speed(inputs, params, output_path, paths, work_dir):
    factor = float(params["factor"])
    if params.get("ramp"):
        # Speed ramp: laju naik/turun linear dari factor ke factor_end selama
        # durasi input. Waktu keluaran = integral dt / laju(t)
        #   = D / (b - a) * ln((a + (b - a) * t / D) / a)     (a = factor, b = factor_end)
        # Nyatakan dalam PTS (T = PTS dalam detik; log = ln di ekspresi ffmpeg).
        factor_end = float(params["factor_end"])
        dur = _probe_media(inputs[0], paths)[0]
        if dur <= 0:
            raise ValueError("speed: durasi input tidak diketahui untuk speed ramp")
        span = factor_end - factor
        expr = (f"{dur:.10g}*log(({factor:.10g}+({span:.10g})*T/{dur:.10g})/{factor:.10g})"
                f"/({span:.10g})/TB")
        # atempo tak bisa melengkung; pakai laju tetap = rata-rata logaritmik
        # (b - a) / ln(b / a) agar durasi audio sama dengan durasi video ramp.
        avg = span / math.log(factor_end / factor)
        cmd = [paths["ffmpeg"], "-y"]
        for p in inputs:
            cmd += ["-i", str(p)]
        cmd += ["-map", "0:v:0", "-map", "0:a?",
                "-vf", f"setpts={expr}",
                "-af", _atempo_chain(avg)]
        cmd += ENC_ARGS + [str(output_path)]
        return cmd, []
    cmd = [paths["ffmpeg"], "-y"]
    for p in inputs:
        cmd += ["-i", str(p)]
    cmd += ["-map", "0:v:0", "-map", "0:a?",
            "-vf", f"setpts=PTS/{factor:g}",
            "-af", _atempo_chain(factor)]
    cmd += ENC_ARGS + [str(output_path)]
    return cmd, []


def _op_transition(inputs, params, output_path, paths, work_dir):
    t = float(params.get("duration", 0.5))
    trans = str(params.get("type", "fade"))
    # This FFmpeg build's xfade has no bare 'slide'; map it to 'slideleft'.
    if trans == "slide":
        trans = "slideleft"
    durs = [_probe_media(p, paths)[0] for p in inputs]
    _, first_has_audio, w0, h0 = _probe_media(inputs[0], paths)
    fps0 = 25.0
    try:
        r = subprocess.run([paths["ffprobe"], "-v", "quiet", "-print_format", "json",
                            "-show_streams", str(inputs[0])],
                           capture_output=True, text=True, timeout=FFPROBE_TIMEOUT)
        for s in json.loads(r.stdout)["streams"]:
            if s.get("codec_type") == "video":
                num, den = s.get("avg_frame_rate", "0/0").split("/")
                if float(den or 1) > 0:
                    fps0 = float(num) / float(den)
                break
    except Exception:
        pass

    if min(durs) <= t:
        raise ValueError(f"durasi transisi {t}s >= durasi klip terpendek {min(durs):.2f}s")

    norm = f"scale={w0}:{h0},setsar=1,fps={fps0:g},settb=AVTB,format=yuv420p"
    fc = []
    for i in range(len(inputs)):
        fc.append(f"[{i}:v]{norm}[v{i}]")
    offsets = []
    acc = durs[0]
    for k in range(1, len(inputs)):
        offsets.append(acc - t)
        acc = acc - t + durs[k]
    chain = "[v0]"
    for k in range(1, len(inputs)):
        last = "vout" if k == len(inputs) - 1 else f"x{k}"
        fc.append(f"{chain}[v{k}]xfade=transition={trans}:duration={t:g}"
                  f":offset={offsets[k-1]:.3f}[{last}]")
        chain = f"[v{k}]"
    audio_tags = []
    for i in range(len(inputs)):
        _, has_audio, _, _ = _probe_media(inputs[i], paths)
        if has_audio:
            audio_tags.append(i)
        else:
            audio_tags = []  # mixed audio: video-only transition
            break
    if audio_tags and len(audio_tags) == len(inputs):
        for i in range(len(inputs)):
            fc.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo[a{i}]")
        ach = "[a0]"
        for k in range(1, len(inputs)):
            last = "aout" if k == len(inputs) - 1 else f"xa{k}"
            fc.append(f"{ach}[a{k}]acrossfade=d={t:g}[{last}]")
            ach = f"[a{k}]"
        fc_str = ";".join(fc)
        cmd = [paths["ffmpeg"], "-y"]
        for p in inputs:
            cmd += ["-i", str(p)]
        cmd += ["-filter_complex", fc_str, "-map", "[vout]", "-map", "[aout]"]
    else:
        cmd = [paths["ffmpeg"], "-y"]
        for p in inputs:
            cmd += ["-i", str(p)]
        cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]"]
    cmd += ENC_ARGS + [str(output_path)]
    return cmd, []


def _op_color(inputs, params, output_path, paths, work_dir):
    b = float(params.get("brightness", 0))
    c = float(params.get("contrast", 0))
    s = float(params.get("saturation", 0))
    w = float(params.get("warmth", 0))
    filters = []
    if any(abs(v) > 1e-9 for v in (b, c, s)):
        filters.append(
            f"eq=brightness={b:g}:contrast={1.0 + c:g}:saturation={1.0 + s:g}")
    if abs(w) > 1e-9:
        # Suhu warna dalam Kelvin: 6500 netral, lebih kecil = lebih hangat.
        # Arah: warmth +1 -> 3500K (hangat), -1 -> 9500K (dingin).
        # pl=1 menjaga kecerahan agar warna tak ikut menggelap.
        kelvin = max(1000.0, min(40000.0, 6500.0 - 3000.0 * w))
        filters.append(f"colortemperature=temperature={kelvin:g}:pl=1")
    if not filters:
        raise ValueError("color: tidak ada perubahan (brightness/contrast/saturation/warmth semuanya 0)")
    vf = ",".join(filters)
    cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]),
           "-map", "0:v:0", "-map", "0:a?",
           "-vf", vf]
    cmd += ENC_ARGS + [str(output_path)]
    return cmd, []


def _op_volume(inputs, params, output_path, paths, work_dir):
    """Volume audio 0..200% (100 = tetap). Video di-stream-copy, audio
    di-re-encode AAC dengan filter volume."""
    level = float(params.get("level", 100))
    gain = level / 100.0
    cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]),
           "-map", "0:v:0", "-map", "0:a?",
           "-c:v", "copy", "-af", f"volume={gain:g}",
           "-c:a", "aac", "-b:a", "192k", str(output_path)]
    return cmd, []


def _op_ratio(inputs, params, output_path, paths, work_dir):
    w, h = RATIO_TARGETS[params["ratio"]]
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=increase,"
          f"crop={w}:{h},setsar=1")
    cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]),
           "-map", "0:v:0", "-map", "0:a?",
           "-vf", vf]
    cmd += ENC_ARGS + [str(output_path)]
    return cmd, []


def _op_subtitle(inputs, params, output_path, paths, work_dir):
    """Burn subtitles: 'srt' file via the subtitles filter, or plain 'text'
    via drawtext (textfile + expansion=none so '%' needs no escaping)."""
    work_dir.mkdir(parents=True, exist_ok=True)
    temp_files = []
    fontsize = int(params.get("fontsize", 28))
    pos = params.get("position", "bottom")
    alignments = {"bottom": 2, "center": 5, "top": 8}
    if pos not in alignments:
        raise ValueError(f"position subtitle tidak dikenal: {pos} (pakai bottom/top/center)")
    if "srt" in params and params["srt"]:
        # Copy the .srt next to the output so a bare filename works (the
        # subtitles filter splits option values on ':' and Windows paths
        # contain 'C:' - verified on FFmpeg 9.1).
        srt_src = Path(params["srt"])
        srt_tmp = work_dir / f".vt-{uuid.uuid4().hex[:8]}.srt"
        shutil.copyfile(srt_src, srt_tmp)
        temp_files.append(srt_tmp)
        vf = f"subtitles={srt_tmp.name}:force_style='FontSize={fontsize},Alignment={alignments[pos]}'"
    else:
        txt_src = params.get("text", "")
        txt_tmp = work_dir / f".vt-{uuid.uuid4().hex[:8]}.txt"
        txt_tmp.write_text(str(txt_src), encoding="utf-8")
        temp_files.append(txt_tmp)
        fontfile = params.get("fontfile") or DEFAULT_FONTFILE
        y_expr = {"bottom": "y=h-th-20", "top": "y=20", "center": "y=(h-th)/2"}[pos]
        vf = (f"drawtext=fontfile={_path_escape(fontfile)}:textfile={txt_tmp.name}"
              f":expansion=none:fontsize={fontsize}:fontcolor=white"
              f":box=1:boxcolor=black@0.5:x=(w-text_w)/2:{y_expr}")
    cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]),
           "-map", "0:v:0", "-map", "0:a?",
           "-vf", vf]
    cmd += ENC_ARGS + [str(output_path)]
    return cmd, temp_files


def _op_audio(inputs, params, output_path, paths, work_dir):
    """Mix or replace the video's audio with another file.
    params: 'mix' (bool) + 'audio' (path). Replace copies video, re-encodes
    audio, and trims to the shorter stream. Mix uses amix duration=first."""
    audio_path = params["audio"]
    if params.get("mix"):
        _, first_has_audio, _, _ = _probe_media(inputs[0], paths)
        if not first_has_audio:
            # Nothing to mix with - fall back to replacing the (missing) audio.
            cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]), "-i", str(audio_path),
                   "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                   "-c:a", "aac", "-b:a", "192k", "-shortest", str(output_path)]
            return cmd, []
        fc = ("[0:a]aformat=sample_rates=44100:channel_layouts=stereo[a0];"
              "[1:a]aformat=sample_rates=44100:channel_layouts=stereo[a1];"
              "[a0][a1]amix=inputs=2:duration=first:normalize=0[a]")
        cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]), "-i", str(audio_path),
               "-filter_complex", fc, "-map", "0:v:0", "-map", "[a]",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
               "-shortest", str(output_path)]
    else:
        cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]), "-i", str(audio_path),
               "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
               "-c:a", "aac", "-b:a", "192k", "-shortest", str(output_path)]
    return cmd, []


def _op_concat(inputs, params, output_path, paths, work_dir):
    """Concat via concat demuxer (stream copy); all inputs must share
    codec/geometry, same as core.concatenate_clips. Kept as an op so the UI
    registry covers it; delegates to the same recipe."""
    list_file = work_dir / f".vt-concat-{uuid.uuid4().hex[:8]}.txt"
    list_file.parent.mkdir(parents=True, exist_ok=True)
    with open(list_file, "w", encoding="utf-8") as f:
        for p in inputs:
            f.write(f"file '{Path(p).as_posix()}'\n")
    cmd = [paths["ffmpeg"], "-y", "-f", "concat", "-safe", "0",
           "-i", str(list_file), "-c", "copy", str(output_path)]
    return cmd, [list_file]


def _op_watermark(inputs, params, output_path, paths, work_dir):
    """Static text watermark for the whole video via drawtext. Same
    textfile + expansion=none pattern as _op_subtitle (so '%' and ':' in the
    text need no escaping), but semi-transparent font and no box."""
    work_dir.mkdir(parents=True, exist_ok=True)
    txt_src = str(params.get("text", ""))
    if not txt_src.strip():
        raise ValueError("watermark: teks kosong")
    txt_tmp = work_dir / f".vt-{uuid.uuid4().hex[:8]}.txt"
    txt_tmp.write_text(txt_src, encoding="utf-8")
    fontfile = params.get("fontfile") or DEFAULT_FONTFILE
    fontsize = int(params.get("fontsize", 28))
    opacity = float(params.get("opacity", 0.5))
    pos = params.get("position", "bottom-right")
    xy = {
        "top-left": "x=20:y=20",
        "top-right": "x=w-text_w-20:y=20",
        "bottom-left": "x=20:y=h-th-20",
        "bottom-right": "x=w-text_w-20:y=h-th-20",
        "center": "x=(w-text_w)/2:y=(h-th)/2",
    }.get(pos)
    if xy is None:
        raise ValueError(f"posisi watermark tidak dikenal: {pos}")
    vf = (f"drawtext=fontfile={_path_escape(fontfile)}:textfile={txt_tmp.name}"
          f":expansion=none:fontsize={fontsize}:fontcolor=white@{opacity:g}:{xy}")
    cmd = [paths["ffmpeg"], "-y", "-i", str(inputs[0]),
           "-map", "0:v:0", "-map", "0:a?",
           "-vf", vf]
    cmd += ENC_ARGS + [str(output_path)]
    return cmd, [txt_tmp]


def _op_transcribe(inputs, cleaned, output_path, paths, work_dir):
    """Tahap 6: video -> SRT via faster-whisper (bukan ffmpeg)."""
    lang = str(cleaned.get("language", "auto") or "auto").strip().lower()
    cmd = [sys.executable, str(PROJECT_ROOT / "core" / "speech.py"),
           "transcribe", str(inputs[0]), "--output", str(output_path)]
    if lang and lang != "auto":
        cmd += ["--language", lang]
    device = str(cleaned.get("device", "auto") or "auto").strip().lower()
    if device and device != "auto":
        cmd += ["--device", device]
    beam = int(float(cleaned.get("beam", 5) or 5))
    cmd += ["--beam", str(beam)]
    return cmd, []


def _op_narrate(inputs, cleaned, output_path, paths, work_dir):
    """Tahap 7: teks -> WAV narasi via Supertonic 3 (bukan ffmpeg)."""
    cmd = [sys.executable, str(PROJECT_ROOT / "core" / "speech.py"),
           "narrate", "--text", str(cleaned.get("text", "")),
           "--output", str(output_path),
           "--voice", str(cleaned.get("voice", "M1")),
           "--lang", str(cleaned.get("lang", "id")),
           "--speed", f"{float(cleaned.get('speed', 1.0)):g}",
           "--steps", str(int(cleaned.get("steps", 8)))]
    return cmd, []


VIDEO_OPS = {
    "concat": {
        "label": "Gabung klip",
        "summary": "Sambung beberapa klip jadi satu (stream copy, format/codec harus sama).",
        "min_inputs": 2,
        "max_inputs": 20,
        "params": [],
        "builder": _op_concat,
    },
    "speed": {
        "label": "Ubah kecepatan",
        "summary": ("Percepat/lambatkan video+audio (0.5x = setengah kecepatan, "
                    "2x = dua kali cepat). Speed ramp (ramp=true + factor_end): "
                    "kecepatan berubah halus dari factor ke factor_end; audio memakai "
                    "laju tetap setara (rata-rata logaritmik) agar tetap sinkron."),
        "min_inputs": 1,
        "max_inputs": 1,
        "params": [
            {"name": "factor", "type": "number", "required": True,
             "min": 0.25, "max": 4.0, "label": "Faktor kecepatan (0.25-4)"},
            {"name": "ramp", "type": "bool", "required": False, "default": False,
             "label": "Speed ramp: kecepatan berubah halus ke factor_end"},
            {"name": "factor_end", "type": "number", "required": False,
             "min": 0.25, "max": 4.0,
             "label": "Faktor akhir speed ramp (0.25-4, wajib bila ramp aktif)"},
        ],
        "builder": _op_speed,
    },
    "transition": {
        "label": "Transisi antar klip",
        "summary": "Gabung 2+ klip dengan transisi crossfade/slide.",
        "min_inputs": 2,
        "max_inputs": 6,
        "params": [
            {"name": "type", "type": "string", "required": False, "default": "fade",
             "choices": ["fade", "slide", "slideleft", "slideright", "slideup", "slidedown"],
             "label": "Jenis transisi"},
            {"name": "duration", "type": "number", "required": False, "default": 0.5,
             "min": 0.1, "max": 2.0, "label": "Durasi transisi (detik)"},
        ],
        "builder": _op_transition,
    },
    "color": {
        "label": "Koreksi warna",
        "summary": "Atur brightness/contrast/saturation (-1..1) dan suhu warna warmth (-1..1).",
        "min_inputs": 1,
        "max_inputs": 1,
        "params": [
            {"name": "brightness", "type": "number", "required": False, "default": 0.0,
             "min": -1.0, "max": 1.0, "label": "Brightness (-1..1)"},
            {"name": "contrast", "type": "number", "required": False, "default": 0.0,
             "min": -1.0, "max": 1.0, "label": "Contrast (-1..1)"},
            {"name": "saturation", "type": "number", "required": False, "default": 0.0,
             "min": -1.0, "max": 1.0, "label": "Saturation (-1..1)"},
            {"name": "warmth", "type": "number", "required": False, "default": 0.0,
             "min": -1.0, "max": 1.0, "label": "Suhu warna"},
        ],
        "builder": _op_color,
    },
    "volume": {
        "label": "Volume",
        "summary": ("Atur volume audio 0-200% (100% = tetap). Video disalin tanpa "
                    "encode ulang; audio di-encode ulang AAC."),
        "min_inputs": 1,
        "max_inputs": 1,
        "params": [
            {"name": "level", "type": "number", "required": False, "default": 100,
             "min": 0, "max": 200, "label": "Volume (%)"},
        ],
        "builder": _op_volume,
    },
    "ratio": {
        "label": "Ubah rasio",
        "summary": "Potong/letterbox ke rasio platform: 16:9, 9:16, atau 1:1.",
        "min_inputs": 1,
        "max_inputs": 1,
        "params": [
            {"name": "ratio", "type": "string", "required": True,
             "choices": ["16:9", "9:16", "1:1"], "label": "Rasio target"},
        ],
        "builder": _op_ratio,
    },
    "subtitle": {
        "label": "Subtitle",
        "summary": "Tempel subtitle .srt ke video, atau teks polos sebagai overlay.",
        "min_inputs": 1,
        "max_inputs": 1,
        "params": [
            {"name": "srt", "type": "path", "required": False,
             "label": "File .srt (satu dari srt/teks)"},
            {"name": "text", "type": "string", "required": False,
             "label": "Teks overlay (satu dari srt/teks)"},
            {"name": "fontsize", "type": "number", "required": False, "default": 28,
             "min": 12, "max": 96, "label": "Ukuran font"},
            {"name": "position", "type": "string", "required": False, "default": "bottom",
             "choices": ["bottom", "top", "center"], "label": "Posisi"},
        ],
        "builder": _op_subtitle,
    },
    "audio": {
        "label": "Audio",
        "summary": "Ganti audio video dengan file lain, atau campur (mix) keduanya.",
        "min_inputs": 1,
        "max_inputs": 2,
        "params": [
            {"name": "audio", "type": "path", "required": True,
             "label": "File audio (input ke-2 boleh dikosongkan)"},
            {"name": "mix", "type": "bool", "required": False, "default": False,
             "label": "Campur dengan audio asli (true) atau ganti (false)"},
        ],
        "builder": _op_audio,
    },
    "watermark": {
        "label": "Watermark",
        "summary": ("Tempel teks watermark semi-transparan di seluruh video "
                    "(drawtext tanpa kotak, video+audio di-encode ulang)."),
        "min_inputs": 1,
        "max_inputs": 1,
        "params": [
            {"name": "text", "type": "string", "required": True,
             "label": "Teks watermark"},
            {"name": "fontsize", "type": "number", "required": False, "default": 28,
             "min": 12, "max": 96, "label": "Ukuran font"},
            {"name": "opacity", "type": "number", "required": False, "default": 0.5,
             "min": 0.1, "max": 1.0, "label": "Opasitas (0.1-1)"},
            {"name": "position", "type": "string", "required": False,
             "default": "bottom-right",
             "choices": ["top-left", "top-right", "bottom-left", "bottom-right", "center"],
             "label": "Posisi watermark"},
        ],
        "builder": _op_watermark,
    },
    "transcribe": {
        "label": "Subtitle otomatis (Whisper)",
        "summary": "Transkripsi audio video jadi file .srt (faster-whisper, GPU).",
        "min_inputs": 1,
        "max_inputs": 1,
        "suffix": ".srt",
        "params": [
            {"name": "language", "type": "string", "required": False, "default": "auto",
             "label": "Bahasa (kode ISO, mis. id/en; 'auto' = deteksi)"},
            {"name": "device", "type": "string", "required": False, "default": "auto",
             "choices": ["auto", "cuda", "cpu"], "label": "Perangkat inferensi"},
            {"name": "beam", "type": "number", "required": False, "default": 5,
             "min": 1, "max": 10, "label": "Beam size"},
        ],
        "builder": _op_transcribe,
    },
    "narrate": {
        "label": "Narasi TTS (Supertonic)",
        "summary": "Sintesis narasi bahasa Indonesia dari teks jadi .wav (Supertonic 3, CPU).",
        "min_inputs": 0,
        "max_inputs": 1,
        "suffix": ".wav",
        "params": [
            {"name": "text", "type": "string", "required": True,
             "label": "Teks narasi"},
            {"name": "voice", "type": "string", "required": False, "default": "M1",
             "choices": ["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"],
             "label": "Suara (M = pria, F = wanita)"},
            {"name": "lang", "type": "string", "required": False, "default": "id",
             "label": "Kode bahasa (default id)"},
            {"name": "speed", "type": "number", "required": False, "default": 1.0,
             "min": 0.7, "max": 2.0, "label": "Kecepatan baca (0.7-2.0)"},
            {"name": "steps", "type": "number", "required": False, "default": 8,
             "min": 5, "max": 12, "label": "Langkah sintesis (kualitas)"},
        ],
        "builder": _op_narrate,
    },
}


def validate_op_params(action, params):
    """Validate params against the registry spec. Returns cleaned params dict.
    Raises ValueError with a human-readable message on bad input."""
    op = VIDEO_OPS.get(action)
    if op is None:
        raise ValueError(f"aksi video tidak dikenal: {action}")
    params = dict(params or {})
    cleaned = {}
    for spec in op["params"]:
        name = spec["name"]
        val = params.pop(name, None)
        if val is None or val == "":
            if spec.get("required"):
                raise ValueError(f"{action}: parameter '{name}' wajib diisi")
            if "default" in spec:
                cleaned[name] = spec["default"]
            continue
        if spec["type"] == "number":
            try:
                val = float(val)
            except (TypeError, ValueError):
                raise ValueError(f"{action}: '{name}' harus angka, dapat {val!r}")
            if "min" in spec and val < spec["min"]:
                raise ValueError(f"{action}: '{name}' minimal {spec['min']}, dapat {val}")
            if "max" in spec and val > spec["max"]:
                raise ValueError(f"{action}: '{name}' maksimal {spec['max']}, dapat {val}")
            cleaned[name] = val
        elif spec["type"] == "bool":
            if isinstance(val, str):
                val = val.strip().lower() in ("1", "true", "yes", "ya")
            cleaned[name] = bool(val)
        else:
            val = str(val)
            # 'ratio' convenience: accept "16x9" / "16/9" spellings too
            if name == "ratio":
                val = val.replace("x", ":").replace("/", ":")
            if "choices" in spec and val not in spec["choices"]:
                raise ValueError(f"{action}: '{name}' harus salah satu dari "
                                 f"{spec['choices']}, dapat {val!r}")
            cleaned[name] = val
    for extra in params:
        raise ValueError(f"{action}: parameter tak dikenal '{extra}'")
    if action == "speed":
        if cleaned.get("ramp"):
            if "factor_end" not in cleaned:
                raise ValueError("speed: ramp=true butuh factor_end (0.25-4)")
            if abs(cleaned["factor_end"] - cleaned["factor"]) < 1e-9:
                raise ValueError("speed: factor_end harus berbeda dari factor")
        elif "factor_end" in cleaned:
            raise ValueError("speed: factor_end butuh ramp=true")
    return cleaned


def run_video_op(action, inputs, params=None, output_path=None, paths=None):
    """Validate, build, run, and clean up one registry video op.

    inputs: list of existing media file paths (count checked against registry).
    params: raw user params, validated at this boundary.
    output_path: destination; default output/<action>-<8hex>.mp4.
    Returns {"output": str, "cmd": [...], "duration": float, "action": str}.
    Raises ValueError on bad input, RuntimeError on ffmpeg failure.
    """
    paths = paths or load_paths()
    paths = dict(paths)
    paths.setdefault("ffmpeg", get_ffmpeg_path(paths))
    paths.setdefault("ffprobe", get_ffprobe_path(paths))

    op = VIDEO_OPS.get(action)
    if op is None:
        raise ValueError(f"aksi video tidak dikenal: {action}")
    # Resolve against the caller's cwd up front: the ffmpeg subprocess runs
    # with cwd=work_dir, so project-relative input/output paths would
    # otherwise resolve against .work instead of the project root.
    inputs = [Path(p).resolve() for p in inputs]
    if not inputs and op["min_inputs"] > 0:
        raise ValueError(f"{action}: butuh minimal satu input")
    for p in inputs:
        if not p.exists():
            raise ValueError(f"input tidak ditemukan: {p}")
    n = len(inputs)
    if n < op["min_inputs"]:
        raise ValueError(f"{action}: butuh {op['min_inputs']} input, dapat {n}")
    if n > op["max_inputs"]:
        raise ValueError(f"{action}: maksimal {op['max_inputs']} input, dapat {n}")

    cleaned = validate_op_params(action, params)
    # Resolve path-type params (srt/audio) against the caller's cwd too:
    # the builder references them from within cwd=work_dir, so a
    # project-relative path would otherwise not resolve.
    for spec in op["params"]:
        if spec["type"] == "path" and cleaned.get(spec["name"]):
            cleaned[spec["name"]] = str(Path(cleaned[spec["name"]]).resolve())

    output_path = (Path(output_path).resolve() if output_path else
                   PROJECT_ROOT / "output"
                   / f"{action}-{uuid.uuid4().hex[:8]}{op.get('suffix', '.mp4')}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    work_dir = PROJECT_ROOT / "output" / ".work"
    work_dir.mkdir(parents=True, exist_ok=True)
    cmd, temp_files = op["builder"](inputs, cleaned, output_path, paths, work_dir)

    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=FFMPEG_TIMEOUT, cwd=str(work_dir))
    if proc.returncode != 0 or not output_path.exists():
        tail = "\n".join((proc.stderr or "").splitlines()[-12:])
        raise RuntimeError(f"ffmpeg gagal untuk '{action}':\n{tail}")

    for t in temp_files:
        try:
            t.unlink(missing_ok=True)
        except OSError:
            pass

    try:
        dur = _probe_media(output_path, paths)[0]
    except Exception:
        dur = 0.0

    return {"output": str(output_path), "cmd": cmd, "duration": dur, "action": action}


def analyze_video(input_path, paths):
    """Analyze video file using FFprobe."""
    log(f"Analyzing video: {input_path}")
    ffprobe = get_ffprobe_path(paths)
    
    cmd = [
        ffprobe,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(input_path)
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFPROBE_TIMEOUT)
    except subprocess.TimeoutExpired:
        log(f"FFprobe timeout after {FFPROBE_TIMEOUT}s", "ERROR")
        return None
    if result.returncode != 0:
        log(f"FFprobe error: {result.stderr}", "ERROR")
        return None
    
    data = json.loads(result.stdout)
    log(f"Video analysis complete: {data['format']['duration']}s, {data['format']['size']} bytes")
    return data

def extract_frames(input_path, output_dir, fps=1, paths=None):
    """Extract frames from video."""
    log(f"Extracting frames from {input_path} at {fps} fps")
    ffmpeg = get_ffmpeg_path(paths)
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    cmd = [
        ffmpeg,
        "-i", str(input_path),
        "-vf", f"fps={fps}",
        str(output_dir / "frame_%04d.png")
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT)
    except subprocess.TimeoutExpired:
        log(f"FFmpeg timeout after {FFMPEG_TIMEOUT}s", "ERROR")
        return False
    if result.returncode != 0:
        log(f"FFmpeg error: {result.stderr}", "ERROR")
        return False
    
    frame_count = len(list(output_dir.glob("frame_*.png")))
    log(f"Extracted {frame_count} frames")
    return True

def create_clip(input_path, output_path, start_time, duration, paths=None):
    """Create a clip from video.

    Re-encodes with libx264 for frame-accurate cuts (stream copy with
    input seek snaps to keyframes and can misreport durations on this
    FFmpeg build). Preset veryfast + crf 18 keeps it fast and high quality.
    """
    log(f"Creating clip from {input_path}: {start_time}s for {duration}s")
    ffmpeg = get_ffmpeg_path(paths)
    
    cmd = [
        ffmpeg,
        "-y",
        "-ss", str(start_time),
        "-i", str(input_path),
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_path)
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT)
    except subprocess.TimeoutExpired:
        log(f"FFmpeg timeout after {FFMPEG_TIMEOUT}s", "ERROR")
        return False
    if result.returncode != 0:
        log(f"FFmpeg error: {result.stderr}", "ERROR")
        return False
    
    log(f"Clip created: {output_path}")
    return True

def concatenate_clips(clip_paths, output_path, paths=None):
    """Concatenate multiple clips into one video."""
    output_path = Path(output_path)
    clip_paths = [str(c) for c in clip_paths]
    log(f"Concatenating {len(clip_paths)} clips into {output_path}")
    ffmpeg = get_ffmpeg_path(paths)
    
    # Create concat file; always remove it afterwards, even on failure/timeout.
    concat_file = output_path.parent / "concat_list.txt"
    try:
        with open(concat_file, "w", encoding="utf-8") as f:
            for clip in clip_paths:
                f.write("file " + "'" + clip.replace("'", "'\\''") + "'\n")
        
        cmd = [
            ffmpeg,
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",
            str(output_path)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT)
        except subprocess.TimeoutExpired:
            log(f"FFmpeg timeout after {FFMPEG_TIMEOUT}s", "ERROR")
            return False
        if result.returncode != 0:
            log(f"FFmpeg error: {result.stderr}", "ERROR")
            return False
    finally:
        try:
            concat_file.unlink()
        except FileNotFoundError:
            pass
    
    log(f"Clips concatenated: {output_path}")
    return True

def detect_scenes(input_path, threshold=0.3, paths=None):
    """Detect scene changes in video."""
    log(f"Detecting scenes in {input_path} with threshold {threshold}")
    ffmpeg = get_ffmpeg_path(paths)
    
    cmd = [
        ffmpeg,
        "-i", str(input_path),
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null", "-"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT)
    except subprocess.TimeoutExpired:
        log(f"FFmpeg timeout after {FFMPEG_TIMEOUT}s", "ERROR")
        return []
    if result.returncode != 0:
        log(f"FFmpeg error: {result.stderr}", "ERROR")
        return []
    
    # Parse scene changes from stderr
    scenes = []
    for line in result.stderr.split("\n"):
        if "pts_time:" in line:
            # Extract timestamp
            match = re.search(r"pts_time:([\d.]+)", line)
            if match:
                scenes.append(float(match.group(1)))
    
    log(f"Detected {len(scenes)} scene changes")
    return scenes

def main():
    parser = argparse.ArgumentParser(description="Video tools for Creative Studio")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze video file")
    analyze_parser.add_argument("input", help="Input video file")
    
    # extract command
    extract_parser = subparsers.add_parser("extract", help="Extract frames from video")
    extract_parser.add_argument("input", help="Input video file")
    extract_parser.add_argument("output", help="Output directory for frames")
    extract_parser.add_argument("--fps", type=float, default=1, help="Frames per second")
    
    # clip command
    clip_parser = subparsers.add_parser("clip", help="Create clip from video")
    clip_parser.add_argument("input", help="Input video file")
    clip_parser.add_argument("output", help="Output clip file")
    clip_parser.add_argument("--start", type=float, required=True, help="Start time in seconds")
    clip_parser.add_argument("--duration", type=float, required=True, help="Duration in seconds")
    
    # concat command
    concat_parser = subparsers.add_parser("concat", help="Concatenate clips")
    concat_parser.add_argument("clips", nargs="+", help="Input clip files")
    concat_parser.add_argument("output", help="Output video file")
    
    # scenes command
    scenes_parser = subparsers.add_parser("scenes", help="Detect scene changes")
    scenes_parser.add_argument("input", help="Input video file")
    scenes_parser.add_argument("--threshold", type=float, default=0.3, help="Scene change threshold")
    
    # run command (registry ops: concat/speed/transition/color/ratio/subtitle/
    # audio/volume/watermark/transcribe/narrate)
    run_parser = subparsers.add_parser("run", help="Run a registered video op")
    run_parser.add_argument("action", help="Op action name (see VIDEO_OPS)")
    run_parser.add_argument("inputs", nargs="*", help="Input media files")
    run_parser.add_argument("--output", help="Output file (default output/<action>-<hex>.mp4)")
    run_parser.add_argument("--param", action="append", default=[],
                            help="Param as key=value (repeatable)")

    edl_parser = subparsers.add_parser("render-edl", help="Render a manual timeline EDL")
    edl_parser.add_argument("manifest", help="Validated EDL JSON manifest")
    edl_parser.add_argument("--output", required=True, help="Output MP4 path")
    
    args = parser.parse_args()
    paths = load_paths()
    
    if args.command == "analyze":
        data = analyze_video(args.input, paths)
        if data:
            print(json.dumps(data, indent=2))
            sys.exit(0)
        else:
            sys.exit(1)
    
    elif args.command == "extract":
        success = extract_frames(args.input, args.output, args.fps, paths)
        sys.exit(0 if success else 1)
    
    elif args.command == "clip":
        success = create_clip(args.input, args.output, args.start, args.duration, paths)
        sys.exit(0 if success else 1)
    
    elif args.command == "concat":
        success = concatenate_clips(args.clips, args.output, paths)
        sys.exit(0 if success else 1)
    
    elif args.command == "scenes":
        scenes = detect_scenes(args.input, args.threshold, paths)
        print(json.dumps(scenes, indent=2))
        sys.exit(0)
    
    elif args.command == "run":
        params = {}
        for kv in args.param:
            if "=" not in kv:
                print(f"--param tidak valid: {kv!r} (harus key=value)", file=sys.stderr)
                sys.exit(2)
            k, v = kv.split("=", 1)
            params[k.strip()] = v
        try:
            result = run_video_op(args.action, args.inputs, params, args.output, paths)
        except (ValueError, RuntimeError) as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(1)
        print(json.dumps(result, indent=2))
        sys.exit(0)

    elif args.command == "render-edl":
        try:
            result = render_manual_edl(args.manifest, args.output, paths)
        except (ValueError, RuntimeError, OSError, KeyError) as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(1)
        print(json.dumps(result, indent=2))
        sys.exit(0)
    
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
