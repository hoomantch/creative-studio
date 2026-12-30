#!/usr/bin/env python3
"""Verifikasi Adaptive AI Orchestrator + approval + mode AI (TANPA inferensi nyata).

Cakupan:
1. Fungsi murni: validate_plan (whitelist intent, path traversal, param per tool),
   extract_json, ApprovalStore (TTL, single-use, deny, sanitasi image_data),
   QwenClient preflight (hold/offline, port lokal tertutup - bukan Qwen4),
   orchestrate dengan klien Qwen4 palsu (sukses, bad-json, unavailable, hold),
   mode free/manual (tanpa panggilan AI), fallback deterministik, ambiguitas.
2. Server HTTP terisolasi di port bebas (BUKAN 8765): /api/mode, /api/orchestrate,
   /api/approval, /api/approvals. Handler aksi di-mock sehingga TIDAK ada job
   berat/RM/ffmpeg/Pillow yang berjalan; file mode/approval diarahkan ke temp.
3. Cek statis UI hasil build: panel orkestrator, mode AI, paritas i18n ID/EN.

Jalankan:
  C:\\AI\\Creative-Studio\\ai\\venv\\Scripts\\python.exe scripts\\verify_orchestrator.py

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

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

import orchestrator as orch  # noqa: E402
import studio_ui  # noqa: E402

RESULTS = []  # (name, status, detail)
BASE = ""


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    RESULTS.append((name, status, detail))
    suffix = f" :: {detail}" if detail and not ok else ""
    print(f"[{status}] {name}{suffix}", flush=True)


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=30) as r:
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
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body[:200]}


class FakeQwen:
    """Provider Strata palsu: tidak pernah menyentuh jaringan."""

    provider_id = "strata"

    def __init__(self, reply="", preflight=(True, "ok"), fail_chat=False):
        self.reply = reply
        self._preflight = preflight
        self.fail_chat = fail_chat
        self.preflight_calls = 0
        self.chat_calls = 0
        self.last_messages = None

    def preflight(self):
        self.preflight_calls += 1
        return self._preflight

    def chat(self, messages, **kw):
        self.chat_calls += 1
        self.last_messages = messages
        if self.fail_chat:
            raise orch.QwenUnavailable("mock down")
        return self.reply


def _extract_obj_keys(src, var, lang):
    m = re.search(rf"Object\.assign\({var}\.{lang},\s*\{{(.*?)\n\s*\}}\);", src, re.DOTALL)
    if not m:
        return set()
    pairs = re.findall(r"(?:'([^']+)'|([A-Za-z_][\w-]*))\s*:", m.group(1))
    return {a or b for a, b in pairs}


def main():
    global BASE
    tmp = Path(tempfile.mkdtemp(prefix="verify-orch-",
                                dir=str(Path.home() / "AppData" / "Local" / "Temp" / "opencode")))
    media_dir = PROJECT_ROOT / "output" / ("_orch_verify_" + uuid.uuid4().hex[:6])
    media_dir.mkdir(parents=True, exist_ok=False)
    stamp = time.strftime("%d/%m/%Y %H:%M:%S") + ",00"
    mode_file = tmp / "mode.json"
    mode_file.write_text(json.dumps({"mode": "local-ai", "updated": stamp}), encoding="utf-8")
    approvals_file = tmp / "approvals.json"

    orig_mode_file = orch.MODE_FILE
    orig_list_media = orch.list_media
    orig_history = studio_ui.HISTORY_FILE
    orig_approvals_file = studio_ui.APPROVALS_FILE
    orig_orch_client = studio_ui._orch_client
    orig_handlers = {}
    H = studio_ui.StudioHTTPRequestHandler
    # tidak mengubah resource_policy.json maupun core/mode.json asli

    v1 = media_dir / "uji-a.mp4"
    v2 = media_dir / "uji-b.mp4"
    img1 = media_dir / "foto-uji.png"
    for f in (v1, v2):
        f.write_bytes(b"\x00\x00\x00\x18ftypmp42")
    img1.write_bytes(b"\x89PNG\r\n\x1a\n")
    srt = media_dir / "sub.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nHalo\n", encoding="utf-8")
    v1_rel = v1.relative_to(PROJECT_ROOT).as_posix()
    v2_rel = v2.relative_to(PROJECT_ROOT).as_posix()
    img1_rel = img1.relative_to(PROJECT_ROOT).as_posix()
    srt_rel = srt.relative_to(PROJECT_ROOT).as_posix()
    test_images = [p.name for p in sorted(orch.TEST_IMAGES_DIR.glob("*"))
                   if p.is_file() and p.suffix.lower() in orch.IMAGE_EXT]
    templates = orch.list_templates()
    tpl_ids = [t["id"] for t in templates]
    TEST_MEDIA = {"videos": [v1_rel, v2_rel], "test_images": test_images,
                  "image_paths": [img1_rel]}
    tpl = tpl_ids[0] if tpl_ids else ""

    try:
        # =============================================== 1. fungsi murni ----
        print("== 1. validasi rencana ==", flush=True)
        p, errs = orch.validate_plan({"intent": "rm_rf", "params": {}}, TEST_MEDIA, templates)
        check("intent di luar whitelist ditolak -> unknown + clarify",
              errs and p["intent"] == "unknown" and p["clarify"])

        p, errs = orch.validate_plan({"intent": "video_clip", "params": {
            "video": "../../core/mode.json", "start": "0", "duration": "2"}}, TEST_MEDIA, templates)
        check("path traversal (../../) ditolak", bool(errs) and p["clarify"])
        p, errs = orch.validate_plan({"intent": "video_analyze", "params": {
            "video": "C:/Windows/win.ini"}}, TEST_MEDIA, templates)
        check("path absolut ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_analyze", "params": {
            "video": "core/mode.json"}}, TEST_MEDIA, templates)
        check("file di luar folder media ditolak (core/mode.json)", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_analyze", "params": {
            "video": "output/tidak-ada.mp4"}}, TEST_MEDIA, templates)
        check("video tidak ada ditolak", bool(errs))

        p, errs = orch.validate_plan({"intent": "video_clip", "params": {
            "video": v1_rel, "start": "1.5", "duration": "3"}}, TEST_MEDIA, templates)
        pr = p["params"]
        check("video_clip valid: action=clip, start/duration dinormalisasi",
              not errs and pr.get("action") == "clip" and pr.get("video") == v1_rel
              and pr.get("start") == "1.5" and pr.get("duration") == "3", str((errs, pr)))
        p, errs = orch.validate_plan({"intent": "video_clip", "params": {
            "video": v1_rel, "start": "-1", "duration": "0"}}, TEST_MEDIA, templates)
        check("video_clip start negatif / durasi 0 ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_extract", "params": {
            "video": v1_rel, "fps": "999"}}, TEST_MEDIA, templates)
        check("video_extract fps di luar batas ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_scenes", "params": {
            "video": v1_rel, "target": "5", "threshold": "0.4"}}, TEST_MEDIA, templates)
        check("video_scenes valid: action=scenes + target/threshold",
              not errs and p["params"].get("action") == "scenes"
              and p["params"].get("target") == "5" and p["params"].get("threshold") == "0.4")

        p, errs = orch.validate_plan({"intent": "video_op", "params": {
            "action": "speed", "videos": v1_rel, "factor": "1.5"}}, TEST_MEDIA, templates)
        pr = p["params"]
        check("video_op speed valid via registry (video+videos+factor)",
              not errs and pr.get("action") == "speed" and pr.get("video") == v1_rel
              and pr.get("videos") == v1_rel and pr.get("factor") == "1.5", str((errs, pr)))
        p, errs = orch.validate_plan({"intent": "video_op", "params": {
            "action": "speed", "videos": v1_rel, "factor": "99"}}, TEST_MEDIA, templates)
        check("video_op param di luar batas registry ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_op", "params": {
            "action": "bogus", "videos": v1_rel}}, TEST_MEDIA, templates)
        check("video_op aksi tak dikenal ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_op", "params": {
            "action": "concat", "videos": v1_rel}}, TEST_MEDIA, templates)
        check("video_op concat < 2 input ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_op", "params": {
            "action": "subtitle", "videos": v1_rel, "srt": srt_rel}}, TEST_MEDIA, templates)
        check("video_op subtitle dengan srt valid",
              not errs and p["params"].get("srt") == srt_rel and p["params"].get("action") == "subtitle")
        p, errs = orch.validate_plan({"intent": "video_op", "params": {
            "action": "subtitle", "videos": v1_rel, "srt": "../luar.srt"}}, TEST_MEDIA, templates)
        check("video_op file srt di luar proyek ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "video_op", "params": {
            "action": "subtitle", "videos": v1_rel, "srt": "tidak-ada.srt"}}, TEST_MEDIA, templates)
        check("video_op file srt tidak ada ditolak", bool(errs))

        p, errs = orch.validate_plan({"intent": "image_edit", "params": {
            "prompt": "buat lebih cerah", "test_image_name": "../x.jpg"}}, TEST_MEDIA, templates)
        check("image_edit nama gambar contoh tak dikenal/traversal ditolak", bool(errs))
        if test_images:
            p, errs = orch.validate_plan({"intent": "image_edit", "params": {
                "prompt": "ganti latar jadi pantai", "test_image_name": test_images[0],
                "width": "512", "height": "512", "fast_mode": "false", "lora": "x"}},
                TEST_MEDIA, templates)
            pr = p["params"]
            check("image_edit valid: whitelist ketat (lora dibuang) + default aman",
                  not errs and set(pr) == {"prompt", "test_image_name", "width", "height", "fast_mode"}
                  and pr.get("fast_mode") == "false" and pr.get("width") == "512", str((errs, pr)))
            check("image_edit diklasifikasi heavy -> wajib approval",
                  orch.approval_reason("image_edit", pr) == "heavy")
        p, errs = orch.validate_plan({"intent": "image_edit", "params": {
            "prompt": "x", "test_image_name": test_images[0] if test_images else "x",
            "width": "99999", "height": "10"}}, TEST_MEDIA, templates)
        check("image_edit width/height di luar batas ditolak", bool(errs))

        p, errs = orch.validate_plan({"intent": "image_adjust", "params": {
            "source": img1_rel, "brightness": "30"}}, TEST_MEDIA, templates)
        check("image_adjust valid (ringan, tanpa approval)",
              not errs and p["params"].get("brightness") == "30"
              and orch.approval_reason("image_adjust", p["params"]) == "")
        p, errs = orch.validate_plan({"intent": "image_adjust", "params": {
            "source": img1_rel}}, TEST_MEDIA, templates)
        check("image_adjust tanpa perubahan ditolak (Tidak ada perubahan)", bool(errs))
        p, errs = orch.validate_plan({"intent": "image_adjust", "params": {
            "source": img1_rel, "brightness": "abc"}}, TEST_MEDIA, templates)
        check("image_adjust slider non-angka ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "image_adjust", "params": {
            "source": "core/mode.json", "brightness": "30"}}, TEST_MEDIA, templates)
        check("image_adjust source di luar folder diizinkan ditolak", bool(errs))

        if tpl:
            p, errs = orch.validate_plan({"intent": "motion_scaffold", "params": {
                "template": tpl, "title": "Halo", "accent": "#00aa88"}}, TEST_MEDIA, templates)
            check("motion_scaffold valid (template registry + accent lowercase)",
                  not errs and p["params"].get("accent") == "#00aa88" and p["params"].get("title") == "Halo")
        p, errs = orch.validate_plan({"intent": "motion_scaffold", "params": {
            "template": "tidak-ada"}}, TEST_MEDIA, templates)
        check("motion_scaffold template tak dikenal ditolak", bool(errs))
        p, errs = orch.validate_plan({"intent": "motion_scaffold", "params": {
            "template": tpl or "x", "accent": "merah"}}, TEST_MEDIA, templates)
        check("motion_scaffold accent bukan hex ditolak", bool(errs))

        p, errs = orch.validate_plan({"intent": "system_status", "params": {"x": "1"}},
                                     TEST_MEDIA, templates)
        check("system_status valid tanpa param & tanpa approval",
              not errs and p["params"] == {} and orch.approval_reason("system_status", {}) == "")

        p, errs = orch.validate_plan({"intent": "video_clip", "params": {"video": v1_rel},
                                      "clarify": True, "clarify_question": "Dari detik berapa?",
                                      "clarify_key": "evilKey"}, TEST_MEDIA, templates)
        check("klarifikasi AI dihormati dan clarify_key asing disaring",
              not errs and p["clarify"] and p["clarify_question"] == "Dari detik berapa?"
              and p["clarify_key"] == "orchClarifyGeneric", str(p.get("clarify_key")))

        check("extract_json: code fence", orch.extract_json('```json\n{"intent":"system_status"}\n```')
              == {"intent": "system_status"})
        check("extract_json: prosa + objek", orch.extract_json('Ini rencananya: {"a": 1} selesai.')
              == {"a": 1})
        check("extract_json: bukan JSON -> None", orch.extract_json("tidak ada json") is None)

        # ApprovalStore: TTL, single-use, deny, sanitasi
        store = orch.ApprovalStore(tmp / "store-unit.json", ttl=300)
        rec = store.create("edit_image", "image_edit",
                           {"prompt": "x", "test_image_name": "photo-1024.jpg",
                            "image_data": "data:image/png;base64,AAAA"}, True, "heavy")
        check("approval: id 12 hex + TTL 300 + image_data tidak disimpan",
              len(rec["id"]) == 12 and abs((rec["expires"] - rec["created"]) - 300) < 0.01
              and "image_data" not in rec["params"], str(rec["params"]))
        ok, st, _ = store.decide(rec["id"], "deny")
        check("approval: deny -> status denied", ok and st == "denied")
        ok2, st2, _ = store.decide(rec["id"], "approve")
        check("approval: record yang ditolak tidak bisa dipakai ulang", not ok2 and st2 == "denied")
        rec2 = store.create("video", "video_analyze", {"action": "analyze", "video": v1_rel})
        ok, st, _ = store.decide(rec2["id"], "approve")
        ok_again, st_again, _ = store.decide(rec2["id"], "approve")
        check("approval: approve sekali pakai (kedua kali ditolak)", ok and st == "approved"
              and not ok_again and st_again == "approved")
        rec3 = store.create("video", "video_analyze", {"action": "analyze", "video": v1_rel})
        ok, st, _ = store.decide(rec3["id"], "approve", now=rec3["expires"] + 1)
        check("approval: kedaluwarsa ditolak", not ok and st == "expired")
        ok, st, _ = store.decide("tidakada", "approve")
        check("approval: id tidak dikenal -> not-found", not ok and st == "not-found")
        ok, st, _ = store.decide(rec3["id"], "maybe")
        check("approval: keputusan tidak valid ditolak", not ok and st in ("bad-decision", "expired"))
        check("approval: list_pending hanya record pending aktif",
              all(r["status"] == "pending" for r in store.list_pending()))

        # QwenClient preflight tanpa menyentuh Qwen4: port 1 tertutup + hold file temp
        hold = tmp / "qwen4.hold"
        hold.write_text("x", encoding="utf-8")
        qc = orch.QwenClient({"strata_proxy_api": "http://127.0.0.1:1",
                              "strata_control_api": "http://127.0.0.1:1",
                              "qwen4_model_name": "qwen4-35b",
                              "heavy_profile": {"gate_file": str(hold)}})
        check("QwenClient preflight: hold file -> (False, 'hold')", qc.preflight() == (False, "hold"))
        hold.unlink()
        check("QwenClient preflight: control tak terjangkau -> (False, 'offline')",
              qc.preflight() == (False, "offline"))
        raised = False
        try:
            qc.chat([{"role": "user", "content": "x"}], timeout=2)
        except orch.QwenUnavailable:
            raised = True
        check("QwenClient chat gagal -> QwenUnavailable", raised)

        print("== 2. orchestrate() dengan Qwen4 palsu ==", flush=True)
        jobs_before = len(studio_ui.jobs)
        store_o = orch.ApprovalStore(tmp / "store-orch.json", ttl=300)

        # 2a. Qwen4 sukses (JSON dalam code fence)
        ai_reply = "```json\n" + json.dumps({
            "intent": "video_clip", "summary": "Potong klip 2 detik.",
            "steps": ["Potong video mulai 1.5s selama 3s", "Simpan hasil"],
            "params": {"video": v1_rel, "start": "1.5", "duration": "3"},
            "clarify": False, "clarify_question": ""}) + "\n```"
        fq = FakeQwen(reply=ai_reply)
        res = orch.orchestrate("potong videonya", store_o, client=fq, mode="local-ai",
                               media=TEST_MEDIA, templates=templates)
        check("orchestrate local-ai: sumber qwen4, intent video_clip, approval dibuat ringan",
              res["ok"] and res["source"] == "qwen4" and res["intent"] == "video_clip"
              and res["summary"] == "Potong klip 2 detik." and res["steps"]
              and res["needs_approval"] is False and res["approval"] is not None,
              str({k: res[k] for k in ("source", "intent", "needs_approval", "errors")}))
        check("provider boundary: adapter palsu dilaporkan sebagai strata",
              res.get("provider") == "strata" and orch.create_ai_provider().provider_id == "strata")
        check("orchestrate: Qwen4 dipanggil tepat 1x + prompt sistem memuat daftar aset",
              fq.chat_calls == 1 and fq.preflight_calls == 1
              and v1_rel in fq.last_messages[0]["content"] and "unknown" in fq.last_messages[0]["content"])
        check("orchestrate: params rencana terikat ke approval (tersimpan = tervalidasi)",
              res["approval"] and store_o.get(res["approval"]["id"])["params"] == res["params"])

        # 2b. Qwen4 balas bad-json -> fallback deterministik
        fq = FakeQwen(reply="maaf saya tidak paham")
        res = orch.orchestrate(f"analisis video {Path(v1_rel).name}", store_o, client=fq,
                               mode="local-ai", media=TEST_MEDIA, templates=templates)
        check("orchestrate: jawaban non-JSON -> fallback deterministik (bad-json)",
              res["source"] == "fallback" and res["fallback_reason"] == "bad-json"
              and res["intent"] == "video_analyze" and res["params"].get("video") == v1_rel,
              str({k: res[k] for k in ("source", "fallback_reason", "intent", "params")}))

        # 2c. Qwen4 unavailable / hold / not-loaded / offline
        for pf, why in (((True, "ok"), "unavailable"), ((False, "hold"), "hold"),
                        ((False, "not-loaded"), "not-loaded"), ((False, "offline"), "offline")):
            fq = FakeQwen(preflight=pf, fail_chat=(why == "unavailable"))
            res = orch.orchestrate(f"cek status sistem", store_o, client=fq, mode="local-ai",
                                   media=TEST_MEDIA, templates=templates)
            check(f"orchestrate: fallback {why} -> rencana system_status tanpa approval",
                  res["source"] == "fallback" and res["fallback_reason"] == why
                  and res["intent"] == "system_status" and res["approval"] is None,
                  str((res["source"], res["fallback_reason"], res["intent"])))
        fq = FakeQwen(preflight=(False, "hold"))
        orch.orchestrate("cek status", store_o, client=fq, mode="local-ai",
                         media=TEST_MEDIA, templates=templates)
        check("orchestrate: saat hold, chat TIDAK dipanggil (tanpa retry/autoload)",
              fq.chat_calls == 0)

        # 2d. Qwen4 membalas intent terlarang -> tidak dieksekusi
        fq = FakeQwen(reply=json.dumps({"intent": "hapus_file", "params": {"path": "x"}}))
        res = orch.orchestrate("hapus semuanya", store_o, client=fq, mode="local-ai",
                               media=TEST_MEDIA, templates=templates)
        check("orchestrate: intent AI di luar whitelist -> unknown + clarify + tanpa approval",
              res["intent"] == "unknown" and res["clarify"] and res["approval"] is None
              and res["errors"], str(res["errors"]))

        # 2e. Qwen4 membalas path traversal -> ditolak validasi -> tanpa approval
        fq = FakeQwen(reply=json.dumps({"intent": "video_analyze",
                                        "params": {"video": "../../core/studio_ui.py"}}))
        res = orch.orchestrate("analisis file itu", store_o, client=fq, mode="local-ai",
                               media=TEST_MEDIA, templates=templates)
        check("orchestrate: params AI dengan path traversal -> clarify + tanpa approval",
              res["clarify"] and res["approval"] is None and res["errors"])

        # 2f. mode free & manual -> tidak ada panggilan AI sama sekali
        fq = FakeQwen(reply=ai_reply)
        res = orch.orchestrate(f"potong video {Path(v1_rel).name} mulai 1 selama 2",
                               store_o, client=fq, mode="free",
                               media=TEST_MEDIA, templates=templates)
        check("mode free: fondasi saja, tanpa panggilan AI, catatan free-ai-unavailable",
              fq.preflight_calls == 0 and fq.chat_calls == 0 and res["source"] == "fallback"
              and res["note"] == "free-ai-unavailable" and res["mode"] == "free")
        fq = FakeQwen(reply=ai_reply)
        res = orch.orchestrate("cerahkan gambar foto-uji.png", store_o, client=fq, mode="manual",
                               media=TEST_MEDIA, templates=templates)
        check("mode manual: tanpa panggilan AI, catatan manual-no-ai, fallback image_adjust",
              fq.preflight_calls == 0 and fq.chat_calls == 0 and res["source"] == "fallback"
              and res["note"] == "manual-no-ai" and res["intent"] == "image_adjust"
              and res["params"].get("source") == img1_rel
              and res["params"].get("brightness") == "30", str(res.get("params")))

        print("== 3. fallback deterministik ==", flush=True)
        fb = lambda text: orch.orchestrate(text, store_o, client=FakeQwen(preflight=(False, "offline")),
                                           mode="local-ai", media=TEST_MEDIA, templates=templates)
        res = fb(f"potong video {Path(v1_rel).name} mulai 5 selama 10")
        check("fallback video_clip: nama video + mulai/selama terurai",
              res["intent"] == "video_clip" and res["params"].get("start") == "5"
              and res["params"].get("duration") == "10"
              and res["params"].get("video") == v1_rel and res["needs_approval"] is False,
              str(res.get("params")))
        res = fb(f"potong video {Path(v1_rel).name}")
        check("fallback video_clip tanpa angka -> klarifikasi ClipDur",
              res["clarify"] and res["clarify_key"] == "orchClarifyClipDur" and res["approval"] is None)
        res = fb(f"analisis video {Path(v1_rel).name}")
        check("fallback video_analyze", res["intent"] == "video_analyze" and not res["clarify"])
        res = fb(f"ekstrak frame video {Path(v1_rel).name} 2 fps")
        check("fallback video_extract fps terurai",
              res["intent"] == "video_extract" and res["params"].get("fps") == "2")
        res = fb(f"deteksi adegan video {Path(v1_rel).name}")
        check("fallback video_scenes", res["intent"] == "video_scenes" and not res["clarify"])
        res = fb(f"percepat video {Path(v1_rel).name} 1.5x")
        check("fallback video_op speed factor 1.5",
              res["intent"] == "video_op" and res["params"].get("action") == "speed"
              and res["params"].get("factor") == "1.5", str(res.get("params")))
        res = fb(f"percepat video {Path(v1_rel).name}")
        check("fallback video_op speed tanpa angka -> klarifikasi OpParam",
              res["clarify"] and res["clarify_key"] == "orchClarifyOpParam")
        res = fb(f'edit gambar {test_images[0] if test_images else "x"} ganti latar jadi pantai')
        check("fallback image_edit -> heavy, wajib approval",
              res["intent"] == "image_edit" and res["needs_approval"] is True
              and res["approval_reason"] == "heavy" and res["approval"] is not None
              and res["params"].get("test_image_name") == (test_images[0] if test_images else ""),
              str((res["intent"], res["needs_approval"], res["errors"])))
        res = fb("ganti latar jadi pantai")
        check("fallback image_edit tanpa nama gambar (2 gambar tersedia) -> klarifikasi PickImage",
              res["clarify"] and res["clarify_key"] == "orchClarifyPickImage")
        res = fb("cerahkan gambar foto-uji.png")
        check("fallback image_adjust brightness 30",
              res["intent"] == "image_adjust" and res["params"].get("brightness") == "30")
        res = fb("hitam putih foto-uji.png")
        check("fallback image_adjust grayscale saturation -100",
              res["intent"] == "image_adjust" and res["params"].get("saturation") == "-100")
        if tpl:
            res = fb(f'buat motion {tpl} dengan judul "Promo Akhir Tahun"')
            check("fallback motion_scaffold: template + judul kutip",
                  res["intent"] == "motion_scaffold" and res["params"].get("template") == tpl
                  and res["params"].get("title") == "Promo Akhir Tahun", str(res.get("params")))
        res = fb("buat motion tanpa template jelas")
        check("fallback motion tanpa template dikenal -> klarifikasi Template",
              res["clarify"] and res["clarify_key"] == "orchClarifyTemplate")
        res = fb("cerahkan gambar foto-uji.png lalu potong video")
        check("fallback ambigu (2 keluarga aksi) -> unknown + klarifikasi, tanpa approval",
              res["intent"] == "unknown" and res["clarify"] and res["approval"] is None
              and res["clarify_key"] == "orchClarifyAmbiguous")
        res = fb("halo apa kabar")
        check("fallback tak dikenal -> unknown + klarifikasi",
              res["intent"] == "unknown" and res["clarify"] and res["clarify_key"] == "orchClarifyUnknown")
        res = orch.orchestrate("   ", store_o, client=FakeQwen(), mode="local-ai",
                               media=TEST_MEDIA, templates=templates)
        check("orchestrate prompt kosong -> ok False", res.get("ok") is False)
        check("orchestrate() tidak pernah membuat job media",
              len(studio_ui.jobs) == jobs_before, f"jobs {jobs_before} -> {len(studio_ui.jobs)}")

        # =============================================== 4. HTTP server ----
        print("== 4. HTTP API (server terisolasi, handler di-mock) ==", flush=True)
        port = free_port()
        BASE = f"http://127.0.0.1:{port}"
        os.environ["STUDIO_UI_PORT"] = str(port)
        studio_ui.HISTORY_FILE = tmp / "history-verify.json"
        studio_ui.APPROVALS_FILE = approvals_file
        orch.MODE_FILE = mode_file
        orch.list_media = lambda: TEST_MEDIA

        HANDLER_CALLS = []

        def make_fake(name):
            def _fake(self, params=None):
                p = params if params is not None else self.read_params()
                HANDLER_CALLS.append((name, dict(p)))
                if name == "motion_scaffold":
                    self.send_json({"project": "motion/projects/fake-" + p.get("template", ""),
                                    "slug": "fake"})
                else:
                    self.send_json({"job_id": "fake-" + name, "status": "queued"})
            return _fake

        orig_handlers = {n: getattr(H, "handle_" + n) for n in
                         ("edit_image", "image_adjust", "video", "motion_scaffold")}
        for n in orig_handlers:
            setattr(H, "handle_" + n, make_fake(n))

        HTTP_FAKE = FakeQwen(reply=json.dumps({
            "intent": "video_analyze", "summary": "Analisis video.",
            "steps": ["Analisis video"], "params": {"video": v1_rel},
            "clarify": False, "clarify_question": ""}))
        studio_ui._orch_client = lambda: HTTP_FAKE
        srv = threading.Thread(target=studio_ui.run_server, daemon=True)
        srv.start()
        up = False
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                s = socket.create_connection(("127.0.0.1", port), 1)
                s.close()
                up = True
                break
            except OSError:
                time.sleep(0.25)
        check(f"server verify naik di port bebas {port} (bukan 8765)", up and port != 8765)
        if up:
            st, d = http_get("/api/mode")
            check("GET /api/mode: mode awal local-ai + daftar 3 mode",
                  st == 200 and d.get("mode") == "local-ai"
                  and d.get("modes") == ["local-ai", "free", "manual"], str(d))
            st, d = http_post("/api/mode", {"mode": "ngawur"})
            check("POST /api/mode invalid -> 400", st == 400 and d.get("ok") is False)
            st, d = http_post("/api/mode", {"mode": "manual"}, as_json=False)
            raw_mode = json.loads(mode_file.read_text(encoding="utf-8"))
            check("POST /api/mode manual -> 200 + file mode.json format benar",
                  st == 200 and d.get("ok") and raw_mode.get("mode") == "manual"
                  and re.match(r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2},\d{2}$", raw_mode.get("updated", "")),
                  str(raw_mode))
            st, d = http_post("/api/orchestrate", {"prompt": "halo"})
            check("HTTP /api/orchestrate mode manual: tanpa panggilan AI + note manual-no-ai",
                  st == 200 and d.get("mode") == "manual" and d.get("note") == "manual-no-ai"
                  and HTTP_FAKE.chat_calls == 0 and HTTP_FAKE.preflight_calls == 0
                  and d.get("source") == "fallback")
            st, d = http_post("/api/mode", {"mode": "free"})
            st, d = http_post("/api/orchestrate", {"prompt": "halo"})
            check("HTTP /api/orchestrate mode free: tanpa panggilan AI + note free-ai-unavailable",
                  st == 200 and d.get("mode") == "free" and d.get("note") == "free-ai-unavailable"
                  and HTTP_FAKE.chat_calls == 0 and HTTP_FAKE.preflight_calls == 0)
            st, d = http_post("/api/mode", {"mode": "local-ai"})
            check("POST /api/mode kembali ke local-ai", st == 200 and d.get("mode") == "local-ai")

            st, d = http_post("/api/orchestrate", {"prompt": ""})
            check("POST /api/orchestrate prompt kosong -> 400", st == 400 and d.get("ok") is False)

            # rencana ringan (video_analyze) dari Qwen4 palsu
            st, plan_light = http_post("/api/orchestrate", {"prompt": "analisis video uji-a"})
            keys = {"ok", "mode", "source", "provider", "fallback_reason", "note", "intent", "summary", "steps",
                    "params", "clarify", "clarify_question", "clarify_key", "clarify_options",
                    "needs_approval", "approval_reason", "approval", "errors"}
            check("HTTP /api/orchestrate: bentuk respons lengkap + approval ringan",
                  st == 200 and keys <= set(plan_light) and plan_light["source"] == "qwen4"
                  and plan_light["intent"] == "video_analyze" and plan_light["needs_approval"] is False
                  and plan_light["approval"] and len(plan_light["approval"]["id"]) == 12,
                  str(sorted(set(plan_light) ^ keys)))
            jobs_after_plan = len(studio_ui.jobs)
            check("HTTP /api/orchestrate TIDAK membuat job (analisis/rencana saja)",
                  jobs_after_plan == jobs_before and not HANDLER_CALLS,
                  f"jobs={jobs_after_plan} calls={HANDLER_CALLS}")

            st, d = http_get("/api/approvals")
            check("GET /api/approvals memuat rencana pending",
                  st == 200 and any(a["id"] == plan_light["approval"]["id"] for a in d.get("approvals", [])))

            st, d = http_post("/api/approval", {"id": "tidakada", "decision": "approve"})
            check("POST /api/approval id asing -> 404", st == 404 and d.get("ok") is False)
            st, d = http_post("/api/approval", {"id": plan_light["approval"]["id"], "decision": "x"})
            check("POST /api/approval keputusan invalid -> 400", st == 400)

            # approve ringan -> dispatch handle_video (mock) dengan params tervalidasi ulang
            st, d = http_post("/api/approval", {"id": plan_light["approval"]["id"], "decision": "approve"},
                              as_json=False)
            check("approve ringan -> dispatch handle_video + job_id (mock)",
                  st == 200 and d.get("job_id") == "fake-video"
                  and len(HANDLER_CALLS) == 1 and HANDLER_CALLS[0][0] == "video"
                  and HANDLER_CALLS[0][1].get("action") == "analyze"
                  and HANDLER_CALLS[0][1].get("video") == v1_rel,
                  str((d, HANDLER_CALLS)))
            st, d = http_post("/api/approval", {"id": plan_light["approval"]["id"], "decision": "approve"})
            check("approve kedua kali -> 409 sudah dipakai, handler tidak dipanggil lagi",
                  st == 409 and len(HANDLER_CALLS) == 1, f"{st} {d}")

            # heavy (image_edit) -> wajib approval; approve tetap lewat handler (mock, tanpa RM)
            HTTP_FAKE.reply = json.dumps({
                "intent": "image_edit", "summary": "Edit gambar heavy.",
                "steps": ["Jalankan edit gambar"], "params": {
                    "prompt": "ganti latar", "test_image_name": test_images[0] if test_images else "x",
                    "width": "768", "height": "768", "fast_mode": "true"},
                "clarify": False, "clarify_question": ""})
            st, plan_heavy = http_post("/api/orchestrate", {"prompt": "edit gambar ganti latar"})
            check("HTTP /api/orchestrate heavy: needs_approval True + reason heavy",
                  st == 200 and plan_heavy["intent"] == "image_edit"
                  and plan_heavy["needs_approval"] is True
                  and plan_heavy["approval_reason"] == "heavy" and plan_heavy["approval"])
            check("rencana heavy belum menjalankan apa pun sebelum approve",
                  len(studio_ui.jobs) == jobs_before and len(HANDLER_CALLS) == 1)
            st, d = http_post("/api/approval", {"id": plan_heavy["approval"]["id"], "decision": "approve"})
            check("approve heavy -> dispatch handle_edit_image (mock; RM TIDAK jalan)",
                  st == 200 and d.get("job_id") == "fake-edit_image"
                  and HANDLER_CALLS[-1][0] == "edit_image"
                  and HANDLER_CALLS[-1][1].get("test_image_name") ==
                  (test_images[0] if test_images else "x")
                  and HANDLER_CALLS[-1][1].get("fast_mode") == "true"
                  and len(studio_ui.jobs) == jobs_before, str(HANDLER_CALLS[-1:]))

            # deny -> tidak ada aksi
            HANDLER_CALLS.clear()
            HTTP_FAKE.reply = json.dumps({"intent": "motion_scaffold", "params": {"template": tpl},
                                          "summary": "Buat proyek motion.", "steps": ["Buat proyek"],
                                          "clarify": False, "clarify_question": ""})
            st, plan_m = http_post("/api/orchestrate", {"prompt": "buat motion " + tpl})
            check("HTTP /api/orchestrate motion_scaffold ringan (tanpa approval)",
                  st == 200 and plan_m["intent"] == "motion_scaffold"
                  and plan_m["needs_approval"] is False and plan_m["approval"])
            st, d = http_post("/api/approval", {"id": plan_m["approval"]["id"], "decision": "deny"})
            check("deny -> status denied tanpa memanggil handler",
                  st == 200 and d.get("status") == "denied" and not HANDLER_CALLS)
            st, d = http_post("/api/approval", {"id": plan_m["approval"]["id"], "decision": "approve"})
            check("approve setelah deny -> 409 sudah ditolak", st == 409 and not HANDLER_CALLS)
            st, d = http_post("/api/orchestrate", {"prompt": "buat motion " + tpl})
            st, d = http_post("/api/approval", {"id": d["approval"]["id"], "decision": "approve"})
            check("approve motion_scaffold -> dispatch handle_motion_scaffold + project (mock)",
                  st == 200 and d.get("project", "").startswith("motion/projects/fake-")
                  and HANDLER_CALLS and HANDLER_CALLS[-1][0] == "motion_scaffold",
                  str((d, HANDLER_CALLS[-1:])))

            # image_adjust light (fallback: jawaban AI dibuat tidak valid) -> approve -> handler
            HANDLER_CALLS.clear()
            HTTP_FAKE.reply = "bukan json"
            st, plan_a = http_post("/api/orchestrate", {"prompt": "cerahkan gambar foto-uji.png"})
            check("HTTP /api/orchestrate image_adjust ringan via fallback",
                  st == 200 and plan_a["intent"] == "image_adjust"
                  and plan_a["needs_approval"] is False and plan_a["params"].get("brightness") == "30",
                  str((plan_a.get("intent"), plan_a.get("params"))))
            st, d = http_post("/api/approval", {"id": plan_a["approval"]["id"], "decision": "approve"})
            check("approve image_adjust -> dispatch handle_image_adjust (mock)",
                  st == 200 and HANDLER_CALLS and HANDLER_CALLS[-1][0] == "image_adjust"
                  and HANDLER_CALLS[-1][1].get("brightness") == "30", str(HANDLER_CALLS[-1:]))

            # params diubah manual di file approval -> validasi ulang menolak
            HANDLER_CALLS.clear()
            st, plan_t = http_post("/api/orchestrate", {"prompt": "analisis video uji-a"})
            aid = plan_t["approval"]["id"]
            data = json.loads(approvals_file.read_text(encoding="utf-8"))
            for r in data["approvals"]:
                if r["id"] == aid:
                    r["params"]["video"] = "../../core/mode.json"
            approvals_file.write_text(json.dumps(data), encoding="utf-8")
            st, d = http_post("/api/approval", {"id": aid, "decision": "approve"})
            check("approval dengan params diubah manual (traversal) -> 400, handler tidak jalan",
                  st == 400 and not HANDLER_CALLS and "tidak valid" in d.get("error", ""),
                  f"{st} {d}")

            # approval kedaluwarsa -> 410
            st, plan_e = http_post("/api/orchestrate", {"prompt": "analisis video uji-a"})
            eid = plan_e["approval"]["id"]
            data = json.loads(approvals_file.read_text(encoding="utf-8"))
            for r in data["approvals"]:
                if r["id"] == eid:
                    r["expires"] = time.time() - 10
            approvals_file.write_text(json.dumps(data), encoding="utf-8")
            st, d = http_post("/api/approval", {"id": eid, "decision": "approve"})
            check("approval kedaluwarsa -> 410 expired, handler tidak jalan",
                  st == 410 and d.get("status") == "expired" and not HANDLER_CALLS,
                  f"{st} {d}")

            check("total job nyata dibuat selama uji HTTP = 0",
                  len(studio_ui.jobs) == jobs_before, f"jobs={len(studio_ui.jobs)}")

        # =============================================== 5. cek statis UI --
        print("== 5. cek statis UI hasil build ==", flush=True)
        idx = (PROJECT_ROOT / "ui" / "index.html").read_text(encoding="utf-8")
        css = (PROJECT_ROOT / "ui" / "static" / "app.css").read_text(encoding="utf-8")
        check("ui/index.html memuat panel orkestrator + pemanggilan orchRun/orchDecide",
              all(t in idx for t in ("orchTitle", "orchRun()", "orchDecide('approve')",
                                     "orchDecide('deny')", "/api/orchestrate", "/api/approval")))
        check("ui/index.html memuat kartu Mode AI + endpoint /api/mode",
              all(t in idx for t in ("aiModeTitle", "saveAiMode()", "/api/mode")))
        check("app.css memuat kelas .orch-*", all(c in css for c in
              (".orch-panel", ".orch-badge", ".orch-steps", ".orch-stepnum")))
        home_src = (PROJECT_ROOT / "ui" / "src" / "ext" / "home.js").read_text(encoding="utf-8")
        sys_src = (PROJECT_ROOT / "ui" / "src" / "ext" / "system.js").read_text(encoding="utf-8")
        id_keys = _extract_obj_keys(home_src, "I18N", "id") | _extract_obj_keys(sys_src, "I18N", "id")
        en_keys = _extract_obj_keys(home_src, "I18N", "en") | _extract_obj_keys(sys_src, "I18N", "en")
        check("i18n ID/EN paralel untuk semua kunci orch*/aiMode*",
              id_keys == en_keys and any(k.startswith("orch") for k in id_keys)
              and any(k.startswith("aiMode") for k in id_keys),
              f"id-en={sorted(id_keys - en_keys)} en-id={sorted(en_keys - id_keys)}")
    finally:
        try:
            orch.MODE_FILE = orig_mode_file
            orch.list_media = orig_list_media
        except Exception:
            pass
        try:
            studio_ui.HISTORY_FILE = orig_history
            studio_ui.APPROVALS_FILE = orig_approvals_file
            studio_ui._orch_client = orig_orch_client
        except Exception:
            pass
        try:
            for n, fn in orig_handlers.items():
                setattr(studio_ui.StudioHTTPRequestHandler, "handle_" + n, fn)
        except Exception:
            pass
        shutil.rmtree(media_dir, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)

    fails = [r for r in RESULTS if r[1] == "FAIL"]
    print(f"\nSUMMARY: {len(RESULTS) - len(fails)} PASS, {len(fails)} FAIL, "
          f"{sum(1 for r in RESULTS if r[1] == 'SKIP')} SKIP", flush=True)
    if fails:
        for name, _st, detail in fails:
            print(f"  FAIL: {name} :: {detail}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
