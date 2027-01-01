#!/usr/bin/env python3
"""Download the pinned Z-Image and Wan models with parallel HTTP ranges."""

import argparse
import msvcrt
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.download_models import MODELS, PROJECT_ROOT, log, sha256_of

CHUNK_SIZE = 16 * 1024 * 1024
ATTEMPTS = 6


def fetch_range(url, size, bounds):
    start, end = bounds
    request = Request(url, headers={"Range": f"bytes={start}-{end}"})
    for attempt in range(ATTEMPTS):
        try:
            with urlopen(request, timeout=60) as response:
                expected = f"bytes {start}-{end}/{size}"
                if response.status != 206 or response.headers.get("Content-Range") != expected:
                    raise RuntimeError(f"server did not return the requested range ({expected})")
                length = end - start + 1
                data = response.read(length + 1)
                if len(data) != length:
                    raise OSError(f"short response for range {start}-{end}")
                return data
        except (OSError, HTTPException):
            if attempt == ATTEMPTS - 1:
                raise
            time.sleep(min(2 * (attempt + 1), 10))


def download_model(model, connections):
    name, size, target = model["name"], model["size"], model["target"]
    expected = model["sha256"]
    if target.is_file() and target.stat().st_size == size and sha256_of(target) == expected:
        log(f"{name}: sudah lengkap dan SHA-256 cocok")
        return

    part = target.with_suffix(target.suffix + ".parallel.part")
    if part.exists() and part.stat().st_size > size:
        part.unlink()
    offset = part.stat().st_size if part.exists() else 0
    url = f"https://huggingface.co/{model['repo']}/resolve/main/{model['path']}"
    target.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    log(f"{name}: {connections} koneksi; mulai dari {offset:,}/{size:,} byte")
    fetch = partial(fetch_range, url, size)
    with ThreadPoolExecutor(max_workers=connections) as pool, part.open("ab") as output:
        done = offset
        last_report = started
        for batch in range(offset, size, CHUNK_SIZE * connections):
            limit = min(size, batch + CHUNK_SIZE * connections)
            bounds = [(pos, min(pos + CHUNK_SIZE, size) - 1) for pos in range(batch, limit, CHUNK_SIZE)]
            for data in pool.map(fetch, bounds):
                output.write(data)
                done += len(data)
            output.flush()
            now = time.monotonic()
            if now - last_report >= 10 or done == size:
                rate = (done - offset) / max(now - started, 1) / 1e6
                log(f"{name}: {done / 1e9:.2f}/{size / 1e9:.2f} GB ({rate:.1f} MB/s)")
                last_report = now

    if sha256_of(part) != expected:
        part.unlink()
        raise RuntimeError(f"{name}: SHA-256 hasil unduhan tidak cocok; jalankan ulang untuk mengunduh dari awal")
    part.replace(target)
    log(f"{name}: selesai; SHA-256 cocok")


def main():
    models = {model["name"]: model for model in MODELS if "sha256" in model}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=models)
    parser.add_argument("--connections", type=int, default=6, choices=range(1, 17), metavar="1-16")
    args = parser.parse_args()
    selected = [models[args.only]] if args.only else models.values()
    lock = PROJECT_ROOT / "output" / ".work" / "fast-download.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        with lock.open("a+b") as handle:
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("fast_download.py sedang berjalan") from exc
            for model in selected:
                download_model(model, args.connections)
    except (OSError, RuntimeError) as exc:
        log(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
