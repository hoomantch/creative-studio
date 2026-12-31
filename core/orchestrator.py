#!/usr/bin/env python3
"""Adaptive AI Orchestrator — Prompt -> intent analysis -> plan -> validation -> approval -> ready.

Rules:
- Analysis/planning only: orchestrate() NEVER creates jobs or runs media work.
- AI = Qwen4 via the local Strata proxy (core/resource_policy.json). Qwen4 is never
  paused/restarted here; when qwen4.hold is active or the engine is not loaded/healthy,
  the planner falls back to a deterministic keyword plan (no retry spam).
- Every plan is validated against the real registries (video_tools.VIDEO_OPS,
  image_adjust, motion/templates, media folders) and an intent whitelist.
- Approval records are bound to the exact action + params, expire (TTL), are single-use,
  and store no secrets/personal data (output/ui/approvals.json).
- Modes (core/mode.json): local-ai (Qwen4), free (foundation only: no external call yet),
  manual (deterministic plan only, no AI call).
"""

import json
import math
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Protocol

CORE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CORE_DIR.parent
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))
import image_adjust  # noqa: E402  (Pillow, dipakai studio_ui juga)
import resource_manager as rm  # noqa: E402
import video_tools as vt_ops  # noqa: E402

MODE_FILE = CORE_DIR / "mode.json"
POLICY_FILE = CORE_DIR / "resource_policy.json"
APPROVALS_FILE = PROJECT_ROOT / "output" / "ui" / "approvals.json"
TEST_IMAGES_DIR = PROJECT_ROOT / "image" / "test-images"
PROJECTS_DIR = PROJECT_ROOT / "projects"
OUTPUT_DIR = PROJECT_ROOT / "output"
UI_OUTPUT_DIR = OUTPUT_DIR / "ui"
MOTION_TEMPLATES_DIR = PROJECT_ROOT / "motion" / "templates"

MODES = ("local-ai", "free", "manual")
APPROVAL_TTL_SECONDS = 300
APPROVAL_MAX_RECORDS = 100
APPROVAL_KEEP_SECONDS = 3600
CHAT_TIMEOUT_SECONDS = 180
HTTP_TIMEOUT_SHORT = 4
MAX_PROMPT_CHARS = 2000
MAX_STORED_VALUE = 8000
WIDTH_RANGE = (256, 2048)
VIDEO_EXT = (".mp4", ".mov", ".avi", ".mkv", ".webm")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg")

# Intent whitelist. handler = kunci dispatch di studio_ui (None = tidak dieksekusi).
INTENTS = {
    "image_edit": {"handler": "edit_image"},
    "image_adjust": {"handler": "image_adjust"},
    "video_analyze": {"handler": "video"},
    "video_clip": {"handler": "video"},
    "video_extract": {"handler": "video"},
    "video_scenes": {"handler": "video"},
    "video_op": {"handler": "video"},
    "motion_scaffold": {"handler": "motion_scaffold"},
    "system_status": {"handler": "status"},
    "unknown": {"handler": None},
}

# Handler yang menjalankan job heavy (Resource Manager mem-pause Qwen4) -> wajib approval.
HEAVY_HANDLERS = {"edit_image"}
# Alasan approval (kode -> key i18n di UI: orchWhy_<kode>).
REASON_HEAVY = "heavy"
REASON_OVERWRITE = "overwrite"


# Kunci klarifikasi yang dikenali UI (i18n orchClarify*). Nilai lain dari AI diabaikan.
CLARIFY_KEYS = {
    "orchClarifyUnknown", "orchClarifyAmbiguous", "orchClarifyFormat", "orchClarifyFix",
    "orchClarifyPickVideo", "orchClarifyPickImage", "orchClarifyClipDur", "orchClarifyOpParam",
    "orchClarifyTemplate", "orchClarifyAdjust", "orchClarifyGeneric",
}


class QwenUnavailable(Exception):
    pass


class AIProvider(Protocol):
    """Kontrak minimum provider untuk planner; tidak memberi akses tool atau job."""

    provider_id: str

    def preflight(self):
        """Return (ready, reason) tanpa menjalankan inferensi."""
        ...

    def chat(self, messages, timeout=CHAT_TIMEOUT_SECONDS, temperature=0.1, max_tokens=1200):
        """Kirim percakapan ke provider dan kembalikan teks respons."""
        ...


# --------------------------------------------------------------- utilities --

def _atomic_write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex[:6])
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def load_policy():
    try:
        data = json.loads(POLICY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_mode():
    try:
        data = json.loads(MODE_FILE.read_text(encoding="utf-8"))
        m = str(data.get("mode") or "").strip().lower()
        if m in MODES:
            return {"mode": m, "updated": str(data.get("updated") or "")}
    except Exception:
        pass
    return {"mode": "local-ai", "updated": ""}


def save_mode(mode):
    m = str(mode or "").strip().lower()
    if m not in MODES:
        raise ValueError("Mode harus local-ai, free, atau manual")
    now = time.time()
    updated = time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(now)) + ",%02d" % int((now % 1) * 100)
    payload = {"mode": m, "updated": updated}
    _atomic_write_json(MODE_FILE, payload)
    return payload


# -------------------------------------------------------------- Qwen client --

class QwenClient:
    """Adapter Qwen4 melalui API Strata lokal; tidak mengelola lifecycle engine."""

    provider_id = "strata"

    def __init__(self, policy=None):
        p = policy if policy is not None else load_policy()
        self.policy = p
        self.proxy_url = str(p.get("strata_proxy_api") or "http://127.0.0.1:47900").rstrip("/")
        self.control_url = str(p.get("strata_control_api") or "http://127.0.0.1:18502").rstrip("/")
        self.model = str(p.get("qwen4_model_name") or "qwen4-35b")
        gate = str((p.get("heavy_profile") or {}).get("gate_file") or "workflows\\queue\\qwen4.hold")
        gp = Path(gate)
        self.gate_file = gp if gp.is_absolute() else (PROJECT_ROOT / gp)

    def _health(self, base_url):
        """GET /health engine. (True|False|None, alasan); None = tak terjangkau."""
        try:
            req = urllib.request.Request(base_url + "/health", method="GET")
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SHORT) as r:
                data = json.loads(r.read().decode("utf-8", "replace") or "{}")
        except Exception:
            return None, "offline"
        if not isinstance(data, dict) or not data.get("loaded"):
            return False, "not-loaded"
        return True, "ok"

    def preflight(self):
        """(ok, alasan). Cek hold file dulu, lalu health engine (GET, tanpa inferensi)."""
        try:
            if self.gate_file.exists():
                return False, "hold"
        except OSError:
            return False, "offline"
        ok, why = self._health(self.control_url)
        if ok is not None:
            return ok, why
        # Policy port is only a fallback: the engine API port follows whoever
        # started the shared "app-1" runtime (proxy 18502, desktop 18500/18501).
        try:
            api = rm.engine_api_url(self.policy, rm.runtime_status(self.policy))
        except Exception:
            return False, "offline"
        if not api or api == self.control_url:
            return False, "offline"
        ok, why = self._health(api)
        return (ok, why) if ok is not None else (False, "offline")

    def chat(self, messages, timeout=CHAT_TIMEOUT_SECONDS, temperature=0.1, max_tokens=1200):
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.proxy_url + "/v1/chat/completions", data=body,
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            raise QwenUnavailable(f"HTTP {e.code}") from None
        except Exception as e:
            raise QwenUnavailable(str(e) or "koneksi gagal") from None
        try:
            content = data["choices"][0]["message"]["content"]
        except Exception:
            raise QwenUnavailable("respons tidak dikenali") from None
        if isinstance(content, list):
            content = "".join(str(p.get("text", "")) for p in content if isinstance(p, dict))
        return str(content or "")


def create_ai_provider(policy=None) -> AIProvider:
    """Factory default. Satu provider bersama dipakai planner; dapat diganti lewat injection."""
    return QwenClient(policy)


# ------------------------------------------------------------ media listing --

def _rel_posix(p):
    try:
        return Path(p).relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return ""


def list_media(limit=40):
    videos = []
    for d in (PROJECTS_DIR, UI_OUTPUT_DIR, OUTPUT_DIR):
        if not d.is_dir():
            continue
        try:
            files = sorted(d.glob("*.mp4"))
        except OSError:
            continue
        for f in files:
            rel = _rel_posix(f)
            if rel and rel not in videos:
                videos.append(rel)
    test_images = []
    if TEST_IMAGES_DIR.is_dir():
        for f in sorted(TEST_IMAGES_DIR.iterdir()):
            try:
                if f.is_file() and f.suffix.lower() in IMAGE_EXT:
                    test_images.append(f.name)
            except OSError:
                continue
    image_paths = []
    for d in (OUTPUT_DIR / "test-image", UI_OUTPUT_DIR, OUTPUT_DIR):
        if not d.is_dir():
            continue
        try:
            files = sorted(d.iterdir())
        except OSError:
            continue
        for f in files:
            if f.is_file() and f.suffix.lower() in IMAGE_EXT:
                rel = _rel_posix(f)
                if rel and rel not in image_paths:
                    image_paths.append(rel)
    return {"videos": videos[:limit], "test_images": test_images[:limit],
            "image_paths": image_paths[:limit]}


_TEMPLATE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


def list_templates():
    out = []
    if not MOTION_TEMPLATES_DIR.is_dir():
        return out
    for d in sorted(MOTION_TEMPLATES_DIR.iterdir(), key=lambda p: p.name):
        if not d.is_dir() or not _TEMPLATE_ID_RE.match(d.name):
            continue
        tj = d / "template.json"
        if not tj.is_file() or not (d / "index.html").is_file():
            continue
        try:
            raw = json.loads(tj.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(raw, dict) or (raw.get("id") and str(raw.get("id")) != d.name):
            continue
        out.append({
            "id": d.name,
            "name_id": str(raw.get("name_id") or raw.get("name_en") or d.name),
            "name_en": str(raw.get("name_en") or raw.get("name_id") or d.name),
        })
    return out


# ----------------------------------------------------------- path & params --

def _norm_rel(rel):
    rel = str(rel or "").strip().replace("\\", "/")
    if not rel or rel.startswith("/") or ":" in rel:
        return None
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        return None
    return "/".join(parts)


def _allowed_roots():
    root = PROJECT_ROOT.resolve()
    return (root / "output", root / "projects", TEST_IMAGES_DIR.resolve())


def _resolve_media(rel, exts=None):
    """path relatif (posix) bila file ada di folder media yang diizinkan, else None."""
    norm = _norm_rel(rel)
    if not norm:
        return None
    root = PROJECT_ROOT.resolve()
    p = (root / norm).resolve()
    if not p.is_relative_to(root):
        return None
    if not any(p.is_relative_to(a.resolve()) for a in _allowed_roots()):
        return None
    if not p.is_file():
        return None
    if exts and p.suffix.lower() not in exts:
        return None
    return p.relative_to(root).as_posix()


def _resolve_file_any(rel):
    """file relatif apa pun di dalam proyek (untuk srt/audio), None bila tidak ada/di luar."""
    norm = _norm_rel(rel)
    if not norm:
        return None
    root = PROJECT_ROOT.resolve()
    p = (root / norm).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        return None
    return p.relative_to(root).as_posix()


def _to_num(raw):
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    try:
        v = float(str(raw).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _fmt_num(v):
    v = float(v)
    if v == int(v):
        return str(int(v))
    return f"{v:.6f}".rstrip("0").rstrip(".")


def _param_str(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return _fmt_num(v) if isinstance(v, float) else str(v)
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return str(v).strip()


def _coerce_params(raw):
    out = {}
    if not isinstance(raw, dict):
        return out
    for k, v in raw.items():
        k = str(k).strip()
        if not k or len(k) > 40 or v is None:
            continue
        if k == "image_data":
            continue  # base64 tidak pernah lewat orkestrator
        out[k] = _param_str(v)
    return out


def sanitize_params(params):
    """Bentuk aman untuk disimpan di approvals.json (tanpa data rahasia/base64)."""
    out = {}
    for k, v in (params or {}).items():
        k = str(k)[:40]
        if k == "image_data":
            continue
        s = _param_str(v)
        if len(s) > MAX_STORED_VALUE:
            s = s[:MAX_STORED_VALUE]
        out[k] = s
    return out


# ----------------------------------------------------------- AI interaction --

def _describe_intents():
    ops = ", ".join(vt_ops.VIDEO_OPS.keys())
    sliders = ", ".join(image_adjust.SLIDERS)
    ratios = ", ".join(image_adjust.GEOM_RATIOS.keys())
    return "\n".join([
        "Intent yang diizinkan (pilih tepat satu):",
        '- "image_edit": edit gambar dengan AI (job heavy). params: {"prompt": "<perintah edit>", '
        '"test_image_name": "<nama dari daftar gambar contoh>", "width": "1024", "height": "1024", "fast_mode": "true"}',
        f'- "image_adjust": penyesuaian lokal Pillow (job ringan). params: {{"source": "<path gambar>", '
        f'slider {sliders} (-100..100), "crop": "{ratios}", "rotate": "0|90|180|270", '
        '"flipH": "true|false", "flipV": "true|false", "format": "png|jpg"}',
        '- "video_analyze": params: {"video": "<path video>"}',
        '- "video_clip": params: {"video": "<path video>", "start": "<detik>", "duration": "<detik>"}',
        '- "video_extract": params: {"video": "<path video>", "fps": "<angka>"}',
        '- "video_scenes": params: {"video": "<path video>", "target": "<1-100>", "threshold": "<0-1>"}',
        f'- "video_op": params: {{"action": "<{ops}>", "videos": "<path1,path2>", ...parameter op...}}',
        '- "motion_scaffold": params: {"template": "<id template>", "title": "...", "subtitle": "...", '
        '"brief": "...", "accent": "#RRGGBB"}',
        '- "system_status": params: {}',
        '- "unknown": dipakai bila permintaan ambigu atau butuh klarifikasi',
    ])


def build_messages(prompt, media, templates):
    videos = media.get("videos", [])[:25]
    test_images = media.get("test_images", [])[:20]
    image_paths = media.get("image_paths", [])[:20]
    tpl_lines = [f"- {t['id']} ({t['name_id']} / {t['name_en']})" for t in templates[:20]]
    system = "\n".join([
        "Kamu adalah perencana (planner) untuk Creative Studio lokal. Tugasmu menganalisis intent "
        "pengguna lalu membuat RENCANA saja. Kamu TIDAK menjalankan apa pun.",
        "",
        _describe_intents(),
        "",
        "File yang tersedia (WAJIB pakai persis dari daftar ini; jangan mengarang path):",
        "Video: " + (", ".join(videos) if videos else "(tidak ada)"),
        "Gambar contoh (test_image_name): " + (", ".join(test_images) if test_images else "(tidak ada)"),
        "Path gambar (source image_adjust): " + (", ".join(image_paths) if image_paths else "(tidak ada)"),
        "Template motion:",
        "\n".join(tpl_lines) if tpl_lines else "(tidak ada)",
        "",
        "Balas HANYA satu objek JSON valid dengan kunci:",
        '{"intent": "<salah satu intent di atas>", "summary": "<ringkasan 1 kalimat>", '
        '"steps": ["<langkah singkat>", ...], "params": { ... }, "clarify": false, '
        '"clarify_question": ""}',
        "",
        "Aturan:",
        "- Semua nilai di params berupa string.",
        "- Bila permintaan ambigu, kurang file, atau kurang angka penting: set clarify=true dan "
        "tulis clarify_question (dalam bahasa pengguna). Jangan menebak.",
        "- summary dan steps dalam bahasa yang sama dengan pengguna. Maksimal 6 langkah.",
        "- Jangan pernah menulis path di luar daftar. Jangan mengklaim aksi sudah dijalankan.",
    ])
    return [{"role": "system", "content": system},
            {"role": "user", "content": str(prompt)[:MAX_PROMPT_CHARS]}]


_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_json(text):
    """Ambil objek JSON pertama yang valid dari jawaban model (toleran code fence)."""
    if not isinstance(text, str) or not text.strip():
        return None
    candidates = [text.strip()]
    for m in _FENCE_RE.finditer(text):
        candidates.append(m.group(1).strip())
    i, j = text.find("{"), text.rfind("}")
    if i != -1 and j > i:
        candidates.append(text[i:j + 1])
    for c in candidates:
        try:
            v = json.loads(c)
        except Exception:
            continue
        if isinstance(v, dict):
            return v
    return None


# -------------------------------------------------------------- validation --

def _clarify_plan(intent="unknown", clarify_key="", question="", options=None, errors=None):
    if clarify_key not in CLARIFY_KEYS:
        clarify_key = "orchClarifyGeneric" if question else "orchClarifyUnknown"
    return {
        "intent": intent, "summary": "", "steps": [], "params": {},
        "clarify": True, "clarify_question": question, "clarify_key": clarify_key,
        "clarify_options": list(options or []), "errors": list(errors or []),
    }


def validate_plan(raw, media=None, templates=None):
    """Normalisasi + validasi rencana AI/fallback. Return (plan, errors).

    plan["clarify"]=True atau errors tidak kosong berarti rencana TIDAK dieksekusi.
    """
    if media is None:
        media = list_media()
    if templates is None:
        templates = list_templates()
    if not isinstance(raw, dict):
        return _clarify_plan("unknown", "orchClarifyFormat", errors=["format rencana bukan objek JSON"]), \
            ["format rencana bukan objek JSON"]

    intent = str(raw.get("intent") or "").strip().lower()
    summary = str(raw.get("summary") or "").strip()[:500]
    steps = []
    if isinstance(raw.get("steps"), list):
        for s in raw["steps"][:8]:
            t = str(s).strip()
            if t:
                steps.append(t[:200])
    params = _coerce_params(raw.get("params"))
    clarify = bool(raw.get("clarify"))
    clarify_question = str(raw.get("clarify_question") or "").strip()[:300]
    clarify_key = str(raw.get("clarify_key") or "").strip()[:40]
    clarify_options = raw.get("clarify_options") if isinstance(raw.get("clarify_options"), list) else []

    if intent not in INTENTS:
        errs = [f"intent tidak diizinkan: {intent[:40]!r}"]
        return _clarify_plan("unknown", "orchClarifyUnknown", clarify_question, errors=errs), errs

    if intent == "unknown":
        plan = _clarify_plan("unknown", clarify_key or ("orchClarifyGeneric" if clarify_question else "orchClarifyUnknown"),
                             clarify_question, clarify_options)
        plan["summary"], plan["steps"] = summary, steps
        return plan, []

    if clarify:
        plan = _clarify_plan(intent, clarify_key or ("orchClarifyGeneric" if clarify_question else "orchClarifyUnknown"),
                             clarify_question, clarify_options)
        plan["summary"], plan["steps"], plan["params"] = summary, steps, params
        return plan, []

    errors = []

    if intent == "image_edit":
        prompt = str(params.get("prompt") or "").strip()
        if not prompt:
            errors.append("image_edit: prompt wajib diisi")
        elif len(prompt) > MAX_PROMPT_CHARS:
            errors.append(f"image_edit: prompt terlalu panjang (maks {MAX_PROMPT_CHARS})")
        img_raw = str(params.get("test_image_name") or params.get("image") or "").strip()
        name = Path(img_raw.replace("\\", "/")).name if img_raw else ""
        valid_names = media.get("test_images", [])
        if not name or name not in valid_names:
            errors.append(f"image_edit: gambar contoh tidak dikenal: {img_raw or '(kosong)'}")
        w = _to_num(params.get("width", "1024"))
        h = _to_num(params.get("height", "1024"))
        if w is None or h is None or not (WIDTH_RANGE[0] <= w <= WIDTH_RANGE[1]
                                          and WIDTH_RANGE[0] <= h <= WIDTH_RANGE[1]):
            errors.append(f"image_edit: width/height harus {WIDTH_RANGE[0]}-{WIDTH_RANGE[1]}")
            wi, hi = 1024, 1024
        else:
            wi, hi = int(w), int(h)
        fast = str(params.get("fast_mode", "true")).strip().lower()
        fast_mode = "false" if fast in ("0", "false", "no", "off") else "true"
        params = {"prompt": prompt[:MAX_PROMPT_CHARS], "test_image_name": name,
                  "width": str(wi), "height": str(hi), "fast_mode": fast_mode}

    elif intent == "image_adjust":
        src_raw = str(params.get("source") or "").strip()
        src = _resolve_media(src_raw, IMAGE_EXT)
        if not src:
            errors.append(f"image_adjust: gambar tidak ditemukan / di luar folder yang diizinkan: {src_raw or '(kosong)'}")
        allowed = set(image_adjust.SLIDERS) | {"rotate", "flipH", "flipV", "crop", "source", "format"}
        clean = {k: v for k, v in params.items() if k in allowed}
        if src:
            clean["source"] = src
        else:
            clean.pop("source", None)
        try:
            image_adjust.parse_adjust(clean)
        except ValueError as exc:
            errors.append(f"image_adjust: {exc}")
        fmt = str(clean.get("format", "png") or "png").strip().lower()
        if fmt == "jpeg":
            fmt = "jpg"
        if fmt not in ("png", "jpg"):
            errors.append("image_adjust: format harus png atau jpg")
        clean["format"] = fmt
        for k in ("flipH", "flipV"):
            if k in clean:
                clean[k] = "true" if str(clean[k]).strip().lower() in ("1", "true", "yes", "ya") else ""
        params = clean

    elif intent in ("video_analyze", "video_clip", "video_extract", "video_scenes"):
        video = _resolve_media(params.get("video", ""), VIDEO_EXT)
        if not video:
            errors.append(f"{intent}: video tidak ditemukan / di luar folder yang diizinkan: "
                          f"{params.get('video', '') or '(kosong)'}")
        # handle_video memilih aksi dari params["action"] (analyze/clip/extract/scenes).
        clean = {"action": intent.split("_", 1)[1], "video": video or ""}
        if intent == "video_clip":
            start = _to_num(params.get("start"))
            duration = _to_num(params.get("duration"))
            if start is None or start < 0:
                errors.append("video_clip: start harus angka >= 0")
            if duration is None or duration <= 0:
                errors.append("video_clip: duration harus angka > 0")
            if start is not None and start >= 0:
                clean["start"] = _fmt_num(start)
            if duration is not None and duration > 0:
                clean["duration"] = _fmt_num(duration)
        elif intent == "video_extract":
            fps = _to_num(params.get("fps", "1"))
            if fps is None or not (0.05 <= fps <= 30):
                errors.append("video_extract: fps harus 0.05-30")
            else:
                clean["fps"] = _fmt_num(fps)
        elif intent == "video_scenes":
            target = _to_num(params.get("target", "10"))
            threshold = _to_num(params.get("threshold", "0.3"))
            if target is None or not (1 <= target <= 100):
                errors.append("video_scenes: target harus 1-100")
            if threshold is None or not (0 <= threshold <= 1):
                errors.append("video_scenes: threshold harus 0-1")
            if target is not None and 1 <= target <= 100:
                clean["target"] = str(int(target))
            if threshold is not None and 0 <= threshold <= 1:
                clean["threshold"] = _fmt_num(threshold)
        params = clean

    elif intent == "video_op":
        op = str(params.get("action") or params.get("op") or "").strip().lower()
        spec = vt_ops.VIDEO_OPS.get(op) if op else None
        if spec is None:
            errors.append(f"video_op: aksi tidak dikenal: {op or '(kosong)'}")
        else:
            raw_vids = params.get("videos") or params.get("video") or ""
            vids = [v.strip() for v in str(raw_vids).split(",") if v.strip()]
            resolved = []
            for v in vids:
                rv = _resolve_media(v, VIDEO_EXT)
                if not rv:
                    errors.append(f"video_op: video tidak ditemukan: {v}")
                elif rv not in resolved:
                    resolved.append(rv)
            if not (spec["min_inputs"] <= len(resolved) <= spec["max_inputs"]):
                errors.append(f"video_op: {op} butuh {spec['min_inputs']}-{spec['max_inputs']} input, "
                              f"dapat {len(resolved)}")
            op_params = {}
            for sp in spec["params"]:
                raw_v = params.get(sp["name"], "")
                if raw_v == "":
                    continue
                if sp["type"] == "path":
                    rp = _resolve_file_any(raw_v)
                    if not rp:
                        errors.append(f"video_op: file tidak ditemukan: {raw_v}")
                        continue
                    raw_v = rp
                op_params[sp["name"]] = raw_v
            cleaned = None
            try:
                cleaned = vt_ops.validate_op_params(op, op_params)
            except ValueError as exc:
                errors.append(f"video_op: {exc}")
            if cleaned is not None:
                clean = {"action": op, "video": resolved[0] if resolved else "",
                         "videos": ",".join(resolved)}
                for k, v in cleaned.items():
                    clean[k] = _param_str(v)
                params = clean

    elif intent == "motion_scaffold":
        tpl_ids = [t["id"] for t in templates]
        tid = str(params.get("template") or "").strip().lower()
        if tid not in tpl_ids:
            errors.append(f"motion_scaffold: template tidak dikenal: {tid or '(kosong)'} "
                          f"(pilihan: {', '.join(tpl_ids) or '-'})")
        clean = {"template": tid}
        for k, lim in (("title", 200), ("subtitle", 300), ("brief", 4000)):
            v = str(params.get(k) or "").strip()
            if v:
                clean[k] = v[:lim]
        accent = str(params.get("accent") or "").strip()
        if accent:
            if re.match(r"^#[0-9a-fA-F]{6}$", accent):
                clean["accent"] = accent.lower()
            else:
                errors.append("motion_scaffold: accent harus format #RRGGBB")
        params = clean

    elif intent == "system_status":
        params = {}

    plan = {
        "intent": intent, "summary": summary, "steps": steps, "params": params,
        "clarify": False, "clarify_question": clarify_question, "clarify_key": "",
        "clarify_options": [], "errors": errors,
    }
    if errors:
        plan["clarify"] = True
        plan["clarify_key"] = "orchClarifyFix"
    return plan, errors


# ------------------------------------------------------ approval classifier --

def approval_reason(intent, params):
    """Kode alasan approval bila rencana wajib disetujui, atau '' bila job ringan."""
    meta = INTENTS.get(intent) or {}
    handler = meta.get("handler")
    if not handler or handler == "status":
        return ""
    if handler in HEAVY_HANDLERS:
        return REASON_HEAVY
    for key in ("output", "output_path"):
        raw = str((params or {}).get(key) or "").strip()
        if raw and (PROJECT_ROOT / raw).is_file():
            return REASON_OVERWRITE
    return ""


# ------------------------------------------------------------ approval store --

_STORE_LOCK = threading.Lock()


class ApprovalStore:
    """Penyimpanan approval atomik: id, aksi+params terikat, TTL, sekali pakai, bisa ditolak."""

    def __init__(self, path=None, ttl=APPROVAL_TTL_SECONDS):
        self.path = Path(path) if path else APPROVALS_FILE
        self.ttl = int(ttl)

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return []
        recs = data.get("approvals") if isinstance(data, dict) else data
        return [r for r in recs if isinstance(r, dict)] if isinstance(recs, list) else []

    def _save(self, recs, now=None):
        now = time.time() if now is None else now
        keep = []
        for r in recs:
            created = float(r.get("created") or 0)
            expires = float(r.get("expires") or 0)
            if r.get("status") == "pending":
                if now <= expires:
                    keep.append(r)
            elif now - created < APPROVAL_KEEP_SECONDS:
                keep.append(r)
        _atomic_write_json(self.path, {"approvals": keep[-APPROVAL_MAX_RECORDS:]})

    def create(self, handler, intent, params, needs_approval=False, reason=""):
        now = time.time()
        rec = {
            "id": uuid.uuid4().hex[:12],
            "created": now,
            "expires": now + self.ttl,
            "intent": intent,
            "handler": handler,
            "params": sanitize_params(params),
            "needs_approval": bool(needs_approval),
            "reason": reason,
            "status": "pending",
        }
        with _STORE_LOCK:
            recs = self._load()
            recs.append(rec)
            self._save(recs, now)
        return rec

    def get(self, approval_id):
        with _STORE_LOCK:
            for r in self._load():
                if r.get("id") == approval_id:
                    return r
        return None

    def list_pending(self, now=None):
        now = time.time() if now is None else now
        with _STORE_LOCK:
            return [r for r in self._load()
                    if r.get("status") == "pending" and now <= float(r.get("expires") or 0)]

    def decide(self, approval_id, decision, now=None):
        """(ok, status, record). decision 'approve'/'deny'. Hanya record pending & belum kedaluwarsa."""
        now = time.time() if now is None else now
        decision = str(decision or "").strip().lower()
        aid = str(approval_id or "").strip()
        if not aid:
            return False, "not-found", None
        if decision not in ("approve", "deny"):
            return False, "bad-decision", None
        with _STORE_LOCK:
            recs = self._load()
            rec = next((r for r in recs if r.get("id") == aid), None)
            if rec is None:
                return False, "not-found", None
            st = rec.get("status")
            if st != "pending":
                return False, st or "not-pending", rec
            if now > float(rec.get("expires") or 0):
                rec["status"] = "expired"
                self._save(recs, now)
                return False, "expired", rec
            if decision == "deny":
                rec["status"] = "denied"
                rec["decided_at"] = now
                self._save(recs, now)
                return True, "denied", rec
            rec["status"] = "approved"
            rec["decided_at"] = now
            self._save(recs, now)
            return True, "approved", rec


# --------------------------------------------------------- deterministic fallback --

_V_OP_KEYWORDS = (
    ("watermark", ("watermark", "tanda air")),
    ("subtitle", ("subtitle", "sub judul", "srt")),
    ("concat", ("gabung", "concat", "sambung")),
    ("speed", ("kecepatan", "percepat", "perlambat", "slow motion", "slowmo", "speed", "fast forward")),
    ("transition", ("transisi", "transition")),
    ("volume", ("volume", "keraskan", "pelankan suara")),
    ("ratio", ("rasio", "ratio", "9:16", "16:9")),
    ("audio", ("ganti audio", "musik", "audio")),
    ("color", ("koreksi warna", "warna video", "color", "brightness video")),
)

_MOTION_WORDS = ("motion", "scaffold", "hyperframes")
_SYSTEM_WORDS = ("status", "kesehatan", "health", "resource manager", "pause", "resume", "vram", "qwen4")
_IMG_EDIT_WORDS = ("edit gambar", "ubah gambar", "edit foto", "ubah foto", "edit image", "ganti latar",
                   "ganti background", "hilangkan objek", "hapus objek", "tambahkan objek", "image edit")
_IMG_ADJ_WORDS = ("cerahkan", "lebih terang", "lebih gelap", "gelapkan", "kontras", "saturasi",
                  "hitam putih", "grayscale", "monokrom", "ketajaman", "lebih tajam", "pertajam",
                  "lebih hangat", "lebih dingin", "crop", "rotasi", "putar", "flip", "cermin",
                  "penyesuaian gambar", "adjust")


def _match_videos(text, videos):
    found = []
    for v in videos:
        base = Path(v).name.lower()
        stem = Path(v).stem.lower()
        if base in text or (len(stem) >= 3 and stem in text):
            if v not in found:
                found.append(v)
    return found


def _quoted(text):
    m = re.search(r"[\"'“”]([^\"'“”]{1,120})[\"'“”]", text)
    return m.group(1).strip() if m else ""


def fallback_plan(prompt, media, templates):
    """Rencana deterministik tanpa AI. Ambigu/tak lengkap -> klarifikasi (bukan menebak)."""
    raw_prompt = str(prompt or "").strip()
    text = re.sub(r"\s+", " ", raw_prompt.lower()).strip()
    videos = media.get("videos", [])
    test_images = media.get("test_images", [])
    image_paths = media.get("image_paths", [])

    hit = {}

    if any(k in text for k in _SYSTEM_WORDS):
        hit["system_status"] = True
    if any(k in text for k in _MOTION_WORDS):
        hit["motion_scaffold"] = True

    mentioned_videos = _match_videos(text, videos)
    has_video_ctx = ("video" in text or "klip" in text or "clip" in text
                     or "mp4" in text or bool(mentioned_videos))
    vid_action = None
    if has_video_ctx:
        for op, keys in _V_OP_KEYWORDS:
            if any(k in text for k in keys):
                vid_action = ("op", op)
                break
        if not vid_action:
            if any(k in text for k in ("frame", "ekstrak", "extract")):
                vid_action = ("extract", None)
            elif any(k in text for k in ("adegan", "scene", "highlight", "momen")):
                vid_action = ("scenes", None)
            elif any(k in text for k in ("potong", "clip", "klip", "iris")):
                vid_action = ("clip", None)
            elif any(k in text for k in ("analisis", "analisa", "analyze", "metadata")) or mentioned_videos:
                vid_action = ("analyze", None)
    if vid_action:
        hit["video"] = vid_action

    if any(k in text for k in _IMG_EDIT_WORDS):
        hit["image_edit"] = True
    if any(k in text for k in _IMG_ADJ_WORDS):
        hit["image_adjust"] = True

    if len(hit) != 1:
        if len(hit) > 1:
            return _clarify_plan("unknown", "orchClarifyAmbiguous")
        return _clarify_plan("unknown", "orchClarifyUnknown")
    family = next(iter(hit))

    if family == "system_status":
        return {"intent": "system_status", "summary": "", "steps": [], "params": {},
                "clarify": False, "clarify_question": "", "clarify_key": "",
                "clarify_options": [], "errors": []}

    if family == "motion_scaffold":
        tpl_ids = [t["id"] for t in templates]
        tid = ""
        for t in templates:
            names = [t["id"].lower(), t["name_id"].lower(), t["name_en"].lower()]
            if any(n and n in text for n in names):
                tid = t["id"]
                break
        if not tid:
            return _clarify_plan("unknown", "orchClarifyTemplate", options=tpl_ids)
        params = {"template": tid}
        title = _quoted(raw_prompt)
        if title:
            params["title"] = title
        return {"intent": "motion_scaffold", "summary": "", "steps": [], "params": params,
                "clarify": False, "clarify_question": "", "clarify_key": "",
                "clarify_options": [], "errors": []}

    if family == "video":
        kind, op = hit["video"]
        video = mentioned_videos[0] if mentioned_videos else (videos[0] if len(videos) == 1 else "")
        if kind != "op" or op in ("concat", "transition"):
            if not video and len(videos) != 1:
                return _clarify_plan("unknown", "orchClarifyPickVideo", options=videos)
        if kind == "analyze":
            if not video:
                return _clarify_plan("unknown", "orchClarifyPickVideo", options=videos)
            return {"intent": "video_analyze", "summary": "", "steps": [], "params": {"video": video},
                    "clarify": False, "clarify_question": "", "clarify_key": "",
                    "clarify_options": [], "errors": []}
        if kind == "extract":
            if not video:
                return _clarify_plan("unknown", "orchClarifyPickVideo", options=videos)
            m = re.search(r"(\d+(?:[.,]\d+)?)\s*fps", text)
            fps = (m.group(1).replace(",", ".") if m else "1")
            return {"intent": "video_extract", "summary": "", "steps": [],
                    "params": {"video": video, "fps": fps},
                    "clarify": False, "clarify_question": "", "clarify_key": "",
                    "clarify_options": [], "errors": []}
        if kind == "scenes":
            if not video:
                return _clarify_plan("unknown", "orchClarifyPickVideo", options=videos)
            return {"intent": "video_scenes", "summary": "", "steps": [], "params": {"video": video},
                    "clarify": False, "clarify_question": "", "clarify_key": "",
                    "clarify_options": [], "errors": []}
        if kind == "clip":
            if not video:
                return _clarify_plan("unknown", "orchClarifyPickVideo", options=videos)
            m_start = re.search(r"(?:mulai|start|dari|awal)\s*(\d+(?:[.,]\d+)?)", text)
            m_dur = re.search(r"(?:selama|durasi|duration|panjang)\s*(\d+(?:[.,]\d+)?)", text)
            if not m_start or not m_dur:
                return _clarify_plan("unknown", "orchClarifyClipDur")
            return {"intent": "video_clip", "summary": "", "steps": [],
                    "params": {"video": video, "start": m_start.group(1).replace(",", "."),
                               "duration": m_dur.group(1).replace(",", ".")},
                    "clarify": False, "clarify_question": "", "clarify_key": "",
                    "clarify_options": [], "errors": []}
        # registry op
        spec = vt_ops.VIDEO_OPS[op]
        inputs = mentioned_videos[:]
        if not inputs:
            if len(videos) == 1:
                inputs = [videos[0]]
            elif spec["min_inputs"] <= len(videos) <= spec["max_inputs"]:
                inputs = videos[:]
        if not (spec["min_inputs"] <= len(inputs) <= spec["max_inputs"]):
            return _clarify_plan("unknown", "orchClarifyPickVideo", options=videos)
        params = {"action": op, "videos": ",".join(inputs)}
        if op == "speed":
            m = re.search(r"(\d+(?:[.,]\d+)?)\s*x", text)
            if not m:
                return _clarify_plan("unknown", "orchClarifyOpParam", options=["speed"])
            params["factor"] = m.group(1).replace(",", ".")
        elif op == "volume":
            m = re.search(r"(\d{1,3})\s*%", text)
            if not m:
                return _clarify_plan("unknown", "orchClarifyOpParam", options=["volume"])
            params["level"] = m.group(1)
        elif op == "ratio":
            m = re.search(r"(16:9|9:16|1:1)", text)
            if not m:
                return _clarify_plan("unknown", "orchClarifyOpParam", options=["ratio"])
            params["ratio"] = m.group(1)
        elif op == "watermark":
            q = _quoted(raw_prompt)
            if not q:
                return _clarify_plan("unknown", "orchClarifyOpParam", options=["watermark"])
            params["text"] = q
        elif op == "subtitle":
            m = re.search(r"(\S+\.srt)", text)
            if m:
                params["srt"] = m.group(1)
            else:
                q = _quoted(raw_prompt)
                if not q:
                    return _clarify_plan("unknown", "orchClarifyOpParam", options=["subtitle"])
                params["text"] = q
        elif op == "audio":
            m = re.search(r"(\S+\.(?:mp3|wav|m4a|aac|flac|ogg))", text)
            if not m:
                return _clarify_plan("unknown", "orchClarifyOpParam", options=["audio"])
            params["audio"] = m.group(1)
            if "mix" in text or "campur" in text:
                params["mix"] = "true"
        elif op == "color":
            return _clarify_plan("unknown", "orchClarifyOpParam", options=["color"])
        return {"intent": "video_op", "summary": "", "steps": [], "params": params,
                "clarify": False, "clarify_question": "", "clarify_key": "",
                "clarify_options": [], "errors": []}

    if family == "image_edit":
        img = ""
        for n in test_images:
            if n.lower() in text:
                img = n
                break
        if not img and len(test_images) == 1:
            img = test_images[0]
        if not img:
            return _clarify_plan("unknown", "orchClarifyPickImage", options=test_images)
        return {"intent": "image_edit", "summary": "", "steps": [],
                "params": {"prompt": raw_prompt[:MAX_PROMPT_CHARS], "test_image_name": img},
                "clarify": False, "clarify_question": "", "clarify_key": "",
                "clarify_options": [], "errors": []}

    if family == "image_adjust":
        src = ""
        for p in image_paths:
            if Path(p).name.lower() in text:
                src = p
                break
        if not src:
            for n in test_images:
                if n.lower() in text:
                    src = f"image/test-images/{n}"
                    break
        if not src and len(test_images) == 1:
            src = f"image/test-images/{test_images[0]}"
        if not src:
            return _clarify_plan("unknown", "orchClarifyPickImage", options=test_images + image_paths)
        params = {"source": src}
        if any(k in text for k in ("lebih terang", "cerahkan", "lebih cerah", "brighten")):
            params["brightness"] = "30"
        if any(k in text for k in ("lebih gelap", "gelapkan", "darken")):
            params["brightness"] = "-30"
        if any(k in text for k in ("lebih kontras", "kontras tinggi", "tambah kontras")):
            params["contrast"] = "25"
        if "kurang kontras" in text:
            params["contrast"] = "-25"
        if any(k in text for k in ("lebih tajam", "pertajam", "sharp")):
            params["sharpness"] = "30"
        if any(k in text for k in ("hitam putih", "grayscale", "monokrom")):
            params["saturation"] = "-100"
        if any(k in text for k in ("lebih berwarna", "vivid")):
            params["saturation"] = "30"
        if any(k in text for k in ("lebih hangat", "warm")):
            params["warmth"] = "30"
        if any(k in text for k in ("lebih dingin", "cool")):
            params["warmth"] = "-30"
        m = re.search(r"(?:crop|potong)\D{0,12}(1:1|4:3|3:2|16:9|9:16|3:4|2:3)", text)
        if m:
            params["crop"] = m.group(1)
        elif "persegi" in text:
            params["crop"] = "1:1"
        m = re.search(r"(?:rotasi|putar|rotate)\s*(\d{1,3})", text)
        if m:
            params["rotate"] = m.group(1)
        if "flip" in text or "cermin" in text:
            params["flipH"] = "true"
        if len(params) == 1:
            return _clarify_plan("unknown", "orchClarifyAdjust")
        return {"intent": "image_adjust", "summary": "", "steps": [], "params": params,
                "clarify": False, "clarify_question": "", "clarify_key": "",
                "clarify_options": [], "errors": []}

    return _clarify_plan("unknown", "orchClarifyUnknown")


# ------------------------------------------------------------------ main --

def _finalize_fallback(plan, media, templates):
    if plan.get("clarify"):
        return plan
    validated, errors = validate_plan({"intent": plan.get("intent"), "params": plan.get("params")},
                                      media, templates)
    if errors:
        return _clarify_plan("unknown", "orchClarifyFix", errors=errors)
    return validated


def orchestrate(prompt, store, client=None, mode=None, media=None, templates=None):
    """Analisis prompt -> rencana tervalidasi -> record approval (bila ada aksi).

    Hanya merencanakan; tidak pernah membuat job. Aksi dijalankan terpisah lewat
    POST /api/approval yang memvalidasi ulang params tersimpan.
    """
    prompt = str(prompt or "").strip()
    if not prompt:
        return {"ok": False, "error": "Prompt wajib diisi"}
    prompt = prompt[:MAX_PROMPT_CHARS]
    mode_info = load_mode() if mode is None else {"mode": str(mode)}
    mode_name = mode_info.get("mode", "local-ai")
    if mode_name not in MODES:
        mode_name = "local-ai"
    if media is None:
        media = list_media()
    if templates is None:
        templates = list_templates()

    source = "fallback"
    fallback_reason = ""
    note = ""
    plan = None

    if mode_name == "free":
        note = "free-ai-unavailable"
        plan = _finalize_fallback(fallback_plan(prompt, media, templates), media, templates)
    elif mode_name == "manual":
        note = "manual-no-ai"
        plan = _finalize_fallback(fallback_plan(prompt, media, templates), media, templates)
    else:  # local-ai -> Qwen4 via Strata proxy
        try:
            client = client or create_ai_provider()
            ready, why = client.preflight()
            if not ready:
                fallback_reason = why
                plan = _finalize_fallback(fallback_plan(prompt, media, templates), media, templates)
            else:
                text = client.chat(build_messages(prompt, media, templates))
                raw = extract_json(text)
                if raw is None:
                    fallback_reason = "bad-json"
                    plan = _finalize_fallback(fallback_plan(prompt, media, templates), media, templates)
                else:
                    plan, _errors = validate_plan(raw, media, templates)
                    source = "qwen4"
        except QwenUnavailable:
            fallback_reason = "unavailable"
            plan = _finalize_fallback(fallback_plan(prompt, media, templates), media, templates)
        except Exception:
            fallback_reason = "error"
            plan = _finalize_fallback(fallback_plan(prompt, media, templates), media, templates)

    intent = plan.get("intent", "unknown")
    if intent not in INTENTS:
        intent = "unknown"
        plan = _clarify_plan("unknown", "orchClarifyUnknown")
    handler = INTENTS[intent]["handler"]
    clarify = bool(plan.get("clarify"))
    errors = list(plan.get("errors") or [])
    executable = (not clarify) and handler is not None and handler != "status" and not errors
    reason = approval_reason(intent, plan.get("params") or {}) if executable else ""
    needs = bool(reason)
    approval = None
    if executable:
        rec = store.create(handler, intent, plan.get("params") or {}, needs, reason)
        approval = {"id": rec["id"], "expires_in": store.ttl, "needs_approval": needs}

    return {
        "ok": True,
        "mode": mode_name,
        "source": source,  # kompatibilitas API lama: qwen4/fallback
        "provider": getattr(client, "provider_id", "strata") if source == "qwen4" else None,
        "fallback_reason": fallback_reason,
        "note": note,
        "intent": intent,
        "summary": str(plan.get("summary") or ""),
        "steps": list(plan.get("steps") or []),
        "params": plan.get("params") or {},
        "clarify": clarify,
        "clarify_question": str(plan.get("clarify_question") or ""),
        "clarify_key": str(plan.get("clarify_key") or ""),
        "clarify_options": list(plan.get("clarify_options") or []),
        "needs_approval": needs,
        "approval_reason": reason,
        "approval": approval,
        "errors": errors,
    }
