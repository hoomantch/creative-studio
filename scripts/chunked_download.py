#!/usr/bin/env python3
"""Unduh besar paralel per-potongan (multi-koneksi) untuk file model HF.

ISP/CDN membatasi tiap koneksi (~70 KB/s); satu file dipecah jadi N potongan
Range yang diunduh paralel, lalu digabung berurutan ke file keluaran.
Dipakai bersama core\\download_models.py: skrip ini hanya transport; tulis ke
file `.part` lalu jalankan downloader untuk rename + verifikasi SHA256.

Usage:
  python scripts\\chunked_download.py --url <resolve-url> --output <file.part> \
      [--size BYTES] [--chunks 16] [--keep-chunks]

Resume: offset awal = ukuran file keluaran yang sudah ada. Potongan gagal
diulang otomatis (curl --retry + 2 attempt level Python).
"""

import argparse
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

CURL = r"C:\WINDOWS\system32\curl.exe"


def probe_total(url):
    """Ukuran total file via Range 0-0 (Content-Range: bytes 0-0/TOTAL)."""
    try:
        out = subprocess.run(
            [CURL, "-s", "-L", "-r", "0-0", "-o", "NUL", "-D", "-", url],
            capture_output=True, text=True, timeout=60).stdout
        total = None
        for line in out.splitlines():
            if line.lower().startswith("content-range:"):
                total = int(line.rsplit("/", 1)[-1].strip())
        return total
    except Exception:
        return None


def fetch_chunk(url, start, end, chunk_path, attempts=2):
    """Unduh Range [start, end] inclusive ke chunk_path. True bila sukses."""
    want = end - start + 1
    for a in range(1, attempts + 1):
        cmd = [CURL, "-s", "-L", "--retry", "5", "--retry-delay", "2",
               "--retry-all-errors", "--max-time", "7200",
               "-r", f"{start}-{end}", "-o", str(chunk_path), url]
        try:
            rc = subprocess.run(cmd).returncode
        except Exception:
            rc = -1
        if rc == 0 and chunk_path.exists() and chunk_path.stat().st_size == want:
            return True
        time.sleep(3 * a)
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", required=True)
    ap.add_argument("--output", required=True, help="File tujuan (konvensi: .part)")
    ap.add_argument("--size", type=int, default=None,
                    help="Ukuran total byte (opsional; else diprobe)")
    ap.add_argument("--chunks", type=int, default=8)
    ap.add_argument("--keep-chunks", action="store_true")
    args = ap.parse_args()

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    start = out.stat().st_size if out.exists() else 0

    total = args.size
    if total is None:
        print(f"memprobe ukuran {args.url} ...", flush=True)
        total = probe_total(args.url)
    if not total:
        print("ERROR: ukuran total tidak diketahui; pakai --size", file=sys.stderr)
        return 2
    if start >= total:
        print(f"{out.name}: sudah lengkap ({start} byte), tidak ada yang diunduh")
        return 0

    remaining = total - start
    n = max(1, min(args.chunks, remaining // (1 << 20) or 1))
    bounds = []
    step = -(-remaining // n)  # ceil
    cur = start
    while cur < total:
        end = min(cur + step, total) - 1
        bounds.append((cur, end))
        cur = end + 1
    n = len(bounds)

    print(f"{out.name}: {start}/{total} byte ada; {remaining / 1e6:.1f} MB sisa "
          f"dalam {n} potongan paralel", flush=True)

    chunk_paths = [out.with_name(out.name + f".c{i:02d}")
                   for i in range(n)]
    t0 = time.time()
    stop = threading.Event()

    def progress():
        while not stop.wait(15):
            done = sum(p.stat().st_size for p in chunk_paths if p.exists())
            el = time.time() - t0
            rate = done / el if el > 0 else 0
            eta = (remaining - done) / rate if rate > 0 else 0
            print(f"  {done / 1e6:.1f}/{remaining / 1e6:.1f} MB "
                  f"({rate / 1024:.0f} KB/s, ETA {eta / 60:.1f} menit)",
                  flush=True)

    th = threading.Thread(target=progress, daemon=True)
    th.start()

    failures = []
    with ThreadPoolExecutor(max_workers=n) as ex:
        futs = {ex.submit(fetch_chunk, args.url, s, e, p): (s, e, p)
                for (s, e), p in zip(bounds, chunk_paths)}
        for f in as_completed(futs):
            s, e, p = futs[f]
            if not f.result():
                failures.append((s, e))
    stop.set()
    wall = time.time() - t0

    if failures:
        for s, e in failures:
            print(f"ERROR: potongan {s}-{e} gagal after retries", file=sys.stderr)
        return 1

    # Gabungkan: pastikan ukuran awal masih sesuai, lalu append berurutan.
    if out.stat().st_size != start:
        out.truncate(start)
    with open(out, "ab") as dst:
        for p in chunk_paths:
            with open(p, "rb") as src:
                shutil.copyfileobj(src, dst, 1 << 22)

    got = out.stat().st_size
    if got != total:
        print(f"ERROR: ukuran akhir {got} != {total}", file=sys.stderr)
        return 1

    if not args.keep_chunks:
        for p in chunk_paths:
            p.unlink(missing_ok=True)

    print(f"{out.name}: SELESAI {got} byte dalam {wall:.0f}s "
          f"({remaining / wall / 1024:.0f} KB/s agregat)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
