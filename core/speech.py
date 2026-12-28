#!/usr/bin/env python3
"""Speech tools for Creative Studio: Whisper subtitle + Supertonic TTS.

Tahap 6 (subtitle otomatis) + Tahap 7 (narasi TTS). Keduanya inferensi
Python lokal, bukan FFmpeg:

- transcribe: faster-whisper (CTranslate2) membaca audio langsung dari file
  video via PyAV, lalu menulis SRT dengan timestamp per segmen.
- narrate: Supertonic 3 (ONNX Runtime, CPU) menyintesis WAV dari teks.
  10 suara bawaan (M1-M5, F1-F5), 31 bahasa termasuk Indonesia.

Hasil narasi dicampur ke video lewat op `audio` yang sudah ada, dan SRT
ditempel lewat op `subtitle` — tidak ada op lama yang berubah.

Job berat (transcribe di GPU) dibungkus Resource Manager oleh pemanggil
(studio_ui / benchmark), sama seperti job ComfyUI.

Usage:
  speech.py transcribe <video> [--output <out.srt>] [--language id|auto]
                       [--model <dir>] [--device auto|cuda|cpu] [--beam N]
  speech.py narrate --text "..." [--output <out.wav>] [--voice M1]
                    [--lang id] [--speed 1.0] [--steps 8]
"""

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

WHISPER_MODEL_DIR = PROJECT_ROOT / "models" / "whisper" / "faster-whisper-large-v3-turbo"
TTS_MODEL_DIR = PROJECT_ROOT / "models" / "tts" / "supertonic-3"

TTS_VOICES = ["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"]
TTS_DEFAULT_VOICE = "M1"
TTS_DEFAULT_LANG = "id"
TTS_DEFAULT_STEPS = 8
TTS_MIN_STEPS = 5
TTS_MAX_STEPS = 12


def _need(path, hint):
    if not path.exists():
        raise FileNotFoundError(
            f"Model tidak ditemukan di {path}. Jalankan dulu: "
            f"ai\\venv\\Scripts\\python.exe core\\download_models.py --only {hint}"
        )
    return path


# --------------------------------------------------------------------------
# Tahap 6: transkripsi -> SRT
# --------------------------------------------------------------------------

def _srt_time(seconds):
    """Detik -> 'HH:MM:SS,mmm' (format SRT)."""
    ms = max(0, int(round(float(seconds) * 1000)))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _free_vram_mb():
    """VRAM bebas (MiB) via nvidia-smi; None bila tidak terbaca."""
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.free",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        return float(out.splitlines()[0].strip())
    except Exception:
        return None


def _ensure_cuda_dlls():
    """Daftarkan folder DLL CUDA 12 (pip nvidia-cublas-cu12/cudnn-cu12).

    ctranslate2 4.x di Windows butuh cublas64_12.dll + cudnn saat init model
    CUDA. Torch di venv ini build cu13 (hanya cublas64_13) sehingga tidak
    dipakai; DLL dari paket nvidia-*-cu12 didaftarkan lewat
    os.add_dll_directory sebelum ctranslate2 diimpor.
    """
    if sys.platform != "win32":
        return
    try:
        import importlib.util
        for pkg in ("nvidia.cublas", "nvidia.cudnn"):
            spec = importlib.util.find_spec(pkg)
            locs = list(spec.submodule_search_locations) if spec else []
            for loc in locs:
                d = Path(loc) / "bin"
                if d.is_dir():
                    os.add_dll_directory(str(d))
                    os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
    except Exception:
        pass


def _resolve_device(device):
    """'auto' -> cuda bila GPU tersedia DAN VRAM bebas cukup; kalau tidak cpu.

    Whisper fp16 butuh ~2 GB. Bila Qwen4 masih loaded (sisa ~1 GB dari
    8 GB), auto jatuh ke cpu int8 (~0,9 GB RAM) daripada OOM. Jalur UI
    membungkus RM heavy sehingga Qwen4 pause dan cuda tetap terpilih.
    """
    if device and device != "auto":
        return device
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() == 0:
            return "cpu"
    except Exception:
        return "cpu"
    free = _free_vram_mb()
    if free is not None and free < 2048:
        return "cpu"
    return "cuda"


def transcribe(video_path, output_path=None, language=None, model_dir=None,
               device="auto", beam_size=5):
    """Transkripsi audio video jadi SRT. Returns dict hasil.

    language: kode bahasa (mis. 'id', 'en') atau None/'auto' untuk deteksi.
    device: 'auto' | 'cuda' | 'cpu'. compute_type float16 di GPU, int8 di CPU.
    """
    _need(Path(model_dir) if model_dir else WHISPER_MODEL_DIR,
          "faster-whisper-large-v3-turbo")
    video_path = Path(video_path)
    if not video_path.is_file():
        raise FileNotFoundError(f"Video tidak ditemukan: {video_path}")
    output_path = Path(output_path) if output_path else (
        PROJECT_ROOT / "output" / f"transcribe-{uuid.uuid4().hex[:8]}.srt")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    _ensure_cuda_dlls()
    from faster_whisper import WhisperModel

    dev = _resolve_device(device)
    compute = "float16" if dev == "cuda" else "int8"
    t0 = time.time()
    wm = WhisperModel(str(_need(Path(model_dir) if model_dir else WHISPER_MODEL_DIR,
                                "faster-whisper-large-v3-turbo")),
                      device=dev, compute_type=compute)
    segments, info = wm.transcribe(
        str(video_path),
        language=language or None,
        beam_size=int(beam_size),
        vad_filter=True,
        word_timestamps=False,
    )

    rows = []
    for seg in segments:
        text = (seg.text or "").strip()
        if not text:
            continue
        rows.append((float(seg.start), float(seg.end), text))

    if not rows:
        raise RuntimeError(
            "Tidak ada ucapan terdeteksi pada audio video tersebut "
            "(Coba video lain, atau set bahasa secara eksplisit)."
        )

    lines = []
    for i, (start, end, text) in enumerate(rows, 1):
        end = max(end, start + 0.05)
        lines.append(f"{i}\n{_srt_time(start)} --> {_srt_time(end)}\n{text}\n")
    output_path.write_text("\n".join(lines), encoding="utf-8")

    return {
        "output": str(output_path),
        "language": info.language or (language or "auto"),
        "language_probability": round(float(info.language_probability or 0), 3),
        "segments": len(rows),
        "video_duration": round(float(info.duration or 0), 2),
        "device": dev,
        "compute_type": compute,
        "elapsed": round(time.time() - t0, 2),
        "action": "transcribe",
    }


# --------------------------------------------------------------------------
# Tahap 7: teks -> narasi WAV
# --------------------------------------------------------------------------

def narrate(text, output_path=None, voice=TTS_DEFAULT_VOICE,
            lang=TTS_DEFAULT_LANG, speed=1.0, steps=TTS_DEFAULT_STEPS,
            model_dir=None):
    """Sintesis narasi dari teks jadi WAV. Returns dict hasil.

    voice: M1-M5 (pria) / F1-F5 (wanita). lang: kode ISO (31 bahasa, 'id').
    steps: 5-12 (kualitas; 8 = default). speed: 0.7-2.0.
    """
    text = (text or "").strip()
    if not text:
        raise ValueError("narrate: teks kosong")
    if voice not in TTS_VOICES:
        raise ValueError(f"narrate: suara tidak dikenal '{voice}' "
                         f"(pilihan: {', '.join(TTS_VOICES)})")
    if not (0.7 <= float(speed) <= 2.0):
        raise ValueError(f"narrate: speed harus 0.7-2.0, dapat {speed}")
    steps = int(steps)
    if not (TTS_MIN_STEPS <= steps <= TTS_MAX_STEPS):
        raise ValueError(f"narrate: steps harus {TTS_MIN_STEPS}-{TTS_MAX_STEPS}, "
                         f"dapat {steps}")

    _need(Path(model_dir) if model_dir else TTS_MODEL_DIR, "supertonic-3")
    output_path = Path(output_path) if output_path else (
        PROJECT_ROOT / "output" / f"narrate-{uuid.uuid4().hex[:8]}.wav")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    from supertonic import TTS

    t0 = time.time()
    tts = TTS(model_dir=str(_need(Path(model_dir) if model_dir else TTS_MODEL_DIR,
                                  "supertonic-3")),
              auto_download=False)
    style = tts.get_voice_style(voice)
    wav, duration = tts.synthesize(
        text=text,
        voice_style=style,
        total_steps=steps,
        speed=float(speed),
        lang=lang or None,
        verbose=False,
    )
    tts.save_audio(wav, str(output_path))

    # supertonic 1.3.1 mengembalikan durasi sebagai array numpy; totalnya
    # ada di elemen 0 (lihat sumber: dur_cat[0]). Skalarisasi defensif.
    try:
        dur_val = float(duration)
    except (TypeError, ValueError):
        try:
            dur_val = float(duration[0])
        except (TypeError, ValueError, IndexError, KeyError):
            dur_val = 0.0

    return {
        "output": str(output_path),
        "voice": voice,
        "lang": lang,
        "duration": round(dur_val, 2),
        "sample_rate": int(getattr(tts, "sample_rate", 0) or 0),
        "elapsed": round(time.time() - t0, 2),
        "action": "narrate",
    }


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    tr = sub.add_parser("transcribe", help="Video -> SRT (faster-whisper)")
    tr.add_argument("video", help="File video sumber")
    tr.add_argument("--output", help="File .srt keluaran")
    tr.add_argument("--language", default="auto",
                    help="Kode bahasa (id/en/...) atau 'auto' untuk deteksi")
    tr.add_argument("--model", help="Direktori model CTranslate2 (default: models/whisper/...)")
    tr.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    tr.add_argument("--beam", type=int, default=5, help="Beam size (default 5)")

    na = sub.add_parser("narrate", help="Teks -> WAV (Supertonic 3)")
    na.add_argument("--text", required=True, help="Teks narasi")
    na.add_argument("--output", help="File .wav keluaran")
    na.add_argument("--voice", default=TTS_DEFAULT_VOICE,
                    help=f"Suara: {', '.join(TTS_VOICES)} (default M1)")
    na.add_argument("--lang", default=TTS_DEFAULT_LANG,
                    help="Kode bahasa (default id; 31 bahasa tersedia)")
    na.add_argument("--speed", type=float, default=1.0, help="0.7-2.0 (default 1.0)")
    na.add_argument("--steps", type=int, default=TTS_DEFAULT_STEPS,
                    help=f"5-12, kualitas (default {TTS_DEFAULT_STEPS})")

    args = parser.parse_args()
    try:
        if args.command == "transcribe":
            lang = args.language.strip().lower()
            result = transcribe(args.video, args.output,
                                language=None if lang in ("", "auto") else lang,
                                model_dir=args.model, device=args.device,
                                beam_size=args.beam)
        else:
            result = narrate(args.text, args.output, voice=args.voice,
                             lang=args.lang, speed=args.speed, steps=args.steps)
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
