#!/usr/bin/env python3
"""Penyesuaian gambar nyata (Pillow) untuk panel "Sempurnakan gambar".

Sebelas slider -100..100 dipetakan ke operasi Pillow:
- brightness : faktor 1 + v/100  -> ImageEnhance.Brightness
- contrast   : faktor 1 + v/100  -> ImageEnhance.Contrast
- saturation : faktor 1 + v/100  -> ImageEnhance.Color
- sharpness  : faktor 1 + v/100  -> ImageEnhance.Sharpness
- warmth     : kanal R x (1 + 0.3*v/100), kanal B x (1 - 0.3*v/100),
               kanal G tetap (positif = lebih hangat, negatif = lebih dingin)
- shadow     : tone curve berbasis luma; positif mengangkat area gelap,
               negatif menggelapkan area gelap
- highlight  : tone curve berbasis luma; positif menaikkan area terang,
               negatif menekan area terang
- clarity    : kontras lokal radius besar; positif unsharp mask,
               negatif blur lembut (soft focus)
- dehaze     : kurve black point + sedikit pemulihan saturasi
               (menghilangkan kesan berkabut; hanya efektif positif)
- grain      : noise Gauss monokrom dicampur ke gambar (hanya positif)
- vignette   : masker radial; positif menggelapkan tepi, negatif mencerahkan
Tone curve menambah delta yang sama ke R/G/B (atau kanal L) sehingga hue
relatif terjaga dan hasil selalu terjepit 0..255.

Geometri opsional (crop rasio terpusat, rotasi 90/180/270 searah jarum jam,
flip horizontal/vertikal) diterapkan lebih dulu; adjust_image menerima
argumen geometry=None.

Nilai di luar -100..100 dijepit. Ukuran dan mode RGB/RGBA/L dipertahankan;
mode lain (P, CMYK, ...) diproses sebagai RGB/RGBA. Format keluaran mengikuti
ekstensi .png atau .jpg/.jpeg (JPEG kualitas 95).
"""

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, UnidentifiedImageError

SLIDERS = ("brightness", "contrast", "saturation", "warmth", "sharpness",
           "shadow", "highlight", "clarity", "dehaze", "grain", "vignette")
WARMTH_GAIN = 0.3
SHADOW_GAIN = 0.5
HIGHLIGHT_GAIN = 0.5
DEHAZE_MAX_BLACKPOINT = 30   # level 0..255 yang diangkat black point pada v=100
GRAIN_MAX_SIGMA = 28.0       # sigma noise pada v=100
GRAIN_MAX_BLEND = 0.35       # campuran noise maksimum pada v=100
JPEG_QUALITY = 95
_SAVE_FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}
_LABELS = {
    "brightness": "kecerahan",
    "contrast": "kontras",
    "saturation": "saturasi",
    "warmth": "kehangatan",
    "sharpness": "ketajaman",
    "shadow": "bayangan",
    "highlight": "sorotan",
    "clarity": "kejelasan",
    "dehaze": "dehaze",
    "grain": "grain",
    "vignette": "vinyet",
}


GEOM_RATIOS = {"1:1": (1, 1), "4:3": (4, 3), "3:2": (3, 2),
               "16:9": (16, 9), "9:16": (9, 16), "3:4": (3, 4), "2:3": (2, 3)}
# transpose untuk rotasi searah jarum jam (ROTATE_90 Pillow = berlawanan jarum)
_GEOM_TRANSPOSE = {90: Image.Transpose.ROTATE_270,
                   180: Image.Transpose.ROTATE_180,
                   270: Image.Transpose.ROTATE_90}


def _slider_values(params):
    """Nilai seluruh slider (angka/string, kosong = 0), jepit ke -100..100."""
    values = {}
    for name in SLIDERS:
        raw = params.get(name, "")
        if raw is None or (isinstance(raw, str) and raw.strip() == ""):
            values[name] = 0.0
            continue
        try:
            v = float(raw)
        except (TypeError, ValueError):
            raise ValueError(f"{name} harus berupa angka")
        if not math.isfinite(v):
            raise ValueError(f"{name} harus berupa angka")
        values[name] = max(-100.0, min(100.0, v))
    return values


def parse_sliders(params):
    """Ambil seluruh slider dari dict (angka atau string, kosong = 0),
    jepit ke -100..100.

    Raise ValueError berpesan Indonesia bila ada yang bukan angka atau
    semuanya nol ("Tidak ada perubahan")."""
    values = _slider_values(params)
    if not any(values[name] != 0 for name in SLIDERS):
        raise ValueError("Tidak ada perubahan")
    return values


def parse_geometry(params):
    """Geometri opsional: rotate (0/90/180/270 searah jarum jam), flipH/flipV,
    dan crop berupa rasio ("1:1", "4:3", "3:2", "16:9", "9:16", "3:4", "2:3").

    Raise ValueError berpesan Indonesia bila nilai tidak valid."""
    geom = {"rotate": 0, "flip_h": False, "flip_v": False, "crop": ""}
    raw = params.get("rotate")
    if raw is not None and not (isinstance(raw, str) and raw.strip() == ""):
        try:
            r = int(raw)
        except (TypeError, ValueError):
            raise ValueError("rotate harus kelipatan 90 derajat (0/90/180/270)")
        r %= 360
        if r not in (0, 90, 180, 270):
            raise ValueError("rotate harus kelipatan 90 derajat (0/90/180/270)")
        geom["rotate"] = r
    geom["flip_h"] = bool(params.get("flipH"))
    geom["flip_v"] = bool(params.get("flipV"))
    crop = str(params.get("crop") or "").strip()
    if crop and crop not in GEOM_RATIOS:
        raise ValueError(f"Rasio crop tidak dikenal: {crop}")
    geom["crop"] = crop
    return geom


def is_identity(geom):
    """True bila geometri tidak mengubah apa pun (tanpa crop/rotasi/flip)."""
    return not geom or not (geom.get("rotate") or geom.get("flip_h")
                            or geom.get("flip_v") or geom.get("crop"))


def parse_adjust(params):
    """Slider + geometri dari dict params; kembalikan (values, geom).

    Raise ValueError berpesan Indonesia hanya bila tidak ada perubahan sama
    sekali (semua slider nol dan geometri identitas)."""
    values = _slider_values(params)
    geom = parse_geometry(params)
    if not any(values.values()) and is_identity(geom):
        raise ValueError("Tidak ada perubahan")
    return values, geom


def describe_geometry(geom):
    """Ringkasan manusiawi geometri, mis. 'crop 1:1, rotasi 90°, flip horizontal'."""
    if is_identity(geom):
        return ""
    parts = []
    if geom.get("crop"):
        parts.append(f"crop {geom['crop']}")
    if geom.get("rotate"):
        parts.append(f"rotasi {geom['rotate']}\u00b0")
    if geom.get("flip_h"):
        parts.append("flip horizontal")
    if geom.get("flip_v"):
        parts.append("flip vertikal")
    return ", ".join(parts)


def describe(sliders, geom=None):
    """Ringkasan manusiawi slider (+geometri) yang berubah."""
    parts = []
    for name in SLIDERS:
        v = sliders.get(name, 0)
        if v:
            parts.append(f"{_LABELS[name]} {v:+g}")
    g = describe_geometry(geom)
    if g:
        parts.append(g)
    return ", ".join(parts)


def _working_copy(raw):
    """RGB/RGBA/L dipakai apa adanya; mode lain (P, CMYK, ...) dinormalisasi."""
    if raw.mode in ("RGB", "RGBA", "L"):
        return raw.copy()
    has_alpha = raw.mode in ("LA", "PA") or (
        raw.mode == "P" and "transparency" in raw.info)
    return raw.convert("RGBA" if has_alpha else "RGB")


def _apply_warmth(im, value):
    """Geser warna ke hangat (v > 0: R naik, B turun) atau dingin (v < 0)."""
    shift = WARMTH_GAIN * value / 100.0
    r_lut = [max(0, min(255, round(i * (1.0 + shift)))) for i in range(256)]
    b_lut = [max(0, min(255, round(i * (1.0 - shift)))) for i in range(256)]
    r, g, b, *rest = im.split()
    return Image.merge(im.mode, (r.point(r_lut), g, b.point(b_lut), *rest))


def _tone_delta_lut(shadow, highlight):
    """LUT 256 entri: delta kecerahan bertanda per level luma 0..255.

    Bobot kuadrat membuat area gelap terutama dipengaruhi shadow dan area
    terang terutama dipengaruhi highlight; transisi di tengah halus."""
    s = shadow / 100.0
    h = highlight / 100.0
    lut = []
    for i in range(256):
        level = i / 255.0
        delta = (SHADOW_GAIN * s * (1.0 - level) ** 2
                 + HIGHLIGHT_GAIN * h * level ** 2)
        lut.append(max(-255, min(255, round(delta * 255.0))))
    return lut


def _apply_tone(im, shadow, highlight):
    """Tone mapping bayangan/sorotan berbasis luma.

    Delta yang sama ditambahkan ke R/G/B (atau kanal L) sesuai luma piksel,
    sehingga perbedaan warna (hue) relatif terjaga; alpha tidak disentuh.
    Penjumlahan/pengurangan oleh ImageChops otomatis menjepit ke 0..255."""
    delta = _tone_delta_lut(shadow, highlight)
    luma = im.convert("L")
    up = luma.point([max(0, d) for d in delta])
    down = luma.point([max(0, -d) for d in delta])
    bands = im.split()
    if im.mode == "L":
        return ImageChops.subtract(ImageChops.add(bands[0], up), down)
    out = [ImageChops.subtract(ImageChops.add(b, up), down) for b in bands[:3]]
    out.extend(bands[3:])  # RGBA: alpha dipertahankan
    return Image.merge(im.mode, out)


def _apply_clarity(im, value):
    """Kontras lokal radius besar (gaya PhotoCraft "Clarity").

    Radius mengikuti ukuran gambar (1/50 sisi terpendek) sehingga yang
    ditonjolkan struktur besar, bukan detail halus. Positif = unsharp
    mask; negatif = blur lembut (soft focus)."""
    w, h = im.size
    radius = max(3.0, min(w, h) / 50.0)
    if value > 0:
        return im.filter(ImageFilter.UnsharpMask(
            radius=radius, percent=int(round(value * 1.5)), threshold=2))
    return im.filter(ImageFilter.GaussianBlur(
        radius=max(1.0, -value / 100.0 * radius / 2.0)))


def _apply_dehaze(im, value):
    """Kurangi kesan berkabut: angkat black point + pulihkan saturasi.

    Kabut menaikkan level tergelap dan menurunkan kontras; kurve
    x' = (x - b)/(255 - b) menurunkan kembali black point b, lalu
    saturasi dikembalikan sedikit. Nilai <= 0 tidak melakukan apa pun."""
    if value <= 0:
        return im
    s = value / 100.0
    b = DEHAZE_MAX_BLACKPOINT * s
    span = 255.0 - b
    lut = [max(0, min(255, round((x - b) / span * 255.0))) for x in range(256)]
    out = [band.point(lut) for band in im.split()]
    im = Image.merge(im.mode, out)
    if im.mode in ("RGB", "RGBA"):
        im = ImageEnhance.Color(im).enhance(1.0 + 0.2 * s)
    return im


def _apply_grain(im, value):
    """Noise Gauss monokrom (gaya film). Positif = grain; <= 0 = apa adanya."""
    if value <= 0:
        return im
    s = value / 100.0
    sigma = GRAIN_MAX_SIGMA * s
    noise = Image.effect_noise(im.size, sigma)
    if im.mode != "L":
        noise = Image.merge(im.mode, (noise, noise, noise, *im.split()[3:]))
    return Image.blend(im, noise, GRAIN_MAX_BLEND * s)


def _apply_vignette(im, value):
    """Masker radial: positif menggelapkan tepi, negatif mencerahkan tepi.

    Gradien radial Pillow (0 di tengah, 255 di sudut). Positif = multiply
    dengan pengali <= 1 (menggelapkan); negatif = screen (mencerahkan
    proporsional, putih tetap putih). Alpha tidak disentuh."""
    s = value / 100.0
    mask = Image.radial_gradient("L").resize(im.size)
    bands = im.split()
    if s > 0:
        lut = [max(0, min(255, round(255.0 * (1.0 - s * x / 255.0))))
               for x in range(256)]
        gain = mask.point(lut)
        out = [ImageChops.multiply(b, gain) for b in bands[:3]]
    else:
        lut = [max(0, min(255, round(-s * x))) for x in range(256)]
        lift = mask.point(lut)
        out = [ImageChops.screen(b, lift) for b in bands[:3]]
    out.extend(bands[3:])
    return Image.merge(im.mode, out)


def _apply_geometry(im, geom):
    """Crop (terpusat) -> flip -> rotasi searah jarum jam. Mengembalikan gambar baru."""
    if is_identity(geom):
        return im
    crop = geom.get("crop")
    if crop:
        rw, rh = GEOM_RATIOS[crop]
        target = rw / rh
        w, h = im.size
        ar = w / h
        if abs(ar - target) > 1e-3:  # rasio sudah sama -> tak perlu crop
            if ar > target:
                nw = max(1, round(h * target))
                box = ((w - nw) // 2, 0, (w - nw) // 2 + nw, h)
            else:
                nh = max(1, round(w / target))
                box = (0, (h - nh) // 2, w, (h - nh) // 2 + nh)
            im = im.crop(box)
    if geom.get("flip_h"):
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if geom.get("flip_v"):
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    rot = geom.get("rotate") or 0
    if rot in _GEOM_TRANSPOSE:
        im = im.transpose(_GEOM_TRANSPOSE[rot])
    return im


def adjust_image(src_path, out_path, brightness=0, contrast=0, saturation=0,
                 warmth=0, sharpness=0, shadow=0, highlight=0, clarity=0,
                 dehaze=0, grain=0, vignette=0, geometry=None):
    """Terapkan geometri (crop/rotasi/flip) + penyesuaian ke src_path, simpan ke out_path.

    Urutan: crop terpusat -> flip -> rotasi searah jarum jam -> slider.
    Raise ValueError bila tidak ada perubahan, gambar tidak terbaca, atau
    ekstensi tujuan bukan .png/.jpg/.jpeg."""
    src, out = Path(src_path), Path(out_path)
    fmt = _SAVE_FORMATS.get(out.suffix.lower())
    if not fmt:
        raise ValueError(
            f"Format tujuan tidak didukung: {out.suffix or '(tanpa ekstensi)'}")
    values = _slider_values({
        "brightness": brightness, "contrast": contrast,
        "saturation": saturation, "warmth": warmth, "sharpness": sharpness,
        "shadow": shadow, "highlight": highlight, "clarity": clarity,
        "dehaze": dehaze, "grain": grain, "vignette": vignette,
    })
    geom = geometry or {}
    if not any(values.values()) and is_identity(geom):
        raise ValueError("Tidak ada perubahan")
    try:
        with Image.open(src) as raw:
            raw.load()
            im = _working_copy(raw)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"Gambar tidak bisa dibaca: {src.name} ({exc})")

    im = _apply_geometry(im, geom)

    def factor(name):
        return 1.0 + values[name] / 100.0

    if values["brightness"]:
        im = ImageEnhance.Brightness(im).enhance(factor("brightness"))
    if values["contrast"]:
        im = ImageEnhance.Contrast(im).enhance(factor("contrast"))
    if values["saturation"] and im.mode in ("RGB", "RGBA"):
        im = ImageEnhance.Color(im).enhance(factor("saturation"))
    if values["warmth"] and im.mode in ("RGB", "RGBA"):
        im = _apply_warmth(im, values["warmth"])
    if values["shadow"] or values["highlight"]:
        im = _apply_tone(im, values["shadow"], values["highlight"])
    if values["dehaze"]:
        im = _apply_dehaze(im, values["dehaze"])
    if values["clarity"]:
        im = _apply_clarity(im, values["clarity"])
    if values["sharpness"]:
        im = ImageEnhance.Sharpness(im).enhance(factor("sharpness"))
    if values["grain"]:
        im = _apply_grain(im, values["grain"])
    if values["vignette"]:
        im = _apply_vignette(im, values["vignette"])

    if fmt == "JPEG" and im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    try:
        if fmt == "JPEG":
            im.save(tmp, format=fmt, quality=JPEG_QUALITY)
        else:
            im.save(tmp, format=fmt)
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
    return {"output": str(out), "width": im.width, "height": im.height,
            "mode": im.mode}
