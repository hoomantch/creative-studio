#!/usr/bin/env python3
"""Verifikasi backend video op registry + endpoint studio_ui baru.

Menjalankan:
1. Uji unit run_video_op untuk SETIAP op registry (speed/speed ramp/transition/
   color(+warmth)/volume/ratio/subtitle/audio/watermark/concat) pada klip sintetis
   (ffmpeg testsrc2+sine); volume diukur dengan volumedetect, warmth dengan
   selisih kanal R-B frame pertama.
2. Uji CLI generik `video_tools.py run <action>`.
3. Uji endpoint HTTP: server kedua di port 8766 (HISTORY_FILE ditambal ke
   file sementara agar history.json asli tidak tertimpa), mem-POST tiap
   aksi, mem-poling job sampai selesai, lalu /api/stats, /api/video-ops,
   /api/delete, dan kasus 400 (aksi/parameter buruk).
4. Uji sistem cache: GET /api/cache-info + POST /api/system action=clearcache
   dengan THUMB_DIR/TEST_IMAGES_DIR/UI_OUTPUT_DIR ditambal ke folder sementara
   (tidak menyentuh cache/output asli).

Jalankan dengan:
  C:\\AI\\Creative-Studio\\ai\\venv\\Scripts\\python.exe scripts\\verify_video_ops.py

Exit code 0 = semua PASS, 1 = ada FAIL.
"""

import json
import math
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "core"))

import video_tools as vt  # noqa: E402
import studio_ui  # noqa: E402

# The Windows console may default to cp1252; force UTF-8 so any non-ASCII
# label in a check name never crashes the report.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

VERIFY_PORT = 8766
BASE = f"http://127.0.0.1:{VERIFY_PORT}"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    mark = "PASS" if ok else "FAIL"
    suffix = f" :: {detail}" if detail and not ok else ""
    print(f"[{mark}] {name}{suffix}", flush=True)


# ---------------------------------------------------------------- helpers --

def ffprobe_info(path):
    paths = vt.load_paths()
    r = subprocess.run(
        [vt.get_ffprobe_path(paths), "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True)
    if r.returncode != 0:
        return {}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {}


def probe_duration(path):
    info = ffprobe_info(path)
    try:
        return float(info["format"]["duration"])
    except (KeyError, TypeError, ValueError):
        return -1.0


def probe_wh(path):
    info = ffprobe_info(path)
    for s in info.get("streams", []):
        if s.get("codec_type") == "video":
            return int(s.get("width", 0)), int(s.get("height", 0))
    return 0, 0


def probe_has_audio(path):
    info = ffprobe_info(path)
    return any(s.get("codec_type") == "audio" for s in info.get("streams", []))


def probe_stream_durations(path):
    """Durasi per jenis stream: {'video': s, 'audio': s}."""
    info = ffprobe_info(path)
    out = {}
    for s in info.get("streams", []):
        ct = s.get("codec_type")
        if ct in ("video", "audio") and ct not in out:
            try:
                out[ct] = float(s.get("duration"))
            except (TypeError, ValueError):
                pass
    return out


def mean_volume_db(path):
    """Rata-rata level audio (dB) via filter volumedetect; None bila gagal."""
    ff = vt.get_ffmpeg_path(vt.load_paths())
    r = subprocess.run([ff, "-hide_banner", "-i", str(path),
                        "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr or "")
    return float(m.group(1)) if m else None


def frame_mean_rgb(path, out_png):
    """Rata-rata R,G,B frame pertama video (via ffmpeg + Pillow)."""
    ff = vt.get_ffmpeg_path(vt.load_paths())
    r = subprocess.run([ff, "-y", "-i", str(path), "-frames:v", "1", str(out_png)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not Path(out_png).is_file():
        return None
    from PIL import Image, ImageStat
    with Image.open(out_png) as im:
        return ImageStat.Stat(im.convert("RGB")).mean


def make_clip(path, seconds, size="640x360", fps=25, audio=True, freq=440):
    paths = vt.load_paths()
    ff = vt.get_ffmpeg_path(paths)
    cmd = [ff, "-y", "-f", "lavfi", "-i", f"testsrc2=d={seconds}:s={size}:r={fps}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate=48000:duration={seconds}",
                "-map", "0:v", "-map", "1:a", "-shortest"]
    else:
        cmd += ["-map", "0:v"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd.append(str(path))
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0


def http_get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


def http_post(path, fields):
    data = urllib.parse.urlencode(fields).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:200]}


def wait_job(job_id, timeout=180):
    deadline = time.time() + timeout
    while time.time() < deadline:
        _, j = http_get(f"/api/job/{job_id}")
        if j.get("status") in ("completed", "failed", "cancelled"):
            return j
        time.sleep(0.5)
    return {"status": "timeout", "job_id": job_id}


# ------------------------------------------------------------------- main --

def main():
    tmp = Path(tempfile.mkdtemp(prefix="verify-video-ops-",
                               dir=str(Path.home() / "AppData" / "Local" / "Temp" / "opencode")))
    # Klip uji harus di dalam proyek karena endpoint mem-resolve path relatif
    # terhadap PROJECT_ROOT (folder tersembunyi, tidak muncul di daftar UI).
    work = PROJECT_ROOT / "output" / f".verify-{uuid.uuid4().hex[:8]}"
    work.mkdir(parents=True, exist_ok=True)

    clip_a = work / "clipA.mp4"   # 5s 640x360@25 + audio
    clip_b = work / "clipB.mp4"   # 3s 640x360@25 + audio (concat: geometri sama)
    clip_c = work / "clipC.mp4"   # 3s 1280x720@30 + audio (transition: geometri beda)
    clip_d = work / "clipD.mp4"   # 0.4s video-only (uji batas durasi transisi)
    audio_wav = work / "beep.wav"  # 4s (uji audio replace/mix)
    srt_file = work / "subs.srt"

    ok = make_clip(clip_a, 5)
    ok &= make_clip(clip_b, 3)
    ok &= make_clip(clip_c, 3, size="1280x720", fps=30, freq=880)
    ok &= make_clip(clip_d, 0.4, audio=False)
    check("setup: 4 klip sintetis dibuat", ok)

    paths = vt.load_paths()
    ff = vt.get_ffmpeg_path(paths)
    r = subprocess.run([ff, "-y", "-f", "lavfi", "-i",
                        "sine=frequency=600:sample_rate=48000:duration=4",
                        str(audio_wav)], capture_output=True, text=True)
    check("setup: audio wav 4s dibuat", r.returncode == 0)
    srt_file.write_text(
        "1\n00:00:00,000 --> 00:00:02,500\nHalo dunia 50%\n\n"
        "2\n00:00:02,500 --> 00:00:05,000\nSubtitle uji\n", encoding="utf-8")

    rel = lambda p: Path(p).resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()  # noqa: E731

    # ------------------------------------------- 1. validasi parameter --
    try:
        vt.validate_op_params("speed", {"factor": 10})
        check("validasi: speed factor=10 ditolak (>4)", False, "tidak melempar ValueError")
    except ValueError:
        check("validasi: speed factor=10 ditolak (>4)", True)
    try:
        vt.validate_op_params("speed", {})
        check("validasi: speed tanpa factor ditolak", False, "tidak melempar ValueError")
    except ValueError:
        check("validasi: speed tanpa factor ditolak", True)
    try:
        vt.validate_op_params("aksi-aneh", {})
        check("validasi: aksi tak dikenal ditolak", False, "tidak melempar ValueError")
    except ValueError:
        check("validasi: aksi tak dikenal ditolak", True)
    try:
        vt.validate_op_params("ratio", {"ratio": "9x16"})
        cleaned = vt.validate_op_params("ratio", {"ratio": "9x16"})
        check("validasi: '9x16' dinormalisasi ke '9:16'", cleaned.get("ratio") == "9:16",
              f"hasil {cleaned.get('ratio')!r}")
    except ValueError as e:
        check("validasi: '9x16' dinormalisasi ke '9:16'", False, str(e))
    try:
        vt.validate_op_params("speed", {"factor": 2, "ngawur": "1"})
        check("validasi: parameter tak dikenal ditolak", False, "tidak melempar ValueError")
    except ValueError:
        check("validasi: parameter tak dikenal ditolak", True)
    try:
        vt.validate_op_params("transition", {"type": "putar"})
        check("validasi: jenis transisi tak dikenal ditolak", False, "tidak melempar ValueError")
    except ValueError:
        check("validasi: jenis transisi tak dikenal ditolak", True)
    try:
        vt.run_video_op("speed", [work / "tidak-ada.mp4"])
        check("validasi: input tidak ada ditolak", False, "tidak melempar ValueError")
    except ValueError:
        check("validasi: input tidak ada ditolak", True)

    def rejects(name, action, params):
        try:
            vt.validate_op_params(action, params)
            check(name, False, "tidak melempar ValueError")
        except ValueError:
            check(name, True)

    rejects("validasi: speed factor_end tanpa ramp ditolak", "speed",
            {"factor": 1, "factor_end": 2})
    rejects("validasi: speed ramp tanpa factor_end ditolak", "speed",
            {"factor": 1, "ramp": True})
    rejects("validasi: speed ramp factor_end==factor ditolak", "speed",
            {"factor": 1, "ramp": True, "factor_end": 1})
    rejects("validasi: speed ramp factor_end=10 ditolak (>4)", "speed",
            {"factor": 1, "ramp": True, "factor_end": 10})
    rejects("validasi: volume level=250 ditolak (>200)", "volume", {"level": 250})
    rejects("validasi: volume level=-5 ditolak (<0)", "volume", {"level": -5})
    rejects("validasi: color warmth=2 ditolak (>1)", "color", {"warmth": 2})
    rejects("validasi: watermark teks kosong ditolak", "watermark", {"text": ""})
    rejects("validasi: watermark posisi tak dikenal ditolak", "watermark",
            {"text": "x", "position": "tengah"})
    rejects("validasi: watermark opacity=2 ditolak (>1)", "watermark",
            {"text": "x", "opacity": 2})
    cleaned = vt.validate_op_params("volume", {})
    check("validasi: volume default level=100", cleaned == {"level": 100}, str(cleaned))
    cleaned = vt.validate_op_params("speed",
                                   {"factor": 1, "ramp": "true", "factor_end": "2"})
    check("validasi: speed ramp ramp='true' -> True, factor_end=2.0",
          cleaned.get("ramp") is True and cleaned.get("factor_end") == 2.0
          and cleaned.get("factor") == 1.0, str(cleaned))

    # --- Tahap 6/7: registry shape + validasi op speech ---
    tr_spec = vt.VIDEO_OPS.get("transcribe", {})
    na_spec = vt.VIDEO_OPS.get("narrate", {})
    check("registry: transcribe suffix=.srt min=1 max=1",
          tr_spec.get("suffix") == ".srt" and tr_spec.get("min_inputs") == 1
          and tr_spec.get("max_inputs") == 1, str({k: tr_spec.get(k) for k in
          ("suffix", "min_inputs", "max_inputs")}))
    check("registry: narrate suffix=.wav min=0 max=1",
          na_spec.get("suffix") == ".wav" and na_spec.get("min_inputs") == 0
          and na_spec.get("max_inputs") == 1, str({k: na_spec.get(k) for k in
          ("suffix", "min_inputs", "max_inputs")}))
    rejects("validasi: narrate tanpa text ditolak", "narrate", {})
    rejects("validasi: narrate voice 'X9' ditolak", "narrate", {"text": "x", "voice": "X9"})
    rejects("validasi: narrate speed=3 ditolak (>2)", "narrate", {"text": "x", "speed": 3})
    rejects("validasi: narrate speed=0.5 ditolak (<0.7)", "narrate", {"text": "x", "speed": 0.5})
    rejects("validasi: narrate steps=20 ditolak (>12)", "narrate", {"text": "x", "steps": 20})
    rejects("validasi: narrate steps=1 ditolak (<5)", "narrate", {"text": "x", "steps": 1})
    rejects("validasi: transcribe device 'tpu' ditolak", "transcribe", {"device": "tpu"})
    rejects("validasi: transcribe beam=99 ditolak (>10)", "transcribe", {"beam": 99})
    rejects("validasi: transcribe beam=0 ditolak (<1)", "transcribe", {"beam": 0})
    cleaned = vt.validate_op_params("transcribe", {})
    check("validasi: transcribe default language/device=auto beam=5",
          cleaned == {"language": "auto", "device": "auto", "beam": 5.0}, str(cleaned))
    cleaned = vt.validate_op_params("narrate", {"text": " halo "})
    check("validasi: narrate default voice=M1 lang=id speed=1.0 steps=8",
          cleaned.get("voice") == "M1" and cleaned.get("lang") == "id"
          and cleaned.get("speed") == 1.0 and cleaned.get("steps") == 8.0
          and cleaned.get("text") == " halo ", str(cleaned))

    # builder command (tanpa eksekusi)
    speech_py = str(PROJECT_ROOT / "core" / "speech.py")
    cmd, _temps = vt._op_transcribe(
        [clip_a], {"language": "id", "device": "cuda", "beam": 3},
        tmp / "b.srt", paths, work)
    check("builder transcribe: speech.py transcribe <video> --output --language id --device cuda --beam 3",
          cmd[1] == speech_py and cmd[2] == "transcribe"
          and str(clip_a) in cmd and "--language" in cmd and "id" in cmd
          and "--device" in cmd and "cuda" in cmd and "--beam" in cmd and "3" in cmd,
          " ".join(str(c) for c in cmd)[:200])
    cmd, _temps = vt._op_narrate(
        [], {"text": " halo ", "voice": "F2", "lang": "en", "speed": 1.1, "steps": 10},
        tmp / "b.wav", paths, work)
    check("builder narrate: speech.py narrate --text --voice F2 --lang en --speed 1.1 --steps 10",
          cmd[1] == speech_py and cmd[2] == "narrate"
          and "--text" in cmd and " halo " in cmd and "--voice" in cmd and "F2" in cmd
          and "--lang" in cmd and "en" in cmd and "--speed" in cmd and "1.1" in cmd
          and "--steps" in cmd and "10" in cmd,
          " ".join(str(c) for c in cmd)[:200])

    # ------------------------------------------------- 2. uji op registry --
    def run_op(name, action, inputs, params=None, out=None,
               dur_expect=None, dur_tol=0.4, wh_expect=None, audio_expect=None):
        if out:
            out = Path(out)
        else:
            # Win32 rejects <>:"/\|?* in file names, so slug the label to
            # alphanumerics/-/_ (the arrow '->' in test labels would fail).
            slug = "".join(c if (c.isalnum() or c in "-_") else "_" for c in name)
            out = tmp / f"{slug}.mp4"
        try:
            res = vt.run_video_op(action, [Path(i) for i in inputs], params, out)
        except (ValueError, RuntimeError) as e:
            lines = str(e).splitlines()
            check(name, False, (lines[-1] if lines else type(e).__name__)[:160])
            return None
        d = probe_duration(out)
        size_ok = out.is_file() and out.stat().st_size > 1024
        details = []
        ok = size_ok
        if not size_ok:
            details.append("file kosong/hilang")
        if dur_expect is not None:
            if abs(d - dur_expect) > dur_tol:
                ok = False
                details.append(f"durasi {d:.2f} != {dur_expect}")
        if wh_expect is not None:
            w, h = probe_wh(out)
            if (w, h) != wh_expect:
                ok = False
                details.append(f"dimensi {w}x{h} != {wh_expect[0]}x{wh_expect[1]}")
        if audio_expect is not None:
            if probe_has_audio(out) != audio_expect:
                ok = False
                details.append("audio stream tidak sesuai")
        check(name, ok, "; ".join(details) or f"durasi={d:.2f}s")
        return res

    run_op("op speed 2x (5s -> ~2.5s)", "speed", [clip_a], {"factor": 2}, dur_expect=2.5)
    run_op("op speed 0.5x (5s -> ~10s)", "speed", [clip_a], {"factor": 0.5}, dur_expect=10.0)
    run_op("op speed video-only (tanpa audio)", "speed",
           [work / "clipD.mp4"], {"factor": 2}, dur_expect=0.2, dur_tol=0.15, audio_expect=False)
    run_op("op transition fade (5+3-0.5 -> ~7.5s)", "transition", [clip_a, clip_c],
           {"type": "fade", "duration": 0.5}, dur_expect=7.5, dur_tol=0.35)
    run_op("op transition slide->slideleft", "transition", [clip_a, clip_c],
           {"type": "slide"}, dur_expect=7.5, dur_tol=0.35)
    # batas: durasi transisi >= klip terpendek harus ditolak
    try:
        vt.run_video_op("transition", [clip_a, clip_d], {"duration": 0.5})
        check("op transition T>=durasi klip ditolak", False, "tidak melempar ValueError")
    except ValueError:
        check("op transition T>=durasi klip ditolak", True)
    run_op("op color (b=0.2 c=0.1 s=-0.1)", "color", [clip_a],
           {"brightness": 0.2, "contrast": 0.1, "saturation": -0.1},
           dur_expect=5.0, audio_expect=True)
    run_op("op ratio 9:16 (1080x1920)", "ratio", [clip_a], {"ratio": "9:16"},
           dur_expect=5.0, wh_expect=(1080, 1920))
    run_op("op ratio 1:1 (1080x1080)", "ratio", [clip_a], {"ratio": "1:1"},
           dur_expect=5.0, wh_expect=(1080, 1080))
    run_op("op subtitle srt burn-in", "subtitle", [clip_a], {"srt": str(srt_file)},
           dur_expect=5.0, audio_expect=True)
    run_op("op subtitle teks '50% hari ini' (desain anti-%)", "subtitle", [clip_a],
           {"text": "Hemat 50% hari ini \\ 'x': y"}, dur_expect=5.0)
    # --- watermark (P2a: drawtext semi-transparan, teks anti-%) ---
    wm_out = tmp / "watermark-kuat.mp4"
    res_wm = run_op("op watermark 'STUDIO 100%' 96px opasitas 1 (durasi 5s)",
                    "watermark", [clip_a],
                    {"text": "STUDIO 100%", "fontsize": 96, "opacity": 1.0,
                     "position": "bottom-right"},
                    out=wm_out, dur_expect=5.0, audio_expect=True)
    if res_wm:
        src_rgb = frame_mean_rgb(clip_a, tmp / "frame-src-wm.png")
        wm_rgb = frame_mean_rgb(wm_out, tmp / "frame-wm.png")
        delta = (sum(wm_rgb) - sum(src_rgb)) if (src_rgb and wm_rgb) else -99.0
        check("op watermark: teks putih menaikkan mean RGB frame", delta > 2.0,
              f"delta total RGB {delta:+.2f}")
    run_op("op audio replace (video 5s, audio 4s -> -shortest ~4s)", "audio",
           [clip_a], {"audio": str(audio_wav), "mix": False},
           dur_expect=4.0, dur_tol=0.35)
    run_op("op audio mix (duration=first -> ~5s)", "audio",
           [clip_a], {"audio": str(audio_wav), "mix": True},
           dur_expect=5.0, dur_tol=0.35, audio_expect=True)
    run_op("op concat 2 klip (5+3 -> ~8s)", "concat", [clip_a, clip_b],
           dur_expect=8.0, dur_tol=0.35)

    # --- op volume (level 0..200%) ---
    src_db = mean_volume_db(clip_a)
    vol_up = tmp / "volume-200.mp4"
    res = run_op("op volume 200% (durasi 5s, audio ada)", "volume", [clip_a],
                 {"level": 200}, out=vol_up, dur_expect=5.0, audio_expect=True)
    up_db = mean_volume_db(vol_up) if res else None
    check("op volume 200%: audio naik ~+6 dB",
          up_db is not None and src_db is not None
          and abs((up_db - src_db) - 6.0) < 1.0,
          f"{src_db} dB -> {up_db} dB")
    vol_dn = tmp / "volume-50.mp4"
    res = run_op("op volume 50% (durasi 5s)", "volume", [clip_a],
                 {"level": 50}, out=vol_dn, dur_expect=5.0, audio_expect=True)
    dn_db = mean_volume_db(vol_dn) if res else None
    check("op volume 50%: audio turun ~-6 dB",
          dn_db is not None and src_db is not None
          and abs((dn_db - src_db) + 6.0) < 1.0,
          f"{src_db} dB -> {dn_db} dB")
    vol_mute = tmp / "volume-0.mp4"
    res = run_op("op volume 0% (bisu, durasi 5s)", "volume", [clip_a],
                 {"level": 0}, out=vol_mute, dur_expect=5.0, audio_expect=True)
    mute_db = mean_volume_db(vol_mute) if res else None
    check("op volume 0%: audio hening (< -60 dB)",
          mute_db is not None and mute_db < -60.0, f"{mute_db} dB")
    run_op("op volume 150% pada video tanpa audio", "volume",
           [work / "clipD.mp4"], {"level": 150}, dur_expect=0.4, dur_tol=0.1,
           audio_expect=False)

    # --- op color + warmth (suhu warna) ---
    src_rgb = frame_mean_rgb(clip_a, tmp / "frame-src.png")
    src_rb = (src_rgb[0] - src_rgb[2]) if src_rgb else 0.0
    warm_out = tmp / "color-warm.mp4"
    res = run_op("op color warmth +0.6 (durasi 5s, audio ada)", "color", [clip_a],
                 {"warmth": 0.6}, out=warm_out, dur_expect=5.0, audio_expect=True)
    warm_rgb = frame_mean_rgb(warm_out, tmp / "frame-warm.png") if res else None
    warm_rb = (warm_rgb[0] - warm_rgb[2]) if warm_rgb else 0.0
    check("op color warmth +0.6: kanal R-B bergeser hangat (naik)",
          res is not None and warm_rb > src_rb + 8,
          f"R-B {warm_rb:+.1f} vs {src_rb:+.1f}")
    cool_out = tmp / "color-cool.mp4"
    res = run_op("op color warmth -0.6 (durasi 5s)", "color", [clip_a],
                 {"warmth": -0.6}, out=cool_out, dur_expect=5.0, audio_expect=True)
    cool_rgb = frame_mean_rgb(cool_out, tmp / "frame-cool.png") if res else None
    cool_rb = (cool_rgb[0] - cool_rgb[2]) if cool_rgb else 0.0
    check("op color warmth -0.6: kanal R-B bergeser dingin (turun)",
          res is not None and cool_rb < src_rb - 5,
          f"R-B {cool_rb:+.1f} vs {src_rb:+.1f}")
    run_op("op color eq+warmth sekaligus", "color", [clip_a],
           {"brightness": 0.2, "contrast": 0.1, "saturation": -0.1, "warmth": 0.5},
           dur_expect=5.0, audio_expect=True)
    try:
        vt.run_video_op("color", [clip_a], {}, tmp / "color-noop.mp4")
        check("op color semua parameter 0 ditolak", False, "tidak melempar ValueError")
    except ValueError:
        check("op color semua parameter 0 ditolak", True)

    # --- op speed ramp ---
    plain_2x = tmp / "speed-plain-2x.mp4"
    res_plain = run_op("op speed plain 2x (pembanding ramp)", "speed", [clip_a],
                       {"factor": 2}, out=plain_2x, dur_expect=2.5)
    ramp_up = tmp / "speed-ramp-1-2.mp4"
    expect_up = 5.0 * math.log(2.0)
    res = run_op(f"op speed ramp 1x->2x (5s -> ~{expect_up:.2f}s)", "speed",
                 [clip_a], {"factor": 1, "ramp": True, "factor_end": 2},
                 out=ramp_up, dur_expect=expect_up, dur_tol=0.25)
    ramp_d = probe_duration(ramp_up) if res else None
    plain_d = probe_duration(plain_2x) if res_plain else None
    check("op speed ramp 1x->2x: durasi beda dari speed 2x lurus & 1x",
          ramp_d is not None and plain_d is not None
          and ramp_d > plain_d + 0.5 and ramp_d < 5.0 - 0.5,
          f"ramp={ramp_d} plain2x={plain_d}")
    stream_durs = probe_stream_durations(ramp_up) if res else {}
    check("op speed ramp 1x->2x: audio ada & durasi audio dekat video (<0.25s)",
          bool(res) and "audio" in stream_durs and "video" in stream_durs
          and abs(stream_durs["audio"] - stream_durs["video"]) < 0.25,
          str(stream_durs))
    ramp_down = tmp / "speed-ramp-2-1.mp4"
    run_op(f"op speed ramp 2x->1x (5s -> ~{expect_up:.2f}s)", "speed",
           [clip_a], {"factor": 2, "ramp": True, "factor_end": 1},
           out=ramp_down, dur_expect=expect_up, dur_tol=0.25)
    expect_slow = 5.0 * math.log(3.0)
    run_op(f"op speed ramp 0.5x->1.5x (5s -> ~{expect_slow:.2f}s)", "speed",
           [clip_a], {"factor": 0.5, "ramp": True, "factor_end": 1.5},
           dur_expect=expect_slow, dur_tol=0.3)

    # --- Tahap 6/7: eksekusi nyata op speech (butuh model terunduh) ---
    whisper_ready = (PROJECT_ROOT / "models" / "whisper"
                     / "faster-whisper-large-v3-turbo" / "model.bin").is_file()
    tts_ready = (PROJECT_ROOT / "models" / "tts" / "supertonic-3"
                 / "onnx" / "vector_estimator.onnx").is_file()
    nar_wav = None
    spoke = None
    if tts_ready:
        nar_wav = tmp / "narasi-uji.wav"
        try:
            vt.run_video_op("narrate", [],
                            {"text": "Halo, ini uji narasi otomatis Creative Studio."},
                            nar_wav)
            d = probe_duration(nar_wav)
            check("op narrate: WAV nyata (>0.5s, audio stream ada)",
                  nar_wav.is_file() and nar_wav.stat().st_size > 16384
                  and d > 0.5 and probe_has_audio(nar_wav), f"durasi={d:.2f}s")
        except (ValueError, RuntimeError) as e:
            nar_wav = None
            check("op narrate: WAV nyata", False, str(e).splitlines()[-1][:160])
    else:
        print("[SKIP] eksekusi nyata op narrate (model supertonic-3 belum terunduh)")
    if whisper_ready and nar_wav:
        # narasi dicampur ke klip (op audio lama) -> transkripsi -> SRT (end-to-end)
        spoke = work / "clip-narasi.mp4"   # di dalam proyek: dipakai juga uji endpoint
        try:
            vt.run_video_op("audio", [clip_a], {"audio": str(nar_wav), "mix": False}, spoke)
        except (ValueError, RuntimeError) as e:
            spoke = None
            check("setup: mix narasi ke klip (op audio)", False,
                  str(e).splitlines()[-1][:160])
        if spoke and spoke.is_file():
            srt_out = tmp / "narasi-uji.srt"
            try:
                vt.run_video_op("transcribe", [spoke], {"language": "id"}, srt_out)
                txt = srt_out.read_text(encoding="utf-8") if srt_out.is_file() else ""
                ok = (srt_out.is_file() and srt_out.stat().st_size > 16
                      and bool(re.search(
                          r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}", txt)))
                check("op transcribe: SRT dengan timestamp valid", ok,
                      txt[:120].replace("\n", " | "))
            except (ValueError, RuntimeError) as e:
                check("op transcribe: SRT dengan timestamp valid", False,
                      str(e).splitlines()[-1][:160])
    elif whisper_ready:
        print("[SKIP] eksekusi nyata op transcribe (WAV narasi tidak tersedia)")
    else:
        print("[SKIP] eksekusi nyata op transcribe (model whisper belum terunduh)")

    # ------------------------------------------------------- 3. uji CLI ----
    cli_out = tmp / "cli-speed.mp4"
    r = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "core" / "video_tools.py"),
         "run", "speed", rel(clip_a), "--output", str(cli_out), "--param", "factor=2"],
        capture_output=True, text=True, cwd=str(PROJECT_ROOT))
    ok = r.returncode == 0 and cli_out.is_file()
    detail = ""
    if ok:
        try:
            payload = json.loads(r.stdout)
            ok = payload.get("action") == "speed" and abs(probe_duration(cli_out) - 2.5) < 0.4
            detail = "" if ok else f"payload/durasi janggal: {str(payload)[:120]}"
        except json.JSONDecodeError:
            ok = False
            detail = f"stdout bukan JSON: {r.stdout[:120]}"
    else:
        detail = (r.stderr or r.stdout)[-200:]
    check("CLI: video_tools.py run speed", ok, detail)

    # regresi: subcommand lama masih hidup. analyze() menulis baris log ke
    # stdout lalu JSON; ambil blok JSON (baris log tidak mengandung '{').
    r = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "core" / "video_tools.py"),
         "analyze", rel(clip_a)],
        capture_output=True, text=True, cwd=str(PROJECT_ROOT))
    ok = r.returncode == 0
    idx = r.stdout.find("{")
    try:
        data = json.loads(r.stdout[idx:]) if idx >= 0 else {}
        ok = ok and "format" in data and float(data["format"]["duration"]) > 0
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        ok = False
    check("CLI regresi: analyze masih bekerja", ok,
          "" if ok else (r.stderr or r.stdout)[-150:])

    # ------------------------------------------------- 4. server endpoint --
    os.environ["STUDIO_UI_PORT"] = str(VERIFY_PORT)
    studio_ui.HISTORY_FILE = tmp / "history-verify.json"
    srv = threading.Thread(target=studio_ui.run_server, daemon=True)
    srv.start()
    up = False
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            socket_probe = socket.create_connection(("127.0.0.1", VERIFY_PORT), 1)
            socket_probe.close()
            up = True
            break
        except OSError:
            time.sleep(0.3)
    check("server verify di port 8766 naik", up)
    if not up:
        finish(tmp, work)
        return

    try:
        # /api/stats
        status, stats = http_get("/api/stats")
        ok = (status == 200 and isinstance(stats, dict)
              and {"cpu", "mem", "gpu", "gpu_mem"} <= set(stats)
              and isinstance(stats["cpu"], (int, float))
              and isinstance(stats["mem"], (int, float)))
        check("GET /api/stats memuat {cpu,mem,gpu,gpu_mem,+detail}", ok,
              f"status={status} data={str(stats)[:150]}")
        # cache ~5s: panggilan kedua harus < TTL dan tetap valid
        status2, stats2 = http_get("/api/stats")
        check("GET /api/stats cache (panggilan kedua OK)",
              status2 == 200 and isinstance(stats2.get("cpu"), (int, float)),
              f"status={status2}")

        # /api/video-ops
        status, ops = http_get("/api/video-ops")
        ok = (status == 200 and isinstance(ops, list)
              and {o.get("action") for o in ops} == set(vt.VIDEO_OPS)
              and all({"action", "label", "summary", "params",
                       "min_inputs", "max_inputs"} <= set(o) for o in ops))
        check("GET /api/video-ops dump registry lengkap", ok,
              f"status={status} n={len(ops) if isinstance(ops, list) else '?'}")

        # endpoint lama masih hidup
        status, _ = http_get("/api/status")
        check("GET /api/status regresi", status == 200)
        status, vids = http_get("/api/videos")
        check("GET /api/videos regresi", status == 200 and isinstance(vids, list))

        # aksi registry lewat endpoint
        jobs_done = []

        def post_op(name, fields, dur_expect=None, dur_tol=0.4):
            status, body = http_post("/api/video", fields)
            if status != 200 or "job_id" not in body:
                check(name, False, f"status={status} body={str(body)[:150]}")
                return None
            j = wait_job(body["job_id"])
            if j.get("status") != "completed":
                check(name, False, f"job {j.get('status')}: {str(j.get('error') or '(tanpa pesan)')[-160]}")
                return j
            out_rel = j.get("output_path")
            out_p = PROJECT_ROOT / out_rel if out_rel else None
            if not out_p or not out_p.is_file():
                check(name, False, f"output_path tidak ada: {out_rel}")
                return j
            d = probe_duration(out_p)
            ok = abs(d - dur_expect) <= dur_tol if dur_expect is not None else True
            check(name, ok, f"durasi {d:.2f} vs {dur_expect}" if not ok else f"durasi={d:.2f}s")
            jobs_done.append((body["job_id"], out_p))
            return j

        post_op("POST /api/video speed factor=2",
                {"action": "speed", "video": rel(clip_a), "factor": "2"}, dur_expect=2.5)
        post_op("POST /api/video transition fade 2 klip",
                {"action": "transition", "videos": f"{rel(clip_a)},{rel(clip_c)}",
                 "type": "fade", "duration": "0.5"}, dur_expect=7.5)
        post_op("POST /api/video color",
                {"action": "color", "video": rel(clip_a), "brightness": "0.3"},
                dur_expect=5.0)
        post_op("POST /api/video ratio 9:16",
                {"action": "ratio", "video": rel(clip_a), "ratio": "9:16"}, dur_expect=5.0)
        post_op("POST /api/video subtitle teks",
                {"action": "subtitle", "video": rel(clip_a), "text": "Uji 100%"},
                dur_expect=5.0)
        post_op("POST /api/video watermark (teks dengan = dan %)",
                {"action": "watermark", "video": rel(clip_a),
                 "text": "Uji 100% = oke", "opacity": "0.8"}, dur_expect=5.0)
        post_op("POST /api/video audio replace",
                {"action": "audio", "video": rel(clip_a), "audio": rel(audio_wav)},
                dur_expect=4.0, dur_tol=0.35)
        post_op("POST /api/video concat 2 klip",
                {"action": "concat", "videos": f"{rel(clip_a)},{rel(clip_b)}"},
                dur_expect=8.0)

        # endpoint Tahap 6/7: narrate (min_inputs 0, tanpa video) dan
        # transcribe (output .srt). Hanya bila model terunduh.
        if tts_ready:
            post_op("POST /api/video narrate tanpa video (min_inputs 0)",
                    {"action": "narrate", "text": "Halo uji endpoint narasi.",
                     "voice": "M1", "lang": "id"})
        if whisper_ready and nar_wav and spoke is not None:
            post_op("POST /api/video transcribe -> SRT",
                    {"action": "transcribe", "video": rel(spoke), "language": "id"})

        # narrate tanpa text -> 400 (validasi boundary)
        status, body = http_post("/api/video", {"action": "narrate"})
        check("POST /api/video narrate tanpa text -> 400",
              status == 400 and "text" in str(body.get("error", "")),
              f"status={status} body={str(body)[:120]}")
        # kasus 400
        status, body = http_post("/api/video", {"action": "aksi-ngawur", "video": rel(clip_a)})
        check("POST /api/video aksi tak dikenal -> 400",
              status == 400 and "tidak dikenal" in str(body.get("error", "")),
              f"status={status} body={str(body)[:120]}")
        status, body = http_post("/api/video", {"action": "speed", "video": rel(clip_a),
                                                "factor": "abc"})
        check("POST /api/video factor bukan angka -> 400", status == 400,
              f"status={status} body={str(body)[:120]}")
        status, body = http_post("/api/video", {"action": "speed"})
        check("POST /api/video tanpa video -> 400", status == 400,
              f"status={status} body={str(body)[:120]}")
        status, body = http_post("/api/video", {"action": "transition",
                                                "video": rel(clip_a)})
        check("POST /api/video transition 1 klip -> 400 (min 2)", status == 400,
              f"status={status} body={str(body)[:120]}")
        status, body = http_post("/api/video", {"action": "speed",
                                                "video": "output/xxx-tidak-ada.mp4"})
        check("POST /api/video video hilang -> 404", status == 404,
              f"status={status}")

        # /api/delete: file job + tandai history
        if jobs_done:
            jid, out_p = jobs_done[0]
            rel_out = rel(out_p)
            status, body = http_post("/api/delete", {"path": rel_out, "job_id": jid})
            ok = status == 200 and body.get("ok") is True and not out_p.exists()
            check("POST /api/delete hapus file output", ok,
                  f"status={status} body={str(body)[:150]} exists={out_p.exists()}")
            status, j = http_get(f"/api/job/{jid}")
            check("job setelah delete berstatus 'deleted'",
                  status == 200 and j.get("status") == "deleted",
                  f"status={status} job={str(j.get('status'))}")
            hist = json.loads(studio_ui.HISTORY_FILE.read_text(encoding="utf-8"))
            marked = [h for h in hist if h.get("job_id") == jid]
            check("history.json menandai job 'deleted'",
                  bool(marked) and marked[0].get("status") == "deleted",
                  f"items={str(marked)[:120]}")
        status, body = http_post("/api/delete", {"path": "core/paths.json"})
        check("POST /api/delete path di luar output/projects -> 400", status == 400,
              f"status={status} body={str(body)[:120]}")
        status, body = http_post("/api/delete", {"path": ""})
        check("POST /api/delete tanpa path -> 400", status == 400, f"status={status}")
        status, body = http_post("/api/delete", {"path": "output/ui-tidak-ada.mp4"})
        check("POST /api/delete file hilang -> 404", status == 404, f"status={status}")
    finally:
        finish(tmp, work)


def finish(tmp, work):
    # Bersihkan folder kerja verify di dalam proyek (file output job tetap
    # di output/ui sebagai artefak verifikasi).
    try:
        shutil.rmtree(work, ignore_errors=True)
    except Exception:
        pass
    try:
        shutil.rmtree(tmp, ignore_errors=True)
    except Exception:
        pass


if __name__ == "__main__":
    main()
    n_fail = sum(1 for _, ok, _ in RESULTS if not ok)
    n = len(RESULTS)
    print()
    print("=" * 72)
    print(f"HASIL: {n - n_fail}/{n} PASS, {n_fail} FAIL")
    print("=" * 72)
    for name, ok, detail in RESULTS:
        if not ok:
            print(f"  FAIL: {name} :: {detail}")
    sys.exit(0 if n_fail == 0 else 1)
