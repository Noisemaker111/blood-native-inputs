#!/usr/bin/env python3
"""Reproducible Blood vs Python benchmark for blood-native-inputs.

Builds native_inputs as a release executable and compares wall-clock latency
(including subprocess spawn) and byte-exactness against a pure-Python reference
implementation on a 24 MiB `# header` TSV corpus scan.
"""

from __future__ import annotations

import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def build_inputs_bin(build_dir: Path) -> Path:
    if shutil.which("blood") is None:
        sys.exit("error: `blood` not found on PATH")
    inputs_bin = build_dir / "native-inputs"
    subprocess.run(
        ["blood", "build", "--release", "-o", str(inputs_bin)],
        cwd=ROOT,
        check=True,
    )
    return inputs_bin


def py_headers_select(catalog_path: Path, corpus_path: Path, families: set[str], needle: str) -> bytes:
    raw = corpus_path.read_bytes()
    asked: set[str] = set()
    i = 0
    n = len(raw)
    while i < n:
        pos = raw.find(b"#", i)
        if pos == -1:
            break
        if (pos == 0 or raw[pos - 1] in (10, 13)) and pos + 1 < n and raw[pos + 1] == 32:
            j = pos + 2
            start = j
            while j < n and raw[j] not in (9, 10, 13):
                j += 1
            if j == n or raw[j] == 9:
                asked.add(raw[start:j].decode("utf-8"))
            i = j + 1
        else:
            i = pos + 1

    out = bytearray()
    for line in catalog_path.read_text("utf-8").splitlines():
        tab = line.find("\t")
        if tab == -1:
            continue
        fam = line[:tab]
        if fam not in families:
            continue
        rest = line[tab + 1 :]
        last = rest.find("\t")
        name = rest if last == -1 else rest[:last]
        if name in asked and (not needle or needle in name):
            out.extend(f"{fam}\t{name}\n".encode("utf-8"))
    return bytes(out)


def bench_ms(fn, iters: int) -> float:
    samples = []
    for _ in range(iters):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(samples)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="blood-native-inputs-bench-") as tmp:
        tmp_path = Path(tmp)
        inputs_bin = build_inputs_bin(tmp_path)

        corpus_path = tmp_path / "corpus.tsv"
        catalog_path = tmp_path / "catalog.tsv"
        chunk = "# func_{i}\tmeta\n" + "0123456789abcdef" * 16 + "\n"
        target_bytes = 24 * 1024 * 1024
        written = 0
        idx = 0
        with corpus_path.open("wb") as fh:
            while written < target_bytes:
                line = chunk.format(i=idx).encode("utf-8")
                fh.write(line)
                written += len(line)
                idx += 1
        with catalog_path.open("w", encoding="utf-8") as fh:
            for j in range(min(idx, 2000)):
                fam = "actor" if j % 2 == 0 else "other"
                fh.write(f"{fam}\tfunc_{j}\t0x{j:x}\n")

        py_out = py_headers_select(catalog_path, corpus_path, {"actor"}, "")

        def run_blood_inputs():
            return subprocess.run(
                [str(inputs_bin), str(catalog_path), "", "actor", "--", str(corpus_path)],
                check=True,
                stdout=subprocess.PIPE,
            ).stdout

        bl_out = run_blood_inputs()
        assert bl_out == py_out

        py_in_ms = bench_ms(lambda: py_headers_select(catalog_path, corpus_path, {"actor"}, ""), iters=5)
        bl_in_ms = bench_ms(run_blood_inputs, iters=10)
        print(
            f"Header TSV scan (24 MiB, incl. spawn): Python {py_in_ms:.2f} ms -> "
            f"Blood {bl_in_ms:.2f} ms ({py_in_ms / bl_in_ms:.1f}x, byte-exact)"
        )


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()
