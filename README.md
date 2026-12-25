# hbench

[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-green.svg)](LICENSE)

Cross-language synthetic benchmark suite comparing **H** (`.hln`) against **C**, **C++**, **Zig**, **Rust**, **D**, **V**, **Go**, **C#**, **Scala**, **HV** (`.hlv`), **Alien** (`.aln`), **Metal** (`.metl`), **Sweat** (`.swt`), **Blood** (`.blood`), **Python** (`.py`), **Ruby** (`.rb`), and **PHP** (`.php`), plus optional **Fire** (`.fire`) ports for select workloads, on identical algorithms, inputs, and deterministic outputs.

## Purpose

`hbench` provides single-threaded and multi-threaded microbenchmarks for compiler codegen inspection, runtime and GC profiling, and regression tracking. Every workload prints a deterministic `RESULT=...` checksum line that the harness verifies for exact equality across all selected languages before recording timings.

The repository also includes the native `hlbench` CLI and `hlbench-gui` desktop Levenshtein distance explorer written in H.

## Benchmarks

| Directory | Workload | Primary Stress Area |
| :--- | :--- | :--- |
| `benchmarks/01_sieve` | Odd-only bit-packed Sieve of Eratosthenes | Bit manipulation, L1/L2 cache bandwidth, integer loops |
| `benchmarks/02_nbody` | 5-body gravitational N-body simulation | Tight `f64` arithmetic, `sqrt`, register allocation |
| `benchmarks/03_matmul` | Dense `512x512` `f64` matrix multiplication (`i-k-j`) | Nested loop codegen, floating-point FMA/vectorization |
| `benchmarks/04_mandelbrot` | `2048x2048` Mandelbrot fractal + FNV-1a checksum | Branch-heavy inner `f64` loops, bit packing |
| `benchmarks/05_quicksort` | Iterative Hoare quicksort + insertion cutoff (`u64`) | Branch prediction, indirect swaps, partitioning |
| `benchmarks/06_sha256` | Pure-language streaming SHA-256 over `128 MiB` | 32-bit rotates, unrolled compression loops, endian loads |
| `benchmarks/07_hashmap` | Open-addressing linear-probing hash table churn | Random memory access, hashing, probing, tombstones |
| `benchmarks/08_binary_trees` | Heap-allocated binary tree churn (`depth 4..16`) | Allocator and GC throughput (GC/RC in HV/Alien/D/V/Go/C#/Scala/Python/Ruby/PHP, manual/RAII in C/C++/Zig/Rust/Blood/H `--no-gc`, static arena in Metal, `Box` nodes in Sweat) |
| `benchmarks/09_json_parse` | Recursive-descent JSON parser over synthetic records | Byte scanning, string/number parsing, recursion |
| `benchmarks/10_dijkstra` | Sparse directed graph shortest paths (`200k` nodes) | Binary min-heap, irregular graph traversal, dynamic buffers |
| `benchmarks/11_fft` | In-place radix-2 Cooley-Tukey 1D FFT (`N = 262,144`, `12` passes) | Complex `f64` butterfly loops, bit-reversal, `sin`/`cos` |
| `benchmarks/12_raytrace` | `512x512` 3D sphere + checkerboard plane ray tracer (4 bounces) | Value struct math, branching, ray/sphere intersections |
| `benchmarks/13_lz77` | Hash-table LZ77 compression + decompression over `16 MiB` | Byte matching, sliding-window copies, hash table updates |
| `benchmarks/14_blake3` | Pure-language streaming BLAKE3 Merkle-tree hashing over `128 MiB` | 32-bit ARX quarter-rounds, stack Merkle reduction |
| `benchmarks/15_regex_nfa` | 29-state Thompson NFA bytecode VM across `400,000` lines | Small state-set simulation, switch dispatch, byte scans |
| `benchmarks/16_mt_mandelbrot` | Multi-threaded `4096x4096` Mandelbrot fractal (16 workers) | Parallel `f64` loops, bit packing, worker scaling |
| `benchmarks/17_mt_matmul` | Multi-threaded `1024x1024` `f64` matrix multiply (16 workers) | Parallel row-strip compute, memory bandwidth |
| `benchmarks/18_mt_raytrace` | Multi-threaded `1024x1024` `4x4` SSAA ray tracer (16 workers) | Parallel FP math, branching, ray intersections |
| `benchmarks/19_mt_blake3` | Multi-threaded BLAKE3 over `256 MiB` (64 tasks, 16 workers) | Parallel ARX hashing, Merkle tree reduction |
| `benchmarks/20_mt_binary_trees` | Multi-threaded binary tree churn (`depth 4..16`, 16 workers) | Multi-threaded allocator and GC throughput |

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

### Install script

Installs `hlbench`, `hlbench-gui`, and `benchmarks/` into `~/.local` (customizable via `PREFIX`) and registers `hlbench-gui` in the user's applications directory:

```sh
curl -fsSL https://raw.githubusercontent.com/hlangdev/hbench/main/scripts/install.sh | sh
```

### Build from source

```sh
make build
make test
make install
```

## Running

Prerequisites on `PATH` (for the full suite): `gcc` (or `clang`), `g++` (or `clang++`), `zig`, `rustc`, `ldc2`, `v`, `go`, `dotnet`, `scalac` (`java`/`scala`), `hlc`, `hvc`, `alien`, `metal`, `sweat`, `blood`, `python3`, `ruby`, and `php` (plus optional `fire` for `01`–`05`).

```sh
# Compile and verify exact RESULT= parity across all default languages
python3 scripts/run.py --check-only

# Run warmup + 5 timed cold-process iterations (median/min/max in ms; supports --json)
python3 scripts/run.py --warmup 1 --runs 5

# Run in-process steady-state iterations (C, H, HV, and Alien)
python3 scripts/run.py --steady --langs c,h,hv,aln --warmup 2 --runs 10

# Run a subset of benchmarks or languages (including optional fire for 01..05)
python3 scripts/run.py --only 01_sieve --langs c,h,blood,metl,swt,fire

# Native hlbench prints mean/sd/p95/ratio/Geomean (interleaved by default; use --grouped for consecutive runs)
hlbench all --compile-time --binary-size --json run.json --csv run.csv --chart charts/ --theme cinema
hlbench all --no-rebuild --baseline run.json

# Generate themed SVG charts from a saved JSON report, or launch the GUI with a preset theme
hlbench chart run.json --out-dir charts/ --theme dark
hlbench gui --theme dark
```

## Fairness & Measurement Notes

- All full-coverage languages implement the same algorithm, constants, PRNG (`SplitMix64`), and workload size for each benchmark; Fire covers `01`–`05`.
- Default release optimization flags per toolchain:
  - **C:** `gcc -O3 -std=c11 -pthread -lm` (or `--cc clang`)
  - **C++:** `g++ -O3 -std=c++20 -pthread -lm` (or `clang++` with `--cc clang`)
  - **Zig:** `zig build-exe -O ReleaseFast`
  - **Rust:** `rustc -C opt-level=3`
  - **D:** `ldc2 -O3 -release -boundscheck=off`
  - **V:** `v -prod`
  - **Go:** `go build`
  - **C#:** Roslyn `csc.dll -optimize+` executed via `dotnet`
  - **Scala:** `scalac -d <out>.jar` executed via `java -cp` (or `scala run --jar`)
  - **H:** `hlc -O3 --no-gc`
  - **HV:** `hvc build`
  - **Alien:** `alien --file bench.aln -O2 --out-elf <out>` (zero-libc native ELF64; emits AVX2/FMA3 by default on x86-64)
  - **Metal:** `metal build <src> --io [--workers] --opt -o <out>` (`--workers` enabled for `_mt_` benchmarks)
  - **Sweat:** `sweat build <src> --release -o <out>`
  - **Blood:** `blood build --release --opt 3 -o <out>`
  - **Python:** `python3 -O` (`.pyc` compiled; `os.fork()` workers for `16`–`20` with `ThreadPoolExecutor` fallback)
  - **Ruby:** `ruby` (`ruby -c` checked; `Process.fork` workers for `16`–`20` with `Thread` fallback)
  - **PHP:** `php -d opcache.enable_cli=1 -d opcache.jit=tracing -d opcache.jit_buffer_size=64M -d memory_limit=-1` (`php -l` checked; `ext-parallel` workers for `16`–`20` with fallback)
  - **Fire:** `fire build <src> -o <out>` (optional; `01`–`05` only)
- Default timings measure full process wall-clock duration and check every run against fixed reference outputs in `benchmarks/expected.json`, so **C# (.NET)**, **Scala (JVM)**, **Python**, **Ruby**, and **PHP** include runtime/VM startup and any JIT compilation on each invocation. Both runners rotate languages in interleaved order by default (`--interleave`; pass `--grouped` to run each language consecutively). `--steady` runs in-process warmup and timed iterations using `CLOCK_MONOTONIC` (currently supported for C, H, HV, and Alien). Native `hlbench` additionally supports `--no-rebuild`, `--compile-time`, `--binary-size`, `--csv`, `--baseline`, and `--chart <dir>` / `hlbench chart` with `--theme <name|path>` (shared `hlgui` presets or custom `.toml`/`.json` themes), reporting sample mean, sample stddev (`sd`), `p95`, ratio vs the first selected language, Linux `/proc/cpuinfo` CPU model, and a `Geomean` summary row; `scripts/run.py` reports median/min/max and supports `--json`, `--chart`, and `--theme`. See [METHODOLOGY.md](METHODOLOGY.md) for measurement boundaries and caveats.
- In `08_binary_trees` and `20_mt_binary_trees`, C, C++, Zig, and H (`@[nogc]` `Heap.alloc`/`Heap.free` under `--no-gc`) manually/RAII allocate and free nodes, Rust and Blood use `Box` ownership, Metal uses a static arena with a free list and explicit stack, Sweat allocates `Box` tree nodes, and HV, Alien, D, V, Go, C#, Scala, Python, Ruby, and PHP rely on garbage collection / reference counting. Interpret those two workloads accordingly rather than as identical memory management.
- These are synthetic microbenchmarks intended to inspect single-threaded and multi-threaded compiler and runtime behavior; real application performance varies by workload, hardware, and toolchain version. Recorded sample tables and version history live in [CHANGELOG.md](CHANGELOG.md).

## License

BSD 3-Clause License (BSD-3-Clause) — see [LICENSE](LICENSE).
