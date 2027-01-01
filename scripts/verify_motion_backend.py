#!/usr/bin/env python3
"""Verifikasi backend Motion: template registry + /api/hf-catalog +
/api/motion-scaffold + upload materi /api/upload-motion-asset + wiring brief di /api/render.

Menjalankan:
1. Uji fungsi murni: load_motion_templates, _parse_hf_json, _normalize_catalog,
   _motion_slug, dan bentuk envelope asli `hf.cmd catalog --json`.
2. Uji endpoint HTTP lewat server kedua di port bebas (BUKAN server 8765 yang
   sedang berjalan; HISTORY_FILE ditambal ke file sementara).
3. Wiring /api/render diuji TANPA menjalankan job Resource Manager heavy:
   - jalur 400/404 lewat HTTP (tidak membuat job)
   - jalur sukses lewat FakeHandler yang mencegat create_job sehingga perintah
     RM heavy + meta {project, output, brief} diperiksa tanpa dieksekusi.

Jalankan dengan:
  C:\\AI\\Creative-Studio\\ai\\venv\\Scripts\\python.exe scripts\\verify_motion_backend.py

Exit code 0 = tidak ada FAIL, 1 = ada FAIL.
"""

import json
import os
import re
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

import studio_ui  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

RESULTS = []  # (name, status, detail) status: PASS / FAIL / SKIP
BASE = ""


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    RESULTS.append((name, status, detail))
    suffix = f" :: {detail}" if detail and not ok else ""
    print(f"[{status}] {name}{suffix}", flush=True)


def skip(name, detail=""):
    RESULTS.append((name, "SKIP", detail))
    suffix = f" :: {detail}" if detail else ""
    print(f"[SKIP] {name}{suffix}", flush=True)


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=40) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:200]}


def http_post(path, fields, as_json=True):
    if as_json:
        data = json.dumps(fields).encode("utf-8")
        ctype = "application/json"
    else:
        data = urllib.parse.urlencode(fields).encode("utf-8")
        ctype = "application/x-www-form-urlencoded"
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:200]}


def http_post_multipart(path, filename, content, field="file"):
    """Kirim multipart/form-data satu file; kembalikan (status, body_json)."""
    boundary = "----verify" + uuid.uuid4().hex[:8]
    parts = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8") + content + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        BASE + path, data=parts,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:200]}


class FakeHandler(studio_ui.StudioHTTPRequestHandler):
    """Handler tanpa socket: menangkap create_job agar RM heavy tidak jalan."""

    def __init__(self, params):
        self._params = params
        self.sent = None
        self.created = None

    def read_params(self):
        return dict(self._params)

    def send_json(self, data, status=200):
        self.sent = (status, data)

    def create_job(self, job_type, cmd, meta=None):
        self.created = (job_type, list(cmd), meta)
        return "fakejob1"


def main():
    global BASE
    tmp = Path(tempfile.mkdtemp(
        prefix="verify-motion-",
        dir=str(Path.home() / "AppData" / "Local" / "Temp" / "opencode")))
    motion_dir = studio_ui.MOTION_OUT_DIR
    motion_dir_existed = motion_dir.exists()
    created_projects = []

    # ------------------------------------------------ 1. fungsi murni ----
    templates = studio_ui.load_motion_templates()
    check("load_motion_templates: >= 3 template ditemukan", len(templates) >= 3,
          f"dapat {len(templates)}")
    required = {"id", "name_id", "name_en", "category", "desc_id", "desc_en",
                "duration", "width", "height", "preview_hint"}
    ok_fields = all(required <= set(t) and t["name_id"] and t["name_en"]
                    and t["desc_id"] and t["desc_en"] for t in templates)
    check("registry: semua template punya field wajib + nama/desc ID & EN",
          bool(templates) and ok_fields)
    check("registry: id template unik", len({t["id"] for t in templates}) == len(templates))

    placeholders_ok = True
    layout_ok = True
    layout_detail = ""
    for t in templates:
        folder = studio_ui.MOTION_TEMPLATES_DIR / t["id"]
        raw_html = (folder / "index.html").read_text(encoding="utf-8")
        if not all(tok in raw_html for tok in
                   ("{{TITLE}}", "{{SUBTITLE}}", "{{ACCENT}}", "{{COMP_ID}}",
                    "{{DURATION}}", "{{STYLE}}", "{{LOGO}}", "{{MEDIA}}", "{{AUDIO}}")):
            placeholders_ok = False
            layout_detail += f"{t['id']}: placeholder kurang; "
        checks = [
            ('data-composition-id="{{COMP_ID}}"', 'data-composition-id="{{COMP_ID}}"'),
            (f'data-width="{t["width"]}"', f'data-width="{t["width"]}"'),
            (f'data-height="{t["height"]}"', f'data-height="{t["height"]}"'),
            ('data-duration="{{DURATION}}"', 'data-duration="{{DURATION}}"'),
            ('data-style="{{STYLE}}"', 'data-style="{{STYLE}}"'),
            ("gsap.timeline({ paused: true", "GSAP timeline paused"),
            ("window.__timelines[comp] = tl", "window.__timelines[comp] = tl"),
        ]
        for needle, label in checks:
            if needle not in raw_html:
                layout_ok = False
                layout_detail += f"{t['id']} tanpa {label}; "
    check("template HTML: placeholder TITLE/SUBTITLE/ACCENT/COMP_ID lengkap",
          bool(templates) and placeholders_ok, layout_detail[:200])
    check("template HTML: struktur komposisi HyperFrames valid (dims/durasi/timeline)",
          bool(templates) and layout_ok, layout_detail[:200])

    prefix = '{"ok": true, "checked": []}\n'
    q_env = json.dumps({"query": "title", "tier": "words", "shown": 1, "total": 452,
                        "results": [{"name": "x", "type": "block", "title": "X",
                                     "description": "D", "tags": ["title-card"],
                                     "dimensions": {"width": 1920, "height": 1080},
                                     "duration": 5}]})
    parsed_q = studio_ui._parse_hf_json(prefix + q_env)
    check("_parse_hf_json: buang baris hf_path_check lalu baca envelope query",
          isinstance(parsed_q, dict) and parsed_q.get("query") == "title")
    parsed_l = studio_ui._parse_hf_json(prefix + '[{"name": "a"}]')
    check("_parse_hf_json: envelope array (tanpa query) terbaca",
          isinstance(parsed_l, list) and parsed_l[0]["name"] == "a")
    parsed_err = studio_ui._parse_hf_json(
        prefix + '{"ok":false,"error":{"code":"usage_error","message":"bad"}}')
    check("_parse_hf_json: envelope error CLI terbaca",
          isinstance(parsed_err, dict) and parsed_err["ok"] is False)
    check("_parse_hf_json: sampah -> None",
          studio_ui._parse_hf_json("bukan json sama sekali") is None)

    norm_q = studio_ui._normalize_catalog(json.loads(q_env))
    check("_normalize_catalog: envelope query -> items + matched(shown) + tier",
          norm_q is not None and norm_q["matched"] == 1 and norm_q["catalog_total"] == 452
          and norm_q["tier"] == "words" and len(norm_q["items"]) == 1
          and norm_q["items"][0]["tags"] == ["title-card"]
          and norm_q["items"][0]["width"] == 1920)
    norm_l = studio_ui._normalize_catalog([{"name": "b", "type": "component", "tags": []}])
    check("_normalize_catalog: envelope array -> matched = jumlah item",
          norm_l is not None and norm_l["matched"] == 1
          and norm_l["items"][0]["title"] == "b")
    check("_normalize_catalog: bentuk tak dikenal -> None",
          studio_ui._normalize_catalog({"foo": 1}) is None)

    check("_motion_slug: '../../Evil Title!!' -> 'evil-title'",
          studio_ui._motion_slug("..\\..\\Evil Title!!") == "evil-title")
    check("_motion_slug: simbol saja -> string kosong (memicu fallback)",
          studio_ui._motion_slug("../../..") == "")
    check("_motion_normalize_duration: clamp 3..120 + fallback default",
          studio_ui._motion_normalize_duration("abc", 5) == 5
          and studio_ui._motion_normalize_duration(1, 5) == 3
          and studio_ui._motion_normalize_duration(999, 5) == 120
          and studio_ui._motion_normalize_duration("7.5", 5) == 7.5)

    # Probe CLI sekali di luar HTTP untuk tahu apakah manifest lokal hidup.
    probe, probe_err = studio_ui._hf_catalog_fetch("title", "all", "")
    catalog_live = probe is not None and len(probe["items"]) > 0
    if catalog_live:
        check("hf.cmd catalog (probe lokal): query 'title' mengembalikan item "
              "(manifest cache, tanpa jaringan)", True)
    else:
        skip("hf.cmd catalog (probe lokal): query 'title' mengembalikan item",
             f"CLI gagal/offline: {probe_err}")

    # ------------------------------------------------ 2. server terisolasi --
    port = free_port()
    BASE = f"http://127.0.0.1:{port}"
    os.environ["STUDIO_UI_PORT"] = str(port)
    studio_ui.HISTORY_FILE = tmp / "history-verify.json"
    studio_ui.MOTION_STAGING_DIR = tmp / "motion-staging"  # isolasi staging upload
    studio_ui._hf_catalog_cache.clear()
    srv = threading.Thread(target=studio_ui.run_server, daemon=True)
    srv.start()
    up = False
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            probe_sock = socket.create_connection(("127.0.0.1", port), 1)
            probe_sock.close()
            up = True
            break
        except OSError:
            time.sleep(0.3)
    check(f"server verify naik di port bebas {port} (bukan 8765)", up and port != 8765)
    if not up:
        _cleanup(created_projects, motion_dir, motion_dir_existed, tmp)
        return

    # ------------------------------------------------ 3. GET templates ----
    status, body = http_get("/api/motion-templates")
    tpls = body.get("templates") if isinstance(body, dict) else None
    ok = (status == 200 and isinstance(tpls, list) and len(tpls) >= 3
          and {t["id"] for t in tpls} == {t["id"] for t in templates}
          and all(required <= set(t) for t in tpls))
    check("GET /api/motion-templates -> 200, >= 3 template + field lokal ID/EN", ok,
          f"status={status} body={str(body)[:150]}")

    # ------------------------------------------------ 4. GET hf-catalog ----
    if catalog_live:
        status, body = http_get("/api/hf-catalog?q=title&limit=5")
        items = body.get("items") if isinstance(body, dict) else None
        ok = (status == 200 and isinstance(items, list) and 1 <= len(items) <= 5
              and body.get("total", 0) >= len(items)
              and body.get("source") == "local-catalog"
              and all({"name", "type", "title", "description", "tags"} <= set(it)
                      for it in items))
        check("GET /api/hf-catalog?q=title&limit=5 -> 200, item ringkas + source local-catalog",
              ok, f"status={status} body={str(body)[:200]}")
        first = body
        first_items = items

        status2, body2 = http_get("/api/hf-catalog?q=title&limit=5")
        check("GET /api/hf-catalog panggilan kedua -> source 'cache', isi sama (5 menit)",
              status2 == 200 and body2.get("source") == "cache"
              and body2.get("items") == first_items,
              f"status={status2} source={body2.get('source')}")

        status3, body3 = http_get("/api/hf-catalog?q=title&limit=3")
        check("GET /api/hf-catalog limit=3 -> maksimal 3 item",
              status3 == 200 and len(body3.get("items", [])) <= 3
              and body3.get("total") == first.get("total"),
              f"len={len(body3.get('items', []))} total={body3.get('total')}")

        status4, body4 = http_get("/api/hf-catalog?q=zzqqxxnomatchterm")
        check("GET /api/hf-catalog tanpa hasil -> 200 items [] (bukan error)",
              status4 == 200 and body4.get("items") == [] and body4.get("total") == 0,
              f"status={status4} body={str(body4)[:150]}")

        status5, body5 = http_get(
            "/api/hf-catalog?tag=title-card&type=component&limit=10")
        its5 = body5.get("items") or []
        check("GET /api/hf-catalog tag=title-card&type=component -> 200, filter cocok",
              status5 == 200 and len(its5) >= 1
              and all(it.get("type") == "component" and "title-card" in it.get("tags", [])
                      for it in its5),
              f"status={status5} n={len(its5)}")
    else:
        skip("GET /api/hf-catalog?q=title&limit=5 (dan cek turunannya)",
             "CLI katalog tidak tersedia; dilewati, bukan PASS palsu")

    status, body = http_get("/api/hf-catalog?q=title&type=bogus")
    check("GET /api/hf-catalog type tidak valid -> 400",
          status == 400 and "type" in str(body.get("error", "")).lower(),
          f"status={status} body={str(body)[:120]}")
    status, body = http_get("/api/hf-catalog?tag=bad%20tag!")
    check("GET /api/hf-catalog tag karakter aneh -> 400",
          status == 400 and "tag" in str(body.get("error", "")).lower(),
          f"status={status} body={str(body)[:120]}")

    # CLI gagal (script hilang) -> 502 JSON rapi, server tetap hidup.
    orig_cmd = studio_ui.HF_CATALOG_CMD
    try:
        studio_ui.HF_CATALOG_CMD = ["scripts\\__tidak_ada__.cmd", "catalog"]
        studio_ui._hf_catalog_cache.clear()
        status, body = http_get("/api/hf-catalog?q=title")
        check("GET /api/hf-catalog saat CLI gagal -> 502 {items:[], error} (server tak crash)",
              status == 502 and body.get("items") == [] and bool(body.get("error")),
              f"status={status} body={str(body)[:160]}")
    finally:
        studio_ui.HF_CATALOG_CMD = orig_cmd
        studio_ui._hf_catalog_cache.clear()
    status, body = http_get("/api/hf-catalog?q=title&limit=2")
    check("GET /api/hf-catalog pulih setelah CLI kembali -> 200",
          status == 200 and len(body.get("items", [])) == 2,
          f"status={status} body={str(body)[:120]}")

    # ------------------------------------------------ 5. POST scaffold ----
    status, body = http_post("/api/motion-scaffold",
                             {"template": "tidak-ada", "title": "X"})
    check("POST /api/motion-scaffold template tak dikenal -> 400",
          status == 400 and "tidak dikenal" in str(body.get("error", "")).lower(),
          f"status={status} body={str(body)[:120]}")

    status, body = http_post("/api/motion-scaffold",
                             {"template": "../judul", "title": "X"})
    check("POST /api/motion-scaffold template traversal '../judul' -> 400",
          status == 400, f"status={status} body={str(body)[:120]}")

    xss_title = 'Promo <script>alert(1)</script> & Uji'
    xss_sub = 'Sub <b>"kutip"</b> & \'x\''
    status, body = http_post("/api/motion-scaffold", {
        "template": "judul", "title": xss_title, "subtitle": xss_sub,
        "brief": "Brief uji gerakan pembuka", "accent": "#00AAFF",
        "duration": 20, "style": "  3D   Brand  ",
    })
    proj_rel = body.get("project", "") if isinstance(body, dict) else ""
    proj_dir = PROJECT_ROOT / proj_rel if proj_rel else None
    ok = (status == 200 and proj_rel.startswith("output/ui/motion/")
          and proj_dir is not None and proj_dir.is_dir())
    check("POST /api/motion-scaffold (judul, JSON body) -> 200 + folder proyek",
          ok, f"status={status} body={str(body)[:200]}")
    if ok:
        created_projects.append(proj_dir)
        files_ok = all((proj_dir / f).is_file() for f in
                       ("index.html", "hyperframes.json", "meta.json",
                        "package.json", "brief.json"))
        check("scaffold: 5 file proyek tertulis (index/hyperframes/meta/package/brief)",
              files_ok, str(sorted(p.name for p in proj_dir.iterdir())))
        htm = (proj_dir / "index.html").read_text(encoding="utf-8")
        check("scaffold: judul <script> di-escape jadi teks (tidak ada tag mentah)",
              "&lt;script&gt;alert(1)&lt;/script&gt;" in htm
              and "<script>alert(1)</script>" not in htm)
        check("scaffold: kutip & apostrof subtitle ikut di-escape",
              "&lt;b&gt;&quot;kutip&quot;&lt;/b&gt; &amp; &#x27;x&#x27;" in htm)
        check("scaffold: tidak ada placeholder {{...}} tersisa",
              not re.search(r"\{\{[A-Z_]+\}\}", htm))
        slug = body.get("slug", "")
        comp_id = f"motion-{slug}"
        check("scaffold: aksen #00aaff dipakai & composition id cocok dengan slug",
              "#00aaff" in htm and f'data-composition-id="{comp_id}"' in htm
              and "window.__timelines[comp] = tl" in htm
              and body.get("composition_id") == comp_id,
              f"comp_id={comp_id}")
        check("scaffold: data-width/height/duration/style = 1920x1080x20 / 3D Brand",
              'data-width="1920"' in htm and 'data-height="1080"' in htm
              and 'data-duration="20"' in htm and 'data-style="3D Brand"' in htm
              and body.get("duration") == 20 and body.get("style") == "3D Brand")
        bref = None
        try:
            bref = json.loads((proj_dir / "brief.json").read_text(encoding="utf-8"))
        except Exception:
            pass
        check("scaffold: brief.json berisi template/title/subtitle/brief/created_at",
              isinstance(bref, dict) and bref.get("template") == "judul"
              and bref.get("title") == xss_title and bref.get("subtitle") == xss_sub
              and bref.get("brief") == "Brief uji gerakan pembuka"
              and bool(bref.get("created_at")), str(bref)[:160])
        check("scaffold: brief.json menyimpan duration/style/width/height",
              isinstance(bref, dict) and bref.get("duration") == 20
              and bref.get("style") == "3D Brand"
              and bref.get("width") == 1920 and bref.get("height") == 1080,
              str(bref)[:200] if isinstance(bref, dict) else str(bref))
        meta_ok = False
        try:
            mj = json.loads((proj_dir / "meta.json").read_text(encoding="utf-8"))
            hj = json.loads((proj_dir / "hyperframes.json").read_text(encoding="utf-8"))
            pj = json.loads((proj_dir / "package.json").read_text(encoding="utf-8"))
            meta_ok = (mj.get("id") == slug and mj.get("name") == xss_title
                       and isinstance(hj.get("paths"), dict) and hj.get("$schema")
                       and pj.get("type") == "module" and pj.get("name") == slug)
        except Exception:
            meta_ok = False
        check("scaffold: meta.json/hyperframes.json/package.json JSON valid", meta_ok)

        status_hf, hf_list = http_get("/api/hf-projects")
        check("GET /api/hf-projects memuat proyek hasil scaffold",
              status_hf == 200 and proj_rel in hf_list, f"list={hf_list[-3:]}")

        status, body_dup = http_post("/api/motion-scaffold", {
            "template": "judul", "title": xss_title, "subtitle": "dup"})
        dup_rel = body_dup.get("project", "")
        dup_dir = PROJECT_ROOT / dup_rel if dup_rel else None
        ok_dup = (status == 200 and dup_rel.endswith("-2")
                  and dup_rel != proj_rel and dup_dir is not None and dup_dir.is_dir())
        check("scaffold: judul sama -> folder unik dengan sufiks -2", ok_dup,
              f"status={status} dup={dup_rel}")
        if dup_dir is not None and dup_dir.is_dir():
            created_projects.append(dup_dir)

    for bad_accent in ("red", "javascript:alert(1)", "#12345", "#1234567"):
        status, body = http_post("/api/motion-scaffold", {
            "template": "promo", "title": "Aksen", "accent": bad_accent})
        if status != 400:
            break
    check("scaffold: aksen bukan hex #RRGGBB -> 400", status == 400,
          f"status={status} body={str(body)[:120]}")

    # form-encoded (bukan JSON) + default accent + template sosial (9:16)
    status, body = http_post("/api/motion-scaffold", {
        "template": "sosial", "title": "Promo Test", "subtitle": "Vertikal",
        "brief": "Brief vertikal"}, as_json=False)
    sos_rel = body.get("project", "")
    sos_dir = PROJECT_ROOT / sos_rel if sos_rel else None
    ok = status == 200 and sos_dir is not None and sos_dir.is_dir()
    check("scaffold: form-urlencoded + template sosial -> 200", ok,
          f"status={status} body={str(body)[:160]}")
    if ok:
        created_projects.append(sos_dir)
        htm = (sos_dir / "index.html").read_text(encoding="utf-8")
        check("scaffold sosial: aksen default #c4122f + kanvas 1080x1920 durasi 6",
              "#c4122f" in htm and 'data-width="1080"' in htm
              and 'data-height="1920"' in htm and 'data-duration="6"' in htm)

    # nilai user berisi {{ACCENT}} tidak boleh disubstitusi ulang
    status, body = http_post("/api/motion-scaffold", {
        "template": "kutipan", "title": "Pakai {{ACCENT}} apa adanya",
        "subtitle": "Kutipan"})
    inj_rel = body.get("project", "")
    inj_dir = PROJECT_ROOT / inj_rel if inj_rel else None
    ok = status == 200 and inj_dir is not None and inj_dir.is_dir()
    check("scaffold: template kutipan (1:1) -> 200", ok,
          f"status={status} body={str(body)[:160]}")
    if ok:
        created_projects.append(inj_dir)
        htm = (inj_dir / "index.html").read_text(encoding="utf-8")
        check("scaffold: placeholder di judul user tidak disubstitusi ulang",
              "Pakai {{ACCENT}} apa adanya" in htm and "#c4122f" in htm)

    # judul kosong -> slug fallback motion-<time>; traversal di judul dijinakkan
    status, body = http_post("/api/motion-scaffold", {
        "template": "judul", "title": "", "subtitle": "Kosong"})
    fb_rel = body.get("project", "")
    fb_dir = PROJECT_ROOT / fb_rel if fb_rel else None
    ok = (status == 200 and re.match(r"^output/ui/motion/motion-\d+$", fb_rel) is not None
          and fb_dir is not None and fb_dir.is_dir())
    check("scaffold: judul kosong -> slug fallback motion-<time>", ok,
          f"status={status} rel={fb_rel}")
    if fb_dir is not None and fb_dir.is_dir():
        created_projects.append(fb_dir)
        htm = (fb_dir / "index.html").read_text(encoding="utf-8")
        check("scaffold: judul kosong memakai teks bawaan 'Judul Baru'",
              'id="title">Judul Baru</h1>' in htm)

    status, body = http_post("/api/motion-scaffold", {
        "template": "judul", "title": "..\\..\\..\\Keluar", "subtitle": "Traversal"})
    tr_rel = body.get("project", "")
    tr_dir = PROJECT_ROOT / tr_rel if tr_rel else None
    ok = (status == 200 and tr_rel == "output/ui/motion/keluar"
          and tr_dir is not None and tr_dir.is_dir()
          and tr_dir.resolve().is_relative_to(studio_ui.UI_OUTPUT_DIR.resolve()))
    check("scaffold: judul traversal tetap di dalam output/ui/motion/", ok,
          f"status={status} rel={tr_rel}")
    if tr_dir is not None and tr_dir.is_dir():
        created_projects.append(tr_dir)

    # --------------------------------------- 5b. upload materi brand ----
    png = (b"\x89PNG\r\n\x1a\n" + bytes(range(64)) * 4)  # isi abu-abu, valid utk uji
    status, body = http_post_multipart(
        "/api/upload-motion-asset?kind=logo", "logo-uji.png", png)
    staged = studio_ui.MOTION_STAGING_DIR / str(body.get("name", "")) if status == 200 else None
    ok = (status == 200 and body.get("ok") is True and body.get("name") == "logo-uji.png"
          and staged is not None and staged.is_file())
    check("POST /api/upload-motion-asset?kind=logo (PNG) -> 200 + file masuk staging",
          ok, f"status={status} body={str(body)[:160]}")

    status, body = http_post_multipart("/api/upload-motion-asset?kind=bogus", "a.png", png)
    check("upload materi kind tidak dikenal -> 400",
          status == 400 and bool(body.get("error")), f"status={status} body={str(body)[:120]}")

    status, body = http_post_multipart(
        "/api/upload-motion-asset?kind=logo", "catatan.txt", b"bukan gambar")
    check("upload materi logo berformat .txt -> 400",
          status == 400 and "format" in str(body.get("error", "")).lower(),
          f"status={status} body={str(body)[:120]}")

    status, body_music = http_post_multipart(
        "/api/upload-motion-asset?kind=music", "musik-uji.mp3",
        b"ID3" + bytes(64))
    check("POST /api/upload-motion-asset?kind=music (MP3) -> 200",
          status == 200 and body_music.get("name") == "musik-uji.mp3",
          f"status={status} body={str(body_music)[:120]}")
    status, body_media = http_post_multipart(
        "/api/upload-motion-asset?kind=media", "foto-uji.png", png)
    check("POST /api/upload-motion-asset?kind=media (PNG) -> 200",
          status == 200 and body_media.get("name") == "foto-uji.png",
          f"status={status} body={str(body_media)[:120]}")

    markup = studio_ui._motion_asset_markup(
        {"logo": ["logo uji.png"], "media": ["klip.mp4"], "music": ["lagu.mp3"]}, 12)
    check("_motion_asset_markup: logo/media video/audio terpasang dengan atribut waktu",
          "asset-logo" in markup[0] and "logo%20uji.png" in markup[0]
          and '<video class="asset-media"' in markup[1] and "muted" in markup[1]
          and 'data-duration="12"' in markup[1] and 'src="assets/lagu.mp3"' in markup[2]
          and 'data-start="0"' in markup[2] and 'data-duration="12"' in markup[2]
          and 'data-volume="0.8"' in markup[2] and 'data-fade-in="0.4"' in markup[2],
          str(markup)[:240])

    # scaffold dengan materi: file staging pindah ke <proyek>/assets/ + brief.json
    status, body = http_post("/api/motion-scaffold", {
        "template": "judul", "title": "Proksi Materi", "subtitle": "M",
        "assets": json.dumps([{"kind": "logo", "file": "logo-uji.png"},
                              {"kind": "media", "file": "foto-uji.png"},
                              {"kind": "music", "file": "musik-uji.mp3"},
                              {"kind": "music", "file": "tidak-ada.mp3"}]),
    }, as_json=False)
    as_rel = body.get("project", "") if isinstance(body, dict) else ""
    as_dir = PROJECT_ROOT / as_rel if as_rel else None
    ok = status == 200 and as_dir is not None and as_dir.is_dir()
    check("scaffold + assets -> 200 (form-urlencoded, assets JSON string)",
          ok, f"status={status} body={str(body)[:160]}")
    if ok:
        created_projects.append(as_dir)
        asset_file = as_dir / "assets" / "logo-uji.png"
        check("scaffold: materi pindah ke <proyek>/assets/ dan hilang dari staging",
              asset_file.is_file() and not staged.exists()
              and (as_dir / "assets" / "musik-uji.mp3").is_file()
              and (as_dir / "assets" / "foto-uji.png").is_file())
        bref2 = None
        try:
            bref2 = json.loads((as_dir / "brief.json").read_text(encoding="utf-8"))
        except Exception:
            pass
        check("scaffold: brief.json mencatat assets yang benar (file hilang diabaikan)",
              isinstance(bref2, dict)
              and bref2.get("assets") == [
                  {"kind": "logo", "path": "assets/logo-uji.png"},
                  {"kind": "media", "path": "assets/foto-uji.png"},
                  {"kind": "music", "path": "assets/musik-uji.mp3"},
              ],
              str(bref2.get("assets") if isinstance(bref2, dict) else bref2)[:200])
        htm_as = (as_dir / "index.html").read_text(encoding="utf-8")
        check("scaffold: logo/media/audio masuk ke HTML komposisi",
              '<img class="asset-logo" src="assets/logo-uji.png" alt="">' in htm_as
              and '<img class="asset-media" src="assets/foto-uji.png" alt="">' in htm_as
              and '<audio id="bgm" src="assets/musik-uji.mp3" data-start="0" '
                  'data-duration="5" data-volume="0.8" data-fade-in="0.4" '
                  'data-fade-out="0.6" preload="auto"></audio>' in htm_as,
              htm_as[htm_as.find("asset-logo") - 20:][:200] if "asset-logo" in htm_as else "no asset-logo")
        check("scaffold: respons melaporkan jumlah materi",
              body.get("assets") == 3, str(body)[:120])

    # scaffold tanpa materi -> brief.json tetap punya kunci assets []
    status, body = http_post("/api/motion-scaffold", {
        "template": "judul", "title": "Tanpa Materi"})
    nm_rel = body.get("project", "") if isinstance(body, dict) else ""
    nm_dir = PROJECT_ROOT / nm_rel if nm_rel else None
    bref3 = None
    try:
        bref3 = json.loads((nm_dir / "brief.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    check("scaffold tanpa assets -> 200 + brief.json assets [] (konsisten)",
          status == 200 and nm_dir is not None and nm_dir.is_dir()
          and isinstance(bref3, dict) and bref3.get("assets") == [],
          f"status={status}")
    if nm_dir is not None and nm_dir.is_dir():
        created_projects.append(nm_dir)

    # --------------------------------------- 5c. preflight + lint gate ----
    pre_rel = (created_projects[0].relative_to(PROJECT_ROOT.resolve()).as_posix()
               if created_projects else "")
    if pre_rel:
        status, body = http_post("/api/motion-preflight",
                                 {"project": pre_rel, "mode": "lint"})
        check("POST /api/motion-preflight mode=lint proyek valid -> 200 ok",
              status == 200 and body.get("ok") is True and body.get("mode") == "lint"
              and body.get("errorCount") == 0
              and isinstance(body.get("findings"), list)
              and isinstance(body.get("elapsed_ms"), int),
              f"status={status} body={str(body)[:180]}")
        status, body = http_post("/api/motion-preflight",
                                 {"project": pre_rel, "mode": "check"})
        secs = body.get("sections") if isinstance(body, dict) else None
        check("POST /api/motion-preflight mode=check proyek valid -> ok + sections",
              status == 200 and body.get("ok") is True and body.get("mode") == "check"
              and isinstance(secs, dict) and "lint" in secs and "contrast" in secs
              and "runtime" in secs,
              f"status={status} body={str(body)[:220]}")
    else:
        skip("POST /api/motion-preflight", "tidak ada proyek scaffold")

    status, body = http_post("/api/motion-preflight",
                             {"project": pre_rel or "output/ui/motion/x",
                              "mode": "bogus"})
    check("POST /api/motion-preflight mode tak dikenal -> 400",
          status == 400 and bool(body.get("error")),
          f"status={status} body={str(body)[:120]}")

    broken_dir = studio_ui.MOTION_OUT_DIR / ("_rusak_" + uuid.uuid4().hex[:6])
    broken_dir.mkdir(parents=True, exist_ok=True)
    (broken_dir / "index.html").write_text(
        "<!DOCTYPE html><html><body><div id=\"root\"><h1>Rusak</h1></div></body></html>",
        encoding="utf-8")
    created_projects.append(broken_dir)
    broken_rel = broken_dir.relative_to(PROJECT_ROOT.resolve()).as_posix()
    status, body = http_post("/api/motion-preflight",
                             {"project": broken_rel, "mode": "lint"})
    check("POST /api/motion-preflight lint proyek rusak -> ok false + error",
          status == 200 and body.get("ok") is False
          and int(body.get("errorCount") or 0) > 0
          and any(f.get("severity") == "error" for f in body.get("findings", [])),
          f"status={status} body={str(body)[:220]}")
    with studio_ui._jobs_lock:
        jobs_broken_before = set(studio_ui.jobs.keys())
    status, body = http_post("/api/render", {
        "project": broken_rel, "output": "output/ui/rusak.mp4"})
    with studio_ui._jobs_lock:
        jobs_broken_after = set(studio_ui.jobs.keys())
    check("POST /api/render proyek lint error -> 422 + lint, tanpa job",
          status == 422 and isinstance(body.get("lint"), dict)
          and int(body["lint"].get("errorCount") or 0) > 0
          and jobs_broken_before == jobs_broken_after,
          f"status={status} body={str(body)[:200]}")

    # ------------------------------------------------ 6. render wiring ----
    with studio_ui._jobs_lock:
        jobs_before = set(studio_ui.jobs.keys())

    status, body = http_post("/api/render", {})
    check("POST /api/render tanpa project -> 400",
          status == 400 and bool(body.get("error")), f"status={status} body={str(body)[:120]}")

    missing = f"output/ui/motion/tidak-ada-{uuid.uuid4().hex[:6]}"
    status, body = http_post("/api/render", {"project": missing})
    check("POST /api/render proyek tak ada -> 404",
          status == 404 and "not found" in str(body.get("error", "")).lower(),
          f"status={status} body={str(body)[:120]}")

    with studio_ui._jobs_lock:
        jobs_after = set(studio_ui.jobs.keys())
    check("POST /api/render 400/404 tidak membuat job (tanpa RM heavy)",
          jobs_before == jobs_after)

    if created_projects:
        target_proj = created_projects[0]
        target_rel = target_proj.relative_to(PROJECT_ROOT.resolve()).as_posix()
        brief_text = "Brief uji dari wizard"
        fake = FakeHandler({"project": target_rel,
                            "output": "output/ui/custom-render.mp4",
                            "brief": brief_text})
        fake.handle_render()
        expected_cmd = [
            studio_ui.PY, str(studio_ui.CORE / "resource_manager.py"),
            "run", "--profile", "heavy", "--",
            "scripts\\hf.cmd", "render", target_rel, "-o", "output/ui/custom-render.mp4",
        ]
        ok = (fake.sent == (200, {"job_id": "fakejob1", "status": "queued"})
              and fake.created is not None
              and fake.created[0] == "render"
              and fake.created[1] == expected_cmd
              and fake.created[2] == {"project": target_rel,
                                      "output": "output/ui/custom-render.mp4",
                                      "brief": brief_text})
        check("handle_render (unit, create_job dicegat): cmd RM heavy + meta {project,output,brief}",
              ok, f"sent={fake.sent} created={str(fake.created)[:260]}")
        check("handle_render: respons tetap {job_id, status:'queued'} (bentuk tak berubah)",
              fake.sent is not None and set(fake.sent[1].keys()) == {"job_id", "status"})

        # tanpa brief di request -> ambil dari brief.json proyek; output nama polos -> output/ui/*.mp4
        fake2 = FakeHandler({"project": target_rel, "output": "nama-polos"})
        fake2.handle_render()
        ok2 = (fake2.created is not None
               and fake2.created[2] == {"project": target_rel,
                                        "output": "output/ui/nama-polos.mp4",
                                        "brief": "Brief uji gerakan pembuka"}
               and fake2.created[1][-3:] == [target_rel, "-o", "output/ui/nama-polos.mp4"])
        check("handle_render: tanpa brief -> fallback brief.json proyek; nama polos -> output/ui/*.mp4",
              ok2, f"created={str(fake2.created)[:260]}")
    else:
        skip("handle_render (unit) cmd RM heavy + meta brief", "tidak ada proyek scaffold")

    # proyek lama tanpa brief.json -> meta brief tetap ada (string kosong).
    # Fixture direktori dibuat di sini: handle_render menolak proyek yang
    # belum ada di filesystem (404), dan output/test-video/hf-project tidak
    # ikut ter-repo (output/ hasil kerja, bukan sumber).
    legacy_dir = PROJECT_ROOT / "output" / "test-video" / "hf-project"
    legacy_created = not legacy_dir.exists()
    if legacy_created:
        legacy_dir.mkdir(parents=True, exist_ok=True)
        (legacy_dir / "index.html").write_text(
            "<!DOCTYPE html><html><head><meta charset=\"utf-8\"><style>"
            "html,body{margin:0;width:640px;height:360px;overflow:hidden;"
            "background:#111;color:#fff}</style></head><body>"
            "<div id=\"root\" data-composition-id=\"legacy-proj\" "
            "data-width=\"640\" data-height=\"360\" data-duration=\"3\">"
            "<h1 style=\"font-size:48px;padding:40px\">Lama</h1>"
            "<script src=\"https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js\"></script>"
            "<script>window.__timelines=window.__timelines||{};"
            "var tl=gsap.timeline({paused:true});"
            "tl.to('#root',{opacity:0.99,duration:3});"
            "window.__timelines['legacy-proj']=tl;</script>"
            "</div></body></html>", encoding="utf-8")
    fake3 = FakeHandler({"project": "output/test-video/hf-project",
                         "output": "output/ui/lama.mp4", "brief": "  "})
    fake3.handle_render()
    ok3 = (fake3.created is not None
           and fake3.created[2] == {"project": "output/test-video/hf-project",
                                    "output": "output/ui/lama.mp4", "brief": ""}
           and fake3.created[1] == [
               studio_ui.PY, str(studio_ui.CORE / "resource_manager.py"),
               "run", "--profile", "heavy", "--",
               "scripts\\hf.cmd", "render", "output/test-video/hf-project",
               "-o", "output/ui/lama.mp4"])
    check("handle_render: proyek lama tanpa brief.json -> meta brief '' (kunci tetap ada)",
          ok3, f"created={str(fake3.created)[:240]}")
    if legacy_created:
        shutil.rmtree(legacy_dir, ignore_errors=True)
        try:
            legacy_dir.parent.rmdir()  # hanya jika kosong
        except OSError:
            pass

    with studio_ui._jobs_lock:
        jobs_end = set(studio_ui.jobs.keys())
    check("tidak ada job nyata / proses RM berat yang dibuat selama verifikasi",
          jobs_end == jobs_before and "fakejob1" not in studio_ui.jobs)

    _cleanup(created_projects, motion_dir, motion_dir_existed, tmp)


def _cleanup(created_projects, motion_dir, motion_dir_existed, tmp):
    for d in created_projects:
        try:
            shutil.rmtree(d, ignore_errors=True)
        except Exception:
            pass
    try:
        if not motion_dir_existed and motion_dir.is_dir() and not any(motion_dir.iterdir()):
            motion_dir.rmdir()
    except Exception:
        pass
    try:
        shutil.rmtree(tmp, ignore_errors=True)
    except Exception:
        pass


if __name__ == "__main__":
    main()
    n_pass = sum(1 for _, st, _ in RESULTS if st == "PASS")
    n_fail = sum(1 for _, st, _ in RESULTS if st == "FAIL")
    n_skip = sum(1 for _, st, _ in RESULTS if st == "SKIP")
    n = len(RESULTS)
    print()
    print("=" * 78)
    print(f"HASIL: {n_pass}/{n} PASS, {n_fail} FAIL, {n_skip} SKIP")
    print("=" * 78)
    print(f"{'#':>3}  {'STATUS':6}  CHECK")
    for i, (name, st, detail) in enumerate(RESULTS, 1):
        line = f"{i:>3}  {st:6}  {name}"
        if st != "PASS" and detail:
            line += f" :: {detail}"
        print(line)
    sys.exit(0 if n_fail == 0 else 1)
