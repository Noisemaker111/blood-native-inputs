# blood-native-inputs

Pure [Blood](https://github.com/anomalyco/blood) zero-decode byte-level `# header` TSV corpus scanner, extracted from [OpenARK](https://github.com/Noisemaker111/OpenARK) (`stock-answers/native-inputs/`), with zero C or Rust dependencies.

Scans multi-hundred-MB TSV corpora directly at the byte level and filters matching `(family, name)` entries without UTF-8 decoding payload lines.

## Benchmarks (Blood vs Python)

| Workload | Python | Blood | Speedup | Correctness |
|---|---:|---:|---:|---|
| Byte-level `# header` TSV corpus scan (24 MiB, incl. spawn) | 22.52 ms | 10.96 ms | **2.1×** | byte-exact |

Zero-decode byte scanning keeps memory usage flat and avoids per-line string decoding over multi-hundred-MB corpora.

## Quick start

```sh
# Type-check the package
blood check

# Build the release executable
blood build --release

# Run the reproducible benchmark suite
python3 benchmarks/bench.py
```

## License

MIT — see [LICENSE](LICENSE).
