#!/usr/bin/env python3
"""Self-test ringan untuk Free Local AI Creative Studio.

Menjalankan pemeriksaan integritas lokal dalam satu perintah tanpa
menyentuh model/aset pengguna dan tanpa meninggalkan cache bytecode.

Pemeriksaan bawaan:
  - sintaks semua skrip Python proyek (core, scripts, image)
  - JSON konfigurasi dan workflow
  - semua path di core\\paths.json
  - aset lokal via core\\check_local_assets.py
  - 26 file model (termasuk bundle Whisper + Supertonic) dan ukuran byte-nya
  - logika lock Resource Manager (unit test di folder sementara)
  - gate path HyperFrames (internal lolos, eksternal ditolak)
  - HyperFrames CLI via scripts\\hf.cmd --help
  - konfigurasi telemetry HyperFrames
  - --help 8 tool Python proyek
  - status runtime Qwen4 via resource_manager.py status
  - job ringan Resource Manager

Opsi:
  --require-runtime  status runtime Qwen4 yang tidak siap dihitung FAIL
  --heavy            jalankan siklus heavy Resource Manager
                     (pause -> echo -> resume -> warmup). Qwen4 di-pause
                     sesaat; hanya pakai bila tidak ada chat aktif.
  --ci               mode CI GitHub Actions: hanya pemeriksaan portabel
                     (sintaks, JSON, lock RM, logika video, gate HF, CLI
                     tool). Melewati registry path, aset lokal, model,
                     HyperFrames CLI, dan runtime Qwen4 yang butuh mesin
                     lokal penuh.

Exit 0 bila tidak ada FAIL, 1 bila ada FAIL.
"""

import argparse
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PYTHON_EXE = PROJECT_ROOT / "ai" / "python" / "cpython-3.12.16-windows-x86_64-none" / "python.exe"
if not PYTHON_EXE.exists():
    PYTHON_EXE = Path(sys.executable)

EXPECTED_MODELS = {
    "models/diffusion_models/qwen-image-edit-2511-Q3_K_S.gguf": 9274468960,
    "models/text_encoders/Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf": 4683072384,
    "models/text_encoders/Qwen2.5-VL-7B-Instruct-mmproj-F16.gguf": 1354163040,
    "models/vae/qwen_image_vae.safetensors": 253806246,
    "models/loras/Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors": 849608296,
    # Tahap 6: bundle CTranslate2 (mirror dropbox-dash, MIT).
    "models/whisper/faster-whisper-large-v3-turbo/config.json": 2263,
    "models/whisper/faster-whisper-large-v3-turbo/model.bin": 1617884929,
    "models/whisper/faster-whisper-large-v3-turbo/preprocessor_config.json": 340,
    "models/whisper/faster-whisper-large-v3-turbo/tokenizer.json": 2710337,
    "models/whisper/faster-whisper-large-v3-turbo/vocabulary.json": 1068114,
    # Tahap 7: bundle ONNX Supertonic 3 + 10 voice styles.
    "models/tts/supertonic-3/onnx/duration_predictor.onnx": 3700147,
    "models/tts/supertonic-3/onnx/text_encoder.onnx": 36416150,
    "models/tts/supertonic-3/onnx/tts.json": 8253,
    "models/tts/supertonic-3/onnx/unicode_indexer.json": 277676,
    "models/tts/supertonic-3/onnx/vector_estimator.onnx": 256534781,
    "models/tts/supertonic-3/onnx/vocoder.onnx": 101424195,
    "models/tts/supertonic-3/voice_styles/F1.json": 292046,
    "models/tts/supertonic-3/voice_styles/F2.json": 292423,
    "models/tts/supertonic-3/voice_styles/F3.json": 290794,
    "models/tts/supertonic-3/voice_styles/F4.json": 291808,
    "models/tts/supertonic-3/voice_styles/F5.json": 291479,
    "models/tts/supertonic-3/voice_styles/M1.json": 291748,
    "models/tts/supertonic-3/voice_styles/M2.json": 292055,
    "models/tts/supertonic-3/voice_styles/M3.json": 290198,
    "models/tts/supertonic-3/voice_styles/M4.json": 291522,
    "models/tts/supertonic-3/voice_styles/M5.json": 291469,
}

PASSES = []
WARNINGS = []
FAILURES = []


class CheckFailure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CheckFailure(message)


def emit(status, name, detail=""):
    line = f"[{status}] {name}"
    if detail:
        line += f": {detail}"
    print(line)
    if status == "PASS":
        PASSES.append(name)
    elif status == "WARN":
        WARNINGS.append(name)
    else:
        FAILURES.append(name)


def run_check(name, fn):
    try:
        result = fn()
    except CheckFailure as e:
        emit("FAIL", name, str(e))
    except Exception as e:
        emit("FAIL", name, f"{type(e).__name__}: {e}")
    else:
        if isinstance(result, tuple) and len(result) == 2 and result[0] in ("PASS", "WARN"):
            emit(result[0], name, str(result[1]))
        else:
            emit("PASS", name, str(result or ""))


def run_cmd(args, timeout=60, cwd=None):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        args,
        cwd=cwd or str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def rel(path):
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


# --------------------------------------------------------------- checks ----

def check_syntax():
    files = []
    for sub in ("core", "scripts", "image"):
        directory = PROJECT_ROOT / sub
        if directory.is_dir():
            files.extend(sorted(p for p in directory.glob("*.py") if p.is_file()))
    require(files, "tidak ada file .py ditemukan")
    errors = []
    for path in files:
        try:
            compile(path.read_bytes(), str(path), "exec")
        except SyntaxError as e:
            errors.append(f"{path.name}:{e.lineno} {e.msg}")
    require(not errors, "; ".join(errors))
    return f"{len(files)} file OK"


def check_config_json():
    files = []
    for path in (
        PROJECT_ROOT / "opencode.example.json",
        PROJECT_ROOT / "core" / "paths.json",
        PROJECT_ROOT / "core" / "resource_policy.json",
    ):
        require(path.exists(), f"hilang: {rel(path)}")
        files.append(path)
    local_config = PROJECT_ROOT / "opencode.json"
    if local_config.exists():
        files.append(local_config)
    for relative in ("core/mode.json", "core/hf-home/config.json"):
        path = PROJECT_ROOT / relative
        if path.exists():
            files.append(path)
    for directory in (PROJECT_ROOT / "image" / "workflows", PROJECT_ROOT / "workflows"):
        if directory.is_dir():
            files.extend(sorted(p for p in directory.rglob("*.json") if p.is_file()))
    bad = []
    for path in files:
        try:
            json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception as e:
            bad.append(f"{rel(path)}: {e}")
    require(not bad, "; ".join(bad))
    return f"{len(files)} file valid"


def check_paths_registry():
    path = PROJECT_ROOT / "core" / "paths.json"
    paths = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(paths, dict), "paths.json bukan object")
    missing = []
    checked = 0
    non_path_keys = {"python_version", "uv_version"}
    for key, value in paths.items():
        if not isinstance(value, str) or key in non_path_keys:
            continue
        if value.startswith(("http://", "https://")):
            continue
        checked += 1
        if not Path(value).exists():
            missing.append(f"{key}={value}")
    require(not missing, "tidak ada: " + "; ".join(missing))
    declared_root = str(paths.get("project_root", ""))
    require(
        os.path.normcase(os.path.normpath(declared_root))
        == os.path.normcase(os.path.normpath(str(PROJECT_ROOT))),
        f"project_root tidak cocok: {declared_root}",
    )
    return f"{checked} path ada"


def check_assets():
    script = PROJECT_ROOT / "core" / "check_local_assets.py"
    result = run_cmd([str(PYTHON_EXE), str(script), "--json"], timeout=60)
    require(
        result.returncode == 0,
        f"check_local_assets exit {result.returncode}: {(result.stderr or result.stdout).strip()[-200:]}",
    )
    data = json.loads(result.stdout)
    required = [
        ("ffmpeg", "ffmpeg"),
        ("ffmpeg", "ffprobe"),
        ("hyperframes", "hyperframes"),
        ("hyperframes", "cli"),
        ("python", "python"),
        ("uv", "uv"),
    ]
    missing = [f"{group}.{key}" for group, key in required if not data.get(group, {}).get(key)]
    require(not missing, "komponen hilang: " + ", ".join(missing))
    version = data.get("hyperframes", {}).get("version", "?")
    return f"ffmpeg/ffprobe, HyperFrames {version}, Python, uv"


def check_models():
    problems = []
    for relative, expected in EXPECTED_MODELS.items():
        path = PROJECT_ROOT / relative
        if not path.is_file():
            problems.append(f"hilang: {relative}")
            continue
        actual = path.stat().st_size
        if actual != expected:
            problems.append(f"{path.name}: ukuran {actual} != {expected}")
    require(not problems, "; ".join(problems))
    total_gb = sum(EXPECTED_MODELS.values()) / 1e9
    return f"{len(EXPECTED_MODELS)} file, total {total_gb:.2f} GB, ukuran sesuai"


def load_resource_manager():
    path = PROJECT_ROOT / "core" / "resource_manager.py"
    spec = importlib.util.spec_from_file_location("rm_selftest", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def find_dead_pid(rm):
    for candidate in (999999, 424242, 2147483646):
        if not rm.pid_alive(candidate):
            return candidate
    raise CheckFailure("tidak menemukan PID mati untuk uji lock")


def check_lock_logic():
    rm = load_resource_manager()
    old_root, old_log = rm.PROJECT_ROOT, rm.LOG_FILE
    passed = 0
    with tempfile.TemporaryDirectory(prefix="rm-lock-selftest-") as directory:
        temp_root = Path(directory)
        rm.PROJECT_ROOT = temp_root
        rm.LOG_FILE = temp_root / "rm.log"
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                lock_rel = "queue/test.lock"
                lock_path = temp_root / lock_rel
                stale_after = 60
                dead_pid = find_dead_pid(rm)

                # 1. Lock held by live PID is rejected.
                require(rm.acquire_lock(lock_rel, stale_after), "acquire awal gagal")
                require(lock_path.exists(), "file lock tidak dibuat")
                info = json.loads(lock_path.read_text(encoding="utf-8"))
                require(info.get("pid") == os.getpid(), "PID lock tidak tercatat")
                require(not rm.acquire_lock(lock_rel, stale_after), "lock PID hidup seharusnya ditolak")
                passed += 2

                # 2. Release by owner removes the lock.
                rm.release_lock(lock_rel)
                require(not lock_path.exists(), "release lock sendiri gagal")
                passed += 1

                # 3. Orphan lock (dead PID) is removed automatically.
                lock_path.write_text(json.dumps({"pid": dead_pid, "created": time.time()}), encoding="utf-8")
                require(rm.acquire_lock(lock_rel, stale_after), "lock yatim PID mati tidak dibersihkan")
                require(json.loads(lock_path.read_text(encoding="utf-8")).get("pid") == os.getpid(), "PID lock salah")
                rm.release_lock(lock_rel)
                passed += 2

                # 4. Legacy plain-PID orphan file is removed automatically.
                lock_path.write_text(str(dead_pid), encoding="utf-8")
                require(rm.acquire_lock(lock_rel, stale_after), "lock format lama PID mati tidak dibersihkan")
                rm.release_lock(lock_rel)
                passed += 1

                # 5. Live PID with age beyond stale limit is removed.
                lock_path.write_text(json.dumps({"pid": os.getpid(), "created": time.time()}), encoding="utf-8")
                old_time = time.time() - (stale_after + 60)
                os.utime(lock_path, (old_time, old_time))
                require(rm.acquire_lock(lock_rel, stale_after), "lock basi (umur) tidak dibersihkan")
                rm.release_lock(lock_rel)
                passed += 1

                # 6. Release refuses to delete a lock owned by another PID.
                lock_path.write_text(json.dumps({"pid": dead_pid}), encoding="utf-8")
                rm.release_lock(lock_rel)
                require(lock_path.exists(), "release menimpa lock milik proses lain")
                lock_path.unlink()
                passed += 1

                # 7. Fresh empty lock is treated as creation-in-progress.
                lock_path.write_text("", encoding="utf-8")
                require(not rm.acquire_lock(lock_rel, stale_after), "lock kosong baru seharusnya ditolak")
                lock_path.unlink()
                passed += 1

                # 8. pid_alive reports live owner and dead PID correctly.
                require(rm.pid_alive(os.getpid()), "pid_alive gagal untuk PID sendiri")
                require(not rm.pid_alive(dead_pid), "pid_alive salah untuk PID mati")
                passed += 2

                # 9. Heavy-job Qwen4 gate is written atomically and cleared idempotently.
                gate_policy = {"heavy_profile": {"gate_file": "queue/test.hold"}}
                rm.set_gate(gate_policy)
                gate_file = temp_root / "queue" / "test.hold"
                ginfo = json.loads(gate_file.read_text(encoding="utf-8"))
                require(ginfo.get("pid") == os.getpid() and gate_file.exists(), "gate Qwen4 tidak dibuat dengan PID benar")
                rm.clear_gate(gate_policy)
                rm.clear_gate(gate_policy)
                require(not gate_file.exists(), "gate Qwen4 tidak terhapus")
                passed += 2

                require(not lock_path.exists(), "file lock tersisa setelah uji")
        finally:
            rm.PROJECT_ROOT = old_root
            rm.LOG_FILE = old_log
    require("gate_file" in rm.load_policy().get("heavy_profile", {}), "resource_policy heavy_profile.gate_file hilang")
    passed += 1
    return f"{passed} kasus lulus"


def check_resume_sync():
    """Resume through Strata desktop removes stale UI state before loading."""
    rm = load_resource_manager()
    policy = {"strata_profile": "app-1", "strata_desktop_model": "qwen4-test"}
    host = ("http://127.0.0.1:47831", "local-test-token", {
        "instances": [{
            "id": "old-instance", "profile": "app-1",
            "model": "qwen4-test", "status": "error",
        }],
    })
    loaded = {
        "instances": [{
            "id": "new-instance", "profile": "app-1",
            "model": "qwen4-test", "status": "ready",
        }],
        "jobs": [{
            "id": "load-job", "kind": "load", "state": "done",
            "result": {"instanceId": "new-instance"},
        }],
    }
    calls = []

    def api(base, token, path, body=None, timeout=10):
        calls.append((path, body))
        if path.endswith("/old-instance/unload"):
            return {"ok": True}
        if path == "/api/native/operations":
            return {"id": "load-job"}
        if path == "/api/native":
            return loaded
        raise CheckFailure(f"endpoint resume tidak dikenal: {path}")

    with patch.object(rm, "strata_desktop_json", side_effect=api), \
            patch.object(rm, "runtime_status", return_value={
                "state": "ready", "model_state": "ready",
                "api_url": "http://127.0.0.1:18500",
            }), \
            patch.object(rm, "engine_health", return_value={"loaded": True}), \
            patch.object(rm.time, "sleep"):
        require(rm.resume_via_desktop(policy, host, 1),
                "resume lewat desktop tidak selesai")

    require(calls[0][0] == "/api/native/instances/old-instance/unload",
            "instance lama tidak dibersihkan")
    require(calls[1][0] == "/api/native/operations"
            and calls[1][1]["args"]["model"] == "qwen4-test",
            "load tidak diminta lewat Strata desktop")
    try:
        rm.resume_via_desktop(policy, (host[0], "", host[2]), 1)
    except RuntimeError as exc:
        require("token is missing" in str(exc), "token kosong tidak ditolak")
    else:
        raise CheckFailure("resume tanpa token seharusnya ditolak")
    return "instance lama dibersihkan, load tercatat di UI, token wajib"


def check_agent_task_executor():
    script = PROJECT_ROOT / "scripts" / "verify_agent_task_executor.py"
    result = run_cmd([str(PYTHON_EXE), str(script)], timeout=30)
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    require(result.returncode == 0,
            f"agent task executor exit {result.returncode}: {output.strip()[-500:]}")
    summary = next((line for line in output.splitlines() if line.startswith("SUMMARY:")), "")
    require(summary == "SUMMARY: 5 checks passed", f"ringkasan tidak sesuai: {summary}")
    return summary


def check_video_tool_logic():
    spec = importlib.util.spec_from_file_location("av_selftest", PROJECT_ROOT / "core" / "analyze_video.py")
    av = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(av)
    real_run = av.subprocess.run

    def fake_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0] if args else "cmd", 1)

    def fake_fail(*args, **kwargs):
        return subprocess.CompletedProcess(args[0] if args else "cmd", 1, "", "boom failure")

    try:
        av.subprocess.run = fake_timeout
        for label, fn in (
            ("ffprobe", lambda: av.probe_video("ffprobe", Path("dummy.mp4"))),
            ("ffmpeg scene", lambda: av.detect_scenes("ffmpeg", Path("dummy.mp4"), 0.3)),
        ):
            try:
                fn()
                raise CheckFailure(f"timeout {label} tidak ditangani")
            except RuntimeError as exc:
                require("timeout" in str(exc).lower(), f"pesan timeout {label} tidak jelas: {exc}")
        av.subprocess.run = fake_fail
        try:
            av.detect_scenes("ffmpeg", Path("dummy.mp4"), 0.3)
            raise CheckFailure("exit ffmpeg non-nol tidak ditangani")
        except RuntimeError as exc:
            require("failed" in str(exc).lower(), f"pesan gagal tidak jelas: {exc}")
    finally:
        av.subprocess.run = real_run

    spec = importlib.util.spec_from_file_location("sh_selftest", PROJECT_ROOT / "core" / "select_highlights.py")
    sh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sh)

    picked = [
        {"start": 4.0, "end": 6.0, "score": 0.9},
        {"start": 2.0, "end": 4.0, "score": 0.8},
    ]
    res, total = sh.extend_picked(picked, 4.2, 8.0)
    require([c["start"] for c in res] == [2.0, 4.0], "urutan segmen tidak kronologis")
    for first, second in zip(res, res[1:]):
        require(first["end"] <= second["start"], f"segmen tumpang tindih: {first['end']} > {second['start']}")
    require(all(c["end"] - c["start"] >= 2.0 for c in res), "segmen menyusut")
    require(abs(total - 4.2) <= sh.TOLERANCE, f"total {total} di luar toleransi")

    res2, total2 = sh.extend_picked([
        {"start": 0.0, "end": 2.0, "score": 0.5},
        {"start": 2.3, "end": 4.3, "score": 0.4},
    ], 5.0, 6.0)
    require(abs(res2[0]["end"] - 2.3) < 0.001, f"segmen 1 tidak diperpanjang ke batas: {res2[0]['end']}")
    require(abs(res2[1]["end"] - 5.0) < 0.001, f"segmen 2 tidak diperpanjang: {res2[1]['end']}")
    require(abs(total2 - 5.0) < 0.001, f"total gap-limited salah: {total2}")

    uniform = sh.build_candidates(8.0, [], 2.0)
    require(len(uniform) == 4, f"fallback seragam salah: {len(uniform)}")
    return "timeout/error ffmpeg ditangani; ekstensi EDL non-overlap"


def check_manual_edl_logic():
    spec = importlib.util.spec_from_file_location(
        "video_tools_edl_selftest", PROJECT_ROOT / "core" / "video_tools.py"
    )
    vt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vt)
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        output_dir = root / "output"
        output_dir.mkdir()
        (root / "one.mp4").write_bytes(b"source")
        (root / "two.mp4").write_bytes(b"source")
        edl = {
            "schema_version": 1,
            "type": "manual_timeline",
            "project": "selftest",
            "entries": [
                {"source": "one.mp4", "source_start": 1, "source_end": 3},
                {"source": "two.mp4", "source_start": 0.5, "source_end": 2.5},
                {"source": "one.mp4", "source_start": 4, "source_end": 5.2},
            ],
        }
        normalized = vt.validate_manual_edl(edl, root)
        require(normalized["sources"] == ["one.mp4", "two.mp4"], "sumber EDL tidak stabil")
        require([e["source_index"] for e in normalized["entries"]] == [0, 1, 0],
                "index sumber EDL salah")
        require([e["order"] for e in normalized["entries"]] == [1, 2, 3],
                "urutan EDL berubah")
        require(abs(normalized["total_duration"] - 5.2) < 0.001, "durasi EDL salah")

        outside = {**edl, "entries": [{**edl["entries"][0], "source": "../outside.mp4"}]}
        try:
            vt.validate_manual_edl(outside, root)
            raise CheckFailure("path EDL di luar proyek diterima")
        except ValueError as exc:
            require("luar proyek" in str(exc), f"pesan path EDL tidak jelas: {exc}")

        invalid_range = {**edl, "entries": [{**edl["entries"][0], "source_end": 1}]}
        try:
            vt.validate_manual_edl(invalid_range, root)
            raise CheckFailure("rentang EDL kosong diterima")
        except ValueError as exc:
            require("In/Out" in str(exc), f"pesan rentang EDL tidak jelas: {exc}")

        with patch.object(vt, "_probe_media", side_effect=lambda path, paths: (
            20.0, Path(path).name == "one.mp4", 1280, 720
        )), patch.object(vt, "get_ffmpeg_path", return_value="ffmpeg-test"):
            command = vt.build_manual_edl_command(
                edl, output_dir / "rendered.mp4",
                paths={"core_dir": str(root)}, project_root=root
            )
        graph = command[command.index("-filter_complex") + 1]
        require("concat=n=3:v=1:a=1" in graph, "perintah render tidak menjaga urutan potongan")
        require("anullsrc=" in graph, "sumber tanpa audio tidak diberi audio hening")
        require(command[1] == "-n", "perintah render boleh menimpa output lama")
        require(command[-1] == str((output_dir / "rendered.mp4").resolve()),
                "path output render tidak sesuai")

        transition_edl = {**edl, "entries": [
            {**edl["entries"][0], "transition_in_frames": 0},
            {**edl["entries"][1], "transition_in_frames": 15},
            {**edl["entries"][2]},
        ]}
        with patch.object(vt, "_probe_media", side_effect=lambda path, paths: (
            20.0, True, 1280, 720
        )), patch.object(vt, "get_ffmpeg_path", return_value="ffmpeg-test"):
            transition_command = vt.build_manual_edl_command(
                transition_edl, output_dir / "transition.mp4",
                paths={"core_dir": str(root)}, project_root=root
            )
        transition_graph = transition_command[transition_command.index("-filter_complex") + 1]
        require("xfade=transition=fade:duration=0.500000:offset=1.500000" in transition_graph,
                "offset xfade tidak sesuai durasi tumpang tindih")
        require("acrossfade=d=0.500000" in transition_graph, "audio transisi tidak disilangkan")
        require("concat=n=2:v=1:a=0" in transition_graph, "potong langsung setelah dissolve hilang")
        normalized_transition = vt.validate_manual_edl(transition_edl, root)
        transition_frames, transition_overlaps = vt._manual_timeline_plan(
            normalized_transition["entries"]
        )
        require(transition_frames == [60, 60, 36], "jumlah frame EDL tidak dibulatkan ke 30 fps")
        require(transition_overlaps == [0, 15, 0], "tumpang tindih transisi salah")
        require([e["transition_in_frames"] for e in normalized_transition["entries"]] == [0, 15, 0],
                "nilai transisi EDL berubah")

        ignored_first = {**edl, "entries": [
            {**edl["entries"][0], "transition_in_frames": 24},
            {**edl["entries"][1]},
            {**edl["entries"][2]},
        ]}
        with patch.object(vt, "_probe_media", side_effect=lambda path, paths: (
            20.0, True, 1280, 720
        )), patch.object(vt, "get_ffmpeg_path", return_value="ffmpeg-test"):
            plain_command = vt.build_manual_edl_command(
                ignored_first, output_dir / "plain.mp4",
                paths={"core_dir": str(root)}, project_root=root
            )
        plain_graph = plain_command[plain_command.index("-filter_complex") + 1]
        require("xfade" not in plain_graph and "concat=n=3:v=1:a=1" in plain_graph,
                "transisi potongan pertama tidak diabaikan")
        for bad_transition in (12, 9.5, True, "x"):
            try:
                vt.validate_manual_edl(
                    {**edl, "entries": [
                        {**edl["entries"][0], "transition_in_frames": bad_transition}
                    ]}, root
                )
                raise CheckFailure(f"nilai transisi tidak valid diterima: {bad_transition!r}")
            except ValueError as exc:
                require("transisi" in str(exc), f"pesan transisi tidak jelas: {exc}")

        style_edl = {**edl, "entries": [
            {**edl["entries"][0], "transition_in_frames": 0},
            {**edl["entries"][1], "transition_in_frames": 15, "transition_in_style": "SlideLeft"},
            {**edl["entries"][2]},
        ]}
        with patch.object(vt, "_probe_media", side_effect=lambda path, paths: (
            20.0, True, 1280, 720
        )), patch.object(vt, "get_ffmpeg_path", return_value="ffmpeg-test"):
            style_command = vt.build_manual_edl_command(
                style_edl, output_dir / "style.mp4",
                paths={"core_dir": str(root)}, project_root=root
            )
        style_graph = style_command[style_command.index("-filter_complex") + 1]
        require("xfade=transition=slideleft:" in style_graph,
                "jenis transisi tidak diteruskan ke xfade")
        normalized_style = vt.validate_manual_edl(style_edl, root)
        require([e["transition_in_style"] for e in normalized_style["entries"]]
                == ["fade", "slideleft", "fade"],
                "jenis transisi tidak ternormalisasi dengan benar")
        for bad_style in ("slide", "diagonal", 5, True):
            try:
                vt.validate_manual_edl(
                    {**edl, "entries": [
                        {**edl["entries"][0], "transition_in_frames": 15,
                         "transition_in_style": bad_style}
                    ]}, root
                )
                raise CheckFailure(f"jenis transisi tidak valid diterima: {bad_style!r}")
            except ValueError as exc:
                require("transisi" in str(exc), f"pesan jenis transisi tidak jelas: {exc}")

        outside_output = {**edl, "entries": [{**edl["entries"][0]}]}
        with patch.object(vt, "_probe_media", return_value=(20.0, True, 1280, 720)):
            try:
                vt.build_manual_edl_command(
                    outside_output, root / "outside.mp4",
                    paths={"core_dir": str(root)}, project_root=root
                )
                raise CheckFailure("output EDL di luar output/ diterima")
            except ValueError as exc:
                require("folder output" in str(exc), f"pesan path output EDL tidak jelas: {exc}")

        protected_source = output_dir / "protected.mp4"
        protected_source.write_bytes(b"source")
        overwrite_edl = {**edl, "entries": [
            {"source": "output/protected.mp4", "source_start": 0, "source_end": 1}
        ]}
        with patch.object(vt, "_probe_media", return_value=(20.0, True, 1280, 720)):
            try:
                vt.build_manual_edl_command(
                    overwrite_edl, protected_source,
                    paths={"core_dir": str(root)}, project_root=root
                )
                raise CheckFailure("render EDL diizinkan menimpa video sumber")
            except ValueError as exc:
                require("menimpa video sumber" in str(exc),
                        f"pesan proteksi sumber EDL tidak jelas: {exc}")

        text_edl = {**edl, "text_tracks": [
            {"text": "Halo 100% dunia", "start": 0.5, "end": 2.5}
        ]}
        normalized_text = vt.validate_manual_edl(text_edl, root)
        require(normalized_text["text_tracks"] == [
            {"text": "Halo 100% dunia", "start": 0.5, "end": 2.5}
        ], "teks ternormalisasi salah")
        require("text_tracks" not in vt.validate_manual_edl(edl, root),
                "key text_tracks kosong harus dihilangkan dari EDL ternormalisasi")
        over_edl = {**edl, "text_tracks": [{"text": "x", "start": 5.0, "end": 6.0}]}
        try:
            vt.validate_manual_edl(over_edl, root)
            raise CheckFailure("teks di luar durasi timeline diterima")
        except ValueError as exc:
            require("melampaui durasi" in str(exc), f"pesan teks tidak jelas: {exc}")
        with patch.object(vt, "_probe_media", return_value=(20.0, True, 1280, 720)), \
             patch.object(vt, "get_ffmpeg_path", return_value="ffmpeg-test"):
            text_command = vt.build_manual_edl_command(
                text_edl, output_dir / "text.mp4",
                paths={"core_dir": str(root)}, project_root=root
            )
        text_graph = text_command[text_command.index("-filter_complex") + 1]
        require("drawtext=" in text_graph, "teks tidak dibakar ke graph drawtext")
        require("enable='between(t,0.500,2.500)'" in text_graph,
                "rentang drawtext tidak sesuai waktu teks")
        require(text_command[text_command.index("-map") + 1] == "[vt0]",
                "map output render bukan hasil terakhir overlay teks")
    return "path/rentang, urutan, transisi, audio hening, graph FFmpeg, teks overlay, dan proteksi output lulus"


def check_hf_gate():
    script = PROJECT_ROOT / "scripts" / "hf_path_check.py"
    internal = run_cmd(
        [str(PYTHON_EXE), str(script), str(PROJECT_ROOT), "render", str(PROJECT_ROOT / "output")],
        timeout=30,
    )
    require(internal.returncode == 0, f"path internal ditolak: {internal.stdout.strip()[-200:]}")
    outside = str(Path(tempfile.gettempdir()) / "creative-studio-outside-selftest")
    external = run_cmd(
        [str(PYTHON_EXE), str(script), str(PROJECT_ROOT), "render", outside],
        timeout=30,
    )
    require(external.returncode != 0, "path di luar proyek tidak ditolak")
    return "internal lolos, eksternal ditolak"


def check_hf_cli():
    hf_cmd = PROJECT_ROOT / "scripts" / "hf.cmd"
    result = run_cmd(["cmd.exe", "/c", str(hf_cmd), "--help"], timeout=120)
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    require(result.returncode == 0, f"hf.cmd --help exit {result.returncode}: {output.strip()[-200:]}")
    require("hyperframes" in output.lower(), "output --help tidak menyebut hyperframes")
    version = "?"
    package = PROJECT_ROOT / "core" / "hyperframes" / "node_modules" / "hyperframes" / "package.json"
    if package.exists():
        version = json.loads(package.read_text(encoding="utf-8-sig")).get("version", "?")
    return f"HyperFrames {version} merespons"


def check_telemetry():
    config = PROJECT_ROOT / "core" / "hf-home" / "config.json"
    if not config.exists():
        return ("WARN", "core\\hf-home\\config.json belum ada (dibuat saat render pertama)")
    data = json.loads(config.read_text(encoding="utf-8-sig"))
    require(
        data.get("telemetryEnabled") is False and data.get("telemetryConsent") == "no",
        f"telemetry tidak mati: enabled={data.get('telemetryEnabled')} consent={data.get('telemetryConsent')}",
    )
    return "telemetryEnabled=false, telemetryConsent=no"


def check_tool_help():
    tools = [
        "core/video_tools.py",
        "core/speech.py",
        "core/analyze_video.py",
        "core/select_highlights.py",
        "core/auto_compile.py",
        "core/download_models.py",
        "image/run_workflow.py",
        "image/bench_run.py",
    ]
    failed = []
    for relative in tools:
        try:
            result = run_cmd([str(PYTHON_EXE), str(PROJECT_ROOT / relative), "--help"], timeout=60)
        except subprocess.TimeoutExpired:
            failed.append(f"{relative} (timeout)")
            continue
        if result.returncode != 0:
            failed.append(f"{relative} (exit {result.returncode})")
    require(not failed, "gagal: " + ", ".join(failed))
    return f"{len(tools)} tool exit 0"


def check_runtime_status(strict):
    script = PROJECT_ROOT / "core" / "resource_manager.py"
    try:
        result = run_cmd([str(PYTHON_EXE), str(script), "status"], timeout=150)
    except subprocess.TimeoutExpired:
        detail = "resource_manager.py status timeout 150s"
        if strict:
            raise CheckFailure(detail)
        return ("WARN", detail)
    lines = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]
    summary = lines[-1] if lines else (result.stderr or "").strip()[-200:]
    if result.returncode == 0:
        return summary
    detail = f"exit {result.returncode}: {summary}"
    if strict:
        raise CheckFailure(detail)
    return ("WARN", detail + " (jalankan: python core\\resource_manager.py resume)")


def check_light_job():
    script = PROJECT_ROOT / "core" / "resource_manager.py"
    result = run_cmd(
        [str(PYTHON_EXE), str(script), "run", "--profile", "light", "--",
         "cmd", "/c", "echo", "SELFTEST_LIGHT_OK"],
        timeout=120,
    )
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    require(result.returncode == 0, f"exit {result.returncode}: {output.strip()[-200:]}")
    require("SELFTEST_LIGHT_OK" in output, "marker output tidak ditemukan")
    return "echo light job exit 0"


def check_heavy_cycle():
    script = PROJECT_ROOT / "core" / "resource_manager.py"
    command = [
        str(PYTHON_EXE), str(script), "run", "--profile", "heavy", "--",
        "cmd", "/c", "echo", "SELFTEST_HEAVY_OK",
    ]
    try:
        result = run_cmd(command, timeout=600)
    except subprocess.TimeoutExpired:
        raise CheckFailure("heavy cycle timeout 600s")
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    require(result.returncode == 0, f"exit {result.returncode}: {output.strip()[-300:]}")
    require("SELFTEST_HEAVY_OK" in output, "marker output tidak ditemukan")
    return "pause -> job -> resume -> warmup OK"


def main():
    parser = argparse.ArgumentParser(description="Self-test ringan Creative Studio")
    parser.add_argument("--require-runtime", action="store_true",
                        help="status runtime Qwen4 tidak siap dihitung FAIL")
    parser.add_argument("--heavy", action="store_true",
                        help="jalankan siklus heavy Resource Manager (Qwen4 di-pause sesaat)")
    parser.add_argument("--ci", action="store_true",
                        help="mode CI: hanya pemeriksaan portabel tanpa aset lokal "
                             "(registry path, aset, model, HF CLI, runtime Qwen4 dilewati)")
    args = parser.parse_args()

    print(f"Self-test Creative Studio - {PROJECT_ROOT}")
    print("-" * 60)

    run_check("Sintaks Python proyek", check_syntax)
    run_check("JSON konfigurasi dan workflow", check_config_json)
    if not args.ci:
        run_check("Registry path core\\paths.json", check_paths_registry)
        run_check("Aset lokal (check_local_assets)", check_assets)
        run_check("File model dan ukuran", check_models)
    run_check("Logika lock Resource Manager", check_lock_logic)
    run_check("Sinkronisasi resume Qwen4 dengan Strata UI", check_resume_sync)
    run_check("Eksekusi agent gambar dengan approval", check_agent_task_executor)
    run_check("Logika tool video (timeout & EDL)", check_video_tool_logic)
    run_check("Logika EDL manual (validasi & graph)", check_manual_edl_logic)
    run_check("Gate path HyperFrames", check_hf_gate)
    if not args.ci:
        run_check("HyperFrames CLI (hf.cmd --help)", check_hf_cli)
    run_check("Konfigurasi telemetry HyperFrames", check_telemetry)
    run_check("CLI 8 tool Python (--help)", check_tool_help)
    if not args.ci:
        run_check("Status runtime Qwen4", lambda: check_runtime_status(args.require_runtime))
        run_check("Job ringan Resource Manager", check_light_job)
    if args.heavy:
        run_check("Siklus heavy Resource Manager", check_heavy_cycle)

    print("-" * 60)
    print(f"Hasil: {len(PASSES)} PASS, {len(WARNINGS)} WARN, {len(FAILURES)} FAIL")
    if FAILURES:
        print("Gagal: " + ", ".join(FAILURES))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
