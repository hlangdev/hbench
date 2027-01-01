# Benchmark methodology

hbench compares these implementations on fixed synthetic workloads. Official
published runs (recorded in [`BENCHMARKS.md`](BENCHMARKS.md),
`results/3pass_20lang.json`, and [langbench.org](https://langbench.org)) are
tested on an **AMD Ryzen 9 7950X on Linux (`x86_64`)**. **Synthetic
microbenchmarks are not indicative of real-world application performance.**
Results apply only to the selected compiler versions, flags, machine, and
measurement mode, and do not establish a universal ranking of languages.

## Correctness

`benchmarks/expected.json` stores the reference `RESULT=` line for each workload.
Both runtime runners check selected implementations against that reference,
including single-language runs. Cold-process invocations must print exactly one
nonempty result line. Warmup and timed invocations are checked, and a failed
implementation receives no aggregate timing. Steady sessions check every result.

The references are regression fixtures derived from the existing suite outputs
and checked against full-size C, H, and C# runs. Matching a checksum does not prove
that every internal operation is correct. Changes to workloads require reviewing
the implementation and reference together, rather than accepting a new checksum
automatically. The compile-time runner exits unsuccessfully on output mismatch.

## Measurement modes

The default measures complete process wall time, including allocation, input
generation, output, runtime startup, JIT compilation, and process teardown.
Separate warmup processes warm operating-system caches; they do not warm the JIT
in a later process. Use these results for complete program latency.

`--steady` measures repeated entry-point calls inside one process for C, H, and
HV. Other languages currently have no steady mode. Allocations, setup,
cleanup, and result printing within an entry point remain inside its interval.
Each language runs in a separate session, so steady sessions are not interleaved.
Do not combine steady and process-lifetime measurements into one ranking.

Cold runs interleave languages by default. The first language rotates every
round, and direction reverses after a complete cycle. Every language occupies
every position equally over multiples of the selected language count. `--grouped`
retains consecutive sampling; `--interleave` explicitly selects the default.

The parity invocation counts as the first requested warmup. It still occurs
with `--warmup 0`. JSON records verification and additional warmup counts
separately, along with the measurement boundary and scheduling policy. Python
reports also record the timed execution order. Raw samples are preserved.

## C-Controlled Ranking & Measurement Protocol (`langbench.org`)

Official rankings published on [langbench.org](https://langbench.org) are
tested on an **AMD Ryzen 9 7950X on Linux (`x86_64`)** across all 30 ranked
languages and all 20 workloads:

- **Cold interleaved pass:** 1 interleaved pass × (`1` warmup + `3` timed runs)
  = `3` timed samples per `(language, workload)` cell (`1,800` total timed cold
  samples across 30 languages × 20 workloads).
- **Steady-state runs (`--steady`, separate table):** 3 passes × (`2` warmups +
  `5` timed iterations) = `15` timed samples per cell for C, H, and HV
  (`900` total steady samples). Steady-state timings are never mixed into
  cold-process rankings.
- **Control baseline:** `C (gcc -O3 -std=c23 -pthread -lm)` is anchored at
  `1.000x` (`Score 100.0`) on every workload. For each language `L` and
  workload `w`, `ratio(L, w) = median(L, w) / median(C, w)`.
- **Equal 1/20 geometric mean:** The primary ranking computes the geometric mean
  of `ratio(L, w)` across all 20 workloads (`Score = 100.0 / Ratio`), so every
  workload carries an exact 5% weight regardless of absolute duration. Because
  the geometric mean of ratios is scale-invariant, switching the control
  baseline on `langbench.org` multiplies all ratios by a constant and preserves
  relative order.
- **Transparent alternate views:** `langbench.org` also computes `Compute 18`
  (excluding `08_binary_trees` and `20_mt_binary_trees`), `Balanced 50/50 ST/MT`
  (`sqrt(GM_ST15 * GM_MT5)`), `ST (15)`, and `MT (5)` directly in freestanding
  H WebAssembly (`langbench_core.wasm`), along with each language's `[min–max]`
  spread relative to the active control.
- **Strict equal coverage:** Only languages passing `20/20` exact `RESULT=`
  checksum parity are ranked.
- **Active maintenance requirement:** Every ranked language must run an
  up-to-date stable toolchain and remain under active development. Languages
  that stop receiving updates or go **3 months** without upstream updates are
  automatically removed from the benchmarks.

## Comparable coverage and interpretation

Chart aggregates use only workloads with valid timings for every active
language (languages with at least one valid timing). Declared languages with
zero valid timings are listed as N/A without invalidating the shared set for
active languages. Heatmaps retain the available individual measurements. With
no shared workloads across active languages, aggregates display N/A without
numeric ranks. Native ratios against the first selected language likewise use
complete rows for every language's geometric mean. Coverage counts accompany
charts and the native JSON lists aggregate workloads.

A geometric mean weights each included workload equally, regardless of duration.
Report the workload set and separate single-threaded, parallel, and allocation
results when discussing performance. Ratios and sorted bars are point estimates;
small differences require repeated independent runs and uncertainty analysis.
Neither a five-sample median nor its p95 establishes a significant winner.

## Workload and platform differences

OCaml tree workloads allocate a distinct node at every depth, including leaves,
with default GC behavior. Dynamic languages (Ruby, PHP) may use idiomatic
standard-library primitives where appropriate rather than penalizing interpreter
overhead unnecessarily, while matching identical inputs, algorithms, and checksums.

The tree workloads compare several allocation systems: general heap allocation
(including H's `-O3 --no-gc` builds, which use `Heap.alloc`/`Heap.free`),
ownership, and managed objects (including HV, which runs H's GC inside its
dual-plane sandbox on `08` and `20`). They cannot
isolate compiler arithmetic performance or compare identical memory-management
policies.

Parallel workloads request 16 workers. Fire's `parFor` worker pool caps at
`MAX_THREADS = 8` (vs 16 threads in other ports) and uses flat index-arena
`ByteBuf` storage on `08` and `20`. Dewdrop uses portable scoped
`spawn`/`join` tasks with `DEW_TASK_WORKERS=16` on MT workloads and recursive
checked `Array<U32>` free-list node pools (8 B/node indexed) on `08` and `20`.
Koru 0.2.0 workloads use standalone
`bench.k` sources compiled with `koruc build bench.k -OReleaseFast`. The
compiler generates Zig internally. The tree ports use `std/tree` with
explicit disposal. Earlier published measurements used different sources
and require a fresh run before comparison with these ports. OCaml uses native OCaml 5 domains
(`Domain.spawn`). Ruby runs with `--yjit --yjit-call-threshold=1` when YJIT is
available in the installed Ruby binary, and uses processes where fork is
available and thread fallbacks elsewhere; these have different sharing and
startup costs from native threads. PHP measurements require ext-parallel for the
parallel suite. Standalone PHP programs retain their serial fallback, but the
runners reject that configuration for MT measurements. The suite does not prove
that fallback threads execute CPU work concurrently on every runtime.

Release flags are toolchain defaults, not a normalized instruction-set or safety
configuration. For example, Sweat (`1.3.2`) and Zig (`-O ReleaseFast`) emit
512-bit AVX-512 (`%zmm`) by default on the Ryzen 9 7950X host, Dewdrop (`0.9.0`)
emits 256-bit `x86-64-v3` (AVX2/FMA) by default, C3 (`0.8.7`) emits 256-bit
AVX (`%ymm`, default `--x86cpu=avx1`), and Vx (`0.0.8`) compiles for the host
CPU (no baseline `x86_64` flag; AVX2/AVX-512 where available) and uses cleared
`std::arena::RefArena` arenas on `08` and `20`, while C, C++, H (`--no-gc`), HV,
Rust, and Mach (`8.30.0`) target baseline `x86_64` SSE2. For memory safety,
Rust, Go, C#, F#, Kotlin, Swift, Blood, and Sweat keep bounds checks on, Dewdrop
compiles with `--prove-strict` to formally certify zero-`assume` bounds and
guard elision on safe arrays, while C, C++, C3 (`-O3` implies `--safe=no`), H
(`--no-gc`), D (`-boundscheck=off`), Zig (`-O ReleaseFast`), Mach, and Vx use
unchecked compute indexing.
Publish exact versions and flags, CPU, OS, warmup count, run count, and raw
samples. Use matching hardware and runtime settings, avoid competing jobs, and
repeat complete runs before interpreting small differences. Do not use
correctness-check runs made during other builds as performance measurements.

`--compile-time` in the native runner is one build observation; use
`scripts/bench_compile.py` for repeated compilation samples. Binary sizes exclude
shared runtimes and are not installed deployment sizes. `--no-rebuild` reuses
existing artifacts; the reported current compiler version does not certify
which compiler produced a reused binary.

## Standardized Memory Footprint Benchmark (`scripts/memory_bench.py`)

`hbench` measures standardized peak memory consumption across the same 20 equal
workloads (`01_sieve` through `20_mt_binary_trees`) where **lower Peak RSS is
better**:

- **Exact kernel measurement:** Every child process is launched through a
  minimal native `vfork()` + `execvp()` + `wait4()` probe (`hbench_rss_probe`)
  so the child does not inherit Python's parent `hiwater_rss` on Linux `fork()`.
  The kernel-reported `ru_maxrss` is recorded in KiB (normalized to KiB on
  platforms where `ru_maxrss` is reported in bytes). Peak RSS captures complete
  resident memory for the process, including runtime/VM overhead, static buffers,
  stacks, and heap allocations.
- **Equal work & exact parity:** Every language runs the same binary and flags as
  the timing suite (including `hlc -O3 --no-gc` for H) and must print the exact
  `RESULT=` line from `benchmarks/expected.json` on every measured run.
- **Interleaved sampling:** Each `(language, workload)` cell takes the median
  Peak RSS across 3 interleaved runs (`1,800` total Peak RSS observations across
  30 languages × 20 workloads).
- **C-controlled ratio (lower is better):** `C (gcc -O3)` is anchored at `1.000x`
  (`Score 100.0`) on every workload. For each language `L` and workload `w`,
  `mem_ratio(L, w) = median_rss_kib(L, w) / median_rss_kib(C, w)`, combined via
  equal-weight `1/20` geometric mean (`Score = 100.0 / Ratio`, so higher score
  and lower ratio mean lower memory usage).
- **Transparent scope views:** `langbench.org/memory/` breaks results down into
  `All 20`, `Small Baseline` (`01_sieve`, `02_nbody`, `04_mandelbrot`,
  `12_raytrace` — highlighting runtime/VM baseline footprint), `Heavy Memory`
  (`06_sha256`, `07_hashmap`, `08_binary_trees`, `09_json_parse`, `10_dijkstra`,
  `13_lz77`, `14_blake3`, `19_mt_blake3`, `20_mt_binary_trees`), `ST (15)`, and
  `MT (5)`.
- **Process-tree caveat:** On Linux, `wait4()` `ru_maxrss` reports the maximum
  resident set size of the child process and any waited descendants (for example,
  HV's Broker/Target pair or Ruby's `Process.fork` workers), not the arithmetic
  sum of concurrent child processes.

## Equal-Program Code Conciseness Test (`conciseness/` & `scripts/conciseness.py`)

To compare how much code each language requires to express the exact same
practical program correctly, `hbench` includes a standalone conciseness suite
kept separate from performance timings:

- **Equal program (`conciseness/01_log_report`):** Every language reads the same
  deterministic CSV access log (`input.csv`, 309 lines) from `stdin`, skips blank
  lines and `#` comments, rejects 14 malformed rows across multiple failure modes,
  filters out non-`prod` and `/health` traffic, groups per-service statistics
  (including sorted nearest-rank P95 latency), multi-key sorts services by
  `(errors desc, p95_ms desc, service asc)`, and emits exact byte-for-byte
  compact JSON (`RESULT=...`) matching `expected.txt` (plus JSON string escaping,
  quotes, backslashes, 64-character service names, and comment lines over 4,096
  bytes via `edge_input.csv` and `edge_expected.txt`).
- **Standard idiomatic formatting (no golfing):** Ports must be written in normal
  readable style for each language without semicolon-packing or stripping standard
  newlines/braces. The harness flags lines over 140 characters automatically. No
  external third-party packages are permitted.
- **Metrics reported:**
  - **SLOC (primary rank):** Non-blank source lines remaining after stripping
    language-specific line and block comments (preserving string and character
    literals).
  - **Non-whitespace bytes:** UTF-8 byte count of comment-stripped code excluding
    ASCII whitespace, eliminating brace-placement differences.
  - **Lexical tokens:** Language-neutral token count on comment-stripped source,
    eliminating identifier-length differences.
  - **Raw lines:** Total line count (`wc -l`) reported for transparency.
- **Runtime note:** Conciseness tests measure correctness and code size only, not
  execution speed. H compiles with standard `hlc -O2` (idiomatic stdlib) for the
  conciseness suite, whereas all speed and memory benchmarks continue to use
  `hlc -O3 --no-gc`.
