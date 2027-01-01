# hbench

[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-green.svg)](LICENSE)

Cross-language benchmark and code-conciseness suite powering **[langbench.org](https://langbench.org)**. Every supported language implements the same deterministic algorithms, inputs, and exact `RESULT=` checksum outputs, anchored against **C (`gcc -O3`)** as the `1.000x` (`100.0`) control.

## Purpose

`hbench` provides single-threaded and multi-threaded synthetic workloads for compiler codegen inspection, runtime and GC profiling, regression tracking, and cross-language code-conciseness comparisons. Every workload prints a deterministic `RESULT=...` line that the harness verifies for exact equality across all selected languages before recording results.

The repository also includes the native `hlbench` CLI, the `hlbench-gui` desktop Levenshtein distance explorer written in H, and the static site source for `langbench.org`.

- **Current rankings, supported languages, and compiler versions:** [langbench.org](https://langbench.org) and [BENCHMARKS.md](BENCHMARKS.md)
- **Workload catalog and expected outputs:** [`benchmarks/workloads.json`](benchmarks/workloads.json) and [`benchmarks/expected.json`](benchmarks/expected.json)
- **Equal-program conciseness suite:** [`conciseness/`](conciseness/)
- **Measurement rules and caveats:** [METHODOLOGY.md](METHODOLOGY.md)
- **Version history:** [CHANGELOG.md](CHANGELOG.md)

## Install

### Homebrew (Linux & macOS)

Installs `hlbench`, `hlbench-gui`, and benchmark suite data, and registers the desktop launcher (`.desktop` on Linux, `.app` bundle on macOS):

```sh
brew install hlangdev/hlang/hbench
```

### `hlpkg` package manager

Installs `hlbench` (including `hlbench gui`) into `~/.local/bin`:

```sh
hlpkg install hlangdev/hbench --name hlbench
```

### Install script (Linux, macOS, FreeBSD)

Installs `hlbench`, `hlbench-gui`, and `benchmarks/` into `~/.local` (customizable via `PREFIX`) and registers `hlbench-gui` in the user's applications directory:

```sh
curl -fsSL https://raw.githubusercontent.com/hlangdev/hbench/main/scripts/install.sh | sh
```

### PowerShell (Windows)

Installs `hlbench.exe`, `hlbench-gui.exe`, and `benchmarks/` into `%LOCALAPPDATA%\hbench` (customizable via `-Prefix`), adds `bin` to the user `PATH`, and creates a Start Menu shortcut:

```powershell
irm https://raw.githubusercontent.com/hlangdev/hbench/main/scripts/install.ps1 | iex
```

### Build from source

```sh
make build
make test
make install
```

## Running

Install the compilers or runtimes for whichever languages you want to test on `PATH` (see [METHODOLOGY.md](METHODOLOGY.md) and [BENCHMARKS.md](BENCHMARKS.md) for current toolchain flags and versions).

```sh
# List available benchmarks and languages
python3 scripts/run.py --list

# Compile and verify exact RESULT= parity across selected languages
python3 scripts/run.py --check-only --langs c,h

# Run warmup + 5 timed cold-process iterations (interleaved by default; supports --json)
python3 scripts/run.py --warmup 1 --runs 5 --langs c,h

# Run in-process steady-state iterations (for languages with steady-mode drivers)
python3 scripts/run.py --steady --langs c,h --warmup 2 --runs 10

# Run the equal-program conciseness (SLOC + correctness) suite
python3 scripts/conciseness.py --check-only

# Native hlbench CLI with compile-time, binary size, JSON/CSV export, and themed SVG charts
hlbench all --compile-time --binary-size --json run.json --csv run.csv --chart charts/ --theme cinema
hlbench all --no-rebuild --baseline run.json
hlbench chart run.json --out-dir charts/ --theme dark
hlbench gui --theme dark
```

## Fairness & Measurement Notes

- Every language implements the same algorithm, constants, PRNG (`SplitMix64`), and workload size for each benchmark, and must match `benchmarks/expected.json` before timings are recorded.
- Default timings measure full process wall-clock duration in interleaved order (`--interleave`; pass `--grouped` for consecutive sampling), so managed and scripting runtimes include startup and JIT warmup on each invocation. `--steady` measures repeated in-process entry-point calls separately and is never mixed into cold-process rankings.
- Official rankings on **[langbench.org](https://langbench.org)** run on a single dedicated Linux (`x86_64`) reference host using interleaved sampling, anchored to `C (gcc -O3)` at `1.000x` (`Score 100.0`). See [METHODOLOGY.md](METHODOLOGY.md) for full details, memory-model differences, and per-toolchain caveats.
- **Active maintenance policy:** Every benchmarked language must run an up-to-date stable toolchain and remain under active development. Languages that are discontinued or have not received upstream updates in **3 months** are automatically removed from the benchmarks.
- **Removal requests:** Any language project that wishes to be removed from the benchmarks at any time, for any reason, may request removal by [opening an issue](https://github.com/hlangdev/hbench/issues/new).
- **Release source:** Languages are pulled from their `main` branch or latest public release updates when preparing a new benchmark run.
- **Disclaimer:** Synthetic microbenchmarks are not indicative of real-world application performance. Real-world software performance varies significantly by architecture, I/O, libraries, hardware, and toolchain version.

## Contributing

Any programming language is welcome to join `hbench` and `langbench.org`. See [CONTRIBUTING.md](CONTRIBUTING.md) for standardization and fairness rules, integration steps, parity verification, and PR guidelines.

## License

BSD 3-Clause License (BSD-3-Clause) — see [LICENSE](LICENSE).
