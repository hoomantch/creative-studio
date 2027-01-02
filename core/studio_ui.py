#!/usr/bin/env python3
"""Creative Studio Web UI - Simple HTTP server (no external dependencies).

Fitur yang dilayani:
- Edit gambar (Qwen-Image-Edit-2511 via ComfyUI, lewat RM heavy)
- Proses video (video_tools.py: analyze/clip/extract/scenes + registry op
  concat/speed(+ramp)/transition/color(+warmth)/volume/ratio/subtitle/audio)
- Motion graphics (HyperFrames render lewat RM heavy; template starter
  motion/templates, katalog registry lokal /api/hf-catalog, scaffold /api/motion-scaffold,
  upload materi brand /api/upload-motion-asset?kind=logo|media|music)
- Sistem (status/pause/resume Resource Manager, self-test, benchmark,
  bersihkan cache lewat POST /api/system action=clearcache + GET /api/cache-info)
- Statistik mesin (GET /api/stats) dan penghapusan output (POST /api/delete)
- Penyesuaian gambar (POST /api/image-adjust, Pillow, tanpa Resource Manager)
"""

import base64
import html
import http.server
import io
import json
import math
import mimetypes
import os
import platform
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse, parse_qs, quote

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import video_tools as vt_ops  # registry op video + validasi parameter
import image_adjust  # penyesuaian gambar Pillow (Cahaya/Warna/Detail)
import orchestrator as orch  # Adaptive AI Orchestrator (rencana + validasi + approval)
import download_models as dm  # inventaris model yang bisa diunduh (MODELS + log SHA256)
import agent_task_api as agent_tasks  # Task Store API; metadata only
import agent_task_executor as agent_executor

UI_DIR = PROJECT_ROOT / "ui"
OUTPUT_DIR = PROJECT_ROOT / "output" / "test-image"
THUMB_DIR = OUTPUT_DIR / "thumbs"
THUMB_SIZE = 384
_THUMB_SRC_EXT = {".png", ".jpg", ".jpeg", ".webp"}


def _thumb_path(src):
    return THUMB_DIR / (Path(src).stem + ".webp")


def make_thumbnail(src, size=THUMB_SIZE):
    """Buat thumbnail WebP terpisah; file asli tidak diubah. None jika tak didukung/gagal."""
    src = Path(src)
    if src.suffix.lower() not in _THUMB_SRC_EXT or not src.is_file():
        return None
    dst = _thumb_path(src)
    try:
        if dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
            return dst
        from PIL import Image
        THUMB_DIR.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            im.load()
            has_alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
            im = im.convert("RGBA" if has_alpha else "RGB")
            im.thumbnail((size, size), Image.Resampling.LANCZOS)
            tmp = dst.with_name(dst.name + ".tmp")
            im.save(tmp, format="WEBP", quality=80, method=6)
            tmp.replace(dst)
        return dst
    except Exception:
        return None


def _ensure_thumbs():
    for f in OUTPUT_DIR.glob("*"):
        if f.is_file() and f.suffix.lower() in _THUMB_SRC_EXT:
            make_thumbnail(f)


def _thumb_url(job):
    op = job.get("output_path")
    if not op:
        return None
    p = Path(op)
    if _thumb_path(p).is_file():
        return f"/output/thumbs/{p.stem}.webp"
    return None
UI_OUTPUT_DIR = PROJECT_ROOT / "output" / "ui"
TEST_IMAGES_DIR = PROJECT_ROOT / "image" / "test-images"
PROJECTS_DIR = PROJECT_ROOT / "projects"

# Motion: registry template starter di-repo + folder proyek hasil scaffold.
MOTION_TEMPLATES_DIR = PROJECT_ROOT / "motion" / "templates"
MOTION_OUT_DIR = UI_OUTPUT_DIR / "motion"
# Pencarian katalog HyperFrames (manifest registry lokal, tanpa jaringan).
HF_CATALOG_CMD = ["scripts\\hf.cmd", "catalog"]
HF_CATALOG_TIMEOUT = 20
HF_CATALOG_DEFAULT_LIMIT = 24
HF_CATALOG_MAX_LIMIT = 200
HF_CATALOG_CACHE_TTL = 300.0
_hf_catalog_lock = threading.Lock()
_hf_catalog_cache = {}  # (q, type, tag) -> (stored_at, normalized)
_MOTION_ACCENT_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
# Link referensi motion: hanya URL http/https (tanpa spasi internal).
_MOTION_REF_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
_MOTION_PLACEHOLDER_RE = re.compile(r"\{\{([A-Z_]+)\}\}")
MOTION_DURATION_MIN = 3
MOTION_DURATION_MAX = 300
MOTION_STYLE_MAX = 120
# Rasio video sebagai parameter scaffold (template tetap rasio-netral).
MOTION_RATIOS = {"16:9": (1920, 1080), "9:16": (1080, 1920),
                 "1:1": (1080, 1080), "4:5": (1080, 1350)}


def _motion_apply_ratio(html, w0, h0, w, h):
    """Skalakan kanvas template (w0×h0 px) agar mengisi frame rasio target.

    Cover-crop terpusat: konten tetap utuh di tengah, tepi terpotong simetris.
    Mengembalikan HTML dengan data-width/height, meta viewport, dan CSS fit.
    """
    scale = max(w / w0, h / h0)
    tx = round((w - w0 * scale) / 2, 2)
    ty = round((h - h0 * scale) / 2, 2)
    html = re.sub(r'(content="width=)\d+(,\s*height=)\d+(")',
                  lambda m: f"{m.group(1)}{w}{m.group(2)}{h}{m.group(3)}", html, count=1)
    html = re.sub(r'(data-width=")\d+("\s+data-height=")\d+(")',
                  lambda m: f"{m.group(1)}{w}{m.group(2)}{h}{m.group(3)}", html, count=1)
    fit = (f'<style id="motion-ratio-fit">html,body{{width:{w}px;height:{h}px}}'
           f'body>.stage{{width:{w0}px;height:{h0}px;transform-origin:0 0;'
           f'transform:translate({tx}px,{ty}px) scale({round(scale, 4)})}}</style>')
    return html.replace("</head>", fit + "</head>", 1)
# Preflight HyperFrames: lint cepat (tanpa browser) + check penuh (Chrome).
HF_LINT_CMD = ["scripts\\hf.cmd", "lint"]
HF_CHECK_CMD = ["scripts\\hf.cmd", "check"]
HF_LINT_TIMEOUT = 30
HF_CHECK_TIMEOUT = 100
HF_CHECK_BUDGET = "60s"

PY = str(PROJECT_ROOT / "ai" / "venv" / "Scripts" / "python.exe")

# Jangan tampilkan jendela konsol untuk anak proses (server jalan via pythonw
# tanpa konsol; tanpa flag ini tiap subprocess.run kedip jendela cmd/conhost).
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CORE = PROJECT_ROOT / "core"

# Job storage (in-memory)
jobs = {}

PORT = 8765

# Upload video: free disk ~307 GB saat implementasi (C:), jadi batas 4 GB
# memberi ruang aman untuk file sementara + file final (2x ukuran upload).
MAX_UPLOAD_BYTES = 4 * 1024 * 1024 * 1024
UPLOAD_VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
UPLOAD_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._\-()]{0,119}$")

# Upload aux (subtitle .srt / audio): kecil, jadi batas 100 MB saja.
MAX_AUX_BYTES = 100 * 1024 * 1024
AUX_EXT = {".srt", ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}

# Upload materi brand Motion (tab Brief): di-stage ke output/ui/motion/_staging
# lalu dipindah ke <proyek>/assets/ saat /api/motion-scaffold. Batas per jenis:
# logo/gambar 25 MB, footage 4 GB, musik 100 MB.
MOTION_STAGING_DIR = MOTION_OUT_DIR / "_staging"
MOTION_ASSET_KINDS = {
    "logo": {".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"},
    "media": {".png", ".jpg", ".jpeg", ".webp", ".gif",
              ".mp4", ".mov", ".webm", ".mkv", ".avi"},
    "music": {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"},
    # Referensi AI (foto/video acuan): ikut disalin ke assets/ proyek,
    # tidak disisipkan ke markup template.
    "ref": {".png", ".jpg", ".jpeg", ".webp", ".gif",
            ".mp4", ".mov", ".webm", ".mkv", ".avi"},
}
MOTION_ASSET_LIMITS = {"logo": 25 * 1024 * 1024,
                       "media": MAX_UPLOAD_BYTES,
                       "music": MAX_AUX_BYTES,
                       "ref": MAX_UPLOAD_BYTES}
MOTION_STAGING_TTL_H = 48  # file staging lebih tua dari ini dibersihkan best-effort

# Persistent history (output/ui/history.json)
HISTORY_FILE = UI_OUTPUT_DIR / "history.json"
HISTORY_MAX = 200
_history_lock = threading.Lock()
# Approval orkestrator (output/ui/approvals.json); di-patch ke file sementara saat uji.
APPROVALS_FILE = UI_OUTPUT_DIR / "approvals.json"


def _orch_client():
    """Klien Qwen4 untuk orkestrator (di-mock pada skrip verifikasi)."""
    return orch.QwenClient()


def _parse_json_obj(text):
    """Ambil objek JSON pertama dari teks respons model (dengan/tanpa code fence)."""
    t = str(text or "").strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("objek JSON tidak ditemukan dalam respons")
    data = json.loads(t[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("respons bukan objek JSON")
    return data


def _approval_store():
    return orch.ApprovalStore(APPROVALS_FILE)


_agent_task_service_instance = None
_agent_task_service_lock = threading.Lock()


def _agent_task_service():
    """Lazy Task API service; loading it never contacts Strata or starts jobs."""
    global _agent_task_service_instance
    if _agent_task_service_instance is None:
        with _agent_task_service_lock:
            if _agent_task_service_instance is None:
                _agent_task_service_instance = agent_tasks.AgentTaskService()
    return _agent_task_service_instance


def _atomic_write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def load_history():
    if not HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data[-HISTORY_MAX:]
    except Exception:
        pass
    return []


def _parse_generation_report(stdout, expected_model):
    decoder = json.JSONDecoder()
    text = stdout or ""
    offset = 0
    while True:
        start = text.find("{", offset)
        if start < 0:
            break
        try:
            report, end = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            offset = start + 1
            continue
        if (isinstance(report, dict) and report.get("model") == expected_model
                and isinstance(report.get("output"), str)):
            return report
        offset = max(end, start + 1)
    raise ValueError("Laporan JSON generasi tidak ditemukan di output job")


def save_history():
    with _history_lock:
        with _jobs_lock:
            snapshot = list(jobs.items())
        items = []
        for jid, j in snapshot:
            items.append({
                "job_id": jid,
                "type": j.get("type"),
                "status": j.get("status"),
                "meta": j.get("meta", {}),
                "output_path": j.get("output_path"),
                "error": j.get("error"),
                "started_at": j.get("started_at"),
                "completed_at": j.get("completed_at"),
                "recovery": j.get("recovery"),
                "result": j.get("result") if j.get("type") == "video" else None,
            })
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write_json(HISTORY_FILE, items[-HISTORY_MAX:])


# Jobs registry lock + status cache + child-process cleanup
_jobs_lock = threading.Lock()
_status_cache = {"at": 0.0, "data": None}
_stats_cache = {"at": 0.0, "data": None}
_STATUS_TTL = 5.0
_MAX_UPLOAD_B64 = 20 * 1024 * 1024  # ~15 MB raw
_WAN_RESOLUTION_CONFIGS = {
    "16:9": {
        "480p": (832, 480),
        "720p": (1280, 704),
    },
    "9:16": {
        "480p": (480, 832),
        "720p": (704, 1280),
    },
    "1:1": {
        "480p": (480, 480),
        "720p": (704, 704),
    },
}
_WAN_PRESET_STEPS = {
    "short": (17, 20),
    "standard": (41, 30),
}
_WAN_LEGACY_PRESETS = {
    "short": (512, 320, 17, 20),
    "standard": (832, 480, 41, 30),
}


def _wan_preset_name(settings, ratio="", resolution="", preset=""):
    if ratio:
        ratio_resolutions = _WAN_RESOLUTION_CONFIGS.get(ratio)
        if preset not in _WAN_PRESET_STEPS:
            preset = next((name for name, frame_steps in _WAN_PRESET_STEPS.items()
                           if settings[2:] == frame_steps), "")
        if (not ratio_resolutions
                or ratio_resolutions.get(resolution) != settings[:2]
                or _WAN_PRESET_STEPS.get(preset) != settings[2:]):
            return None
        return preset
    return next((name for name, config in _WAN_LEGACY_PRESETS.items()
                 if config == settings), None)


def _kill_tree(pid):
    """Terminate a job's whole process tree so grandchildren (ComfyUI/HF) die."""
    if not pid:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                           capture_output=True, timeout=15,
                           creationflags=_NO_WINDOW)
        else:
            import signal
            os.killpg(os.getpgid(pid), signal.SIGTERM)
    except Exception:
        pass


# Serialize heavy image jobs so multiple Generate clicks queue instead of
# colliding on the Resource Manager lock.
_image_job_lock = threading.Lock()

# --- Phase 2.1: cancel/recovery coordination ---
_recover_lock = threading.Lock()
_recovery_running = [False]


def _is_heavy_job(job):
    cmd = " ".join(str(c) for c in (job.get("cmd") or []))
    return "resource_manager.py" in cmd and "heavy" in cmd


def _other_heavy_active(job_id):
    with _jobs_lock:
        for jid, j in jobs.items():
            if jid == job_id:
                continue
            if j.get("status") in ("queued", "running") and _is_heavy_job(j):
                return True
    return False


def _pid_alive(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        h = kernel32.OpenProcess(0x1000, False, pid)
        if not h:
            return ctypes.get_last_error() == 5
        try:
            code = wintypes.DWORD()
            kernel32.GetExitCodeProcess(h, ctypes.byref(code))
            return code.value == 259
        finally:
            kernel32.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _release_stale_heavy_lock():
    lock_path = PROJECT_ROOT / "workflows" / "queue" / "heavy.lock"
    try:
        data = json.loads(lock_path.read_text(encoding="utf-8"))
        pid = data.get("pid")
        if pid is not None and not _pid_alive(pid):
            lock_path.unlink()
    except Exception:
        pass


def _spawn_recovery(job_id):
    with _recover_lock:
        if _recovery_running[0]:
            return
        _recovery_running[0] = True

    def work():
        try:
            r = subprocess.run(
                [PY, str(CORE / "resource_manager.py"), "recover"],
                capture_output=True, text=True, timeout=900,
                creationflags=_NO_WINDOW)
            job = jobs.get(job_id)
            if job is not None:
                job["recovery"] = {
                    "ok": r.returncode == 0,
                    "returncode": r.returncode,
                    "output": (r.stdout or "")[-500:],
                    "error": (r.stderr or "")[-500:],
                }
            _release_stale_heavy_lock()
        except Exception as e:
            job = jobs.get(job_id)
            if job is not None:
                job["recovery"] = {"ok": False, "error": str(e)}
        finally:
            with _recover_lock:
                _recovery_running[0] = False

    threading.Thread(target=work, daemon=True).start()
_RETENTION = 40


def _safe_float(val):
    try:
        v = float(str(val).strip())
        return v if math.isfinite(v) else None
    except (ValueError, TypeError):
        return None


def _cpu_label():
    """Nama CPU yang mudah dibaca (tanpa (R)/(TM)); None bila tak terbaca."""
    raw = ""
    try:
        if os.name == "nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                raw = str(winreg.QueryValueEx(k, "ProcessorNameString")[0] or "")
        else:
            with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.lower().startswith("model name"):
                        raw = line.split(":", 1)[1]
                        break
    except Exception:
        pass
    if not raw:
        try:
            raw = platform.processor() or ""
        except Exception:
            raw = ""
    raw = re.sub(r"\((?:r|tm)\)", "", raw, flags=re.IGNORECASE)
    return " ".join(raw.split()) or None


def _os_label():
    """Nama + versi OS (mis. 'Windows 11 Home · 24H2'); None bila gagal."""
    try:
        if os.name == "nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
                def _val(name):
                    try:
                        return str(winreg.QueryValueEx(k, name)[0] or "").strip()
                    except OSError:
                        return ""
                product = _val("ProductName") or "Windows"
                edition = _val("DisplayVersion") or _val("ReleaseId")
                build = _val("CurrentBuildNumber") or _val("CurrentBuild")
            if build.isdigit() and int(build) >= 22000 and product.startswith("Windows 10"):
                product = product.replace("Windows 10", "Windows 11", 1)
            return " · ".join(x for x in (product, edition) if x) or None
        name = platform.system() or ""
        release = platform.release() or ""
        return " · ".join(x for x in (name, release) if x) or None
    except Exception:
        return None


def _collect_stats():
    """Snapshot CPU/RAM/disk (psutil/shutil) dan GPU (nvidia-smi, GPU pertama).

    Tidak pernah melempar exception; bagian yang gagal tetap null.
    cpu/mem/gpu/gpu_mem_pct/disk_pct dalam persen, gpu_mem* dalam MiB."""
    data = {
        "cpu": None, "cpu_cores": None, "cpu_physical": None, "cpu_name": None, "cpu_temp": None,
        "mem": None, "mem_used_gb": None, "mem_total_gb": None,
        "gpu": None, "gpu_mem": None, "gpu_mem_total": None, "gpu_mem_pct": None,
        "gpu_temp": None, "gpu_power": None, "gpu_power_limit": None,
        "gpu_fan": None, "gpu_name": None,
        "disk_pct": None, "disk_used_gb": None, "disk_total_gb": None, "disk_free_gb": None,
        "uptime_sec": None, "os_name": None,
    }
    data["cpu_name"] = _cpu_label()
    data["os_name"] = _os_label()
    try:
        import psutil
        data["cpu"] = round(psutil.cpu_percent(interval=0.1), 1)
        data["cpu_cores"] = psutil.cpu_count(logical=True)
        data["cpu_physical"] = psutil.cpu_count(logical=False)
        vm = psutil.virtual_memory()
        data["mem"] = round(vm.percent, 1)
        data["mem_used_gb"] = round(vm.used / (1024 ** 3), 1)
        data["mem_total_gb"] = round(vm.total / (1024 ** 3), 1)
        try:
            data["uptime_sec"] = max(0, int(time.time() - psutil.boot_time()))
        except Exception:
            pass
        if hasattr(psutil, "sensors_temperatures"):
            try:
                temps = psutil.sensors_temperatures() or {}
                for key in ("coretemp", "k10temp", "cpu_thermal"):
                    entries = temps.get(key)
                    if entries:
                        t = _safe_float(entries[0].current)
                        if t is not None:
                            data["cpu_temp"] = round(t, 1)
                            break
            except Exception:
                pass
    except Exception:
        pass
    try:
        du = shutil.disk_usage(str(PROJECT_ROOT))
        if du.total > 0:
            data["disk_pct"] = round(du.used / du.total * 100, 1)
            data["disk_used_gb"] = round(du.used / (1024 ** 3), 1)
            data["disk_total_gb"] = round(du.total / (1024 ** 3), 1)
            data["disk_free_gb"] = round(du.free / (1024 ** 3), 1)
    except Exception:
        pass
    try:
        out = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,power.limit,fan.speed",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
            creationflags=_NO_WINDOW)
        if out.returncode == 0:
            for line in (out.stdout or "").strip().splitlines():
                parts = [x.strip() for x in line.split(",")]
                if len(parts) >= 4:
                    if parts[0] and parts[0].upper() not in ("N/A", "[N/A]"):
                        data["gpu_name"] = parts[0]
                    data["gpu"] = _safe_float(parts[1])
                    used = _safe_float(parts[2])
                    total = _safe_float(parts[3])
                    data["gpu_mem"] = used
                    data["gpu_mem_total"] = total
                    if used is not None and total and total > 0:
                        data["gpu_mem_pct"] = round(used / total * 100, 1)
                    if len(parts) >= 5:
                        data["gpu_temp"] = _safe_float(parts[4])
                    if len(parts) >= 6:
                        data["gpu_power"] = _safe_float(parts[5])
                    if len(parts) >= 7:
                        data["gpu_power_limit"] = _safe_float(parts[6])
                    if len(parts) >= 8:
                        data["gpu_fan"] = _safe_float(parts[7])
                    break
    except Exception:
        pass
    return data


def _prune_outputs(keep=_RETENTION):
    """Keep the newest N generated/uploaded files; drop older ones."""
    for d, pat in ((OUTPUT_DIR, "ui-*"), (TEST_IMAGES_DIR, "upload_*"),
                   (UI_OUTPUT_DIR, "adjust-*"), (UI_OUTPUT_DIR, "z-image-*.png"),
                   (UI_OUTPUT_DIR, "wan-*.webm")):
        try:
            files = sorted(d.glob(pat), key=lambda p: p.stat().st_mtime, reverse=True)
            for f in files[keep:]:
                f.unlink()
        except Exception:
            pass
    try:
        for t in THUMB_DIR.glob("*.webp"):
            if not any((d / (t.stem + ext)).is_file()
                       for d in (OUTPUT_DIR, UI_OUTPUT_DIR) for ext in _THUMB_SRC_EXT):
                t.unlink()
    except Exception:
        pass


# --- Proyek video (sistem proyek sederhana ala CapCut) ---------------------
# Metadata proyek di projects/projects.json; media tiap proyek di projects/<id>/.
# Proyek bawaan "umum" memakai file datar langsung di projects/. Hasil job video
# dicatat ke results list proyek pemilik agar panel Media bisa memfilter per proyek.
PROJECTS_META_FILE = PROJECTS_DIR / "projects.json"
DEFAULT_PROJECT_ID = "umum"
_PROJECTS_LOCK = threading.RLock()


def _slugify_project(name):
    s = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return s[:40] or f"prj-{uuid.uuid4().hex[:6]}"


def _load_projects():
    """Baca projects/projects.json; pastikan proyek bawaan selalu ada."""
    data = {"projects": []}
    if PROJECTS_META_FILE.exists():
        try:
            loaded = json.loads(PROJECTS_META_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("projects"), list):
                data = loaded
        except (json.JSONDecodeError, OSError, ValueError):
            data = {"projects": []}
    with _PROJECTS_LOCK:
        clean = []
        seen = set()
        for p in data.get("projects", []):
            if not isinstance(p, dict):
                continue
            pid = str(p.get("id") or "").strip()
            if not pid or pid in seen:
                continue
            seen.add(pid)
            results = [str(r) for r in (p.get("results") or []) if isinstance(r, str)]
            preset = p.get("preset")
            if not isinstance(preset, dict):
                preset = {}
            clean.append({
                "id": pid,
                "name": str(p.get("name") or "")[:60],
                "created_at": p.get("created_at") or time.time(),
                "results": results[-500:],
                "preset": {"ratio": preset.get("ratio", "16:9"),
                           "target": preset.get("target", 30),
                           "transition": preset.get("transition", "fade")},
            })
        if DEFAULT_PROJECT_ID not in seen:
            clean.insert(0, {"id": DEFAULT_PROJECT_ID, "name": "",
                             "created_at": time.time(), "results": []})
    return {"projects": clean}


def _save_projects(data):
    with _PROJECTS_LOCK:
        PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
        tmp = PROJECTS_META_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1),
                       encoding="utf-8")
        tmp.replace(PROJECTS_META_FILE)


def _video_project(rel, res_map=None):
    """Tebak proyek dari path video relatif.

    projects/<id>/x.mp4 -> <id>; projects/x.mp4 (datar) -> umum;
    output/... -> dari res_map (atribusi hasil), fallback umum."""
    rel = str(rel or "").replace("\\", "/")
    if rel.startswith("projects/"):
        parts = rel.split("/")
        if len(parts) >= 3 and parts[1]:
            return parts[1]
        return DEFAULT_PROJECT_ID
    if res_map and rel in res_map:
        return res_map[rel]
    return DEFAULT_PROJECT_ID


# --- Bersihkan cache (POST /api/system action=clearcache, GET /api/cache-info) --
# Semua path diambil dari konstanta modul saat dipanggil agar verifikasi bisa
# menambal THUMB_DIR/TEST_IMAGES_DIR/UI_OUTPUT_DIR ke folder sementara.
CACHE_TMP_MIN_AGE = 300.0  # detik; *.tmp lebih muda mungkin milik job berjalan
CACHE_LOG_FILE = PROJECT_ROOT / "logs" / "studio_ui.log"
_CACHE_KINDS = ("thumbs", "uploads", "frames", "temp")


def _iter_cache_targets(now=None):
    """Kandidat cache aman-hapus: [{"kind", "path", "dir"}].

    Cakupan (tidak menyentuh output job, proyek, model, log, pengaturan):
    - thumbs : file di THUMB_DIR (thumbnail WebP hasil generate)
    - uploads: file upload_* di TEST_IMAGES_DIR (upload uji UI)
    - frames : folder *-frames di UI_OUTPUT_DIR (hasil ekstrak frame)
    - temp   : file *.tmp di UI_OUTPUT_DIR yang lebih tua dari CACHE_TMP_MIN_AGE
    """
    now = time.time() if now is None else now
    targets = []
    try:
        if THUMB_DIR.is_dir():
            for p in sorted(THUMB_DIR.iterdir()):
                if p.is_file():
                    targets.append({"kind": "thumbs", "path": p, "dir": False})
    except OSError:
        pass
    try:
        if TEST_IMAGES_DIR.is_dir():
            for p in sorted(TEST_IMAGES_DIR.glob("upload_*")):
                if p.is_file():
                    targets.append({"kind": "uploads", "path": p, "dir": False})
    except OSError:
        pass
    try:
        if UI_OUTPUT_DIR.is_dir():
            for p in sorted(UI_OUTPUT_DIR.iterdir()):
                if p.is_dir() and p.name.endswith("-frames"):
                    targets.append({"kind": "frames", "path": p, "dir": True})
                elif p.is_file() and p.name.endswith(".tmp"):
                    try:
                        if now - p.stat().st_mtime >= CACHE_TMP_MIN_AGE:
                            targets.append({"kind": "temp", "path": p, "dir": False})
                    except OSError:
                        pass
    except OSError:
        pass
    return targets


def _tree_stats(path):
    """(bytes, files, dirs) untuk file/folder cache; error diabaikan."""
    try:
        if path.is_file():
            return path.stat().st_size, 1, 0
    except OSError:
        return 0, 0, 0
    total_bytes = files = dirs = 0
    try:
        for p in path.rglob("*"):
            try:
                if p.is_file():
                    total_bytes += p.stat().st_size
                    files += 1
                elif p.is_dir():
                    dirs += 1
            except OSError:
                pass
    except OSError:
        pass
    return total_bytes, files, dirs


def _cache_info():
    """Ringkasan ukuran cache yang bisa dibersihkan (tanpa menghapus)."""
    totals = {k: {"bytes": 0, "files": 0} for k in _CACHE_KINDS}
    n_files = n_dirs = 0
    for t in _iter_cache_targets():
        b, f, d = _tree_stats(t["path"])
        if t["dir"]:
            d += 1  # folder frame itu sendiri
        totals[t["kind"]]["bytes"] += b
        totals[t["kind"]]["files"] += f
        n_files += f
        n_dirs += d
    return {
        "ok": True,
        "bytes": sum(v["bytes"] for v in totals.values()),
        "files": n_files,
        "dirs": n_dirs,
        "categories": totals,
    }


def _remove_cache_file(path):
    """(bytes, files, errors[]) untuk satu file; file terkunci dilewati."""
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    try:
        path.unlink()
    except FileNotFoundError:
        return 0, 0, []
    except OSError as exc:
        return 0, 0, [f"{type(exc).__name__}: {exc}"]
    return size, 1, []


def _remove_cache_dir(root):
    """(bytes, files, dirs, errors[]) untuk satu folder frame, tahan file terkunci."""
    freed = files = dirs = 0
    errors = []
    try:
        entries = sorted(root.rglob("*"), key=lambda p: len(p.parts), reverse=True)
    except OSError as exc:
        return 0, 0, 0, [f"{type(exc).__name__}: {exc}"]
    for p in entries:
        try:
            if p.is_file() or p.is_symlink():
                size = p.stat().st_size if p.is_file() else 0
                p.unlink()
                freed += size
                files += 1
            elif p.is_dir():
                p.rmdir()
                dirs += 1
        except OSError as exc:
            errors.append(f"{p.name}: {type(exc).__name__}: {exc}")
    try:
        root.rmdir()
        dirs += 1
    except OSError as exc:
        errors.append(f"{root.name}: {type(exc).__name__}: {exc}")
    return freed, files, dirs, errors


def _clear_cache():
    """Hapus cache yang aman dibersihkan; selalu kembalikan ringkasan JSON.

    File yang terkunci/error dilewati dan dicatat di details, tidak melempar."""
    freed_bytes = removed_files = removed_dirs = 0
    by_kind = {k: {"bytes": 0, "files": 0, "dirs": 0} for k in _CACHE_KINDS}
    skipped = []
    for target in _iter_cache_targets():
        kind = target["kind"]
        if target["dir"]:
            b, f, d, errs = _remove_cache_dir(target["path"])
        else:
            b, f, errs = _remove_cache_file(target["path"])
            d = 0
        entry = by_kind[kind]
        entry["bytes"] += b
        entry["files"] += f
        entry["dirs"] += d
        freed_bytes += b
        removed_files += f
        removed_dirs += d
        for err in errs:
            skipped.append(f"{kind}/{target['path'].name}: {err}")
    with _hf_catalog_lock:
        _hf_catalog_cache.clear()
    details = [
        f"{k}: {by_kind[k]['files']} file, {by_kind[k]['dirs']} folder, "
        f"{by_kind[k]['bytes']} byte"
        for k in _CACHE_KINDS
        if by_kind[k]["files"] or by_kind[k]["dirs"] or by_kind[k]["bytes"]
    ]
    details.extend(f"dilewati {s}" for s in skipped[:20])
    try:
        CACHE_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CACHE_LOG_FILE, "a", encoding="utf-8") as fh:
            fh.write(f"{_now_iso()} clearcache: {removed_files} file, "
                     f"{removed_dirs} folder, {freed_bytes} byte, "
                     f"{len(skipped)} dilewati\n")
    except OSError:
        pass
    return {
        "ok": True,
        "freed_bytes": freed_bytes,
        "removed_files": removed_files,
        "removed_dirs": removed_dirs,
        "details": details,
    }


def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_motion_templates():
    """Baca registry template motion dari motion/templates/*/template.json.

    Folder dianggap template bila punya template.json valid + index.html.
    Field Indonesia/Inggris dikembalikan berdua agar UI bisa memilih via tr()."""
    templates = []
    if not MOTION_TEMPLATES_DIR.is_dir():
        return templates
    for d in sorted(MOTION_TEMPLATES_DIR.iterdir(), key=lambda p: p.name):
        if not d.is_dir():
            continue
        tj = d / "template.json"
        if not tj.is_file() or not (d / "index.html").is_file():
            continue
        if not re.match(r"^[a-z0-9][a-z0-9-]{0,40}$", d.name):
            continue
        try:
            raw = json.loads(tj.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(raw, dict):
            continue
        if raw.get("id") and str(raw.get("id")) != d.name:
            continue
        name_id = str(raw.get("name_id") or raw.get("name_en") or d.name)
        name_en = str(raw.get("name_en") or name_id)
        templates.append({
            "id": d.name,
            "name_id": name_id,
            "name_en": name_en,
            "category": str(raw.get("category") or "umum"),
            "desc_id": str(raw.get("desc_id") or raw.get("desc_en") or ""),
            "desc_en": str(raw.get("desc_en") or raw.get("desc_id") or ""),
            "duration": raw.get("duration", 5),
            "width": raw.get("width", 1920),
            "height": raw.get("height", 1080),
            "preview_hint": str(raw.get("preview_hint") or ""),
        })
    return templates


def _motion_slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:48].strip("-")


def _motion_normalize_duration(raw, default):
    """Durasi komposisi (detik): angka 3..300; nilai tak valid -> default template."""
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(val):
        return default
    val = max(MOTION_DURATION_MIN, min(MOTION_DURATION_MAX, val))
    return int(val) if val.is_integer() else round(val, 2)


def _fmt_motion_duration(value):
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    return str(int(f)) if f.is_integer() else ("%g" % f)


def _motion_asset_markup(by_kind, duration_s):
    """Markup materi brand untuk placeholder {{LOGO}}, {{MEDIA}}, {{AUDIO}}."""
    logo_html = ""
    if by_kind.get("logo"):
        src = "assets/" + quote(by_kind["logo"][0], safe="")
        logo_html = f'<img class="asset-logo" src="{html.escape(src, quote=True)}" alt="">'
    media_html = ""
    if by_kind.get("media"):
        f = by_kind["media"][0]
        src = "assets/" + quote(f, safe="")
        if Path(f).suffix.lower() in {".mp4", ".mov", ".webm", ".mkv", ".avi"}:
            media_html = (
                f'<video class="asset-media" src="{html.escape(src, quote=True)}" '
                f'muted playsinline data-start="0" data-duration="{duration_s}" '
                f'data-volume="0" preload="auto"></video>')
        else:
            media_html = (
                f'<img class="asset-media" src="{html.escape(src, quote=True)}" alt="">')
    audio_html = ""
    if by_kind.get("music"):
        f = by_kind["music"][0]
        src = "assets/" + quote(f, safe="")
        audio_html = (
            f'<audio id="bgm" src="{html.escape(src, quote=True)}" '
            f'data-start="0" data-duration="{duration_s}" data-volume="0.8" '
            f'data-fade-in="0.4" data-fade-out="0.6" preload="auto"></audio>')
    return logo_html, media_html, audio_html


def _validate_motion_project(project):
    """Validasi path proyek relatif di dalam PROJECT_ROOT.

    Kembalikan (path_abs, error_code, error_message); code 0 = valid."""
    raw = str(project or "").strip()
    if not raw:
        return None, 400, "Proyek HyperFrames belum dipilih"
    if Path(raw).is_absolute() or re.match(r"^[A-Za-z]:", raw):
        return None, 400, "Path proyek tidak valid"
    root = PROJECT_ROOT.resolve()
    try:
        target = (root / raw).resolve()
    except OSError:
        return None, 400, "Path proyek tidak valid"
    if not target.is_relative_to(root) or target == root:
        return None, 400, "Path proyek tidak valid"
    if not target.is_dir():
        return None, 404, f"Proyek not found: {raw}"
    return target, 0, ""


def _motion_finding_list(raw_findings, area=None):
    out = []
    for f in raw_findings or []:
        if not isinstance(f, dict):
            continue
        item = {
            "severity": str(f.get("severity") or "info"),
            "code": str(f.get("code") or ""),
            "message": str(f.get("message") or ""),
            "selector": str(f.get("selector") or ""),
        }
        if f.get("fixHint"):
            item["fixHint"] = str(f.get("fixHint"))
        if f.get("time") is not None:
            item["time"] = f.get("time")
        if area:
            item["area"] = area
        out.append(item)
    return out


def _motion_preflight(project, mode="lint"):
    """Jalankan `hf lint` atau `hf check` untuk proyek (sinkron, tanpa RM)."""
    if mode == "check":
        cmd = list(HF_CHECK_CMD) + [
            project, "--json", "--no-cache", "--budget", HF_CHECK_BUDGET,
            "--no-browser-gpu", "--no-faces", "--no-craft",
        ]
        timeout = HF_CHECK_TIMEOUT
    else:
        mode = "lint"
        cmd = list(HF_LINT_CMD) + [project, "--json"]
        timeout = HF_LINT_TIMEOUT
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout,
            cwd=str(PROJECT_ROOT), encoding="utf-8", errors="replace",
            creationflags=_NO_WINDOW)
    except subprocess.TimeoutExpired:
        msg = f"Pemeriksaan {mode} timeout (>{timeout} dtk)"
        return {"ok": False, "mode": mode, "error": msg, "toolError": msg,
                "errorCount": 0, "warningCount": 0, "findings": []}
    except Exception as e:
        msg = f"Pemeriksaan {mode} gagal dijalankan: {e}"
        return {"ok": False, "mode": mode, "error": msg, "toolError": msg,
                "errorCount": 0, "warningCount": 0, "findings": []}
    payload = _parse_hf_json(proc.stdout)
    if not isinstance(payload, dict):
        tail = [ln for ln in (proc.stderr or proc.stdout or "").splitlines() if ln.strip()]
        msg = (tail[-1] if tail else f"exit code {proc.returncode}")[:300]
        return {"ok": False, "mode": mode, "error": msg, "toolError": msg,
                "errorCount": 0, "warningCount": 0, "findings": []}
    if mode == "lint":
        findings = _motion_finding_list(payload.get("findings"))
        errors = int(payload.get("errorCount") or 0)
        warnings = int(payload.get("warningCount") or 0)
        infos = int(payload.get("infoCount") or 0)
        return {
            "ok": errors == 0 and payload.get("ok") is not False,
            "mode": "lint",
            "errorCount": errors,
            "warningCount": warnings,
            "infoCount": infos,
            "findings": findings,
        }
    # check: gabungkan temuan dari semua bagian laporan.
    findings = []
    errors = warnings = infos = 0
    sections = {}
    for area in ("lint", "runtime", "layout", "motion", "contrast", "craft", "audio"):
        sec = payload.get(area)
        if not isinstance(sec, dict):
            continue
        e = int(sec.get("errorCount") or 0)
        w = int(sec.get("warningCount") or 0)
        i = int(sec.get("infoCount") or 0)
        errors += e
        warnings += w
        infos += i
        sections[area] = {"ok": sec.get("ok") is not False,
                          "errorCount": e, "warningCount": w, "infoCount": i}
        findings.extend(_motion_finding_list(sec.get("findings"), area=area))
    return {
        "ok": errors == 0 and payload.get("ok") is not False,
        "mode": "check",
        "errorCount": errors,
        "warningCount": warnings,
        "infoCount": infos,
        "findings": findings,
        "sections": sections,
    }


def _parse_hf_json(text):
    """Ambil payload JSON dari stdout hf.cmd.

    Baris pertama stdout adalah hasil hf_path_check.py ({"ok": true, ...}),
    payload catalog menyusul setelahnya; coba buang baris depan satu per satu."""
    lines = (text or "").splitlines()
    for i in range(min(len(lines), 8)):
        chunk = "\n".join(lines[i:]).strip()
        if not chunk:
            continue
        try:
            return json.loads(chunk)
        except (ValueError, TypeError):
            continue
    return None


def _normalize_catalog(payload):
    """Normalisasi dua bentuk envelope `hf.cmd catalog --json`:
    - tanpa query: array item
    - dengan query: objek {query, tier, shown, total, results:[...]}
    Kembalikan None bila bentuk tidak dikenal."""
    tier = None
    if isinstance(payload, list):
        raw_items = payload
        matched = len(raw_items)
        catalog_total = len(raw_items)
    elif isinstance(payload, dict) and isinstance(payload.get("results"), list):
        raw_items = payload["results"]
        matched = payload.get("shown")
        if not isinstance(matched, int):
            matched = len(raw_items)
        catalog_total = payload.get("total")
        if not isinstance(catalog_total, int):
            catalog_total = matched
        if isinstance(payload.get("tier"), str):
            tier = payload["tier"]
    else:
        return None
    items = []
    for it in raw_items:
        if not isinstance(it, dict):
            continue
        name = str(it.get("name") or "").strip()
        if not name:
            continue
        tags = it.get("tags")
        item = {
            "name": name,
            "type": str(it.get("type") or ""),
            "title": str(it.get("title") or name),
            "description": str(it.get("description") or ""),
            "tags": [str(t) for t in tags] if isinstance(tags, list) else [],
        }
        dims = it.get("dimensions")
        if isinstance(dims, dict):
            item["width"] = dims.get("width")
            item["height"] = dims.get("height")
        if it.get("duration") is not None:
            item["duration"] = it.get("duration")
        preview = it.get("preview")
        if isinstance(preview, dict):
            if preview.get("poster"):
                item["poster"] = str(preview["poster"])
            if preview.get("video"):
                item["preview_video"] = str(preview["video"])
        items.append(item)
    return {"items": items, "matched": matched, "catalog_total": catalog_total, "tier": tier}


def _hf_catalog_fetch(q, qtype, tag):
    """Jalankan `hf.cmd catalog` (baca manifest lokal, tanpa jaringan).

    Kembalikan (normalized, None) atau (None, pesan_error)."""
    cmd = list(HF_CATALOG_CMD)
    if q:
        cmd += ["--query", q]
    if qtype in ("block", "component"):
        cmd += ["--type", qtype]
    if tag:
        cmd += ["--tag", tag]
    cmd.append("--json")
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=HF_CATALOG_TIMEOUT,
            cwd=str(PROJECT_ROOT), encoding="utf-8", errors="replace",
            creationflags=_NO_WINDOW)
    except subprocess.TimeoutExpired:
        return None, f"Pencarian katalog timeout (>{HF_CATALOG_TIMEOUT} dtk)"
    except Exception as e:
        return None, f"Pencarian katalog gagal dijalankan: {e}"
    payload = _parse_hf_json(proc.stdout)
    if proc.returncode != 0:
        msg = ""
        if isinstance(payload, dict) and isinstance(payload.get("error"), dict):
            msg = str(payload["error"].get("message") or "")
        if not msg:
            lines = [ln for ln in (proc.stderr or proc.stdout or "").splitlines() if ln.strip()]
            msg = lines[-1] if lines else f"exit code {proc.returncode}"
        return None, msg[:300]
    norm = _normalize_catalog(payload)
    if norm is None:
        return None, "Keluaran hf catalog bukan JSON yang dikenali"
    return norm, None


MODEL_DOWNLOAD_LOG = PROJECT_ROOT / "logs" / "model-downloads.json"


def _model_catalog():
    """Katalog model lokal untuk UI: status terpasang (filesystem) + SHA256
    dari logs/model-downloads.json (dicatat saat download_models.py verifikasi).
    Sumber daftar = dm.MODELS (download_models.py), bukan asumsi."""
    try:
        log_data = json.loads(MODEL_DOWNLOAD_LOG.read_text(encoding="utf-8")) \
            if MODEL_DOWNLOAD_LOG.exists() else {}
        if not isinstance(log_data, dict):
            log_data = {}
    except Exception:
        log_data = {}
    out = []
    for m in getattr(dm, "MODELS", []):
        target = Path(m.get("target", ""))
        rec = log_data.get(m.get("name", ""))
        rec = rec if isinstance(rec, dict) else {}
        files = m.get("files")
        if files:
            installed = all((target / f.get("path", "")).is_file() for f in files)
        else:
            installed = target.is_file()
        out.append({
            "name": m.get("name", ""),
            "kind": m.get("kind", ""),
            "folder": target.parent.name,
            "target": target.name,
            "size_bytes": m.get("size"),
            "installed": installed,
            "sha256": rec.get("sha256", "") or "",
            "verified_at": rec.get("verified_at", "") or "",
        })
    return out


class StudioHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom request handler for Creative Studio UI."""

    def __init__(self, *args, directory=None, **kwargs):
        if directory is None:
            directory = str(UI_DIR)
        super().__init__(*args, directory=directory, **kwargs)

    def end_headers(self):
        # File UI sering berubah; jangan biarkan browser memakai salinan basi.
        buf = getattr(self, "_headers_buffer", None)
        if buf and any(b"text/html" in h for h in buf):
            buf.append(b"Cache-Control: no-store\r\n")
        super().end_headers()

    # ------------------------------------------------------------ routing --

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/test-images":
            self.handle_test_images()
        elif parsed.path == "/api/videos":
            self.handle_videos()
        elif parsed.path == "/api/projects":
            self.handle_projects()
        elif parsed.path == "/api/hf-projects":
            self.handle_hf_projects()
        elif parsed.path == "/api/hf-catalog":
            self.handle_hf_catalog(parsed)
        elif parsed.path == "/api/motion-templates":
            self.handle_motion_templates()
        elif parsed.path == "/api/status":
            self.handle_status()
        elif parsed.path == "/api/logs":
            try:
                lines = CACHE_LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]
            except OSError:
                lines = []
            self.send_json({"lines": lines})
        elif parsed.path == "/api/stats":
            self.handle_stats()
        elif parsed.path == "/api/video-ops":
            self.handle_video_ops()
        elif parsed.path == "/api/cache-info":
            self.handle_cache_info()
        elif parsed.path == "/api/log":
            self.handle_log()
        elif parsed.path == "/api/jobs":
            self.handle_list_jobs()
        elif parsed.path == "/api/benchmarks":
            self.handle_benchmarks()
        elif parsed.path == "/api/models":
            self.handle_models()
        elif parsed.path == "/api/mode":
            self.handle_get_mode()
        elif parsed.path == "/api/approvals":
            self.handle_list_approvals()
        elif parsed.path == "/api/agent/tasks":
            self.handle_agent_task_list(parsed)
        elif parsed.path == "/api/agent/profiles":
            self.handle_agent_profiles()
        elif parsed.path == "/api/agent/approvals":
            self.handle_agent_approvals()
        elif parsed.path.startswith("/api/agent/task/"):
            task_id = parsed.path.split("/")[-1]
            self.handle_agent_task_detail(task_id)
        elif parsed.path == "/api/frames":
            self.handle_frames(parsed)
        elif parsed.path.startswith("/api/job/"):
            self.handle_job_status(parsed.path.split("/")[-1])
        elif parsed.path.startswith("/projects/"):
            self.handle_output_image("/projects/", PROJECTS_DIR)
        elif parsed.path.startswith("/output/"):
            self.handle_output_image("/output/", OUTPUT_DIR)
        elif parsed.path.startswith("/output-root/"):
            self.handle_output_image("/output-root/", PROJECT_ROOT / "output")
        elif parsed.path.startswith("/ui-output/"):
            self.handle_output_image("/ui-output/", UI_OUTPUT_DIR)
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/edit-image":
            self.handle_edit_image()
        elif parsed.path == "/api/generate":
            self.handle_generate()
        elif parsed.path == "/api/image-adjust":
            self.handle_image_adjust()
        elif parsed.path == "/api/video":
            self.handle_video()
        elif parsed.path == "/api/upload-video":
            self.handle_upload_video()
        elif parsed.path == "/api/delete-video-media":
            self.handle_delete_video_media()
        elif parsed.path == "/api/projects":
            self.handle_project_action()
        elif parsed.path == "/api/upload-aux":
            self.handle_upload_aux()
        elif parsed.path == "/api/upload-motion-asset":
            self.handle_upload_motion_asset()
        elif parsed.path == "/api/render":
            self.handle_render()
        elif parsed.path == "/api/motion-scaffold":
            self.handle_motion_scaffold()
        elif parsed.path == "/api/motion-preflight":
            self.handle_motion_preflight()
        elif parsed.path == "/api/motion-draft":
            self.handle_motion_draft()
        elif parsed.path == "/api/system":
            self.handle_system()
        elif parsed.path == "/api/cancel":
            self.handle_cancel()
        elif parsed.path == "/api/delete":
            self.handle_delete()
        elif parsed.path == "/api/orchestrate":
            self.handle_orchestrate()
        elif parsed.path == "/api/approval":
            self.handle_approval()
        elif parsed.path == "/api/agent/tasks":
            self.handle_agent_task_create()
        elif parsed.path.startswith("/api/agent/task/") and parsed.path.endswith("/status"):
            task_id = parsed.path.split("/")[-2]
            self.handle_agent_task_transition(task_id)
        elif parsed.path.startswith("/api/agent/task/") and parsed.path.endswith("/dependencies"):
            task_id = parsed.path.split("/")[-2]
            self.handle_agent_task_dependency(task_id)
        elif parsed.path.startswith("/api/agent/task/") and parsed.path.endswith("/execute-image-adjust"):
            task_id = parsed.path.split("/")[-2]
            self.handle_agent_task_execute(task_id)
        elif parsed.path == "/api/agent/approval":
            self.handle_agent_approval()
        elif parsed.path == "/api/mode":
            self.handle_set_mode()
        else:
            self.send_error(404, "Not Found")

    # ------------------------------------------------------------ helpers --

    def read_params(self):
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length).decode("utf-8") if content_length else ""
        if "application/json" in self.headers.get("Content-Type", ""):
            try:
                data = json.loads(post_data or "{}")
            except json.JSONDecodeError:
                return {}
            return data if isinstance(data, dict) else {}
        return self.parse_form(post_data)

    def parse_form(self, post_data):
        """Parse multipart/form-data or URL-encoded form data into a flat dict."""
        content_type = self.headers.get("Content-Type", "")
        if "multipart/form-data" in content_type:
            boundary = None
            for part in content_type.split(";"):
                part = part.strip()
                if part.startswith("boundary="):
                    boundary = part.split("=", 1)[1].strip('"')
            if boundary:
                params = {}
                for chunk in post_data.split("--" + boundary):
                    chunk = chunk.strip()
                    if not chunk or chunk == "--":
                        continue
                    if "\r\n\r\n" in chunk:
                        headers, body = chunk.split("\r\n\r\n", 1)
                        body = body.rstrip("\r\n--")
                        for line in headers.split("\r\n"):
                            if line.lower().startswith("content-disposition:") and 'name="' in line:
                                name = line.split('name="')[1].split('"')[0]
                                params[name] = body
                                break
                return params
        params = parse_qs(post_data)
        return {k: v[0] for k, v in params.items()}

    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        try:
            self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass  # client went away; not an error worth a traceback

    def log_message(self, format, *args):
        sys.stderr.write(f"[Studio UI pid={os.getpid()}] {args[0]}\n")

    # ------------------------------------------------------- job machinery --

    def create_job(self, job_type, cmd, meta=None, source_temp=None):
        job_id = str(uuid.uuid4())[:8]
        job = {
            "type": job_type,
            "status": "queued",
            "cmd": cmd,
            "meta": meta or {},
            "started_at": time.time(),
            "completed_at": None,
            "result": None,
            "output_path": None,
            "error": None,
        }
        if source_temp is not None:
            job["_source_temp"] = str(source_temp)
        with _jobs_lock:
            jobs[job_id] = job
        threading.Thread(target=self.run_job, args=(job_id, cmd), daemon=True).start()
        save_history()
        return job_id

    def run_job(self, job_id, cmd):
        job = jobs[job_id]
        job["status"] = "running"
        job["started_at"] = time.time()
        meta = job.get("meta") or {}
        img_lock = _image_job_lock if job.get("type") == "image" or meta.get("generation") else None
        if img_lock:
            img_lock.acquire()
        try:
            if job.get("cancelled"):
                job["status"] = "cancelled"
                job["completed_at"] = job.get("completed_at") or time.time()
                return
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, cwd=str(PROJECT_ROOT),
                creationflags=_NO_WINDOW,
            )
            job["proc"] = proc
            try:
                stdout, stderr = proc.communicate(timeout=3600)
            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate()
                job["completed_at"] = time.time()
                job["status"] = "failed"
                job["error"] = "Job timeout (>3600 s)"
                save_history()
                return
            job["completed_at"] = time.time()
            scene_edl_job = (
                job.get("type") == "video"
                and str((job.get("meta") or {}).get("action", "")).startswith("scenes")
            )
            highlight_plan_job = (job.get("meta") or {}).get("op") == "plan_highlights"
            if job.get("cancelled"):
                job["status"] = "cancelled"
            elif proc.returncode == 0 or (scene_edl_job and proc.returncode == 2):
                raw_stdout = stdout or ""
                result_parse_error = ""
                if scene_edl_job or highlight_plan_job:
                    try:
                        scene_result = json.loads(raw_stdout)
                        if not isinstance(scene_result, dict) or not isinstance(scene_result.get("entries"), list):
                            raise ValueError("Format EDL scene tidak valid")
                        job["result"] = scene_result
                    except (json.JSONDecodeError, ValueError) as exc:
                        result_parse_error = f"Hasil EDL scene tidak valid: {exc}"
                        job["result"] = raw_stdout[-8000:]
                else:
                    job["result"] = raw_stdout[-8000:]
                # Resolve output + thumbnail DULU, status "completed" TERAKHIR:
                # poller /api/jobs membaca dict memori secara live, jadi tidak boleh
                # melihat "completed" saat output_path/thumb belum terisi (race).
                ok = not result_parse_error
                if result_parse_error:
                    job["error"] = result_parse_error
                if job["type"] == "image":
                    meta = job.get("meta") or {}
                    if meta.get("generation"):
                        try:
                            report = _parse_generation_report(stdout, meta.get("generation"))
                            generated = Path(report["output"]).resolve()
                            if (generated.suffix.lower() != ".png"
                                    or not generated.is_relative_to(UI_OUTPUT_DIR.resolve())
                                    or not generated.is_file()):
                                raise ValueError("Lokasi hasil generasi tidak valid")
                            job["output_path"] = generated.relative_to(
                                PROJECT_ROOT.resolve()).as_posix()
                            make_thumbnail(generated)
                        except (KeyError, TypeError, ValueError, OSError) as exc:
                            ok = False
                            job["error"] = f"Hasil generasi gambar tidak ditemukan: {exc}"
                    else:
                        # run_workflow prepends its own random tag to the prefix, so
                        # match the job id anywhere in the filename.
                        matches = sorted(OUTPUT_DIR.glob(f"*{job_id}*.png"))
                        if matches:
                            job["output_path"] = str(matches[-1])
                            make_thumbnail(matches[-1])
                if job["type"] == "video":
                    meta = job.get("meta") or {}
                    if meta.get("generation"):
                        try:
                            report = _parse_generation_report(stdout, meta.get("generation"))
                            generated = Path(report["output"]).resolve()
                            if (generated.suffix.lower() != ".webm"
                                    or not generated.is_relative_to(UI_OUTPUT_DIR.resolve())
                                    or not generated.is_file()):
                                raise ValueError("Lokasi hasil generasi tidak valid")
                            meta["out"] = generated.relative_to(PROJECT_ROOT.resolve()).as_posix()
                        except (KeyError, TypeError, ValueError, OSError) as exc:
                            ok = False
                            job["error"] = f"Hasil generasi video tidak ditemukan: {exc}"
                    out_rel = meta.get("out")
                    is_clip = str(meta.get("action", "")).startswith("clip")
                    if ok and out_rel and (is_clip or meta.get("op")):
                        out_p = PROJECT_ROOT / out_rel
                        # Hasil .srt/.wav sah berukuran kecil; threshold
                        # 1 KB hanya untuk mp4.
                        min_bytes = 1024 if out_p.suffix.lower() == ".mp4" else 16
                        if not out_p.is_file() or out_p.stat().st_size < min_bytes:
                            ok = False
                            job["error"] = ("Clip kosong: waktu mulai melebihi durasi video, "
                                            "atau video sumber tidak berisi frame pada rentang tersebut."
                                            if is_clip else
                                            "Output op video kosong atau terlalu kecil.")
                        else:
                            job["output_path"] = out_rel
                if ok:
                    job["status"] = "completed"
                else:
                    job["status"] = "failed"
                    job["error"] = job.get("error") or "Output job tidak valid."
            else:
                job["status"] = "failed"
                job["error"] = ((stderr or "") + (stdout or ""))[-4000:].strip() \
                    or f"Job gagal (kode keluar {proc.returncode}) tanpa pesan."
        except Exception as e:
            job["status"] = "failed"
            job["error"] = str(e).strip() or type(e).__name__
        finally:
            save_history()
            if img_lock:
                img_lock.release()
            source_temp = job.pop("_source_temp", None)
            if source_temp:
                Path(source_temp).unlink(missing_ok=True)
            _prune_outputs()

    def run_adjust_job(self, job_id, src_path, out_path, sliders, geometry=None):
        """Job Pillow ringan di thread ini: tanpa Resource Manager/subprocess."""
        job = jobs[job_id]
        job["status"] = "running"
        job["started_at"] = time.time()
        try:
            info = image_adjust.adjust_image(src_path, out_path, **sliders,
                                             geometry=geometry)
            job["completed_at"] = time.time()
            if job.get("cancelled"):
                job["status"] = "cancelled"
                try:
                    Path(out_path).unlink(missing_ok=True)
                except Exception:
                    pass
            else:
                out_rel = Path(out_path).resolve().relative_to(
                    PROJECT_ROOT.resolve()).as_posix()
                job["output_path"] = out_rel
                job["result"] = json.dumps({
                    "output": out_rel,
                    "width": info["width"],
                    "height": info["height"],
                    "sliders": sliders,
                }, ensure_ascii=False)
                make_thumbnail(out_path)
                # Status TERAKHIR: poller /api/jobs tidak melihat "completed"
                # sebelum output_path + thumbnail terisi (race).
                job["status"] = "completed"
        except Exception as e:
            job["completed_at"] = time.time()
            job["status"] = "failed"
            job["error"] = str(e).strip() or type(e).__name__
        finally:
            save_history()
            _prune_outputs()

    # ------------------------------------------------------------- GET API --

    def handle_test_images(self):
        images = []
        if TEST_IMAGES_DIR.exists():
            for f in sorted(TEST_IMAGES_DIR.iterdir()):
                if f.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]:
                    images.append({"name": f.name, "size": f.stat().st_size})
        self.send_json(images)

    def handle_videos(self):
        """Daftar video dengan kind (project/results) + proyek pemilik."""
        data = _load_projects()
        res_map = {}
        for p in data["projects"]:
            for r in p.get("results", []):
                res_map[str(r).replace("\\", "/")] = p["id"]
        videos = []
        seen = set()

        def add(f, kind, proj):
            rel = f.relative_to(PROJECT_ROOT).as_posix()
            if rel in seen:
                return
            seen.add(rel)
            videos.append({"path": rel, "name": f.name,
                           "size": f.stat().st_size, "kind": kind, "project": proj})

        # Media proyek: bawaan (datar di projects/) + folder tiap proyek non-bawaan.
        for f in sorted(PROJECTS_DIR.glob("*.mp4")):
            add(f, "project", DEFAULT_PROJECT_ID)
        for p in data["projects"]:
            pid = p["id"]
            if pid == DEFAULT_PROJECT_ID:
                continue
            d = PROJECTS_DIR / pid
            if not d.is_dir():
                continue
            for f in sorted(d.glob("*.mp4")):
                add(f, "project", pid)
        # Hasil render: atribusi via res_map (output job), fallback proyek bawaan.
        for d in (UI_OUTPUT_DIR, PROJECT_ROOT / "output"):
            if not d.exists():
                continue
            for f in sorted(d.glob("*.mp4")):
                rel = f.relative_to(PROJECT_ROOT).as_posix()
                add(f, "results", res_map.get(rel, DEFAULT_PROJECT_ID))
        if UI_OUTPUT_DIR.is_dir():
            for f in sorted(UI_OUTPUT_DIR.rglob("*.webm")):
                add(f, "results", DEFAULT_PROJECT_ID)
        self.send_json(videos)

    def handle_delete_video_media(self):
        """Delete one uploaded video listed in the project media library."""
        path = self.read_params().get("path", "")
        parts = path.split("/")
        if (len(parts) not in (2, 3) or parts[0] != "projects"
                or any(part in ("", ".", "..") for part in parts)
                or any(char in path for char in ("\\", ":", "\0"))
                or Path(parts[-1]).suffix.lower() != ".mp4"):
            self.send_json({"error": "Path media proyek tidak valid"}, 400)
            return

        with _PROJECTS_LOCK:
            if len(parts) == 3 and not any(
                p["id"] == parts[1] and p["id"] != DEFAULT_PROJECT_ID
                for p in _load_projects()["projects"]
            ):
                self.send_json({"error": "Proyek media tidak ditemukan"}, 404)
                return
            root = PROJECTS_DIR.resolve()
            target = root.joinpath(*parts[1:])
            try:
                if target.resolve() != target or not target.is_file():
                    self.send_json({"error": "Media proyek tidak ditemukan"}, 404)
                    return
                with _jobs_lock:
                    for job in jobs.values():
                        if job.get("type") != "video" or job.get("status") not in ("queued", "running"):
                            continue
                        meta = job.get("meta") or {}
                        sources = [meta.get("video") or "", *(meta.get("inputs") or [])]
                        if any(os.path.normcase(path) == os.path.normcase(source) for source in sources):
                            self.send_json({"error": "Media sedang dipakai oleh job video"}, 409)
                            return
                    target.unlink()
            except FileNotFoundError:
                self.send_json({"error": "Media proyek tidak ditemukan"}, 404)
                return
            except (OSError, RuntimeError) as exc:
                self.send_json({"error": f"Gagal menghapus media: {exc}"}, 500)
                return
        self.send_json({"ok": True, "deleted": path})

    def handle_projects(self):
        """Daftar proyek video + jumlah media (GET /api/projects)."""
        data = _load_projects()
        out = []
        for p in data["projects"]:
            pid = p["id"]
            if pid == DEFAULT_PROJECT_ID:
                n = sum(1 for f in PROJECTS_DIR.glob("*.mp4"))
            else:
                d = PROJECTS_DIR / pid
                n = sum(1 for f in d.glob("*.mp4")) if d.is_dir() else 0
            out.append({"id": pid, "name": p["name"],
                        "created_at": p["created_at"], "media": n,
                        "preset": p["preset"]})
        self.send_json({"projects": out, "default": DEFAULT_PROJECT_ID})

    def handle_project_action(self):
        """Aksi proyek video (POST /api/projects): action=create|rename|delete."""
        params = self.read_params()
        action = str(params.get("action") or "create").strip().lower()
        if action == "create":
            name = str(params.get("name") or "").strip()[:60]
            if not name:
                self.send_json({"error": "Nama proyek wajib diisi"}, 400)
                return
            with _PROJECTS_LOCK:
                data = _load_projects()
                base = _slugify_project(name)
                ids = {p["id"] for p in data["projects"]}
                pid = base
                n = 2
                while pid in ids:
                    pid = f"{base}-{n}"
                    n += 1
                try:
                    (PROJECTS_DIR / pid).mkdir(parents=True, exist_ok=True)
                except OSError as e:
                    self.send_json({"error": f"Gagal membuat folder proyek: {e}"}, 500)
                    return
                data["projects"].append({"id": pid, "name": name,
                                         "created_at": time.time(), "results": []})
                _save_projects(data)
            self.send_json({"ok": True, "action": "create", "id": pid,
                            "name": name, "media": 0})
        elif action == "rename":
            pid = str(params.get("id") or "").strip()
            name = str(params.get("name") or "").strip()[:60]
            if not pid or not name:
                self.send_json({"error": "id dan nama wajib diisi"}, 400)
                return
            with _PROJECTS_LOCK:
                data = _load_projects()
                target = next((p for p in data["projects"] if p["id"] == pid), None)
                if not target:
                    self.send_json({"error": f"Proyek tidak ditemukan: {pid}"}, 404)
                    return
                target["name"] = name
                _save_projects(data)
            self.send_json({"ok": True, "action": "rename", "id": pid, "name": name})
        elif action == "delete":
            pid = str(params.get("id") or "").strip()
            if not pid:
                self.send_json({"error": "id wajib diisi"}, 400)
                return
            if pid == DEFAULT_PROJECT_ID:
                self.send_json({"error": "Proyek bawaan tidak bisa dihapus"}, 400)
                return
            with _PROJECTS_LOCK:
                data = _load_projects()
                target = next((p for p in data["projects"] if p["id"] == pid), None)
                if not target:
                    self.send_json({"error": f"Proyek tidak ditemukan: {pid}"}, 404)
                    return
                root = PROJECTS_DIR.resolve()
                folder = root / pid
                try:
                    if folder.parent != root or folder == root or folder.resolve() != folder:
                        self.send_json({"error": "Folder proyek tidak valid"}, 400)
                        return
                    if folder.exists():
                        shutil.rmtree(folder)
                except (OSError, RuntimeError) as exc:
                    self.send_json({"error": f"Gagal menghapus folder proyek: {exc}"}, 500)
                    return
                data["projects"] = [p for p in data["projects"] if p["id"] != pid]
                _save_projects(data)
            self.send_json({"ok": True, "action": "delete", "id": pid})
        elif action == "preset":
            pid = str(params.get("id") or "").strip()
            ratio = str(params.get("ratio") or "16:9").strip()
            if ratio not in ("16:9", "9:16", "1:1"):
                ratio = "16:9"
            try:
                target = float(params.get("target", 30) or 30)
            except (TypeError, ValueError):
                target = 30
            if not (target > 0):
                target = 30
            transition = str(params.get("transition") or "fade").strip()
            if transition not in ("fade", "slide", "slideleft", "slideright",
                                  "slideup", "slidedown", "none"):
                transition = "fade"
            with _PROJECTS_LOCK:
                data = _load_projects()
                tp = next((p for p in data["projects"] if p["id"] == pid), None)
                if not tp:
                    self.send_json({"error": f"Proyek tidak ditemukan: {pid}"}, 404)
                    return
                tp["preset"] = {"ratio": ratio, "target": target,
                                "transition": transition}
                _save_projects(data)
            self.send_json({"ok": True, "action": "preset", "id": pid,
                            "preset": {"ratio": ratio, "target": target,
                                       "transition": transition}})
        else:
            self.send_json({"error": f"Aksi proyek tidak dikenal: {action}"}, 400)

    def handle_hf_projects(self):
        projects = []
        for d in [PROJECTS_DIR, PROJECT_ROOT / "output" / "test-video", MOTION_OUT_DIR]:
            if not d.exists():
                continue
            for sub in sorted(d.iterdir()):
                if sub.is_dir() and (sub / "package.json").exists() or (sub / ".hyperframes").exists():
                    rel = sub.relative_to(PROJECT_ROOT).as_posix()
                    if rel not in projects:
                        projects.append(rel)
        self.send_json(projects)

    def handle_hf_catalog(self, parsed):
        """Cari blok/komponen registry HyperFrames lewat scripts\\hf.cmd (tanpa jaringan).

        Respons 200: {"items":[...], "total":N, "catalog_total":N, "limit":N,
        "query":q, "type":..., "tag":..., "tier":..., "source":"local-catalog"|"cache"}.
        Kegagalan CLI -> 502 {"items": [], "total": 0, "error": "..."} (server tetap hidup)."""
        qs = parse_qs(parsed.query)
        q = " ".join(qs.get("q", [""])[0].split())[:120]
        qtype = qs.get("type", ["all"])[0].strip().lower() or "all"
        if qtype not in ("all", "block", "component"):
            self.send_json({"items": [], "error": "Parameter type harus block, component, atau all"}, 400)
            return
        tag = qs.get("tag", [""])[0].strip().lower()
        if tag and not re.match(r"^[a-z0-9][a-z0-9_-]{0,39}$", tag):
            self.send_json({"items": [], "error": "Parameter tag tidak valid"}, 400)
            return
        raw_limit = qs.get("limit", [""])[0].strip()
        try:
            limit = int(raw_limit) if raw_limit else HF_CATALOG_DEFAULT_LIMIT
        except ValueError:
            limit = HF_CATALOG_DEFAULT_LIMIT
        if limit <= 0:
            limit = HF_CATALOG_DEFAULT_LIMIT
        limit = min(limit, HF_CATALOG_MAX_LIMIT)

        key = (q, qtype, tag)
        now = time.time()
        cached = None
        with _hf_catalog_lock:
            entry = _hf_catalog_cache.get(key)
            if entry and now - entry[0] < HF_CATALOG_CACHE_TTL:
                cached = entry[1]
        if cached is not None:
            norm, source = cached, "cache"
        else:
            norm, err = _hf_catalog_fetch(q, qtype, tag)
            if err:
                self.send_json({"items": [], "total": 0, "error": err,
                                "source": "local-catalog"}, 502)
                return
            source = "local-catalog"
            with _hf_catalog_lock:
                _hf_catalog_cache[key] = (now, norm)
                if len(_hf_catalog_cache) > 64:
                    oldest = sorted(_hf_catalog_cache.items(), key=lambda kv: kv[1][0])
                    for k, _ in oldest[:len(_hf_catalog_cache) - 64]:
                        _hf_catalog_cache.pop(k, None)
        self.send_json({
            "items": norm["items"][:limit],
            "total": norm["matched"],
            "catalog_total": norm["catalog_total"],
            "limit": limit,
            "query": q,
            "type": qtype,
            "tag": tag,
            "tier": norm.get("tier"),
            "source": source,
        })

    def handle_motion_templates(self):
        self.send_json({"templates": load_motion_templates()})

    def handle_status(self):
        now = time.time()
        if _status_cache["data"] and now - _status_cache["at"] < _STATUS_TTL:
            self.send_json(_status_cache["data"])
            return
        try:
            result = subprocess.run(
                [PY, str(CORE / "resource_manager.py"), "status"],
                capture_output=True, text=True, timeout=90, cwd=str(PROJECT_ROOT),
                creationflags=_NO_WINDOW,
            )
            text = ((result.stdout or "") + (result.stderr or "")).strip()
            m = re.search(r"proxy=(\S+)\s+engine=(\S+)\s+runtime=(\S+)\s+vram=(\S+)", text)
            status = {
                "proxy": m.group(1) if m else "?",
                "engine": m.group(2) if m else "?",
                "runtime": m.group(3) if m else "?",
                "vram": m.group(4) if m else "?",
                "exit": result.returncode,
            }
        except Exception as e:
            status = {"proxy": "?", "engine": "?", "runtime": "?", "vram": "?", "exit": 1, "error": str(e)}
        _status_cache["data"] = status
        _status_cache["at"] = now
        self.send_json(status)

    def handle_stats(self):
        now = time.time()
        if _stats_cache["data"] and now - _stats_cache["at"] < _STATUS_TTL:
            self.send_json(_stats_cache["data"])
            return
        data = _collect_stats()
        _stats_cache["data"] = data
        _stats_cache["at"] = now
        self.send_json(data)

    def handle_cache_info(self):
        """GET /api/cache-info: ukuran cache yang bisa dibersihkan."""
        self.send_json(_cache_info())

    def handle_log(self):
        """GET /api/log: cuplikan terbaru log server (tail per file, teknis)."""
        def tail(path, limit=120):
            try:
                if not path.is_file():
                    return None
                with open(path, encoding="utf-8", errors="replace") as fh:
                    lines = fh.readlines()[-limit:]
                return "".join(lines).strip()
            except OSError:
                return None

        parts = []
        for name, path in (
            ("studio_ui", CACHE_LOG_FILE),
            ("resource_manager", PROJECT_ROOT / "logs" / "resource_manager.log"),
            ("video_tools", PROJECT_ROOT / "logs" / "video_tools.log"),
        ):
            text = tail(path)
            if text:
                parts.append(f"===== {name} =====\n{text}")
        self.send_json({"ok": True, "text": "\n\n".join(parts)})

    def handle_video_ops(self):
        """Dump registry op video: bentuk murni JSON untuk consumed UI."""
        ops = []
        for name, op in vt_ops.VIDEO_OPS.items():
            ops.append({
                "action": name,
                "label": op["label"],
                "summary": op["summary"],
                "min_inputs": op["min_inputs"],
                "max_inputs": op["max_inputs"],
                "suffix": op.get("suffix", ".mp4"),
                "params": op["params"],
            })
        self.send_json(ops)

    def handle_delete(self):
        """Hapus file/direktori output + tandai job 'deleted' di history."""
        params = self.read_params()
        job_id = params.get("job_id", "").strip()
        path_rel = params.get("path", "").strip()
        if not path_rel:
            self.send_json({"error": "Path wajib diisi"}, 400)
            return
        target = PROJECT_ROOT / path_rel
        rp = target.resolve()
        root_out = (PROJECT_ROOT / "output").resolve()
        root_projects = PROJECTS_DIR.resolve()
        if not (rp.is_relative_to(root_out) or rp.is_relative_to(root_projects)):
            self.send_json({"error": f"Path di luar output/ atau projects/: {path_rel}"}, 400)
            return
        if not target.exists():
            # File sudah hilang (mis. ter-prune): tetap boleh tandai job terhapus
            # bila job_id diberikan; tanpa job_id baru dianggap tidak ditemukan.
            if not job_id:
                self.send_json({"error": f"Tidak ditemukan: {path_rel}"}, 404)
                return
        else:
            try:
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            except Exception as e:
                self.send_json({"error": f"Gagal menghapus {path_rel}: {e}"}, 500)
                return

        job_marked = False
        if job_id:
            with _jobs_lock:
                job = jobs.get(job_id)
                if job is not None:
                    job["status"] = "deleted"
                    job["completed_at"] = job.get("completed_at") or time.time()
                    job_marked = True
            if job_marked:
                save_history()
            else:
                # Job tidak ada di memori: patch history.json langsung (atomik).
                try:
                    with _history_lock:
                        items = []
                        if HISTORY_FILE.exists():
                            loaded = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
                            if isinstance(loaded, list):
                                items = loaded
                        for it in items:
                            if it.get("job_id") == job_id:
                                it["status"] = "deleted"
                                it["completed_at"] = it.get("completed_at") or time.time()
                        _atomic_write_json(HISTORY_FILE, items)
                    job_marked = True
                except Exception:
                    pass
        self.send_json({"ok": True, "deleted": path_rel, "job_deleted": job_marked})

    def handle_list_jobs(self):
        with _jobs_lock:
            snapshot = list(jobs.items())
        job_list = [
            {
                "job_id": job_id,
                "type": job["type"],
                "status": job["status"],
                "meta": job["meta"],
                "output_path": job["output_path"],
                "thumb_url": _thumb_url(job),
                "error": job["error"],
                "started_at": job.get("started_at"),
                "completed_at": job.get("completed_at"),
            }
            for job_id, job in snapshot
        ]
        job_list.sort(key=lambda j: j.get("started_at") or 0, reverse=True)
        self.send_json(job_list)

    def handle_job_status(self, job_id):
        if job_id not in jobs:
            self.send_json({"error": "Job not found"}, 404)
            return
        job = jobs[job_id]
        self.send_json({
            "job_id": job_id,
            "type": job["type"],
            "status": job["status"],
            "meta": job["meta"],
            "started_at": job["started_at"],
            "completed_at": job["completed_at"],
            "result": job["result"],
            "output_path": job["output_path"],
            "thumb_url": _thumb_url(job),
            "error": job["error"],
            "recovery": job.get("recovery"),
        })

    def handle_benchmarks(self):
        bench_dir = PROJECT_ROOT / "image" / "bench-results"
        results = []
        if bench_dir.exists():
            for f in sorted(bench_dir.glob("*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                    cfg = d.get("config", {})
                    results.append({
                        "tag": d.get("tag", f.stem),
                        "width": cfg.get("width"),
                        "height": cfg.get("height"),
                        "steps": cfg.get("steps"),
                        "lora": bool(cfg.get("lora")),
                        "cfg": cfg.get("cfg"),
                        "wall_seconds": d.get("wall_seconds"),
                        "status": d.get("status"),
                    })
                except Exception:
                    results.append({"tag": f.stem, "status": "invalid JSON",
                                    "width": None, "height": None, "steps": None,
                                    "wall_seconds": None})
        self.send_json(results)

    def handle_models(self):
        models = PROJECT_ROOT / "models"
        loras = sorted(f.name for f in (models / "loras").glob("*.safetensors")) \
            if (models / "loras").exists() else []
        diffusion = sorted(f.name for f in (models / "diffusion_models").glob("*.gguf")) \
            if (models / "diffusion_models").exists() else []
        # catalog: tambah kunci baru (kompatibel balik); konsumen lama hanya baca loras/diffusion
        self.send_json({"loras": loras, "diffusion": diffusion, "catalog": _model_catalog()})

    def handle_frames(self, parsed):
        name = parse_qs(parsed.query).get("dir", [""])[0]
        # sanitize: no path traversal
        name = Path(name).name
        d = UI_OUTPUT_DIR / name
        frames = []
        if d.is_dir():
            for f in sorted(d.glob("*.png")) + sorted(d.glob("*.jpg")):
                frames.append(f"/ui-output/{name}/{f.name}")
        self.send_json(frames)

    def handle_cancel(self):
        params = self.read_params()
        job_id = params.get("job_id", "")
        job = jobs.get(job_id)
        if not job:
            self.send_json({"error": "Job not found"}, 404)
            return
        if job["status"] in ("completed", "failed", "cancelled"):
            self.send_json({"job_id": job_id, "status": job["status"]})
            return
        with _jobs_lock:
            job["cancelled"] = True
        proc = job.get("proc")
        if proc is None:
            # No live process (e.g. restored after a restart): settle now.
            with _jobs_lock:
                job["status"] = "cancelled"
                job["completed_at"] = job.get("completed_at") or time.time()
            save_history()
            self.send_json({"job_id": job_id, "status": "cancelled"})
            return
        if proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
            # Kill the whole tree so ComfyUI/HyperFrames grandchildren are released.
            _kill_tree(proc.pid)
            # Wait for the main process to actually exit before recovery.
            try:
                proc.wait(timeout=30)
            except Exception:
                pass
        # Recovery only for heavy (RM-profile) jobs, and only if no other
        # heavy job is still active; light jobs never trigger recovery.
        if _is_heavy_job(job) and not _other_heavy_active(job_id):
            _spawn_recovery(job_id)
        self.send_json({"job_id": job_id, "status": "cancelling"})

    def handle_output_image(self, path_prefix, base_dir):
        # Join the remaining URL segments, sanitizing each to block traversal.
        rel = urlparse(self.path).path.split(path_prefix, 1)[-1]
        parts = [p for p in rel.split("/") if p not in ("", ".", "..")]
        image_path = base_dir.joinpath(*parts) if parts else base_dir
        if not image_path.is_file():
            self.send_error(404, "Image not found")
            return
        size = image_path.stat().st_size
        ctype = mimetypes.guess_type(image_path.name)[0] or f"image/{image_path.suffix.lstrip('.')}"
        # Range support (206) + streaming chunks: video preview can seek without
        # loading a whole multi-GB file into memory.
        start, end, status = 0, max(0, size - 1), 200
        rng = self.headers.get("Range")
        if rng and size > 0:
            m = re.match(r"bytes=(\d*)-(\d*)", rng.strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    n = int(m.group(2))
                    start = max(0, size - n)
                    end = size - 1
                if start >= size or end < start:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                end = min(end, size - 1)
                status = 206
        length = (end - start + 1) if size > 0 else 0
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(image_path, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    # ------------------------------------------------------------ POST API --

    def handle_image_adjust(self, params=None):
        """Penyesuaian gambar nyata (Pillow): job ringan, tanpa RM/heavy.

        Sumber: path relatif (source) atau upload base64 (image_data),
        sama seperti handle_edit_image."""
        params = params if params is not None else self.read_params()
        source = str(params.get("source", "") or "").strip()
        image_data = str(params.get("image_data", "") or "")
        job_id = str(uuid.uuid4())[:8]
        root = PROJECT_ROOT.resolve()
        if source:
            src = (PROJECT_ROOT / source).resolve()
            allowed = ((root / "output").resolve(), PROJECTS_DIR.resolve(),
                       TEST_IMAGES_DIR.resolve())
            if not any(src.is_relative_to(d) for d in allowed):
                self.send_json({"error": f"Path di luar folder yang diizinkan: {source}"}, 400)
                return
            if not src.is_file():
                self.send_json({"error": f"Gambar tidak ditemukan: {source}"}, 404)
                return
        elif image_data:
            if not image_data.startswith("data:image/"):
                self.send_json({"error": "Invalid image type (expected data:image/...)"}, 400)
                return
            if len(image_data) > _MAX_UPLOAD_B64:
                self.send_json({"error": "Image too large (max ~15 MB)"}, 400)
                return
            b64 = image_data.split(",", 1)[1] if "," in image_data else image_data
            name = str(params.get("image_name", "upload.png") or "upload.png")
            ext = Path(name).suffix.lower() or ".png"
            src = TEST_IMAGES_DIR / f"upload_adj_{job_id}{ext}"
            src.write_bytes(base64.b64decode(b64))
        else:
            self.send_json({"error": "Gambar sumber belum dipilih"}, 400)
            return

        fmt = str(params.get("format", "png") or "png").strip().lower()
        if fmt == "jpeg":
            fmt = "jpg"
        if fmt not in ("png", "jpg"):
            self.send_json({"error": "Format harus png atau jpg"}, 400)
            return
        try:
            sliders, geom = image_adjust.parse_adjust(params)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, 400)
            return

        out_rel = f"output/ui/adjust-{job_id}.{fmt}"
        out_path = PROJECT_ROOT / out_rel
        meta = {
            "description": f"Sempurnakan gambar: {image_adjust.describe(sliders, geom)}",
            "source": src.relative_to(root).as_posix(),
            "output": out_rel,
            "format": fmt,
            "rotate": geom["rotate"],
            "flip_h": geom["flip_h"],
            "flip_v": geom["flip_v"],
            "crop": geom["crop"],
            **sliders,
        }
        with _jobs_lock:
            jobs[job_id] = {
                "type": "adjust",
                "status": "queued",
                "cmd": None,
                "meta": meta,
                "started_at": time.time(),
                "completed_at": None,
                "result": None,
                "output_path": None,
                "error": None,
            }
        threading.Thread(target=self.run_adjust_job,
                         args=(job_id, src, out_path, sliders, geom), daemon=True).start()
        save_history()
        self.send_json({"job_id": job_id, "status": "queued"})

    def handle_edit_image(self, params=None):
        params = params if params is not None else self.read_params()
        prompt = params.get("prompt", "").strip()
        if not prompt:
            self.send_json({"error": "Prompt wajib diisi"}, 400)
            return

        job_id = str(uuid.uuid4())[:8]
        width = int(params.get("width", "1024"))
        height = int(params.get("height", "1024"))
        fast_mode = params.get("fast_mode", "true").lower() == "true"

        # Resolve input image: upload (base64) or test image
        image_data = params.get("image_data", "")
        test_image_name = params.get("test_image_name", "")
        if image_data:
            if not image_data.startswith("data:image/"):
                self.send_json({"error": "Invalid image type (expected data:image/...)"}, 400)
                return
            if len(image_data) > _MAX_UPLOAD_B64:
                self.send_json({"error": "Image too large (max ~15 MB)"}, 400)
                return
            b64 = image_data.split(",", 1)[1] if "," in image_data else image_data
            name = params.get("image_name", "upload.png")
            ext = Path(name).suffix.lower() or ".png"
            image_path = TEST_IMAGES_DIR / f"upload_{job_id}{ext}"
            image_path.write_bytes(base64.b64decode(b64))
        elif test_image_name:
            image_path = TEST_IMAGES_DIR / test_image_name
            if not image_path.exists():
                self.send_json({"error": f"Image not found: {test_image_name}"}, 404)
                return
        else:
            self.send_json({"error": "No image provided"}, 400)
            return

        cmd = [
            PY, str(CORE / "resource_manager.py"), "run", "--profile", "heavy", "--",
            PY, str(PROJECT_ROOT / "image" / "run_workflow.py"),
            "--image", str(image_path),
            "--prompt", prompt,
            "--width", str(width),
            "--height", str(height),
            "--prefix", f"ui-{job_id}",
        ]
        if fast_mode:
            cmd.append("--fast")
        lora = params.get("lora", "").strip()
        if lora:
            cmd += ["--lora", lora]
        negative = str(params.get("negative", "") or "").strip()
        if negative:
            cmd += ["--negative", negative[:2000]]
        seed_raw = str(params.get("seed", "") or "").strip()
        seed = None
        if re.fullmatch(r"-?\d{1,10}", seed_raw):
            seed = int(seed_raw)
            cmd += ["--seed", str(seed)]

        with _jobs_lock:
            jobs[job_id] = {
                "type": "image",
                "status": "queued",
                "cmd": cmd,
                "meta": {"prompt": prompt, "width": width, "height": height,
                         "fast_mode": fast_mode, "image": image_path.name,
                         "negative": negative, "seed": seed},
                "started_at": time.time(),
                "completed_at": None,
                "result": None,
                "output_path": None,
                "error": None,
            }
        threading.Thread(target=self.run_job, args=(job_id, cmd), daemon=True).start()
        save_history()
        self.send_json({"job_id": job_id, "status": "queued"})

    def handle_generate(self, params=None):
        params = params if params is not None else self.read_params()
        model = str(params.get("model", "")).strip()
        prompt = str(params.get("prompt", "")).strip()
        if model not in ("z-image", "wan"):
            self.send_json({"error": "Model generasi tidak dikenal"}, 400)
            return
        if not prompt or len(prompt) > 4000:
            self.send_json({"error": "Prompt wajib diisi (maksimal 4.000 karakter)"}, 400)
            return

        try:
            width, height = int(params.get("width", 768)), int(params.get("height", 768))
            frames, steps = int(params.get("frames", 41)), int(params.get("steps", 30))
        except (TypeError, ValueError):
            self.send_json({"error": "Resolusi, frame, dan langkah harus berupa bilangan bulat"}, 400)
            return

        image_data = str(params.get("image_data", "") or "")
        source_temp = None
        if model == "z-image":
            if width != height or width not in (512, 768, 1024):
                self.send_json({"error": "Resolusi Z-Image yang didukung: 512, 768, atau 1024 persegi"}, 400)
                return
            if image_data:
                self.send_json({"error": "Z-Image tidak menerima gambar sumber"}, 400)
                return
            job_type = "image"
            action = "Z-Image-Turbo text-to-image"
            cmd = [
                PY, str(CORE / "resource_manager.py"), "run", "--profile", "heavy", "--",
                PY, str(PROJECT_ROOT / "image" / "generate.py"), "z-image",
                "--prompt", prompt, "--width", str(width), "--height", str(height),
                "--output-scope", "ui",
            ]
            negative = str(params.get("negative", "") or "").strip()
            if negative:
                cmd += ["--negative", negative[:2000]]
            seed_raw = str(params.get("seed", "") or "").strip()
            seed = None
            if re.fullmatch(r"-?\d{1,10}", seed_raw):
                seed = int(seed_raw)
                cmd += ["--seed", str(seed)]
            meta = {"generation": model, "prompt": prompt, "width": width,
                    "height": height, "action": action,
                    "negative": negative, "seed": seed}
        else:
            ratio = str(params.get("ratio") or "").strip()
            resolution = str(params.get("resolution") or "").strip()
            preset = str(params.get("preset") or "").strip()
            settings = (width, height, frames, steps)
            preset = _wan_preset_name(settings, ratio, resolution, preset)
            if not preset:
                self.send_json({"error": "Preset Wan tidak cocok dengan rasio yang dipilih"}, 400)
                return
            image_mode = bool(image_data)
            if not image_mode and preset != "standard":
                self.send_json({"error": "Mode teks ke video memakai preset Standar"}, 400)
                return
            if image_mode and len(image_data) > _MAX_UPLOAD_B64 + 128:
                self.send_json({"error": "Gambar terlalu besar (maksimal sekitar 15 MB)"}, 400)
                return
            job_type = "video"
            action = "Wan 2.2 image-to-video" if image_mode else "Wan 2.2 text-to-video"
            cmd = [
                PY, str(CORE / "resource_manager.py"), "run", "--profile", "heavy", "--",
                PY, str(PROJECT_ROOT / "image" / "generate.py"), "wan",
                "--prompt", prompt, "--width", str(width), "--height", str(height),
                "--frames", str(frames), "--steps", str(steps), "--cfg", "5",
                "--output-scope", "ui",
            ]
            if image_mode:
                match = re.fullmatch(
                    r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/]*={0,2})",
                    image_data,
                )
                if not match:
                    self.send_json({"error": "Gambar harus PNG, JPEG, atau WebP yang valid"}, 400)
                    return
                try:
                    image_bytes = base64.b64decode(match.group(2), validate=True)
                    from PIL import Image
                    with Image.open(io.BytesIO(image_bytes)) as source:
                        source.verify()
                except (ValueError, OSError) as exc:
                    self.send_json({"error": f"Gambar sumber tidak valid: {exc}"}, 400)
                    return
                if not image_bytes or len(image_bytes) > 15 * 1024 * 1024:
                    self.send_json({"error": "Gambar terlalu besar (maksimal sekitar 15 MB)"}, 400)
                    return
                ext = {"png": ".png", "jpeg": ".jpg", "webp": ".webp"}[match.group(1)]
                input_dir = PROJECT_ROOT / "output" / ".work" / "generation-inputs"
                input_dir.mkdir(parents=True, exist_ok=True)
                source_temp = input_dir / f"{uuid.uuid4().hex}{ext}"
                source_temp.write_bytes(image_bytes)
                cmd += ["--image", str(source_temp)]
            meta = {
                "generation": model, "op": "generate", "action": action,
                "prompt": prompt, "width": width, "height": height,
                "frames": frames, "steps": steps,
                "ratio": ratio or None, "resolution": resolution or None,
                "preset": preset,
                "source_image_name": str(params.get("image_name", ""))[:120] if image_mode else "",
            }

        job_id = self.create_job(job_type, cmd, meta, source_temp=source_temp)
        self.send_json({"job_id": job_id, "status": "queued"})

    @staticmethod
    def _describe_op(action, cleaned):
        """Teks meta yang manusiawi untuk job registry op."""
        if action == "speed":
            if cleaned.get("ramp"):
                return (f"speed ramp {cleaned.get('factor', 1)}x"
                        f"->{cleaned.get('factor_end')}x")
            return f"speed {cleaned.get('factor', 1)}x"
        if action == "transition":
            return (f"transition {cleaned.get('type', 'fade')} "
                    f"{cleaned.get('duration', 0.5)}s")
        if action == "color":
            text = (f"color b={cleaned.get('brightness', 0)} "
                    f"c={cleaned.get('contrast', 0)} s={cleaned.get('saturation', 0)}")
            if cleaned.get("warmth"):
                text += f" warmth={cleaned['warmth']}"
            return text
        if action == "volume":
            return f"volume {cleaned.get('level', 100):g}%"
        if action == "ratio":
            return f"ratio {cleaned.get('ratio')}"
        if action == "subtitle":
            return f"subtitle {cleaned.get('srt') or 'teks overlay'}"
        if action == "audio":
            mode = "mix" if cleaned.get("mix") else "replace"
            return f"audio {mode} {cleaned.get('audio')}"
        if action == "transcribe":
            return f"transcribe {cleaned.get('language', 'auto')}"
        if action == "narrate":
            return (f"narrate {cleaned.get('voice', 'M1')} "
                    f"{cleaned.get('lang', 'id')}")
        if action == "concat":
            return "concat"
        return action

    def handle_video(self, params=None):
        params = params if params is not None else self.read_params()
        action = params.get("action", "analyze")
        video = params.get("video", "")
        is_op = action in vt_ops.VIDEO_OPS
        is_highlight_plan = action == "plan_highlights"
        is_compile = action == "compile" or is_highlight_plan
        is_edl = action == "render_edl"
        sources = None
        if (is_compile or is_op) and "sources" in params:
            try:
                sources = json.loads(params["sources"])
                if not isinstance(sources, list) or not all(isinstance(v, str) and v.strip() for v in sources):
                    raise ValueError("Daftar sumber tidak valid")
            except (TypeError, ValueError):
                self.send_json({"error": "Daftar sumber tidak valid"}, 400)
                return
        if not is_op and not is_compile and not is_edl and not video:
            self.send_json({"error": "Video belum dipilih"}, 400)
            return
        video_path = (PROJECT_ROOT / video) if video else None
        if video and not video_path.exists():
            self.send_json({"error": f"Video not found: {video}"}, 404)
            return

        UI_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        stem = video_path.stem if video_path else "video"
        vt = str(CORE / "video_tools.py")
        meta_out = ""
        meta_op = None
        meta_inputs = []
        meta_params = {}
        source_temp = None

        if is_edl:
            raw_edl = params.get("edl")
            try:
                edl = json.loads(raw_edl) if isinstance(raw_edl, str) else raw_edl
                normalized = vt_ops.validate_manual_edl(edl, PROJECT_ROOT)
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                self.send_json({"error": f"EDL tidak valid: {exc}"}, 400)
                return
            meta_inputs = normalized["sources"]
            video = meta_inputs[0]
            stem = Path(video).stem or "timeline"
            out = f"output/ui/{stem}-timeline-{uuid.uuid4().hex[:6]}.mp4"
            manifest_dir = PROJECT_ROOT / "output" / ".work"
            manifest_dir.mkdir(parents=True, exist_ok=True)
            source_temp = manifest_dir / f"manual-edl-{uuid.uuid4().hex}.json"
            source_temp.write_text(json.dumps(normalized, ensure_ascii=False), encoding="utf-8")
            cmd = [PY, vt, "render-edl", str(source_temp), "--output", out]
            meta_action = f"render timeline ({len(normalized['entries'])} cuts)"
            meta_out = out
            meta_op = "render_edl"
            meta_params = {"entries": len(normalized["entries"]),
                           "duration": normalized["total_duration"]}
        elif is_compile:
            vids_raw = params.get("videos", "").strip() or video
            vids = sources if sources is not None else [v.strip() for v in vids_raw.split(",") if v.strip()]
            if not vids:
                self.send_json({"error": "Pilih minimal satu video"}, 400)
                return
            if len(vids) > 20:
                self.send_json({"error": "Maksimal 20 video"}, 400)
                return
            root = PROJECT_ROOT.resolve()
            inputs_rel = []
            for v in vids:
                vp = (PROJECT_ROOT / v).resolve()
                if not vp.is_relative_to(root):
                    self.send_json({"error": f"Path di luar proyek: {v}"}, 400)
                    return
                if not vp.is_file():
                    self.send_json({"error": f"Video not found: {v}"}, 404)
                    return
                inputs_rel.append(vp.relative_to(root).as_posix())
            try:
                target = float(params.get("target", 30) or 30)
                threshold = float(params.get("threshold", 0.3) or 0.3)
                tdur = float(params.get("transition_duration", 0.4) or 0.4)
                segment = float(params.get("segment", 10) or 10)
                max_share = float(params.get("max_share", 0.6) or 0.6)
            except (TypeError, ValueError):
                self.send_json({"error": "Durasi target, ambang, durasi transisi, ukuran segmen, dan porsi harus berupa angka"}, 400)
                return
            if not all(math.isfinite(x) for x in (target, threshold, tdur, segment, max_share)):
                self.send_json({"error": "Durasi target, ambang, durasi transisi, ukuran segmen, dan porsi harus berupa angka"}, 400)
                return
            if target <= 0 or target > 7200:
                self.send_json({"error": "Durasi target harus lebih dari 0 dan maksimal 7200 detik"}, 400)
                return
            if not (0 <= threshold <= 1):
                self.send_json({"error": "Ambang harus di antara 0 dan 1"}, 400)
                return
            if not (0.5 <= segment <= 300):
                self.send_json({"error": "Ukuran segmen harus di antara 0.5 dan 300 detik"}, 400)
                return
            if not (0.05 <= max_share <= 1):
                self.send_json({"error": "Porsi per video harus di antara 0.05 dan 1"}, 400)
                return
            transition = params.get("transition", "fade") or "fade"
            if transition not in ("fade", "slide", "slideleft", "slideright",
                                  "slideup", "slidedown", "none"):
                self.send_json({"error": f"Transisi tidak dikenal: {transition}"}, 400)
                return
            order = str(params.get("order", "score") or "score").strip()
            if order not in ("score", "source"):
                self.send_json({"error": f"Urutan compile tidak dikenal: {order}"}, 400)
                return
            if not (0.05 <= tdur <= 2):
                self.send_json({"error": "Durasi transisi harus di antara 0.05 dan 2 detik"}, 400)
                return
            cmd = [PY, str(CORE / "auto_compile.py")] + inputs_rel + [
                "--target", f"{target:g}", "--threshold", f"{threshold:g}",
                "--segment", f"{segment:g}", "--max-share", f"{max_share:g}",
            ]
            if is_highlight_plan:
                cmd += ["--plan-only"]
            else:
                meta_out = f"output/ui/compile-{uuid.uuid4().hex[:6]}.mp4"
                cmd += ["--transition", transition, "--transition-duration", f"{tdur:g}",
                        "--output", meta_out]
            if order != "score":
                cmd += ["--order", order]
            trans_raw = str(params.get("transitions", "") or "").strip()
            if trans_raw and not is_highlight_plan:
                cmd += ["--transitions", trans_raw]
            meta_op = action
            meta_action = f"{action} {target:g}s"
            meta_inputs = inputs_rel
            meta_params = {"target": target, "threshold": threshold,
                           "segment": segment, "max_share": max_share,
                           "transition": transition,
                           "transition_duration": tdur, "order": order}
            if trans_raw:
                meta_params["transitions"] = trans_raw
            if not video:
                video = inputs_rel[0]
        elif action == "analyze":
            cmd = [PY, vt, "analyze", video]
            meta_action = "analyze"
        elif action == "clip":
            start = params.get("start", "0")
            duration = params.get("duration", "5")
            try:
                start_f = float(start); duration_f = float(duration)
            except (TypeError, ValueError):
                self.send_json({"error": "Waktu mulai dan durasi harus berupa angka"}, 400)
                return
            if not (math.isfinite(start_f) and math.isfinite(duration_f)):
                self.send_json({"error": "Waktu mulai dan durasi harus berupa angka"}, 400)
                return
            if start_f < 0 or duration_f <= 0:
                self.send_json({"error": "Waktu mulai minimal 0 dan durasi harus lebih dari 0"}, 400)
                return
            # Unique per job so consecutive clips never overwrite each other.
            out = f"output/ui/{stem}-clip-{uuid.uuid4().hex[:6]}.mp4"
            cmd = [PY, vt, "clip", video, out, "--start", start, "--duration", duration]
            def _fmt(x):
                if x == int(x):
                    return str(int(x))
                return f"{x:.6f}".rstrip("0").rstrip(".") or "0"
            meta_action = f"clip {_fmt(start_f)}s +{_fmt(duration_f)}s"
            meta_out = out
        elif action == "extract":
            fps = params.get("fps", "1")
            outdir = f"output/ui/{stem}-frames"
            cmd = [PY, vt, "extract", video, outdir, "--fps", fps]
            meta_action = f"extract {fps} fps"
        elif action == "scenes":
            target = params.get("target", "10")
            threshold = params.get("threshold", "0.3")
            cmd = [PY, str(CORE / "select_highlights.py"), video,
                   "--target", target, "--threshold", threshold]
            meta_action = f"scenes target={target} thr={threshold}"
        elif is_op:
            # Registry op: validasi input + parameter di boundary ini (400
            # untuk input buruk); subprocess memvalidasi ulang.
            spec = vt_ops.VIDEO_OPS[action]
            vids_raw = params.get("videos", "").strip() or video
            vids = sources if sources is not None else [v.strip() for v in vids_raw.split(",") if v.strip()]
            if not vids and spec["min_inputs"] > 0:
                self.send_json({"error": "Input video belum dipilih"}, 400)
                return
            root = PROJECT_ROOT.resolve()
            inputs_rel = []
            for v in vids:
                vp = (PROJECT_ROOT / v).resolve()
                if not vp.is_relative_to(root):
                    self.send_json({"error": f"Path di luar proyek: {v}"}, 400)
                    return
                if not vp.is_file():
                    self.send_json({"error": f"Video not found: {v}"}, 404)
                    return
                inputs_rel.append(vp.relative_to(root).as_posix())
            if not (spec["min_inputs"] <= len(inputs_rel) <= spec["max_inputs"]):
                self.send_json({"error": (f"{action}: butuh {spec['min_inputs']}"
                                          f"-{spec['max_inputs']} input, "
                                          f"dapat {len(inputs_rel)}")}, 400)
                return
            op_params = {}
            for sp in spec["params"]:
                raw = params.get(sp["name"], "")
                if raw == "":
                    continue
                if sp["type"] == "path":
                    ap = (PROJECT_ROOT / raw).resolve()
                    if not ap.is_relative_to(root):
                        self.send_json({"error": f"Path di luar proyek: {raw}"}, 400)
                        return
                    if not ap.is_file():
                        self.send_json({"error": f"File tidak ditemukan: {raw}"}, 404)
                        return
                    raw = ap.relative_to(root).as_posix()
                op_params[sp["name"]] = raw
            try:
                cleaned = vt_ops.validate_op_params(action, op_params)
            except ValueError as exc:
                self.send_json({"error": str(exc)}, 400)
                return
            suffix = spec.get("suffix", ".mp4")
            out = f"output/ui/{stem}-{action}-{uuid.uuid4().hex[:6]}{suffix}"
            cmd = [PY, vt, "run", action] + inputs_rel + ["--output", out]
            for k, v in cleaned.items():
                cmd += ["--param", f"{k}={v}"]
            if action == "transcribe":
                # Whisper = job GPU: bungkus Resource Manager heavy, sama
                # seperti render ComfyUI/HyperFrames.
                cmd = ([PY, str(CORE / "resource_manager.py"), "run",
                        "--profile", "heavy", "--"] + cmd)
            meta_action = self._describe_op(action, cleaned)
            meta_out = out
            meta_op = action
            meta_inputs = inputs_rel
            meta_params = cleaned
        else:
            self.send_json({"error": f"Aksi tidak dikenal: {action}"}, 400)
            return

        meta = {"action": meta_action, "video": video or (meta_inputs[0] if meta_inputs else ""), "out": meta_out}
        if meta_op:
            meta["op"] = meta_op
            meta["inputs"] = meta_inputs
            meta["params"] = meta_params
        # Catat proyek pemilik hasil agar panel Media/Hasil bisa memfilter per proyek.
        _pdata = _load_projects()
        _res_map = {str(r).replace("\\", "/"): p["id"]
                    for p in _pdata["projects"] for r in p.get("results", [])}
        meta["project"] = _video_project(
            meta.get("video") or (meta_inputs[0] if meta_inputs else ""), _res_map)
        if meta_out:
            for p in _pdata["projects"]:
                if p["id"] == meta["project"]:
                    p["results"] = (list(p.get("results", [])) + [meta_out])[-500:]
                    break
            _save_projects(_pdata)
        job_id = self.create_job("video", cmd, meta, source_temp=source_temp)
        self.send_json({"job_id": job_id, "status": "queued"})

    @staticmethod
    def _video_upload_name_error(name):
        if not name:
            return "Nama file wajib ada"
        if "/" in name or "\\" in name or name != Path(name).name:
            return "Nama file tidak valid (path tidak diizinkan)"
        if not UPLOAD_NAME_RE.match(name):
            return "Nama file tidak valid"
        if Path(name).suffix.lower() not in UPLOAD_VIDEO_EXT:
            return "Format tidak didukung. Gunakan: MP4, MOV, AVI, MKV, WEBM"
        return None

    def handle_upload_video(self):
        """Upload video ke folder proyek aktif (?project=<id>, default 'umum')."""
        qs = parse_qs(urlparse(self.path).query)
        pid = (qs.get("project") or [DEFAULT_PROJECT_ID])[0].strip() or DEFAULT_PROJECT_ID
        ids = {p["id"] for p in _load_projects()["projects"]}
        if pid not in ids:
            pid = DEFAULT_PROJECT_ID
        dest = PROJECTS_DIR if pid == DEFAULT_PROJECT_ID else PROJECTS_DIR / pid
        self._stream_upload(MAX_UPLOAD_BYTES, self._video_upload_name_error,
                            dest_dir=dest, resp_extra={"project": pid})

    def handle_upload_aux(self):
        """Upload .srt / audio kecil (subtitle & mix audio)."""
        self._stream_upload(MAX_AUX_BYTES, self._aux_upload_name_error)

    @staticmethod
    def _motion_asset_name_error(name, exts):
        if not name:
            return "Nama file wajib ada"
        if "/" in name or "\\" in name or name != Path(name).name:
            return "Nama file tidak valid (path tidak diizinkan)"
        if not UPLOAD_NAME_RE.match(name):
            return "Nama file tidak valid"
        if Path(name).suffix.lower() not in exts:
            allowed = ", ".join(sorted(e.lstrip(".").upper() for e in exts))
            return f"Format tidak didukung. Gunakan: {allowed}"
        return None

    def _prune_motion_staging(self):
        """Hapus file staging motion yang lebih tua dari TTL (best-effort)."""
        cutoff = time.time() - MOTION_STAGING_TTL_H * 3600
        try:
            for p in MOTION_STAGING_DIR.iterdir():
                try:
                    if p.is_file() and p.stat().st_mtime < cutoff:
                        p.unlink()
                except OSError:
                    pass
        except OSError:
            pass

    def _drain_body(self, cap=64 * 1024 * 1024):
        """Habiskan body request agar koneksi tidak RST saat respons error dikirim."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0:
            return
        left = length
        try:
            while left > 0:
                chunk = self.rfile.read(min(65536, left))
                if not chunk:
                    break
                left -= len(chunk)
        except OSError:
            pass
        if left > 0:
            self.close_connection = True

    def handle_upload_motion_asset(self):
        """Upload materi brand untuk alur Buat video: ?kind=logo|media|music.

        File di-stage ke output/ui/motion/_staging; dipindah ke folder proyek
        saat /api/motion-scaffold membuat proyek.
        """
        kind = (parse_qs(urlparse(self.path).query).get("kind") or [""])[0]
        kind = kind.strip().lower()
        exts = MOTION_ASSET_KINDS.get(kind)
        if not exts:
            self._drain_body()
            self.send_json({"error": "Jenis materi tidak dikenal. Gunakan: logo, media, music, ref"}, 400)
            return
        self._prune_motion_staging()
        self._stream_upload(MOTION_ASSET_LIMITS[kind],
                            lambda n: self._motion_asset_name_error(n, exts),
                            dest_dir=MOTION_STAGING_DIR)

    @staticmethod
    def _aux_upload_name_error(name):
        if not name:
            return "Nama file wajib ada"
        if "/" in name or "\\" in name or name != Path(name).name:
            return "Nama file tidak valid (path tidak diizinkan)"
        if not UPLOAD_NAME_RE.match(name):
            return "Nama file tidak valid"
        if Path(name).suffix.lower() not in AUX_EXT:
            return "Format tidak didukung. Gunakan: SRT, MP3, WAV, M4A, AAC, OGG, FLAC"
        return None

    def _stream_upload(self, max_bytes, name_err_fn, dest_dir=None, resp_extra=None):
        ctype = self.headers.get("Content-Type", "")
        if "multipart/form-data" not in ctype:
            self.send_json({"error": "Upload harus multipart/form-data"}, 400)
            return
        boundary = None
        for part in ctype.split(";"):
            if part.strip().lower().startswith("boundary="):
                boundary = part.strip().split("=", 1)[1].strip('"')
        dest_dir = Path(dest_dir) if dest_dir else PROJECTS_DIR
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not boundary or length <= 0:
            self.send_json({"error": "Upload tidak valid"}, 400)
            return
        max_mb = max_bytes // (1024 * 1024)
        limit_label = (f"{max_mb // 1024} GB"
                       if max_mb >= 1024 and max_mb % 1024 == 0
                       else f"{max_mb} MB")
        if length > max_bytes + 65536:
            self.close_connection = True
            self.send_json({"error": f"File terlalu besar (maks {limit_label})"}, 413)
            return
        delim = b"--" + boundary.encode("latin-1")
        tmp = PROJECTS_DIR / f".upload-{uuid.uuid4().hex[:8]}.part"
        consumed = 0
        written = 0
        try:
            PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
            line = self.rfile.readline(65536)
            consumed += len(line)
            if line.strip() != delim:
                self.close_connection = True
                self.send_json({"error": "Format multipart tidak valid"}, 400)
                return
            headers = {}
            while True:
                line = self.rfile.readline(65536)
                consumed += len(line)
                if line in (b"\r\n", b"\n", b""):
                    break
                k, _, v = line.decode("utf-8", "replace").partition(":")
                headers[k.strip().lower()] = v.strip()
            raw_name = ""
            for seg in headers.get("content-disposition", "").split(";"):
                seg = seg.strip()
                if seg.lower().startswith("filename="):
                    raw_name = seg.split("=", 1)[1].strip().strip('"')
            name_err = name_err_fn(raw_name)
            if name_err:
                self.close_connection = True
                self.send_json({"error": name_err}, 400)
                return
            if shutil.disk_usage(PROJECTS_DIR).free < length * 2:
                self.close_connection = True
                self.send_json({"error": "Ruang disk tidak cukup untuk upload"}, 507)
                return
            remaining = length - consumed
            tail_keep = len(delim) + 8
            buf = b""
            too_big = False
            with open(tmp, "wb") as out:
                while remaining > 0:
                    chunk = self.rfile.read(min(65536, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    buf += chunk
                    if len(buf) > tail_keep:
                        emit, buf = buf[:-tail_keep], buf[-tail_keep:]
                        written += len(emit)
                        if written > max_bytes:
                            too_big = True
                            break
                        out.write(emit)
                if not too_big:
                    idx = buf.rfind(b"\r\n" + delim)
                    if idx < 0:
                        tmp.unlink(missing_ok=True)
                        self.close_connection = True
                        self.send_json({"error": "Upload tidak lengkap"}, 400)
                        return
                    tail = buf[:idx]
                    written += len(tail)
                    if written > max_bytes:
                        too_big = True
                    else:
                        out.write(tail)
            if too_big:
                tmp.unlink(missing_ok=True)
                self.close_connection = True
                self.send_json({"error": f"File terlalu besar (maks {limit_label})"}, 413)
                return
            if written == 0:
                tmp.unlink(missing_ok=True)
                self.send_json({"error": "File kosong"}, 400)
                return
            stem, suffix = Path(raw_name).stem, Path(raw_name).suffix.lower()
            dest_dir.mkdir(parents=True, exist_ok=True)
            final = dest_dir / (stem + suffix)
            n = 1
            while final.exists():
                final = dest_dir / f"{stem}-{n}{suffix}"
                n += 1
            tmp.replace(final)
            try:
                rel_path = final.relative_to(PROJECT_ROOT).as_posix()
            except ValueError:
                rel_path = str(final)  # dest di luar PROJECT_ROOT (mis. saat verifikasi)
            resp = {"ok": True, "name": final.name, "path": rel_path,
                    "size": written, "renamed": final.name != raw_name}
            if resp_extra:
                resp.update(resp_extra)
            self.send_json(resp)
        except Exception as e:
            try:
                tmp.unlink(missing_ok=True)
            except Exception:
                pass
            self.send_json({"error": f"Upload gagal: {e}"}, 500)

    def handle_motion_scaffold(self, params=None):
        """Buat proyek HyperFrames starter dari template motion (tanpa RM/job)."""
        params = params if params is not None else self.read_params()
        tid = str(params.get("template", "") or "").strip()
        registry = {t["id"]: t for t in load_motion_templates()}
        if tid not in registry:
            self.send_json({"error": f"Template tidak dikenal: {tid or '(kosong)'}"}, 400)
            return
        tpl = registry[tid]
        title = str(params.get("title", "") or "").strip()[:200]
        subtitle = str(params.get("subtitle", "") or "").strip()[:300]
        brief = str(params.get("brief", "") or "").strip()[:4000]
        raw_dur = params.get("duration")
        duration = _motion_normalize_duration(
            tpl["duration"] if raw_dur in (None, "") else raw_dur,
            tpl["duration"])
        style = " ".join(str(params.get("style", "") or "").split())[:MOTION_STYLE_MAX]
        ratio = str(params.get("ratio", "") or "").strip()
        if ratio and ratio not in MOTION_RATIOS:
            self.send_json({"error": "Rasio tidak dikenal: gunakan 16:9, 9:16, 1:1, atau 4:5"}, 400)
            return
        w, h = MOTION_RATIOS.get(ratio) or (tpl["width"], tpl["height"])
        accent = str(params.get("accent", "") or "").strip() or "#C4122F"
        if not _MOTION_ACCENT_RE.match(accent):
            self.send_json({"error": "Warna aksen harus format hex #RRGGBB"}, 400)
            return
        accent = accent.lower()
        # Materi brand opsional (tab Brief): daftar {kind,file} yang sudah
        # di-stage; dipindah ke <proyek>/assets/ saat proyek dibuat.
        wanted = []
        raw_assets = params.get("assets")
        if raw_assets:
            try:
                arr = json.loads(raw_assets) if isinstance(raw_assets, str) else raw_assets
            except (json.JSONDecodeError, TypeError, ValueError):
                arr = []
            seen = set()
            if isinstance(arr, list):
                for item in arr:
                    if not isinstance(item, dict):
                        continue
                    k = str(item.get("kind", "") or "").strip().lower()
                    f = str(item.get("file", "") or "").strip()
                    exts = MOTION_ASSET_KINDS.get(k)
                    if not exts or not f or Path(f).name != f:
                        continue
                    if not UPLOAD_NAME_RE.match(f) or Path(f).suffix.lower() not in exts:
                        continue
                    if f.lower() in seen:
                        continue
                    seen.add(f.lower())
                    wanted.append((k, f))
        # Link referensi (foto/video/motif/halaman) untuk arahan AI.
        refs = []
        raw_refs = params.get("refs")
        if raw_refs:
            try:
                arr = json.loads(raw_refs) if isinstance(raw_refs, str) else raw_refs
            except (json.JSONDecodeError, TypeError, ValueError):
                arr = None
            if not isinstance(arr, list):
                self.send_json({"error": "Referensi harus berupa daftar URL"}, 400)
                return
            seen_ref = set()
            for item in arr:
                u = " ".join(str(item or "").split())[:2000]
                if not _MOTION_REF_RE.match(u):
                    self.send_json(
                        {"error": "Referensi bukan URL http/https: " + (u[:80] or "(kosong)")}, 400)
                    return
                key = u.lower()
                if key in seen_ref:
                    continue
                seen_ref.add(key)
                refs.append(u)
            if len(refs) > 5:
                self.send_json({"error": "Maksimal 5 link referensi"}, 400)
                return
        src_html = MOTION_TEMPLATES_DIR / tid / "index.html"
        try:
            template_html = src_html.read_text(encoding="utf-8")
        except Exception as e:
            self.send_json({"error": f"File template tidak bisa dibaca: {e}"}, 500)
            return

        slug = _motion_slug(title) or f"motion-{int(time.time())}"
        MOTION_OUT_DIR.mkdir(parents=True, exist_ok=True)
        base = MOTION_OUT_DIR.resolve()
        target = (base / slug).resolve()
        if not target.is_relative_to(base) or target == base:
            self.send_json({"error": "Nama proyek tidak valid"}, 400)
            return
        if target.exists():
            n = 2
            while (base / f"{slug}-{n}").exists():
                n += 1
                if n > 500:
                    self.send_json({"error": "Terlalu banyak nama proyek yang sama"}, 409)
                    return
            slug = f"{slug}-{n}"
            target = (base / slug).resolve()
            if not target.is_relative_to(base):
                self.send_json({"error": "Nama proyek tidak valid"}, 400)
                return

        comp_id = f"motion-{slug}"
        duration_s = _fmt_motion_duration(duration)
        # Hanya file yang benar-benar masih ada di staging yang ikut.
        moved = [(k, f) for k, f in wanted if (MOTION_STAGING_DIR / f).is_file()]
        brief_assets = [{"kind": k, "path": "assets/" + f} for k, f in moved]
        # File referensi (foto/video asli) ikut tercatat di brief sebagai
        # arahan AI, sama seperti link referensi.
        refs = refs + ["assets/" + f for k, f in moved if k == "ref"]
        by_kind = {}
        for k, f in moved:
            by_kind.setdefault(k, []).append(f)
        logo_html, media_html, audio_html = _motion_asset_markup(by_kind, duration_s)
        values = {
            "TITLE": html.escape(title or "Judul Baru", quote=True),
            "SUBTITLE": html.escape(subtitle or "Creative Studio", quote=True),
            "ACCENT": accent,
            "COMP_ID": comp_id,
            "DURATION": duration_s,
            "STYLE": html.escape(style, quote=True),
            "LOGO": logo_html,
            "MEDIA": media_html,
            "AUDIO": audio_html,
        }
        # Satu lintasan substitusi: nilai user yang mengandung {{...}} tidak
        # ikut diganti lagi. Teks user sudah di-escape (aman dari tag HTML).
        rendered = _MOTION_PLACEHOLDER_RE.sub(
            lambda m: values.get(m.group(1), m.group(0)), template_html)
        if (w, h) != (tpl["width"], tpl["height"]):
            rendered = _motion_apply_ratio(rendered, tpl["width"], tpl["height"], w, h)
        created_at = _now_iso()
        files = {
            "index.html": rendered,
            "hyperframes.json": json.dumps({
                "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
                "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
                "paths": {
                    "blocks": "compositions",
                    "components": "compositions/components",
                    "assets": "assets",
                },
                "media": {"autoProxy": True},
            }, ensure_ascii=False, indent=2) + "\n",
            "meta.json": json.dumps({
                "id": slug,
                "name": title or slug,
                "createdAt": created_at,
            }, ensure_ascii=False, indent=2) + "\n",
            "package.json": json.dumps({
                "name": slug,
                "private": True,
                "type": "module",
                "scripts": {
                    "dev": "npx --yes hyperframes@0.10.69 preview",
                    "check": "npx --yes hyperframes@0.10.69 check",
                    "render": "npx --yes hyperframes@0.10.69 render",
                    "share": "npx --yes hyperframes@0.10.69 share",
                },
            }, ensure_ascii=False, indent=2) + "\n",
            "brief.json": json.dumps({
                "template": tid,
                "title": title,
                "subtitle": subtitle,
                "brief": brief,
                "style": style,
                "duration": duration,
                "ratio": ratio or None,
                "width": w,
                "height": h,
                "accent": accent,
                "composition_id": comp_id,
                "assets": brief_assets,
                "references": refs,
                "created_at": created_at,
            }, ensure_ascii=False, indent=2) + "\n",
        }
        try:
            target.mkdir(parents=False, exist_ok=False)
            if moved:
                assets_dir = target / "assets"
                assets_dir.mkdir(parents=True, exist_ok=False)
                for _k, f in moved:
                    shutil.move(str(MOTION_STAGING_DIR / f), str(assets_dir / f))
            for name, text in files.items():
                (target / name).write_text(text, encoding="utf-8")
        except FileExistsError:
            self.send_json({"error": "Folder proyek sudah ada, coba lagi"}, 409)
            return
        except Exception as e:
            shutil.rmtree(target, ignore_errors=True)
            self.send_json({"error": f"Gagal membuat proyek: {e}"}, 500)
            return
        rel_project = target.relative_to(PROJECT_ROOT.resolve()).as_posix()
        self.send_json({
            "project": rel_project,
            "slug": slug,
            "template": tid,
            "composition_id": comp_id,
            "default_output": f"output/ui/{slug}-render.mp4",
            "width": w,
            "height": h,
            "ratio": ratio or None,
            "duration": duration,
            "style": style,
            "assets": len(brief_assets),
            "references": refs,
            "files": list(files.keys()),
        })

    def handle_motion_preflight(self):
        """Preflight sinkron: lint cepat atau hf check penuh proyek motion."""
        params = self.read_params()
        project = str(params.get("project", "") or "").strip()
        mode = str(params.get("mode", "lint") or "lint").strip().lower()
        if mode not in ("lint", "check"):
            self.send_json({"error": "Mode harus lint atau check"}, 400)
            return
        _target, code, msg = _validate_motion_project(project)
        if code:
            self.send_json({"error": msg}, code)
            return
        started = time.time()
        result = _motion_preflight(project, mode)
        result.update({
            "project": project,
            "mode": mode,
            "elapsed_ms": int((time.time() - started) * 1000),
        })
        if result.get("toolError"):
            self.send_json(result, 502)
            return
        self.send_json(result)

    def handle_motion_draft(self):
        """Draf AI per langkah wizard motion. UI menampilkan draf untuk direview;
        barulah pengguna menyetujui dan langkah berikutnya berjalan."""
        params = self.read_params()
        step = str(params.get("step", "") or "").strip().lower()
        payload = params.get("payload")
        if not isinstance(payload, dict):
            payload = {}
        try:
            if step == "brief":
                idea = str(payload.get("idea", "") or "").strip()
                if not idea:
                    self.send_json({"ok": False, "error": "Tulis ide singkat video dulu"}, 400)
                    return
                client = _orch_client()
                raw = client.chat([
                    {"role": "system", "content": (
                        "Anda penulis brief motion graphics untuk video pendek 10-30 detik. "
                        "Kembangkan ide pengguna menjadi brief video yang jelas dan siap produksi. "
                        "Balas HANYA dengan JSON valid (tanpa teks lain) dengan kunci: "
                        "title (maks 8 kata), subtitle (opsional, maks 10 kata), "
                        "brief (2-3 kalimat instruksi visual/pesan yang konkret), "
                        "style (salah satu dari: \"\", \"Collage Explainer\", \"Finance Explainer\", "
                        "\"Animated Science\", \"3D Brand\", \"3D True Crime\"). "
                        "Ikuti bahasa ide pengguna.")},
                    {"role": "user", "content": idea},
                ], temperature=0.4, max_tokens=700)
                draft = _parse_json_obj(raw)
                draft = {
                    "title": str(draft.get("title", "") or "").strip()[:120],
                    "subtitle": str(draft.get("subtitle", "") or "").strip()[:160],
                    "brief": str(draft.get("brief", "") or "").strip()[:2000],
                    "style": str(draft.get("style", "") or "").strip(),
                }
                if not (draft["title"] or draft["brief"]):
                    raise ValueError("respons AI tidak memuat title/brief")
                self.send_json({"ok": True, "step": step, "draft": draft})
                return
            if step == "direction":
                templates = payload.get("templates") or []
                if not isinstance(templates, list) or not templates:
                    self.send_json({"ok": False, "error": "Daftar template kosong"}, 400)
                    return
                ids = [str(t.get("id", "")) for t in templates if isinstance(t, dict) and t.get("id")]
                if not ids:
                    self.send_json({"ok": False, "error": "Daftar template kosong"}, 400)
                    return
                brief = str(payload.get("brief", "") or payload.get("title", "") or "").strip()
                client = _orch_client()
                raw = client.chat([
                    {"role": "system", "content": (
                        "Anda memilih template motion graphics sebagai dasar video. "
                        "Balas HANYA dengan JSON valid: {\"template\": \"<id dari daftar>\", "
                        "\"reason\": \"<satu kalimat alasan>\"}. "
                        "Id template harus salah satu dari id yang diberikan. "
                        "Alasan mengikuti bahasa brief.")},
                    {"role": "user", "content": json.dumps({
                        "brief": brief,
                        "templates": [
                            {"id": t.get("id"), "name": t.get("name") or t.get("id"),
                             "ratio": t.get("ratio"), "duration": t.get("duration")}
                            for t in templates if isinstance(t, dict)]}, ensure_ascii=False)},
                ], temperature=0.2, max_tokens=300)
                draft = _parse_json_obj(raw)
                tpl = str(draft.get("template", "") or "").strip()
                if tpl not in ids:
                    tpl = ids[0]
                self.send_json({"ok": True, "step": step,
                                "draft": {"template": tpl,
                                          "reason": str(draft.get("reason", "") or "").strip()[:300]}})
                return
            if step == "compose":
                try:
                    dur = max(4, min(300, int(payload.get("dur"))))
                except (TypeError, ValueError):
                    dur = 15
                title = str(payload.get("title", "") or "").strip()
                brief = str(payload.get("brief", "") or "").strip()
                client = _orch_client()
                raw = client.chat([
                    {"role": "system", "content": (
                        "Anda memecah video pendek menjadi adegan (storyboard). "
                        "Balas HANYA dengan JSON valid: {\"scenes\": [{\"title\": \"<nama adegan>\", "
                        "\"duration\": <bilangan detik>, \"visual\": \"<visual/aksi konkret>\"}]}. "
                        "2-6 adegan; jumlah durasi HARUS tepat sama dengan target_duration; "
                        "visual harus konkret agar mudah dirender. Ikuti bahasa brief.")},
                    {"role": "user", "content": json.dumps(
                        {"title": title, "brief": brief, "target_duration": dur},
                        ensure_ascii=False)},
                ], temperature=0.3, max_tokens=900)
                draft = _parse_json_obj(raw)
                scenes = []
                for s in (draft.get("scenes") or [])[:6]:
                    if not isinstance(s, dict):
                        continue
                    try:
                        d = max(1, min(300, int(s.get("duration"))))
                    except (TypeError, ValueError):
                        d = 4
                    scenes.append({"title": str(s.get("title", "") or "").strip()[:80],
                                   "duration": d,
                                   "visual": str(s.get("visual", "") or "").strip()[:400]})
                if not scenes:
                    raise ValueError("AI tidak mengembalikan adegan")
                total = sum(s["duration"] for s in scenes)
                scenes[-1]["duration"] = max(1, scenes[-1]["duration"] + (dur - total))
                self.send_json({"ok": True, "step": step, "draft": {"scenes": scenes}})
                return
            self.send_json({"ok": False, "error": "Langkah tidak dikenal"}, 400)
        except orch.QwenUnavailable as e:
            self.send_json({"ok": False, "error": f"Model lokal tidak tersedia: {e}"}, 503)
        except ValueError as e:
            self.send_json({"ok": False, "error": f"Respons AI tidak valid: {e}"}, 502)
        except Exception as e:
            self.send_json({"ok": False, "error": f"Draf AI gagal: {e}"}, 500)

    def handle_render(self):
        params = self.read_params()
        project = str(params.get("project", "") or "")
        if not project:
            self.send_json({"error": "Proyek HyperFrames belum dipilih"}, 400)
            return
        _target, code, msg = _validate_motion_project(project)
        if code:
            self.send_json({"error": msg}, code)
            return
        # Gate lint server: jangan antre render kalau komposisi punya error lint.
        lint = _motion_preflight(project, "lint")
        if lint.get("toolError"):
            self.send_json({
                "error": f"Preflight lint gagal: {lint.get('toolError')}",
                "lint": lint,
            }, 502)
            return
        if not lint.get("ok"):
            first = next(
                (f for f in lint.get("findings", [])
                 if f.get("severity") == "error" and f.get("message")),
                None)
            detail = ""
            if first:
                where = f" {first['selector']}" if first.get("selector") else ""
                detail = f" {first.get('message')}{where}".strip()
            self.send_json({
                "error": (f"Lint gagal: {lint.get('errorCount', 0)} error, "
                          f"{lint.get('warningCount', 0)} peringatan.{detail}").strip(),
                "lint": lint,
            }, 422)
            return
        raw_output = params.get("output", "").strip()
        if not raw_output:
            output = f"output/ui/{Path(project).name}-render.mp4"
        elif "/" not in raw_output and "\\" not in raw_output:
            # Friendly default: a bare filename is placed in output/ui with .mp4.
            name = raw_output if raw_output.lower().endswith(".mp4") else raw_output + ".mp4"
            output = f"output/ui/{name}"
        else:
            output = raw_output
        UI_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        brief = params.get("brief", "")
        if isinstance(brief, (dict, list)):
            brief = json.dumps(brief, ensure_ascii=False)
        brief = str(brief or "").strip()[:4000]
        if not brief:
            # Proyek hasil scaffold motion menyimpan brief di brief.json;
            # pakai itu bila UI tidak mengirim ulang agar brief tetap tercatat.
            try:
                bj = PROJECT_ROOT / project / "brief.json"
                if bj.is_file():
                    bd = json.loads(bj.read_text(encoding="utf-8"))
                    if isinstance(bd, dict) and isinstance(bd.get("brief"), str):
                        brief = bd["brief"].strip()[:4000]
            except Exception:
                pass

        cmd = [
            PY, str(CORE / "resource_manager.py"), "run", "--profile", "heavy", "--",
            "scripts\\hf.cmd", "render", project, "-o", output,
        ]
        job_id = self.create_job("render", cmd,
                                 {"project": project, "output": output, "brief": brief})
        self.send_json({"job_id": job_id, "status": "queued"})

    def handle_system(self):
        params = self.read_params()
        action = params.get("action", "status")

        if action in ("pause", "resume"):
            cmd = [PY, str(CORE / "resource_manager.py"), action]
            job_id = self.create_job("system", cmd, {"action": action})
            self.send_json({"job_id": job_id, "status": "queued"})
        elif action == "selftest":
            cmd = [PY, str(CORE / "selftest.py")]
            job_id = self.create_job("system", cmd, {"action": "self-test ringan"})
            self.send_json({"job_id": job_id, "status": "queued"})
        elif action == "selftest-heavy":
            cmd = [PY, str(CORE / "selftest.py"), "--heavy", "--require-runtime"]
            job_id = self.create_job("system", cmd, {"action": "self-test heavy"})
            self.send_json({"job_id": job_id, "status": "queued"})
        elif action == "benchmark":
            tag = params.get("tag", "").strip() or f"ui-bench-{int(time.time())}"
            width = params.get("width", "1024")
            height = params.get("height", "1024")
            steps = params.get("steps", "8")
            cfg = params.get("cfg", "1.0")
            lora = params.get("lora", "").strip()
            cmd = [
                PY, str(CORE / "resource_manager.py"), "run", "--profile", "heavy", "--",
                PY, str(PROJECT_ROOT / "image" / "bench_run.py"),
                "--tag", tag, "--width", width, "--height", height,
                "--steps", steps, "--cfg", cfg,
            ]
            if lora:
                cmd += ["--lora", lora]
            job_id = self.create_job("system", cmd, {
                "action": f"benchmark {width}x{height} {steps} step", "tag": tag})
            self.send_json({"job_id": job_id, "status": "queued"})
        elif action == "clearcache":
            # Sinkron & cepat: tidak lewat Resource Manager / job.
            self.send_json(_clear_cache())
        else:
            self.send_json({"error": f"Aksi tidak dikenal: {action}"}, 400)

    # --------------------------------------------------- API supervised tasks --

    def handle_agent_task_list(self, parsed):
        try:
            query = parse_qs(parsed.query)
            workflow_id = (query.get("workflow_id") or [None])[0]
            self.send_json({"tasks": _agent_task_service().list_tasks(workflow_id=workflow_id)})
        except (agent_tasks.AgentTaskAPIError, agent_tasks.TaskStoreError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Task API gagal: {exc}"}, 500)

    def handle_agent_profiles(self):
        try:
            self.send_json({"profiles": _agent_task_service().list_profiles()})
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Profil agent gagal dimuat: {exc}"}, 500)

    def handle_agent_approvals(self):
        try:
            query = parse_qs(urlparse(self.path).query)
            limit = (query.get("limit") or [200])[0]
            self.send_json({"approvals": _agent_task_service().list_approvals(limit=limit)})
        except (ValueError, agent_tasks.TaskStoreError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Approval agent gagal dimuat: {exc}"}, 500)

    def handle_agent_task_detail(self, task_id):
        if not task_id or "/" in task_id:
            self.send_json({"ok": False, "error": "task_id tidak valid"}, 400)
            return
        try:
            self.send_json(_agent_task_service().get_task(task_id))
        except agent_tasks.TaskStoreError as exc:
            self.send_json({"ok": False, "error": str(exc)}, 404)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Task API gagal: {exc}"}, 500)

    def handle_agent_task_create(self):
        try:
            task = _agent_task_service().create_task(self.read_params())
            self.send_json({"ok": True, "task": task}, 201)
        except (agent_tasks.AgentTaskAPIError, agent_tasks.TaskStoreError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Task API gagal: {exc}"}, 500)

    def handle_agent_task_transition(self, task_id):
        params = self.read_params()
        try:
            task = _agent_task_service().transition(task_id, params.get("status"))
            self.send_json({"ok": True, "task": task})
        except agent_tasks.TaskStoreError as exc:
            status = 404 if "task tidak ditemukan" in str(exc).lower() else 400
            self.send_json({"ok": False, "error": str(exc)}, status)
        except agent_tasks.AgentTaskAPIError as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Task API gagal: {exc}"}, 500)

    def handle_agent_task_dependency(self, task_id):
        params = self.read_params()
        try:
            task = _agent_task_service().add_dependency(task_id, params.get("dependency_id"))
            self.send_json({"ok": True, "task": task})
        except agent_tasks.TaskStoreError as exc:
            status = 404 if "task tidak ditemukan" in str(exc).lower() else 400
            self.send_json({"ok": False, "error": str(exc)}, status)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Task API gagal: {exc}"}, 500)


    def handle_agent_task_execute(self, task_id):
        """Jalankan satu tool image.adjust melalui policy + approval agent."""
        payload = self.read_params()
        params = payload.get("params", {})
        approval_id = payload.get("approval_id")
        service = _agent_task_service()
        executor = agent_executor.AgentTaskExecutor(
            service, user_intents={"image_adjust"}, lead_intents={"image_adjust"}
        )

        def validate(intent, proposed):
            if intent != "image_adjust" or not isinstance(proposed, dict):
                raise ValueError("proposal image.adjust tidak valid")
            allowed_fields = {
                "source", "brightness", "contrast", "saturation", "warmth",
                "sharpness", "shadow", "highlight", "clarity", "dehaze",
                "grain", "vignette", "rotate", "flipH", "flipV", "crop",
                "format",
            }
            if set(proposed) - allowed_fields:
                raise ValueError("parameter image.adjust tidak diizinkan")
            root = PROJECT_ROOT.resolve()
            src = (PROJECT_ROOT / proposed["source"]).resolve()
            allowed_roots = (
                (root / "output").resolve(), PROJECTS_DIR.resolve(),
                TEST_IMAGES_DIR.resolve(),
            )
            if not any(src.is_relative_to(folder) for folder in allowed_roots):
                raise ValueError("input_ref berada di luar folder gambar yang diizinkan")
            if not src.is_file():
                raise ValueError("gambar input tidak ditemukan")
            sliders, geometry = image_adjust.parse_adjust(proposed)
            fmt = str(proposed.get("format", "png") or "png").strip().lower()
            if fmt == "jpeg":
                fmt = "jpg"
            if fmt not in {"png", "jpg"}:
                raise ValueError("format harus png atau jpg")
            return {
                "source": src.relative_to(root).as_posix(),
                "sliders": sliders, "geometry": geometry, "format": fmt,
            }

        def dispatch(handler, normalized):
            if handler != "image_adjust":
                raise ValueError("handler agent tidak dikenal")
            src = PROJECT_ROOT / normalized["source"]
            out_rel = f"output/ui/agent-adjust-{uuid.uuid4().hex[:10]}.{normalized['format']}"
            out_path = PROJECT_ROOT / out_rel
            info = image_adjust.adjust_image(
                src, out_path, **normalized["sliders"],
                geometry=normalized["geometry"],
            )
            make_thumbnail(out_path)
            return {"output_ref": out_rel, "width": info["width"], "height": info["height"]}

        try:
            result = executor.execute_image_adjust(
                task_id, params, validate, dispatch, approval_id=approval_id
            )
            status = 202 if result.get("decision") == "requires_approval" else (
                403 if result.get("decision") in {"denied", "dispatch_failed"} else 200
            )
            self.send_json({"ok": result.get("decision") in {"executed", "requires_approval"}, **result}, status)
        except (agent_tasks.AgentTaskAPIError, agent_tasks.TaskStoreError,
                agent_executor.AgentTaskExecutionError, ValueError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": f"Eksekusi agent gagal: {exc}"}, 500)

    def handle_agent_approval(self):
        payload = self.read_params()
        try:
            record = _agent_task_service().decide_approval(
                payload.get("approval_id"), payload.get("decision")
            )
            self.send_json({"ok": True, "approval": {
                "approval_id": record["approval_id"], "status": record["status"]
            }})
        except (agent_tasks.AgentTaskAPIError, agent_tasks.TaskStoreError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)

    # --------------------------------------------------- API orkestrator --

    def handle_get_mode(self):
        info = orch.load_mode()
        self.send_json({"mode": info["mode"], "updated": info.get("updated", ""),
                        "modes": list(orch.MODES)})

    def handle_set_mode(self):
        params = self.read_params()
        mode = str(params.get("mode", "") or "").strip().lower()
        if mode not in orch.MODES:
            self.send_json({"ok": False, "error": "Mode harus local-ai, free, atau manual"}, 400)
            return
        try:
            saved = orch.save_mode(mode)
        except Exception as e:
            self.send_json({"ok": False, "error": f"Gagal menyimpan mode: {e}"}, 500)
            return
        self.send_json({"ok": True, "mode": saved["mode"], "updated": saved["updated"]})

    def handle_list_approvals(self):
        items = [{k: r.get(k) for k in ("id", "intent", "handler", "expires",
                                        "needs_approval", "reason", "created")}
                 for r in _approval_store().list_pending()]
        self.send_json({"approvals": items})

    def handle_orchestrate(self):
        """Prompt -> analisis -> rencana tervalidasi -> approval. TIDAK menjalankan job."""
        params = self.read_params()
        prompt = str(params.get("prompt", "") or "").strip()
        if not prompt:
            self.send_json({"ok": False, "error": "Prompt wajib diisi"}, 400)
            return
        try:
            res = orch.orchestrate(prompt, _approval_store(), client=_orch_client())
        except Exception as e:
            self.send_json({"ok": False, "error": f"Orkestrator gagal: {e}"}, 500)
            return
        self.send_json(res)

    def handle_approval(self):
        """Setujui/tolak rencana; aksi hanya jalan setelah approve + validasi ulang params."""
        params = self.read_params()
        aid = str(params.get("id", "") or "").strip()
        decision = str(params.get("decision", "") or "").strip().lower()
        if not aid:
            self.send_json({"ok": False, "error": "ID approval wajib diisi"}, 400)
            return
        if decision not in ("approve", "deny"):
            self.send_json({"ok": False, "error": "Keputusan harus approve atau deny"}, 400)
            return
        ok, status, rec = _approval_store().decide(aid, decision)
        if not ok:
            msgs = {"not-found": "Approval tidak ditemukan", "approved": "Approval sudah dipakai",
                    "denied": "Approval sudah ditolak", "expired": "Approval kedaluwarsa",
                    "pending": "Approval tidak aktif", "not-pending": "Approval tidak aktif",
                    "bad-decision": "Keputusan tidak valid"}
            used = ("approved", "denied", "pending", "not-pending")
            code = 410 if status == "expired" else (409 if status in used else 404)
            self.send_json({"ok": False, "status": status,
                            "error": msgs.get(status, status)}, code)
            return
        if decision == "deny":
            self.send_json({"ok": True, "status": "denied"})
            return
        intent = str(rec.get("intent") or "")
        handler = str(rec.get("handler") or "")
        # Validasi ulang params tersimpan sebelum aksi (pertahanan bila file diubah manual).
        plan, errors = orch.validate_plan({"intent": intent, "params": rec.get("params") or {}})
        if errors or handler != (orch.INTENTS.get(intent) or {}).get("handler"):
            detail = "; ".join(errors) if errors else "handler tidak cocok dengan intent"
            self.send_json({"ok": False,
                            "error": f"Rencana tersimpan tidak valid: {detail}"}, 400)
            return
        stored = dict(plan.get("params") or {})
        if handler == "edit_image":
            self.handle_edit_image(stored)
        elif handler == "image_adjust":
            self.handle_image_adjust(stored)
        elif handler == "video":
            self.handle_video(stored)
        elif handler == "motion_scaffold":
            self.handle_motion_scaffold(stored)
        else:
            self.send_json({"ok": False,
                            "error": f"Aksi tidak dapat dijalankan: {handler}"}, 400)


def run_server():
    UI_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_ensure_thumbs, daemon=True).start()
    # Restore persisted history so it survives a server restart.
    # Jobs that were running when the server stopped are orphaned (their
    # child processes die with it), so settle them instead of showing a
    # stale "running" state forever.
    for item in load_history():
        jid = item.get("job_id")
        if not jid:
            continue
        status = item.get("status")
        if status in ("queued", "running"):
            item["status"] = "cancelled"
            item["completed_at"] = item.get("completed_at") or time.time()
            item["error"] = "Job terputus karena server di-restart saat job berjalan."
        jobs[jid] = {
            "type": item.get("type"),
            "status": item.get("status"),
            "cmd": None,
            "meta": item.get("meta", {}),
            "started_at": item.get("started_at"),
            "completed_at": item.get("completed_at"),
            "result": item.get("result"),
            "output_path": item.get("output_path"),
            "error": item.get("error"),
        }
    save_history()
    socketserver.ThreadingTCPServer.allow_reuse_address = False
    port = int(os.environ.get("STUDIO_UI_PORT", str(PORT)))
    with socketserver.ThreadingTCPServer(("", port), StudioHTTPRequestHandler) as httpd:
        print(f"Creative Studio UI running at http://127.0.0.1:{port} (pid={os.getpid()})")
        print("Press Ctrl+C to stop")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping server...")
            httpd.shutdown()


if __name__ == "__main__":
    run_server()
