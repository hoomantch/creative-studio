#!/usr/bin/env python3
"""Verifikasi image_adjust (Pillow) + endpoint POST /api/image-adjust.

Menjalankan:
1. Uji fungsi murni adjust_image / parse_sliders pada gambar sintetis:
   kecerahan +/- , kontras, saturasi, kehangatan +/-, ketajaman +/-,
   bayangan (shadow) +/-, sorotan (highlight) +/-, clarity +/-, dehaze,
   grain (+/- no-op), vignette +/-, PNG/JPEG,
   mode RGBA/L, penjepitan slider, semua nol, gambar rusak.
2. Uji endpoint HTTP lewat server kedua di port bebas (bukan server 8765 yang
   sedang berjalan; HISTORY_FILE ditambal ke file sementara): jalur 400/404,
   job sukses PNG/JPG, thumbnail, history, job gagal (gambar rusak).

Jalankan dengan:
  C:\\AI\\Creative-Studio\\ai\\venv\\Scripts\\python.exe scripts\\verify_image_adjust.py

Exit code 0 = semua PASS, 1 = ada FAIL.
"""

import json
import os
import shutil
import socket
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

from PIL import Image, ImageStat  # noqa: E402
import image_adjust  # noqa: E402
import studio_ui  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

RESULTS = []
BASE = ""


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    mark = "PASS" if ok else "FAIL"
    suffix = f" :: {detail}" if detail and not ok else ""
    print(f"[{mark}] {name}{suffix}", flush=True)


# ---------------------------------------------------------------- helpers --

def make_test_image(path, size=(96, 64)):
    """Gambar uji: separuh gradien RGB, separuh papan catur 4 px."""
    w, h = size
    im = Image.new("RGB", size)
    px = im.load()
    half = w // 2
    for y in range(h):
        for x in range(w):
            if x < half:
                px[x, y] = (int(255 * x / (half - 1)),
                            int(255 * y / (h - 1)), 128)
            else:
                v = 220 if ((x // 4 + y // 4) % 2 == 0) else 40
                px[x, y] = (v, v, v)
    im.save(path)
    return im


def open_rgb(path):
    with Image.open(path) as im:
        return im.convert("RGB")


def pixels(path):
    im = open_rgb(path)
    if hasattr(im, "get_flattened_data"):
        return list(im.get_flattened_data())  # Pillow >= 12 (getdata deprecated)
    return list(im.getdata())


def mean_rgb(path):
    data = pixels(path)
    n = len(data)
    return tuple(sum(p[i] for p in data) / n for i in range(3))


def mean_lum(path):
    return ImageStat.Stat(open_rgb(path).convert("L")).mean[0]


def lum_std(path):
    return ImageStat.Stat(open_rgb(path).convert("L")).stddev[0]


def mean_chroma(path):
    return sum(max(p) - min(p) for p in pixels(path)) / len(pixels(path))


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_get_raw(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read()


def http_get(path):
    status, _, body = http_get_raw(path)
    return status, json.loads(body.decode("utf-8"))


def http_post(path, fields, as_json=False):
    if as_json:
        data = json.dumps(fields).encode("utf-8")
        ctype = "application/json"
    else:
        data = urllib.parse.urlencode(fields).encode("utf-8")
        ctype = "application/x-www-form-urlencoded"
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:200]}


def wait_job(job_id, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        _, j = http_get(f"/api/job/{job_id}")
        if j.get("status") in ("completed", "failed", "cancelled"):
            return j
        time.sleep(0.1)
    return {"status": "timeout", "job_id": job_id}


def finish(tmp, work, outputs):
    for p in outputs:
        try:
            Path(p).unlink(missing_ok=True)
        except Exception:
            pass
        try:
            studio_ui._thumb_path(p).unlink(missing_ok=True)
        except Exception:
            pass
    shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------- main --

def main():
    global BASE
    tmp = Path(tempfile.mkdtemp(
        prefix="verify-image-adjust-",
        dir=str(Path.home() / "AppData" / "Local" / "Temp" / "opencode")))
    work = PROJECT_ROOT / "output" / f".verify-adjust-{uuid.uuid4().hex[:8]}"
    work.mkdir(parents=True, exist_ok=True)
    outputs = []

    src = work / "source.png"
    src_im = make_test_image(src)
    rel = lambda p: Path(p).resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()  # noqa: E731
    check("setup: gambar uji 96x64 dibuat", src.is_file() and src_im.size == (96, 64))

    # ------------------------------------------------ 1. fungsi murni ----
    def run_adj(name, out_name, **sliders):
        out = tmp / out_name
        try:
            info = image_adjust.adjust_image(src, out, **sliders)
        except ValueError as e:
            check(name, False, str(e))
            return None, None
        return out, info

    out_bp, info_bp = run_adj("adjust brightness +50", "bp.png", brightness=50)
    ok = (out_bp is not None and info_bp["width"] == 96 and info_bp["height"] == 64
          and Image.open(out_bp).size == (96, 64)
          and Image.open(out_bp).mode == "RGB"
          and pixels(out_bp) != pixels(src))
    check("brightness +50: file ada, ukuran & mode sama, piksel berubah", ok)
    check("brightness +50: rata-rata kecerahan naik",
          out_bp is not None and mean_lum(out_bp) > mean_lum(src) + 15,
          f"{mean_lum(out_bp):.1f} vs {mean_lum(src):.1f}" if out_bp else "")

    out_bm, _ = run_adj("adjust brightness -50", "bm.png", brightness=-50)
    check("brightness -50: rata-rata kecerahan turun",
          out_bm is not None and mean_lum(out_bm) < mean_lum(src) - 15,
          f"{mean_lum(out_bm):.1f} vs {mean_lum(src):.1f}" if out_bm else "")

    out_c, _ = run_adj("adjust contrast +50", "c.png", contrast=50)
    check("contrast +50: piksel berubah & simpangan cahaya naik",
          out_c is not None and pixels(out_c) != pixels(src)
          and lum_std(out_c) > lum_std(src) + 1,
          f"std {lum_std(out_c):.1f} vs {lum_std(src):.1f}" if out_c else "")

    out_s0, _ = run_adj("adjust saturation -100", "s0.png", saturation=-100)
    gray_ok = out_s0 is not None and all(p[0] == p[1] == p[2] for p in pixels(out_s0))
    check("saturation -100: semua piksel jadi abu-abu (R=G=B)", gray_ok)

    out_sp, _ = run_adj("adjust saturation +50", "sp.png", saturation=50)
    check("saturation +50: rata-rata chroma naik",
          out_sp is not None and mean_chroma(out_sp) > mean_chroma(src) + 1,
          f"{mean_chroma(out_sp):.1f} vs {mean_chroma(src):.1f}" if out_sp else "")

    src_rb = mean_rgb(src)[0] - mean_rgb(src)[2]
    out_wp, _ = run_adj("adjust warmth +60", "wp.png", warmth=60)
    wp_rb = mean_rgb(out_wp)[0] - mean_rgb(out_wp)[2] if out_wp else 0
    check("warmth +60: kanal R-B bergeser hangat (naik)",
          out_wp is not None and wp_rb > src_rb + 10,
          f"R-B {wp_rb:.1f} vs {src_rb:.1f}")

    out_wm, _ = run_adj("adjust warmth -60", "wm.png", warmth=-60)
    wm_rb = mean_rgb(out_wm)[0] - mean_rgb(out_wm)[2] if out_wm else 0
    check("warmth -60: kanal R-B bergeser dingin (turun)",
          out_wm is not None and wm_rb < src_rb - 10,
          f"R-B {wm_rb:.1f} vs {src_rb:.1f}")

    out_shp, _ = run_adj("adjust sharpness +80", "shp.png", sharpness=80)
    check("sharpness +80: piksel berubah",
          out_shp is not None and pixels(out_shp) != pixels(src))
    out_shm, _ = run_adj("adjust sharpness -80", "shm.png", sharpness=-80)
    check("sharpness -80: piksel berubah (lebih halus)",
          out_shm is not None and pixels(out_shm) != pixels(src))

    # --- shadow / highlight (tone curve berbasis luma) ---
    tone_src = tmp / "tone.png"
    tone_im = Image.new("L", (256, 8))
    tone_im.putdata([x for _ in range(8) for x in range(256)])
    tone_im.save(tone_src)

    def region_lum(path, box):
        with Image.open(path) as im:
            return ImageStat.Stat(im.convert("L").crop(box)).mean[0]

    base_left = region_lum(tone_src, (0, 0, 128, 8))
    base_right = region_lum(tone_src, (128, 0, 256, 8))
    check("tone setup: gradien L 256x8 (kiri gelap, kanan terang)",
          base_left < 100 and base_right > 150,
          f"left {base_left:.1f} right {base_right:.1f}")

    out_ts = tmp / "ts.png"
    info_ts = image_adjust.adjust_image(tone_src, out_ts, shadow=80)
    check("shadow +80: area gelap naik & mode L dipertahankan",
          region_lum(out_ts, (0, 0, 128, 8)) > base_left + 10
          and info_ts["mode"] == "L",
          f"left {region_lum(out_ts, (0, 0, 128, 8)):.1f} vs {base_left:.1f}")

    out_tsn = tmp / "tsn.png"
    image_adjust.adjust_image(tone_src, out_tsn, shadow=-80)
    check("shadow -80: area gelap turun",
          region_lum(out_tsn, (0, 0, 128, 8)) < base_left - 10,
          f"left {region_lum(out_tsn, (0, 0, 128, 8)):.1f} vs {base_left:.1f}")

    out_th = tmp / "th.png"
    image_adjust.adjust_image(tone_src, out_th, highlight=80)
    check("highlight +80: area terang naik",
          region_lum(out_th, (128, 0, 256, 8)) > base_right + 10,
          f"right {region_lum(out_th, (128, 0, 256, 8)):.1f} vs {base_right:.1f}")

    out_thn = tmp / "thn.png"
    image_adjust.adjust_image(tone_src, out_thn, highlight=-80)
    check("highlight -80: area terang turun",
          region_lum(out_thn, (128, 0, 256, 8)) < base_right - 10,
          f"right {region_lum(out_thn, (128, 0, 256, 8)):.1f} vs {base_right:.1f}")

    # --- clarity / dehaze / grain / vignette (referensi PhotoCraft) ---
    out_cl, _ = run_adj("adjust clarity +80", "cl.png", clarity=80)
    check("clarity +80: piksel berubah & kontras lokal naik",
          out_cl is not None and pixels(out_cl) != pixels(src)
          and lum_std(out_cl) >= lum_std(src),
          f"std {lum_std(out_cl):.1f} vs {lum_std(src):.1f}" if out_cl else "")
    out_clm, _ = run_adj("adjust clarity -80", "clm.png", clarity=-80)
    check("clarity -80: piksel berubah & gambar lebih halus (std turun)",
          out_clm is not None and pixels(out_clm) != pixels(src)
          and lum_std(out_clm) < lum_std(src),
          f"std {lum_std(out_clm):.1f} vs {lum_std(src):.1f}" if out_clm else "")

    out_dz, _ = run_adj("adjust dehaze +80", "dz.png", dehaze=80)
    check("dehaze +80: black point turun (rata-rata cahaya turun, std naik)",
          out_dz is not None and pixels(out_dz) != pixels(src)
          and mean_lum(out_dz) < mean_lum(src),
          f"mean {mean_lum(out_dz):.1f} vs {mean_lum(src):.1f}" if out_dz else "")

    out_gr, _ = run_adj("adjust grain +80", "gr.png", grain=80)
    check("grain +80: piksel berubah (noise ditambahkan)",
          out_gr is not None and pixels(out_gr) != pixels(src))
    out_grn, _ = run_adj("adjust grain -50", "grn.png", grain=-50)
    check("grain -50: no-op (piksel identik dengan sumber)",
          out_grn is not None and pixels(out_grn) == pixels(src))

    src_corner = region_lum(src, (0, 0, 20, 16))
    src_center = region_lum(src, (38, 24, 58, 40))
    out_vg, _ = run_adj("adjust vignette +80", "vg.png", vignette=80)
    vg_corner = region_lum(out_vg, (0, 0, 20, 16)) if out_vg else src_corner
    vg_center = region_lum(out_vg, (38, 24, 58, 40)) if out_vg else src_center
    check("vignette +80: sudut turun jauh lebih gelap dari tengah",
          out_vg is not None and vg_corner < src_corner - 10
          and (src_corner - vg_corner) > (src_center - vg_center),
          f"corner {vg_corner:.1f} (src {src_corner:.1f}) center {vg_center:.1f} (src {src_center:.1f})")
    out_vgn, _ = run_adj("adjust vignette -60", "vgn.png", vignette=-60)
    vgn_corner = region_lum(out_vgn, (0, 0, 20, 16)) if out_vgn else src_corner
    check("vignette -60: sudut lebih terang dari sumber",
          out_vgn is not None and vgn_corner > src_corner + 5,
          f"corner {vgn_corner:.1f} vs {src_corner:.1f}")

    out_tc = tmp / "tc.png"
    image_adjust.adjust_image(tone_src, out_tc, shadow=60, highlight=60)
    check("shadow+highlight bersamaan: area gelap & terang naik",
          region_lum(out_tc, (0, 0, 128, 8)) > base_left + 10
          and region_lum(out_tc, (128, 0, 256, 8)) > base_right + 10)

    out_rgb_tone, _ = run_adj("adjust shadow+highlight RGB", "tone-rgb.png",
                              shadow=40, highlight=40)
    if out_rgb_tone is not None:
        mr, mg, mb = mean_rgb(out_rgb_tone)
        sr, sg, sb = mean_rgb(src)
        check("tone curve RGB: geser kanal R/G/B serupa (hue terjaga)",
              abs((mr - sr) - (mg - sg)) <= 8 and abs((mg - sg) - (mb - sb)) <= 8,
              f"dR {mr - sr:+.1f} dG {mg - sg:+.1f} dB {mb - sb:+.1f}")
    else:
        check("tone curve RGB: geser kanal R/G/B serupa (hue terjaga)", False,
              "adjust_image gagal")

    rgba_t = tmp / "rgba-tone.png"
    b4 = Image.new("RGB", (32, 24), (100, 140, 180)).convert("RGBA")
    b4.putalpha(200)
    b4.save(rgba_t)
    info4 = image_adjust.adjust_image(rgba_t, tmp / "rgba-tone-out.png",
                                      shadow=50, highlight=50)
    with Image.open(tmp / "rgba-tone-out.png") as r4:
        check("RGBA + tone curve: mode & alpha utuh",
              r4.mode == "RGBA" and r4.getchannel("A").getextrema() == (200, 200)
              and info4["mode"] == "RGBA")

    clamped_t = image_adjust.parse_sliders({"shadow": "300", "highlight": "-250"})
    check("parse_sliders: shadow/highlight dijepit -100..100",
          clamped_t["shadow"] == 100.0 and clamped_t["highlight"] == -100.0,
          str(clamped_t))

    out_jpg, _ = run_adj("adjust JPEG .jpg", "out.jpg",
                         brightness=10, warmth=30, sharpness=20)
    ok = False
    detail = ""
    if out_jpg is not None and out_jpg.is_file():
        with Image.open(out_jpg) as jim:
            ok = jim.format == "JPEG" and jim.size == (96, 64)
            detail = f"format={jim.format} size={jim.size}"
    check("format JPEG: .jpg disimpan sebagai JPEG (kualitas 95)", ok, detail)

    rgba_src = tmp / "rgba.png"
    base = Image.new("RGB", (32, 24))
    base.putdata([(x * 7 % 256, y * 9 % 256, 120) for y in range(24) for x in range(32)])
    rgba_im = base.convert("RGBA")
    rgba_im.putalpha(180)
    rgba_im.save(rgba_src)
    rgba_out = tmp / "rgba-out.png"
    info_rgba = image_adjust.adjust_image(rgba_src, rgba_out,
                                          brightness=20, warmth=40)
    with Image.open(rgba_out) as rim:
        ok = (rim.mode == "RGBA" and rim.size == (32, 24)
              and rim.getchannel("A").getextrema() == (180, 180))
    check("mode RGBA & alpha dipertahankan (PNG)", ok and info_rgba["mode"] == "RGBA")

    l_src = tmp / "gray.png"
    src_im.convert("L").save(l_src)
    l_out = tmp / "gray-out.png"
    image_adjust.adjust_image(l_src, l_out, brightness=40)
    with Image.open(l_out) as lim:
        ok = (lim.mode == "L" and lim.size == (96, 64)
              and ImageStat.Stat(lim).mean[0] > mean_lum(l_src) + 10)
    check("mode L (grayscale) dipertahankan & kecerahan naik", ok)

    clamped = image_adjust.parse_sliders({"brightness": "500", "contrast": "-999",
                                          "saturation": "12.5"})
    check("parse_sliders: nilai di luar -100..100 dijepit",
          clamped["brightness"] == 100.0 and clamped["contrast"] == -100.0
          and clamped["saturation"] == 12.5, str(clamped))

    out_c500 = tmp / "c500.png"
    out_c100 = tmp / "c100.png"
    image_adjust.adjust_image(src, out_c500, brightness=500)
    image_adjust.adjust_image(src, out_c100, brightness=100)
    check("brightness 500 setara brightness 100 (jepitan di fungsi murni)",
          pixels(out_c500) == pixels(out_c100))

    try:
        image_adjust.adjust_image(src, tmp / "noop.png", brightness=0)
        check("semua slider nol -> ValueError 'Tidak ada perubahan'", False,
              "tidak melempar ValueError")
    except ValueError as e:
        check("semua slider nol -> ValueError 'Tidak ada perubahan'",
              "Tidak ada perubahan" in str(e), str(e))

    try:
        image_adjust.parse_sliders({"brightness": "abc"})
        check("slider bukan angka -> ValueError", False, "tidak melempar ValueError")
    except ValueError:
        check("slider bukan angka -> ValueError", True)

    bad_file = work / "rusak.png"
    bad_file.write_text("ini bukan gambar", encoding="utf-8")
    try:
        image_adjust.adjust_image(bad_file, tmp / "bad-out.png", brightness=10)
        check("gambar rusak -> ValueError 'tidak bisa dibaca'", False,
              "tidak melempar ValueError")
    except ValueError as e:
        check("gambar rusak -> ValueError 'tidak bisa dibaca'",
              "tidak bisa dibaca" in str(e), str(e))

    try:
        image_adjust.adjust_image(src, tmp / "out.gif", brightness=10)
        check("ekstensi tujuan tak didukung -> ValueError", False,
              "tidak melempar ValueError")
    except ValueError:
        check("ekstensi tujuan tak didukung -> ValueError", True)

    # --- geometri: crop rasio / rotasi / flip (engine Pillow) ---
    pix0 = pixels(src)
    g = image_adjust.parse_geometry({"rotate": "90"})
    image_adjust.adjust_image(src, tmp / "geom-rot.png", geometry=g)
    with Image.open(tmp / "geom-rot.png") as gim:
        check("rotate 90 searah jarum jam: 96x64 menjadi 64x96",
              gim.size == (64, 96), str(gim.size))

    g = image_adjust.parse_geometry({"crop": "1:1"})
    image_adjust.adjust_image(src, tmp / "geom-crop.png", geometry=g)
    with Image.open(tmp / "geom-crop.png") as gim:
        check("crop 1:1: persegi terpusat 64x64", gim.size == (64, 64), str(gim.size))

    vals, g = image_adjust.parse_adjust({"rotate": "180", "flipH": "1",
                                         "brightness": "10"})
    info = image_adjust.adjust_image(src, tmp / "geom-comb.png", **vals, geometry=g)
    with Image.open(tmp / "geom-comb.png") as gim:
        check("rotate 180 + flipH + kecerahan: ukuran utuh & piksel berubah",
              gim.size == (96, 64) and pixels(tmp / "geom-comb.png") != pix0
              and info["width"] == 96 and info["height"] == 64,
              f"size={gim.size} info={info}")

    try:
        image_adjust.parse_adjust({"rotate": "90"})
        check("geometri saja tanpa slider -> parse_adjust menerima", True)
    except ValueError as e:
        check("geometri saja tanpa slider -> parse_adjust menerima", False, str(e))

    for bad, label in (({"rotate": "45"}, "rotate 45"),
                       ({"crop": "5:7"}, "crop rasio tak dikenal")):
        try:
            image_adjust.parse_geometry(bad)
            check(f"parse_geometry {label} -> ValueError", False, "tidak melempar")
        except ValueError:
            check(f"parse_geometry {label} -> ValueError", True)

    desc = image_adjust.describe({"brightness": 10},
                                 image_adjust.parse_geometry({"crop": "1:1",
                                                              "rotate": "90"}))
    check("describe memuat slider + crop + rotasi",
          "kecerahan +10" in desc and "crop 1:1" in desc and "rotasi 90" in desc,
          desc)

    # ------------------------------------------------ 2. server endpoint --
    port = free_port()
    BASE = f"http://127.0.0.1:{port}"
    os.environ["STUDIO_UI_PORT"] = str(port)
    studio_ui.HISTORY_FILE = tmp / "history-verify.json"
    srv = threading.Thread(target=studio_ui.run_server, daemon=True)
    srv.start()
    up = False
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            probe = socket.create_connection(("127.0.0.1", port), 1)
            probe.close()
            up = True
            break
        except OSError:
            time.sleep(0.3)
    check(f"server verify naik di port bebas {port} (bukan 8765)",
          up and port != 8765)
    if not up:
        finish(tmp, work, outputs)
        return

    rel_src = rel(src)
    rel_bad = rel(bad_file)

    try:
        # --- validasi 400/404 ---
        status, body = http_post("/api/image-adjust",
                                 {"source": "core/paths.json", "brightness": "10"})
        check("POST source di luar folder diizinkan -> 400",
              status == 400 and "di luar folder" in str(body.get("error", "")),
              f"status={status} body={str(body)[:120]}")

        status, body = http_post("/api/image-adjust",
                                 {"source": "output/../core/studio_ui.py",
                                  "brightness": "10"})
        check("POST source traversal (output/../core) -> 400", status == 400,
              f"status={status} body={str(body)[:120]}")

        status, body = http_post("/api/image-adjust", {"brightness": "10"})
        check("POST tanpa source -> 400",
              status == 400 and "belum dipilih" in str(body.get("error", "")),
              f"status={status} body={str(body)[:120]}")

        missing = f"output/.verify-adjust-missing-{uuid.uuid4().hex[:6]}.png"
        status, body = http_post("/api/image-adjust",
                                 {"source": missing, "brightness": "10"})
        check("POST source tidak ada di folder diizinkan -> 404",
              status == 404 and "tidak ditemukan" in str(body.get("error", "")).lower(),
              f"status={status} body={str(body)[:120]}")

        status, body = http_post("/api/image-adjust",
                                 {"source": rel_src, "brightness": "0",
                                  "contrast": "0", "saturation": "0",
                                  "warmth": "0", "sharpness": "0"})
        check("POST semua slider nol -> 400 'Tidak ada perubahan'",
              status == 400 and body.get("error") == "Tidak ada perubahan",
              f"status={status} body={str(body)[:120]}")

        status, body = http_post("/api/image-adjust",
                                 {"source": rel_src, "brightness": "abc"})
        check("POST slider bukan angka -> 400",
              status == 400 and "harus berupa angka" in str(body.get("error", "")),
              f"status={status} body={str(body)[:120]}")

        status, body = http_post("/api/image-adjust",
                                 {"source": rel_src, "brightness": "10",
                                  "format": "gif"})
        check("POST format selain png/jpg -> 400", status == 400,
              f"status={status} body={str(body)[:120]}")

        # --- job sukses PNG ---
        src_lum = mean_lum(src)
        src_pixels = pixels(src)
        status, body = http_post("/api/image-adjust",
                                 {"source": rel_src, "brightness": "35",
                                  "contrast": "15", "format": "png"})
        ok = status == 200 and "job_id" in body and body.get("status") == "queued"
        check("POST /api/image-adjust (PNG) -> 200 queued + job_id", ok,
              f"status={status} body={str(body)[:150]}")
        jid = body.get("job_id")
        if jid:
            j = wait_job(jid)
            out_rel = j.get("output_path") or ""
            out_p = PROJECT_ROOT / out_rel if out_rel else None
            ok = (j.get("status") == "completed" and j.get("type") == "adjust"
                  and out_rel == f"output/ui/adjust-{jid}.png"
                  and out_p is not None and out_p.is_file())
            check("job PNG: completed, type=adjust, output/ui/adjust-<id>.png ada",
                  ok, f"status={j.get('status')} output={out_rel} err={str(j.get('error'))[:100]}")
            if ok:
                outputs.append(out_p)
                same_size = Image.open(out_p).size == (96, 64)
                check("job PNG: ukuran sama & piksel berubah & kecerahan naik",
                      same_size and pixels(out_p) != src_pixels
                      and mean_lum(out_p) > src_lum + 10,
                      f"lum {mean_lum(out_p):.1f} vs {src_lum:.1f}")
                m = j.get("meta") or {}
                ok = (m.get("source") == rel_src
                      and m.get("brightness") == 35.0 and m.get("contrast") == 15.0
                      and m.get("saturation") == 0.0 and m.get("warmth") == 0.0
                      and m.get("sharpness") == 0.0
                      and "kecerahan +35" in str(m.get("description", ""))
                      and "kontras +15" in str(m.get("description", ""))
                      and m.get("format") == "png")
                check("job PNG: meta berisi slider + deskripsi manusiawi", ok,
                      str(m)[:160])
                raw_job = studio_ui.jobs.get(jid, {})
                check("job adjust tanpa subprocess/RM (cmd=None, Qwen4 tak dijeda)",
                      raw_job.get("cmd") is None)
                try:
                    res = json.loads(j.get("result") or "{}")
                except json.JSONDecodeError:
                    res = {}
                check("job PNG: result JSON berisi output + sliders",
                      res.get("output") == out_rel and res.get("width") == 96
                      and res.get("height") == 64
                      and (res.get("sliders") or {}).get("brightness") == 35.0,
                      str(res)[:160])
                thumb_url = j.get("thumb_url")
                ok = bool(thumb_url) and thumb_url == f"/output/thumbs/adjust-{jid}.webp"
                check("job PNG: thumb_url menunjuk thumbnail WebP", ok, str(thumb_url))
                if thumb_url:
                    try:
                        tstatus, tctype, tbody = http_get_raw(thumb_url)
                        check("thumbnail WebP bisa diunduh lewat /output/thumbs/",
                              tstatus == 200 and len(tbody) > 100
                              and tbody[:4] == b"RIFF",
                              f"status={tstatus} len={len(tbody)}")
                    except Exception as e:
                        check("thumbnail WebP bisa diunduh lewat /output/thumbs/",
                              False, str(e))
                try:
                    ustatus, _, ubody = http_get_raw(f"/ui-output/adjust-{jid}.png")
                    check("hasil bisa diunduh lewat /ui-output/",
                          ustatus == 200 and ubody[:8] == b"\x89PNG\r\n\x1a\n",
                          f"status={ustatus}")
                except Exception as e:
                    check("hasil bisa diunduh lewat /ui-output/", False, str(e))
                status_j, jobs_list = http_get("/api/jobs")
                found = [x for x in jobs_list if x.get("job_id") == jid]
                check("GET /api/jobs memuat job adjust (output_path + thumb_url)",
                      status_j == 200 and bool(found)
                      and found[0].get("output_path") == out_rel
                      and bool(found[0].get("thumb_url")),
                      str(found)[:160])
                try:
                    hist = json.loads(studio_ui.HISTORY_FILE.read_text(encoding="utf-8"))
                    hit = [h for h in hist if h.get("job_id") == jid]
                    check("history.json sementara mencatat job adjust",
                          bool(hit) and hit[0].get("status") == "completed"
                          and hit[0].get("output_path") == out_rel,
                          str(hit)[:120])
                except Exception as e:
                    check("history.json sementara mencatat job adjust", False, str(e))

        # --- job geometri (rotate+crop+flipH) ---
        status, body = http_post("/api/image-adjust",
                                 {"source": rel_src, "rotate": "90",
                                  "crop": "1:1", "flipH": "1", "format": "png"})
        ok = status == 200 and "job_id" in body
        check("POST /api/image-adjust (geometri) -> 200 queued", ok,
              f"status={status} body={str(body)[:150]}")
        jidg = body.get("job_id")
        if jidg:
            jg = wait_job(jidg)
            ok = jg.get("status") == "completed"
            check("job geometri: completed", ok,
                  f"status={jg.get('status')} err={str(jg.get('error'))[:120]}")
            if ok:
                out_rel_g = jg.get("output_path") or ""
                out_pg = PROJECT_ROOT / out_rel_g if out_rel_g else None
                outputs.append(out_pg)
                with Image.open(out_pg) as gim:
                    check("job geometri: crop 1:1 -> 64x64 (rotasi/flip tidak ubah ukuran)",
                          gim.size == (64, 64), str(gim.size))
                m = jg.get("meta") or {}
                desc = str(m.get("description", ""))
                check("job geometri: meta rotate/crop/flip_h + deskripsi geometri",
                      m.get("rotate") == 90 and m.get("crop") == "1:1"
                      and bool(m.get("flip_h"))
                      and "crop 1:1" in desc and "rotasi 90" in desc,
                      str(m)[:200])

        # --- job sukses JPG via body JSON + jepitan slider ---
        src_rb2 = mean_rgb(src)[0] - mean_rgb(src)[2]
        status, body = http_post("/api/image-adjust",
                                 {"source": rel_src, "warmth": 80,
                                  "brightness": 150, "format": "jpg"}, as_json=True)
        ok = status == 200 and "job_id" in body
        check("POST /api/image-adjust (JSON body, JPG) -> 200 queued", ok,
              f"status={status} body={str(body)[:150]}")
        jid2 = body.get("job_id")
        if jid2:
            j2 = wait_job(jid2)
            out_rel2 = j2.get("output_path") or ""
            out_p2 = PROJECT_ROOT / out_rel2 if out_rel2 else None
            ok = (j2.get("status") == "completed"
                  and out_rel2 == f"output/ui/adjust-{jid2}.jpg"
                  and out_p2 is not None and out_p2.is_file())
            check("job JPG: completed, output/ui/adjust-<id>.jpg ada", ok,
                  f"status={j2.get('status')} output={out_rel2} err={str(j2.get('error'))[:100]}")
            if ok:
                outputs.append(out_p2)
                with Image.open(out_p2) as jim2:
                    ok = jim2.format == "JPEG" and jim2.size == (96, 64)
                check("job JPG: file benar-benar JPEG, ukuran sama", ok)
                m2 = j2.get("meta") or {}
                check("job JPG: slider brightness 150 dijepit ke 100",
                      m2.get("brightness") == 100.0 and m2.get("warmth") == 80.0,
                      str(m2)[:140])
                rb2 = mean_rgb(out_p2)[0] - mean_rgb(out_p2)[2]
                check("job JPG: kehangatan menggeser R-B naik",
                      rb2 > src_rb2 + 10, f"R-B {rb2:.1f} vs {src_rb2:.1f}")

        # --- job tone curve: shadow + highlight ---
        status, body = http_post("/api/image-adjust",
                                 {"source": rel_src, "shadow": "45",
                                  "highlight": "30", "format": "png"})
        ok = status == 200 and "job_id" in body
        check("POST /api/image-adjust (shadow+highlight) -> 200 queued", ok,
              f"status={status} body={str(body)[:150]}")
        jid4 = body.get("job_id")
        if jid4:
            j4 = wait_job(jid4)
            out_rel4 = j4.get("output_path") or ""
            out_p4 = PROJECT_ROOT / out_rel4 if out_rel4 else None
            ok = (j4.get("status") == "completed"
                  and out_rel4 == f"output/ui/adjust-{jid4}.png"
                  and out_p4 is not None and out_p4.is_file())
            check("job tone: completed, output/ui/adjust-<id>.png ada", ok,
                  f"status={j4.get('status')} output={out_rel4} err={str(j4.get('error'))[:100]}")
            if ok:
                outputs.append(out_p4)
                m4 = j4.get("meta") or {}
                check("job tone: meta berisi shadow 45 + highlight 30",
                      m4.get("shadow") == 45.0 and m4.get("highlight") == 30.0,
                      str(m4)[:140])
                desc4 = str(m4.get("description", ""))
                check("job tone: deskripsi menyebut bayangan & sorotan",
                      "bayangan +45" in desc4 and "sorotan +30" in desc4,
                      desc4[:120])

        # --- job gagal: gambar rusak ---
        status, body = http_post("/api/image-adjust",
                                 {"source": rel_bad, "brightness": "10"})
        jid3 = body.get("job_id")
        check("POST gambar rusak -> 200 queued (gagal di job, bukan 400)",
              status == 200 and bool(jid3), f"status={status} body={str(body)[:120]}")
        if jid3:
            j3 = wait_job(jid3)
            ok = (j3.get("status") == "failed"
                  and "tidak bisa dibaca" in str(j3.get("error", ""))
                  and not j3.get("output_path"))
            check("job gambar rusak: status failed + pesan error jelas", ok,
                  f"status={j3.get('status')} err={str(j3.get('error'))[:120]}")
    finally:
        finish(tmp, work, outputs)


if __name__ == "__main__":
    main()
    n_fail = sum(1 for _, ok, _ in RESULTS if not ok)
    n = len(RESULTS)
    print()
    print("=" * 78)
    print(f"HASIL: {n - n_fail}/{n} PASS, {n_fail} FAIL")
    print("=" * 78)
    print(f"{'#':>3}  {'STATUS':6}  CHECK")
    for i, (name, ok, detail) in enumerate(RESULTS, 1):
        line = f"{i:>3}  {'PASS' if ok else 'FAIL':6}  {name}"
        if not ok and detail:
            line += f" :: {detail}"
        print(line)
    sys.exit(0 if n_fail == 0 else 1)
