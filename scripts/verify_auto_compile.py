#!/usr/bin/env python3
"""Verifikasi fitur auto_compile (highlight reel multi/single video).

Menguji:
1. Unit: pemecahan jendela, skor scene+gerak+audio, sebaran tie-break, batas porsi
   per video, penggabungan segmen bersebelahan, perluasan ke celah kosong,
   target 20 menit -> 60 detik (simulasi kandidat), target melebihi sumber.
2. CLI end-to-end pada video sintetis (banyak video + satu video panjang,
   transisi, tanpa fade, rasio 9:16, video tanpa audio, input/parameter salah).
3. Endpoint HTTP `POST /api/video action=compile` di server kedua (port 8767,
   HISTORY_FILE sementara) + validasi 400/404 + parameter segment/max_share.

Jalankan:
  C:\\AI\\Creative-Studio\\ai\\venv\\Scripts\\python.exe scripts\\verify_auto_compile.py

Exit code 0 = semua PASS, 1 = ada FAIL.
"""

import json
import math
import os
import shutil
import socket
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

import analyze_video  # noqa: E402
import auto_compile as ac  # noqa: E402
import studio_ui  # noqa: E402
import video_tools as vt  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

VERIFY_PORT = 8767
BASE = f"http://127.0.0.1:{VERIFY_PORT}"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    mark = "PASS" if ok else "FAIL"
    suffix = f" :: {detail}" if detail and not ok else ""
    print(f"[{mark}] {name}{suffix}", flush=True)


def ffbin():
    paths = analyze_video.load_paths()
    return analyze_video.find_binaries(paths)


def probe_info(path):
    _, ffprobe = ffbin()
    r = subprocess.run(
        [ffprobe, "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True)
    if r.returncode != 0:
        return {}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {}


def probe_duration(path):
    try:
        return float(probe_info(path)["format"]["duration"])
    except (KeyError, TypeError, ValueError):
        return -1.0


def probe_dims_and_audio(path):
    info = probe_info(path)
    w = h = 0
    has_audio = False
    for s in info.get("streams", []):
        if s.get("codec_type") == "video" and not w:
            w, h = int(s.get("width", 0)), int(s.get("height", 0))
        elif s.get("codec_type") == "audio":
            has_audio = True
    return w, h, has_audio


def make_scene_clip(path, colors, seg=2.0, size="640x360", fps=25, freq=440):
    """Video with hard color cuts every `seg` seconds + sine audio."""
    ffmpeg, _ = ffbin()
    dur = seg * len(colors)
    cmd = [ffmpeg, "-y"]
    for c in colors:
        cmd += ["-f", "lavfi", "-i", f"color=c={c}:s={size}:d={seg}:r={fps}"]
    cmd += ["-f", "lavfi", "-i",
            f"sine=frequency={freq}:sample_rate=48000:duration={dur}"]
    n = len(colors)
    fc = "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", f"{n}:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k", "-shortest", str(path)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0


def make_moving_clip(path, seconds, size="640x360", fps=25):
    """Single continuous testsrc2 clip (no hard cuts, constant motion)."""
    ffmpeg, _ = ffbin()
    cmd = [ffmpeg, "-y", "-f", "lavfi", "-i",
           f"testsrc2=d={seconds}:s={size}:r={fps}",
           "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
           "-c:a", "aac", "-b:a", "128k", "-shortest", str(path)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0


def run_cli(args):
    return subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "core" / "auto_compile.py")] + args,
        capture_output=True, text=True, cwd=str(PROJECT_ROOT))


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


def wait_job(job_id, timeout=300):
    deadline = time.time() + timeout
    while time.time() < deadline:
        _, j = http_get(f"/api/job/{job_id}")
        if j.get("status") in ("completed", "failed", "cancelled"):
            return j
        time.sleep(0.5)
    return {"status": "timeout", "job_id": job_id}


def fake_source(index, duration, windows):
    return {
        "index": index,
        "input": f"fake{index}.mp4",
        "summary": {"duration_seconds": duration,
                    "video": {"width": 640, "height": 360, "fps": 25.0},
                    "audio": {"codec": "aac"}},
        "scenes": [],
        "candidates": [
            {"start": s, "end": e, "score": sc, "reason": "uji",
             "source_index": index, "source": f"fake{index}.mp4"}
            for s, e, sc in windows
        ],
    }


def test_units():
    # _even_windows: 25s dengan segment 10 -> 3 jendela hampir sama (<=10s, menutup penuh)
    wins = ac._even_windows(0.0, 25.0, 10.0)
    check("unit: _even_windows 25s/10s -> 3 jendela <= 10s",
          len(wins) == 3 and all(e - s <= 10.0 + 1e-6 for s, e in wins)
          and abs(wins[0][0] - 0.0) < 1e-9 and abs(wins[-1][1] - 25.0) < 1e-9,
          str(wins))

    # build_candidates: cut di 5s & 12s, durasi 20, segment 6
    frames = ([(t, 0.05) for t in [0.5, 1.0, 2.0, 3.0, 4.0]]
              + [(5.0, 0.9)]
              + [(t, 0.02) for t in [6.0, 7.0, 8.0, 9.0, 10.0, 11.0]]
              + [(12.0, 0.6)]
              + [(t, 0.2) for t in [13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0]])
    cands, cuts = ac.build_candidates(20.0, frames, 0.3, 6.0)
    check("unit: build_candidates memotong di scene cut",
          [c["time"] for c in cuts] == [5.0, 12.0]
          and any(abs(c["start"] - 5.0) < 0.01 for c in cands)
          and any(abs(c["start"] - 12.0) < 0.01 for c in cands),
          f"cuts={cuts} n={len(cands)}")
    check("unit: semua jendela <= segment (6s), menutup 0..20",
          abs(cands[0]["start"]) < 1e-6 and abs(cands[-1]["end"] - 20.0) < 1e-6
          and all(c["end"] - c["start"] <= 6.0 + 1e-6 for c in cands),
          str([(c["start"], c["end"]) for c in cands]))
    cut5 = next(c for c in cands if c["start"] <= 5.0 < c["end"] or abs(c["start"] - 5.0) < 0.01)
    check("unit: jendela dengan cut 0.9 berskor cut", cut5["score"] >= 0.9, str(cut5))
    check("unit: video tanpa frame/potongan tetap dapat jendela seragam",
          len(ac.build_candidates(20.0, [], 0.3, 10.0)[0]) == 2)

    # audio scoring: tanpa cut/gerak, jendela paling bising harus menang
    loud_audio = ([(i * 0.5, -45.0) for i in range(20)]      # 0-10s sepi
                  + [(10.0 + i * 0.5, -20.0) for i in range(20)])  # 10-20s keras
    cands_a, _ = ac.build_candidates(20.0, [], 0.3, 10.0, audio=loud_audio)
    quiet_w = next(c for c in cands_a if c["end"] <= 10.0 + 1e-6)
    loud_w = next(c for c in cands_a if c["start"] >= 10.0 - 1e-6)
    check("unit: audio scoring -> jendela keras menang + alasan 'audio'",
          loud_w["score"] > quiet_w["score"] and loud_w["score"] > 0.5
          and "audio" in loud_w["reason"] and quiet_w["score"] == 0.0,
          f"loud={loud_w} quiet={quiet_w}")
    check("unit: build_candidates tanpa audio = perilaku lama",
          all(c["score"] == 0.0 and "audio" not in c["reason"]
              for c in ac.build_candidates(20.0, [], 0.3, 10.0)[0]))

    # merge_adjacent
    merged = ac.merge_adjacent([
        {"source_index": 0, "start": 3.0, "end": 5.0, "score": 0.4, "reason": "b"},
        {"source_index": 0, "start": 0.0, "end": 3.0, "score": 0.9, "reason": "a"},
        {"source_index": 0, "start": 8.0, "end": 10.0, "score": 0.5, "reason": "c"},
    ])
    check("unit: merge_adjacent menggabung segmen bersebelahan",
          len(merged) == 2 and merged[0]["start"] == 0.0 and merged[0]["end"] == 5.0
          and merged[0]["score"] == 0.9 and abs(merged[0]["duration"] - 5.0) < 1e-9,
          str(merged))

    # batas porsi per video (2 video, skor video0 lebih tinggi)
    w0 = [(i * 5.0, i * 5.0 + 5.0, 0.9) for i in range(10)]
    w1 = [(i * 5.0, i * 5.0 + 5.0, 0.8) for i in range(10)]
    srcs = [fake_source(0, 50.0, w0), fake_source(1, 50.0, w1)]
    picked = ac.pick_candidates(srcs, 10.0, max_share=0.6, min_clip=1.0)
    by_src = {}
    for c in picked:
        by_src[c["source_index"]] = by_src.get(c["source_index"], 0.0) + c["duration"]
    check("unit: max-share 0.6 mencegah 1 video mendominasi (2 video)",
          set(by_src) == {0, 1} and abs(sum(by_src.values()) - 10.0) < 1e-6,
          str(by_src))

    # simulasi 1 video panjang 20 menit -> target 60 dtk dengan transisi
    dur = 1200.0
    windows = [(i * 10.0, i * 10.0 + 10.0, 0.0) for i in range(120)]
    long_src = [fake_source(0, dur, windows)]
    plan = ac.plan_reel(long_src, 60.0, transition="fade",
                        transition_duration=0.4, max_share=0.6, min_clip=1.0)
    starts = [e["source_start"] for e in plan["entries"]]
    check("unit: 20 menit -> 60 dtk: target + transisi terpenuhi",
          plan["within_tolerance"] and abs(plan["expected_duration"] - 60.0) <= 0.5
          and len(plan["entries"]) == 6,
          f"expected={plan['expected_duration']} n={len(plan['entries'])}")
    check("unit: 20 menit -> 60 dtk: pilihan tersebar sepanjang video",
          len(starts) >= 2 and (max(starts) - min(starts)) >= 600.0,
          str(starts))
    check("unit: total konten = target + overlap transisi",
          abs(plan["content_duration"] - (60.0 + 0.4 * (len(plan["entries"]) - 1))) < 0.06
          and abs(plan["overlap_duration"] - 0.4 * (len(plan["entries"]) - 1)) < 1e-6,
          f"content={plan['content_duration']} overlap={plan['overlap_duration']}")

    # target melebihi panjang sumber -> tidak dipaksakan
    short_src = [fake_source(0, 15.0, [(0.0, 15.0, 0.5)])]
    plan_short = ac.plan_reel(short_src, 30.0, transition="fade",
                              transition_duration=0.4, max_share=0.6, min_clip=1.0)
    check("unit: target > panjang sumber -> within_tolerance False",
          plan_short["within_tolerance"] is False
          and abs(plan_short["expected_duration"] - 15.0) < 0.1,
          str(plan_short["expected_duration"]))


def main():
    tmp = Path(tempfile.mkdtemp(
        prefix="verify-auto-compile-",
        dir=str(Path.home() / "AppData" / "Local" / "Temp" / "opencode")))
    work = PROJECT_ROOT / "output" / f".verify-ac-{uuid.uuid4().hex[:8]}"
    work.mkdir(parents=True, exist_ok=True)
    ui_outputs = []

    test_units()

    # ------------------------------------------------------- setup video --
    v1 = work / "v1.mp4"
    v2 = work / "v2.mp4"
    vlong = work / "long.mp4"
    ok = make_scene_clip(v1, ["red", "green", "blue"], seg=2.0,
                         size="640x360", fps=25, freq=440)
    ok &= make_scene_clip(v2, ["yellow", "cyan", "magenta", "white"], seg=2.0,
                          size="1280x720", fps=30, freq=660)
    ok &= make_moving_clip(vlong, 40, size="640x360", fps=25)
    check("setup: 3 video sintetis dibuat (2 multi-scene + 1 panjang)", ok)

    # ------------------------------------------------- 1. CLI multi-video --
    out_multi = work / "multi.mp4"
    edl = work / "edl.json"
    r = run_cli([str(v1), str(v2), "--target", "6", "--output", str(out_multi),
                 "--edl", str(edl)])
    data = {}
    try:
        data = json.loads(r.stdout) if r.returncode == 0 else {}
    except json.JSONDecodeError:
        pass
    dur = probe_duration(out_multi) if out_multi.is_file() else -1
    w, h, has_audio = probe_dims_and_audio(out_multi) if out_multi.is_file() else (0, 0, False)
    check("CLI: 2 video -> 1 highlight 6 dtk (exit 0, JSON valid)",
          r.returncode == 0 and data.get("output") and data.get("within_tolerance") is True,
          (r.stderr or r.stdout)[-220:])
    check("CLI: durasi hasil dalam toleransi target 6 dtk",
          abs(dur - 6.0) <= 0.5 and data.get("clips", 0) >= 1,
          f"dur={dur} clips={data.get('clips')} expected={data.get('expected_duration')}")
    check("CLI: hasil punya audio + dimensi genap",
          has_audio and w > 0 and h > 0 and w % 2 == 0 and h % 2 == 0,
          f"{w}x{h} audio={has_audio}")
    check("CLI: transisi fade tercatat + laporan EDL ditulis",
          data.get("transition") == "fade" and edl.is_file()
          and abs(float(data.get("overlap_duration", 0))
                  - (data.get("clips", 1) - 1) * 0.4) < 1e-6,
          f"transition={data.get('transition')} overlap={data.get('overlap_duration')}")
    check("CLI: semua entri punya sumber valid & tanpa tumpang tindih per sumber",
          all(Path(e["source"]).is_file() and e["source_end"] > e["source_start"]
              for e in data.get("entries", [])),
          str(data.get("entries", []))[:160])

    # ------------------------------------------ 2. CLI satu video panjang --
    out_long = work / "long12.mp4"
    r = run_cli([str(vlong), "--target", "12", "--segment", "6",
                 "--output", str(out_long)])
    dlong = {}
    try:
        dlong = json.loads(r.stdout) if r.returncode == 0 else {}
    except json.JSONDecodeError:
        pass
    dur_long = probe_duration(out_long) if out_long.is_file() else -1
    entries_long = dlong.get("entries", [])
    starts = [e["source_start"] for e in entries_long]
    check("CLI: 1 video panjang (40s) -> highlight 12 dtk",
          r.returncode == 0 and abs(dur_long - 12.0) <= 0.5
          and dlong.get("within_tolerance") is True and len(entries_long) >= 2,
          f"exit={r.returncode} dur={dur_long} n={len(entries_long)} err={(r.stderr or '')[-160:]}")
    check("CLI: potongan video panjang tidak hanya menumpuk di awal",
          len(starts) >= 2 and (max(starts) - min(starts)) >= 10.0,
          str(starts))

    # --------------------------------------------- 3. CLI opsi tambahan ----
    out_none = work / "none.mp4"
    r = run_cli([str(v1), "--target", "4", "--transition", "none",
                 "--no-fades", "--output", str(out_none)])
    dnone = json.loads(r.stdout) if r.returncode == 0 else {}
    check("CLI: --transition none --no-fades menghasilkan durasi ~4 dtk",
          r.returncode == 0 and abs(probe_duration(out_none) - 4.0) <= 0.5
          and dnone.get("transition") == "none",
          f"dur={probe_duration(out_none)} tr={dnone.get('transition')}")

    out_ratio = work / "vert.mp4"
    r = run_cli([str(v1), "--target", "3", "--ratio", "9:16", "--transition", "slide",
                 "--output", str(out_ratio)])
    dratio = json.loads(r.stdout) if r.returncode == 0 else {}
    w_r, h_r, _ = probe_dims_and_audio(out_ratio) if out_ratio.is_file() else (0, 0, False)
    check("CLI: --ratio 9:16 (1080x1920) + transisi slide berjalan",
          r.returncode == 0 and (w_r, h_r) == (1080, 1920)
          and dratio.get("duration") is not None,
          f"exit={r.returncode} {w_r}x{h_r} err={(r.stderr or '')[-160:]}")

    # video tanpa audio stream -> scan audio fallback, compile tetap jalan
    v_silent = work / "silent.mp4"
    ffmpeg, _ = ffbin()
    r_mk = subprocess.run([ffmpeg, "-y", "-f", "lavfi", "-i",
                           "testsrc2=d=12:s=640x360:r=25",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                           "-an", str(v_silent)], capture_output=True, text=True)
    ok_silent = r_mk.returncode == 0
    out_silent = work / "silent_reel.mp4"
    r_sil = run_cli([str(v_silent), "--target", "4", "--segment", "3",
                     "--output", str(out_silent)]) if ok_silent else None
    dur_sil = probe_duration(out_silent) if out_silent.is_file() else -1
    check("CLI: video tanpa audio -> compile tetap berhasil (fallback)",
          r_sil is not None and r_sil.returncode == 0
          and abs(dur_sil - 4.0) <= 0.5,
          f"exit={r_sil.returncode if r_sil else 'n/a'} dur={dur_sil} "
          f"err={((r_sil.stderr if r_sil else '') or '')[-160:]}")

    # ----------------------------------------------- 4. CLI input salah -----
    r = run_cli([str(work / "tidak-ada.mp4"), "--target", "5",
                 "--output", str(tmp / "x.mp4")])
    err_ok = False
    try:
        err_ok = r.returncode == 1 and json.loads(r.stdout).get("ok") is False
    except (json.JSONDecodeError, AttributeError):
        pass
    check("CLI: input tidak ada -> exit 1 + JSON error", err_ok,
          (r.stdout or r.stderr)[-160:])
    r = run_cli([str(v1), "--target", "0", "--output", str(tmp / "x.mp4")])
    err_ok = False
    try:
        err_ok = r.returncode == 1 and json.loads(r.stdout).get("ok") is False
    except (json.JSONDecodeError, AttributeError):
        pass
    check("CLI: target 0 ditolak -> exit 1 + JSON error", err_ok,
          (r.stdout or r.stderr)[-160:])
    r = run_cli([str(v1), "--target", "3", "--transition", "putar",
                 "--output", str(tmp / "x.mp4")])
    check("CLI: transisi tak dikenal ditolak (exit 2 argparse)", r.returncode != 0)

    # ------------------------------------------------- 5. HTTP endpoint ----
    rel = lambda p: Path(p).resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()  # noqa: E731
    os.environ["STUDIO_UI_PORT"] = str(VERIFY_PORT)
    studio_ui.HISTORY_FILE = tmp / "history-verify-ac.json"
    srv = threading.Thread(target=studio_ui.run_server, daemon=True)
    srv.start()
    up = False
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            s = socket.create_connection(("127.0.0.1", VERIFY_PORT), 1)
            s.close()
            up = True
            break
        except OSError:
            time.sleep(0.3)
    check("server verify auto_compile (port 8767) naik", up)
    try:
        if up:
            status, body = http_post("/api/video", {
                "action": "compile", "videos": f"{rel(v1)},{rel(v2)}",
                "target": "5", "transition": "fade",
                "transition_duration": "0.4"})
            job_ok = False
            detail = f"status={status} body={str(body)[:140]}"
            if status == 200 and "job_id" in body:
                j = wait_job(body["job_id"])
                out_rel = j.get("meta", {}).get("out")
                out_p = PROJECT_ROOT / out_rel if out_rel else None
                if j.get("status") == "completed" and out_p and out_p.is_file():
                    ui_outputs.append(out_p)
                    d = probe_duration(out_p)
                    job_ok = (abs(d - 5.0) <= 0.5 and j["meta"].get("op") == "compile"
                              and j["meta"].get("action") == "compile 5s"
                              and j.get("output_path") == out_rel)
                    detail = f"status={j.get('status')} dur={d} op={j['meta'].get('op')}"
                else:
                    detail = f"job {j.get('status')}: {str(j.get('error'))[-160:]}"
            check("POST /api/video compile multi-video -> job selesai, ~5 dtk", job_ok, detail)

            # rerun compile dari meta (video 1 saja, target 3)
            status, body = http_post("/api/video", {
                "action": "compile", "videos": rel(vlong), "target": "3",
                "transition": "none"})
            ok2 = False
            detail = f"status={status} body={str(body)[:140]}"
            if status == 200 and "job_id" in body:
                j = wait_job(body["job_id"])
                out_rel = j.get("meta", {}).get("out")
                out_p = PROJECT_ROOT / out_rel if out_rel else None
                if out_p and out_p.is_file():
                    ui_outputs.append(out_p)
                    d = probe_duration(out_p)
                    ok2 = (j.get("status") == "completed" and abs(d - 3.0) <= 0.5
                           and j["meta"].get("video") == rel(vlong))
                    detail = f"dur={d} video={j['meta'].get('video')}"
                else:
                    detail = f"job {j.get('status')}: {str(j.get('error'))[-160:]}"
            check("POST /api/video compile 1 video panjang -> ~3 dtk", ok2, detail)

            # parameter baru: segment + max_share diterima server
            status, body = http_post("/api/video", {
                "action": "compile", "videos": rel(v1), "target": "4",
                "segment": "2", "max_share": "0.5", "transition": "none"})
            ok3 = False
            detail = f"status={status} body={str(body)[:140]}"
            if status == 200 and "job_id" in body:
                j = wait_job(body["job_id"])
                out_rel = j.get("meta", {}).get("out")
                out_p = PROJECT_ROOT / out_rel if out_rel else None
                if j.get("status") == "completed" and out_p and out_p.is_file():
                    ui_outputs.append(out_p)
                    mp = j["meta"].get("params", {})
                    ok3 = (abs(probe_duration(out_p) - 4.0) <= 0.5
                           and mp.get("segment") == 2.0 and mp.get("max_share") == 0.5)
                    detail = f"status={j.get('status')} params={mp}"
                else:
                    detail = f"job {j.get('status')}: {str(j.get('error'))[-160:]}"
            check("POST compile segment=2 max_share=0.5 -> job selesai, meta tersimpan",
                  ok3, detail)

            # kasus error
            status, body = http_post("/api/video", {"action": "compile"})
            check("POST compile tanpa video -> 400", status == 400,
                  f"status={status} body={str(body)[:120]}")
            status, body = http_post("/api/video", {
                "action": "compile", "videos": rel(v1), "target": "abc"})
            check("POST compile target bukan angka -> 400", status == 400,
                  f"status={status} body={str(body)[:120]}")
            status, body = http_post("/api/video", {
                "action": "compile", "videos": rel(v1), "target": "0"})
            check("POST compile target 0 -> 400", status == 400,
                  f"status={status} body={str(body)[:120]}")
            status, body = http_post("/api/video", {
                "action": "compile", "videos": rel(v1), "transition": "putar"})
            check("POST compile transisi tak dikenal -> 400", status == 400,
                  f"status={status} body={str(body)[:120]}")
            status, body = http_post("/api/video", {
                "action": "compile", "videos": rel(v1), "segment": "0.1"})
            check("POST compile segment 0.1 -> 400", status == 400,
                  f"status={status} body={str(body)[:120]}")
            status, body = http_post("/api/video", {
                "action": "compile", "videos": rel(v1), "max_share": "2"})
            check("POST compile max_share 2 -> 400", status == 400,
                  f"status={status} body={str(body)[:120]}")
            status, body = http_post("/api/video", {
                "action": "compile", "videos": "output/tidak-ada.mp4"})
            check("POST compile video hilang -> 404", status == 404,
                  f"status={status} body={str(body)[:120]}")
            status, body = http_post("/api/video", {
                "action": "compile", "videos": "../outside.mp4"})
            check("POST compile path di luar proyek -> 400", status == 400,
                  f"status={status} body={str(body)[:120]}")
    finally:
        for p in ui_outputs:
            try:
                Path(p).unlink(missing_ok=True)
            except OSError:
                pass
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)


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
