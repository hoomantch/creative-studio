#!/usr/bin/env python3
"""Resource Manager for Creative Studio - manages Qwen4 pause/resume via Strata.

Strata replaces the old llama-swap stack:
- Proxy strata-autoload (OpenAI-compatible) at http://127.0.0.1:47900
- Shared runtime profile "app-1" (proxy and Strata desktop use the same slot)
- Engine API resolved from runtime status `api_url` (18502 when the proxy
  started the engine, 18500/18501 when the desktop started it), falling back
  to strata_control_api in the policy
- Owner-local management bridge: python -m strata_control.management
  (one JSON request on stdin, one JSON response on stdout), run from the
  Strata control dir.

Pause  = runtime.stop  (drains in-flight requests, frees ~6.3 GB VRAM).
Resume = runtime.start (only when the engine is stopped), wait for engine
         /health loaded, then warmup chat through the proxy.

The proxy auto-restarts the engine when an inference request arrives while it
is stopped. To keep that from happening during a heavy job, run_heavy_job
writes a gate file (heavy_profile.gate_file) before pausing; the autoload
proxy refuses /v1 requests with 503 while the gate exists (owner PID alive),
and the gate is cleared when the engine is resumed/warmed up or the job ends.
"""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

# Jangan tampilkan jendela konsol utk anak proses saat RM dipanggil dari
# pythonw (server UI) - tanpa flag ini tiap subprocess kedip jendela cmd.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

PROJECT_ROOT = Path(__file__).parent.parent
POLICY_FILE = PROJECT_ROOT / "core" / "resource_policy.json"
LOG_FILE = PROJECT_ROOT / "logs" / "resource_manager.log"

# Windows: when stdout/stderr are redirected they default to the locale
# encoding (cp1252), which crashes log() on non-ASCII job output (e.g. the
# HyperFrames banner). Force UTF-8 so console logging never fails.
for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def load_policy():
    with open(POLICY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def log(msg, level="INFO"):
    timestamp = datetime.now().isoformat()
    line = f"{timestamp} [{level}] {msg}"
    print(line)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------- bridge ----

def bridge(policy, action, params, timeout=120):
    """One-shot call to the Strata management bridge. Returns parsed JSON."""
    payload = json.dumps({
        "schema_version": 1,
        "action": action,
        "profile": policy["strata_profile"],
        "params": params,
    })
    result = subprocess.run(
        [policy["strata_control_python"], "-m", policy["strata_bridge_module"]],
        input=payload,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=policy["strata_control_dir"],
        creationflags=_NO_WINDOW,
    )
    out = result.stdout.strip()
    try:
        return json.loads(out)
    except Exception:
        raise RuntimeError(
            f"bridge {action} returned non-JSON (rc={result.returncode}): "
            f"stdout={out[-400:]!r} stderr={result.stderr[-400:]!r}"
        )


def runtime_status(policy):
    """Return the bridge status dict. ok=false responses still carry useful
    state/error info (e.g. state=stale, error=owner_host_lost after an
    interrupted resume), so keep them; callers check `state` themselves."""
    data = bridge(policy, "runtime.status", {})
    return data if isinstance(data, dict) else {}


def http_json(url, timeout=10):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def proxy_health(policy):
    try:
        data = http_json(policy["strata_proxy_api"] + "/health", timeout=5)
        return bool(data.get("ok"))
    except Exception:
        return False


def engine_api_url(policy, status=None):
    """Engine base URL for the running profile: runtime status `api_url`
    when the engine is up, else the policy fallback."""
    st = status if status is not None else {}
    url = st.get("api_url") or policy.get("strata_control_api") or ""
    return str(url).rstrip("/")


def engine_health(policy, status=None):
    """Engine /health is open (no api key). Returns dict or None."""
    if status is not None and status.get("state") == "stopped":
        return None  # this profile has no engine; do not probe a fallback port
    base = engine_api_url(policy, status)
    if not base:
        return None
    try:
        return http_json(base + "/health", timeout=5)
    except Exception:
        return None


def strata_desktop_host():
    """Return the live packaged Strata desktop host and its local API token."""
    appdata = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    logs = appdata / "Strata" / "logs"
    token_file = appdata / "Strata" / "runtime" / "opencode-host-token"
    candidates = sorted(logs.glob("desktop-*.log"),
                        key=lambda path: path.stat().st_mtime, reverse=True)
    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        ports = re.findall(r"strata host[^\r\n]*?http://127\.0\.0\.1:(\d+)", text)
        if not ports:
            continue
        base = f"http://127.0.0.1:{ports[-1]}"
        try:
            state = http_json(base + "/api/native", timeout=3)
        except Exception:
            continue
        try:
            token = token_file.read_text(encoding="utf-8").strip()
        except OSError:
            token = ""
        return base, token, state
    return None


def strata_desktop_json(base, token, path, body=None, timeout=10):
    """Call the local Strata desktop API; only mutations carry its owner token."""
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
        headers["x-strata-token"] = token
    req = urllib.request.Request(base + path, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def resume_via_desktop(policy, host, start_wait):
    """Resume through Strata's UI owner so its model status tracks the new engine."""
    base, token, state = host
    if not token:
        raise RuntimeError("Strata desktop API token is missing; refusing a headless resume")

    model = policy.get("strata_desktop_model", "qwen4-35b-a3b-ud-iq4_xs")
    profile = policy["strata_profile"]
    stale = next((item for item in state.get("instances", [])
                  if item.get("profile") == profile
                  and item.get("model") == model
                  and item.get("status") == "error"), None)
    if stale:
        strata_desktop_json(
            base, token, f"/api/native/instances/{stale['id']}/unload",
            body={}, timeout=20)
        log(f"Removed stale Strata UI instance {stale['id']} before resume")

    started = strata_desktop_json(
        base, token, "/api/native/operations",
        body={"kind": "load", "args": {"model": model}}, timeout=20)
    job_id = started.get("id")
    if not job_id:
        raise RuntimeError("Strata desktop did not return a load job ID")

    deadline = time.time() + start_wait
    while time.time() < deadline:
        current = strata_desktop_json(base, token, "/api/native", timeout=5)
        job = next((item for item in current.get("jobs", [])
                    if item.get("id") == job_id), None)
        if job and job.get("state") == "error":
            raise RuntimeError(job.get("error") or "Strata desktop model load failed")
        result = (job or {}).get("result") or {}
        instance_id = result.get("instanceId")
        instance = next((item for item in current.get("instances", [])
                         if item.get("id") == instance_id), None)
        if job and job.get("state") == "done" and instance:
            runtime = runtime_status(policy)
            if (instance.get("status") == "ready"
                    and runtime.get("state") == "ready"
                    and runtime.get("model_state") == "ready"
                    and engine_health(policy, runtime)):
                log(f"Strata desktop resumed Qwen4 (instance {instance_id})")
                return True
            if instance.get("status") == "error":
                raise RuntimeError(instance.get("error") or "Strata desktop engine stopped")
        time.sleep(3)
    raise RuntimeError("Strata desktop did not report Qwen4 ready before the resume timeout")


def vram_mib():
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=15,
            creationflags=_NO_WINDOW,
        )
        return int(r.stdout.strip())
    except Exception:
        return -1


# ------------------------------------------------------------- operations ---

def wait_engine_loaded(policy, max_wait):
    deadline = time.time() + max_wait
    while time.time() < deadline:
        st = runtime_status(policy)
        h = engine_health(policy, st)
        if h and h.get("status") == "ok" and h.get("loaded"):
            return True
        time.sleep(5)
    return False


def warmup(policy):
    model = policy["qwen4_model_name"]
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "warmup"}],
        "max_tokens": 50,
    }).encode("utf-8")
    req = urllib.request.Request(
        policy["strata_proxy_api"] + "/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as resp:
        resp.read()
        log(f"Warmup successful via proxy ({time.time() - t0:.1f}s)")
        return True


def do_pause(policy):
    """Stop the Strata engine via runtime.stop. Returns True when stopped."""
    st = runtime_status(policy)
    state = st.get("state")
    if state == "stopped":
        log("Qwen4 already stopped (paused)")
        return True
    if not state:
        log("runtime.status unavailable, cannot verify state", "ERROR")
        return False

    vram_before = vram_mib()
    stop_wait = policy.get("stop_wait_seconds", 180)

    if state == "stale":
        # The runtime host died without a clean stop; the engine may still be
        # alive. runtime.stop without identity preconditions ends the recorded
        # leftovers (re-checked by PID/start time/command line) and clears state.
        log(f"Qwen4 state=stale (host not live); ending leftover runtime, VRAM {vram_before} MiB")
        res = bridge(policy, "runtime.stop", {"wait_s": stop_wait},
                     timeout=stop_wait + 120)
        if not res.get("ok"):
            log(f"runtime.stop (stale) failed: {res.get('error')}", "ERROR")
            return False
    else:
        log(f"Pausing Qwen4 via runtime.stop (state={state}, VRAM {vram_before} MiB)")

        plan = bridge(policy, "runtime.stop.plan", {})
        p = plan.get("plan", {})
        owner = p.get("owner_id")
        instance = p.get("instance_id")
        if not owner:
            log("runtime.stop.plan returned no owner_id", "ERROR")
            return False

        res = bridge(
            policy, "runtime.stop",
            {"wait_s": stop_wait, "if_owner_id": owner, "if_instance_id": instance},
            timeout=stop_wait + 120,
        )
        if not res.get("ok"):
            log(f"runtime.stop failed: {res.get('error')}", "ERROR")
            return False

    # Confirm the engine is really down.
    deadline = time.time() + 30
    stopped = False
    while time.time() < deadline:
        st2 = runtime_status(policy)
        if st2.get("state") == "stopped":
            stopped = True
            break
        time.sleep(2)

    vram_after = vram_mib()
    if stopped:
        log(f"Qwen4 paused, VRAM {vram_before} -> {vram_after} MiB")
        return True
    log("runtime.stop reported ok but state not stopped within 30s", "WARN")
    return False


def gate_path(policy):
    return PROJECT_ROOT / policy["heavy_profile"]["gate_file"]


def set_gate(policy):
    """Hold Qwen4: the autoload proxy returns 503 instead of starting the engine."""
    path = gate_path(policy)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"pid": os.getpid(), "created": time.time()}), encoding="utf-8")
    os.replace(tmp, path)
    log(f"Qwen4 gate set: {path}")


def clear_gate(policy):
    """Release the Qwen4 gate (idempotent)."""
    path = gate_path(policy)
    try:
        path.unlink()
        log(f"Qwen4 gate cleared: {path}")
    except FileNotFoundError:
        pass


def do_resume(policy):
    """Start the Strata engine when stopped, then warmup. Returns True on ready."""
    st = runtime_status(policy)
    state = st.get("state")
    model_state = st.get("model_state")

    if state == "ready" and model_state == "ready":
        log("Qwen4 already ready, running warmup only")
        clear_gate(policy)
        return warmup(policy)

    if not state:
        log("runtime.status unavailable, cannot resume safely", "ERROR")
        return False

    vram_before = vram_mib()
    desktop = strata_desktop_host()
    if desktop:
        log(f"Resuming Qwen4 through Strata desktop so its UI tracks the engine (state={state})")
        if not resume_via_desktop(
                policy, desktop, policy.get("start_wait_seconds", 600)):
            return False
        vram_after = vram_mib()
        log(f"Qwen4 ready again, VRAM {vram_before} -> {vram_after} MiB")
        clear_gate(policy)
        return warmup(policy)

    log(f"Strata desktop host is unavailable; resuming Qwen4 via runtime.start "
        f"(state={state}, VRAM {vram_before} MiB)")

    shutdown_timeout = policy.get("shutdown_timeout_seconds", 30)
    splan = bridge(policy, "runtime.start.plan", {"shutdown_timeout_s": shutdown_timeout})
    splan_plan = splan.get("plan", {})
    launch = splan_plan.get("launch", {})
    revision = launch.get("profile_revision")
    sha = splan_plan.get("source_sha256")
    if not revision or not sha:
        log(f"runtime.start.plan missing revision/sha: {json.dumps(splan)[:300]}", "ERROR")
        return False

    start_wait = policy.get("start_wait_seconds", 600)
    res = bridge(
        policy, "runtime.start",
        {
            "wait_s": start_wait,
            "shutdown_timeout_s": shutdown_timeout,
            "if_profile_revision": revision,
            "if_source_sha256": sha,
        },
        timeout=start_wait + 180,
    )
    if not res.get("ok"):
        err = str(res.get("error", ""))
        if "already has a live managed runtime" in err:
            # The autoload host already restarted the engine (e.g. a chat
            # request arrived first). Not an error; just verify below.
            log(f"runtime.start: live runtime already present ({err}); verifying engine state", "WARN")
        else:
            log(f"runtime.start failed: {err}", "ERROR")
            return False

    if not wait_engine_loaded(policy, start_wait):
        log("Engine did not become loaded within start window", "ERROR")
        return False

    vram_after = vram_mib()
    log(f"Qwen4 ready again, VRAM {vram_before} -> {vram_after} MiB")
    clear_gate(policy)
    return warmup(policy)


# ------------------------------------------------------------------ locks ----

def pid_alive(pid):
    """Return True when a process with this PID is currently running."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            # ACCESS_DENIED (5) still means the PID exists (protected process).
            return ctypes.get_last_error() == 5
        try:
            exit_code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return False
            return exit_code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def read_lock_info(lock_path):
    """Read lock metadata; supports JSON format and legacy plain-PID files."""
    try:
        text = lock_path.read_text(encoding="utf-8").strip()
    except OSError:
        return {}
    if not text:
        return {}
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            pid = data.get("pid")
            if isinstance(pid, int) and pid > 0:
                return {"pid": pid}
    except (ValueError, TypeError):
        pass
    try:
        pid = int(text)
        if pid > 0:
            return {"pid": pid}
    except ValueError:
        pass
    return {}


def acquire_lock(lock_file, stale_after_seconds):
    """Acquire the heavy-job lock atomically, with PID-aware stale recovery.

    The lock owner is recorded as JSON ({"pid": ..., "created": ...}) using
    O_CREAT|O_EXCL so two processes can never both acquire it. A lock is
    stale when:
      - its recorded PID is no longer alive (crash / killed RM), or
      - its age exceeds stale_after_seconds (job timeout + overhead upper
        bound, also covers malformed locks and PID reuse).
    A lock owned by a live PID within the age bound is never taken over.
    """
    lock_path = PROJECT_ROOT / lock_file
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({
        "pid": os.getpid(),
        "created": time.time(),
        "created_iso": datetime.now().isoformat(timespec="seconds"),
    })

    for _ in range(2):
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            info = read_lock_info(lock_path)
            pid = info.get("pid")
            try:
                age = time.time() - lock_path.stat().st_mtime
            except FileNotFoundError:
                continue
            alive = pid is not None and pid_alive(pid)
            if alive and age <= stale_after_seconds:
                log(f"Lock file exists: {lock_path} (held by live PID {pid}, age {age:.0f}s)", "WARN")
                return False
            if pid is None and age < 5:
                log(f"Lock file is being created by another process: {lock_path}", "WARN")
                return False

            if pid is None:
                reason = "unreadable metadata"
            elif not alive:
                reason = f"owner PID {pid} is not alive"
            else:
                reason = f"age {age:.0f}s exceeds stale limit {stale_after_seconds}s"
            log(f"Removing stale lock ({reason}): {lock_path}", "WARN")
            try:
                lock_path.unlink()
            except FileNotFoundError:
                pass
            continue

        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload)
        log(f"Lock acquired: {lock_path} (PID {os.getpid()})")
        return True

    log(f"Failed to acquire lock after removing stale lock: {lock_path}", "ERROR")
    return False


def release_lock(lock_file):
    lock_path = PROJECT_ROOT / lock_file
    if not lock_path.exists():
        return
    info = read_lock_info(lock_path)
    pid = info.get("pid")
    if pid is not None and pid != os.getpid():
        log(f"Lock not released (owned by PID {pid}, current PID {os.getpid()}): {lock_path}", "WARN")
        return
    try:
        lock_path.unlink()
        log(f"Lock released: {lock_path}")
    except FileNotFoundError:
        pass


# ------------------------------------------------------------------ jobs ----

def kill_process_tree(pid):
    """Force-terminate a process and all its descendants (best effort)."""
    if os.name == "nt":
        try:
            result = subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True, text=True, timeout=30,
                creationflags=_NO_WINDOW,
            )
            if result.returncode != 0:
                detail = (result.stderr or result.stdout or "").strip()
                log(f"taskkill PID {pid} rc={result.returncode}: {detail}", "WARN")
            return result.returncode == 0
        except Exception as e:
            log(f"taskkill PID {pid} failed: {e}", "ERROR")
            return False
    try:
        os.killpg(os.getpgid(pid), signal.SIGKILL)
        return True
    except Exception as e:
        log(f"killpg PID {pid} failed: {e}", "ERROR")
        return False


CREATE_BELOW_NORMAL_PRIORITY_CLASS = 0x4000


def available_ram_gib():
    """Available physical RAM in GiB via ctypes GlobalMemoryStatusEx (Windows)."""
    import ctypes
    from ctypes import wintypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD),
            ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_uint64),
            ("ullAvailPhys", ctypes.c_uint64),
            ("ullTotalPageFile", ctypes.c_uint64),
            ("ullAvailPageFile", ctypes.c_uint64),
            ("ullTotalVirtual", ctypes.c_uint64),
            ("ullAvailVirtual", ctypes.c_uint64),
            ("ullAvailExtendedVirtual", ctypes.c_uint64),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
    kernel32.GlobalMemoryStatusEx.restype = wintypes.BOOL
    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError(f"GlobalMemoryStatusEx failed (error {ctypes.get_last_error()})")
    return status.ullAvailPhys / (1024 ** 3)


def start_ram_watchdog(policy):
    """Start a daemon thread that samples available RAM during a heavy job.

    Returns (stop_event, stats, thread). The job thread reads stats only
    after join; the watchdog thread only writes. A WARN is logged at most
    once per drop below heavy_profile.watchdog_min_free_gib (logging again
    only after RAM recovers above the threshold).
    """
    heavy_profile = policy["heavy_profile"]
    interval = heavy_profile.get("watchdog_interval_seconds", 30)
    threshold = heavy_profile.get("watchdog_min_free_gib", 2)
    stop_event = threading.Event()
    stats = {"min_free_gib": None, "warn_count": 0}

    def _sample_loop():
        warned = False
        while True:
            try:
                free_gib = available_ram_gib()
            except Exception as e:
                log(f"RAM watchdog: sample failed: {e}", "WARN")
            else:
                if stats["min_free_gib"] is None or free_gib < stats["min_free_gib"]:
                    stats["min_free_gib"] = free_gib
                if free_gib < threshold and not warned:
                    log(f"RAM watchdog: available RAM {free_gib:.2f} GiB "
                        f"below {threshold} GiB", "WARN")
                    stats["warn_count"] += 1
                    warned = True
                elif free_gib >= threshold:
                    warned = False
            if stop_event.wait(interval):
                break

    thread = threading.Thread(target=_sample_loop, name="ram-watchdog", daemon=True)
    thread.start()
    return stop_event, stats, thread


def stop_ram_watchdog(watchdog):
    """Stop and join the watchdog thread, then log the one INFO job summary.

    Accepts None so callers can call it unconditionally in finally even when
    the watchdog never started (e.g. pause failed before execution).
    """
    if not watchdog:
        return
    stop_event, stats, thread = watchdog
    stop_event.set()
    thread.join(timeout=10)
    if stats["min_free_gib"] is None:
        log("RAM watchdog: no samples collected during job", "WARN")
    else:
        log(f"RAM watchdog summary: min free RAM {stats['min_free_gib']:.2f} GiB, "
            f"{stats['warn_count']} low-RAM warning(s) during job")


def run_command_with_timeout(command, timeout, priority_below_normal=False):
    """Run a shell command and capture output; on timeout kill the whole tree.

    Returns (returncode, stdout, stderr). On timeout the entire process tree
    is terminated first (a shell child alone could leave grandchildren such
    as ComfyUI or Node running and holding VRAM), then TimeoutExpired is
    raised with any output collected before the kill.

    With priority_below_normal=True on Windows the process tree starts at
    below-normal priority so lighter interactive work keeps the CPU.
    """
    kwargs = {}
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | _NO_WINDOW
        if priority_below_normal:
            flags |= CREATE_BELOW_NORMAL_PRIORITY_CLASS
        kwargs["creationflags"] = flags
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        **kwargs,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return proc.returncode, stdout, stderr
    except subprocess.TimeoutExpired as exc:
        log(f"Command timed out after {timeout}s; killing process tree (PID {proc.pid})", "ERROR")
        kill_process_tree(proc.pid)
        try:
            stdout, stderr = proc.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                log(f"PID {proc.pid} did not exit after kill", "ERROR")
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()
            stdout, stderr = "", ""
        if stdout:
            log(f"Timed-out job output: {stdout}")
        if stderr:
            log(f"Timed-out job stderr: {stderr}", "WARN")
        raise subprocess.TimeoutExpired(command, timeout, output=stdout, stderr=stderr) from exc


def run_heavy_job(command, policy):
    """Run a heavy GPU job with pause/resume."""
    log(f"Running heavy job: {command}")

    heavy_profile = policy["heavy_profile"]
    lock_file = heavy_profile["lock_file"]
    timeout = heavy_profile["timeout_seconds"]
    # A live job may run up to its timeout plus pause/resume overhead, so a
    # lock younger than that is never stale.
    stale_after = timeout + 300

    if not acquire_lock(lock_file, stale_after):
        log("Failed to acquire lock, job rejected", "ERROR")
        return False

    job_ok = False
    watchdog = None
    try:
        if heavy_profile["pause_qwen4"]:
            # Close the gate before stopping the engine so the autoload proxy
            # refuses new requests instead of restarting Qwen4 during the job.
            set_gate(policy)
            if not do_pause(policy):
                log("Failed to pause Qwen4, aborting heavy job before execution", "ERROR")
                if heavy_profile["resume_after_job"]:
                    try:
                        do_resume(policy)
                    except Exception as e:
                        log(f"Qwen4 resume after failed pause error: {e}", "ERROR")
                return False

        log(f"Executing: {command}")
        watchdog = start_ram_watchdog(policy)
        rc, stdout, stderr = run_command_with_timeout(
            command, timeout, priority_below_normal=True)

        log(f"Job output: {stdout}")
        if stderr:
            log(f"Job stderr: {stderr}", "WARN")

        job_ok = rc == 0

        if heavy_profile["resume_after_job"]:
            if not do_resume(policy):
                log("Failed to resume Qwen4", "ERROR")
                return False

        return job_ok

    except subprocess.TimeoutExpired:
        log(f"Job timeout after {timeout}s", "ERROR")
        if heavy_profile["resume_after_job"]:
            if not do_resume(policy):
                log("Failed to resume Qwen4", "ERROR")
        return False
    except Exception as e:
        log(f"Job error: {e}", "ERROR")
        if heavy_profile["resume_after_job"]:
            try:
                if not do_resume(policy):
                    log("Failed to resume Qwen4", "ERROR")
            except Exception as resume_error:
                log(f"Qwen4 resume after job error: {resume_error}", "ERROR")
        return False
    finally:
        stop_ram_watchdog(watchdog)
        if heavy_profile["pause_qwen4"]:
            clear_gate(policy)
        release_lock(lock_file)


# ------------------------------------------------------------------- CLI ----

def print_status(policy):
    proxy_ok = proxy_health(policy)
    st = runtime_status(policy)
    h = engine_health(policy, st)
    log(
        f"proxy={'UP' if proxy_ok else 'DOWN'} "
        f"engine={'loaded' if h and h.get('loaded') else ('up' if h else 'down')} "
        f"runtime={st.get('state', '?')}/{st.get('model_state', '?')} "
        f"vram={vram_mib()}MiB"
    )
    return proxy_ok, h, st


def main():
    parser = argparse.ArgumentParser(
        description="Resource Manager for Creative Studio (Strata runtime)")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    run_parser = subparsers.add_parser("run", help="Run a job")
    run_parser.add_argument("--profile", choices=["heavy", "light"],
                            default="heavy", help="Job profile")
    run_parser.add_argument("job_command", nargs="+", help="Command to execute")

    subparsers.add_parser("check", help="Check Qwen4 status (alias of status)")
    subparsers.add_parser("status", help="Check Qwen4 status")

    pause_parser = subparsers.add_parser("pause", aliases=["quiesce"],
                                         help="Pause Qwen4 (runtime.stop)")
    subparsers.add_parser("resume", help="Resume Qwen4 (runtime.start + warmup)")
    subparsers.add_parser("recover", help="Recover Qwen4 if stopped")

    args = parser.parse_args()

    policy = load_policy()

    if args.command in ("check", "status"):
        proxy_ok, h, st = print_status(policy)
        engine_ready = bool(h and h.get("loaded"))
        sys.exit(0 if proxy_ok and engine_ready else 1)

    elif args.command == "pause":
        sys.exit(0 if do_pause(policy) else 1)

    elif args.command == "resume":
        sys.exit(0 if do_resume(policy) else 1)

    elif args.command == "recover":
        log("Recovery mode: checking Qwen4 status")
        proxy_ok, h, st = print_status(policy)

        if not proxy_ok:
            log("Proxy strata-autoload (47900) is down. It is managed by the "
                "Strata app, not by this script. Open the Strata app, then retry.",
                "ERROR")
            sys.exit(1)

        engine_ready = bool(h and h.get("loaded"))
        if engine_ready and st.get("state") == "ready":
            log("Qwen4 is healthy, no recovery needed")
            sys.exit(0)

        log("Qwen4 not ready, attempting resume via management bridge")
        sys.exit(0 if do_resume(policy) else 1)

    elif args.command == "run":
        # Quote each argument so values containing spaces (e.g. a prompt)
        # survive the shell=True join in run_command_with_timeout.
        if os.name == "nt":
            command = subprocess.list2cmdline(args.job_command)
        else:
            import shlex
            command = shlex.join(args.job_command)
        if args.profile == "heavy":
            success = run_heavy_job(command, policy)
        else:
            log(f"Running light job: {command}")
            light_timeout = policy["light_profile"]["timeout_seconds"]
            try:
                rc, stdout, stderr = run_command_with_timeout(command, light_timeout)
            except subprocess.TimeoutExpired:
                log(f"Light job timeout after {light_timeout}s", "ERROR")
                sys.exit(1)
            log(f"Job output: {stdout}")
            if stderr:
                log(f"Job stderr: {stderr}", "WARN")
            success = rc == 0

        sys.exit(0 if success else 1)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
