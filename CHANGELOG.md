# Changelog

All notable changes and recorded benchmark samples for `hbench` are documented in this file.

## [Unreleased]

### Added
- **Vx (`vx`) benchmark ports (`20/20`) and conciseness port:** Added `benchmarks/*/bench.vx` across all 20 workloads with `20/20` exact `RESULT=` parity, and `conciseness/01_log_report/prog.vx` (165 SLOC, exact `expected.txt` parity). Vx builds with `vxc -O3 -c` from the Vx checkout (`VX_ROOT`, default `~/Vx`; `VXC`, `VX_RUNTIME`, and `VX_LLVM_BIN` override the compiler, the folder of `libvx_std_core.a`, and the LLVM bin dir) and links `libvx_std_core.a -lm -lpthread -ldl`. `vxc` targets the host CPU by default (AVX2/AVX-512 on current x86_64), unlike the baseline-x86_64 C control. Ports keep each workload's algorithm, constants, and reduction order and use explicit SIMD vectors across independent lanes (pixels, rays, chunks, pair distances), `RefArena`s cleared after each tree in `08`/`20`, and unchecked indexing in hot loops. MT workloads use `std::sync::jobs::run_jobs` with 16 jobs. Wired `vx` into `scripts/run.py`, `scripts/memory_bench.py`, `scripts/conciseness.py` (`//` comments), `scripts/chart.py`, `scripts/build_site_data.py`, `src/runner.hln`, `src/chart.hln`, `src/main.hln`, `src/levenshtein.hln` (`21x21 = 441` matrices, `210` MST edge slots, `20` MST edges, `20x21 = 420` source files), `src/gui.hln`, `site/src/components/LangIcon.astro`, `site/public/logos/vx.svg`, `THIRD_PARTY_NOTICES.txt`, and `tests/{runner_test,levenshtein_test,gui_test}.hln` and `tests/test_harness.py`.
  - **Local sample (not an official ranking):** Intel Xeon 6975P-C, Linux `x86_64`, cold interleaved, 1 warmup + 5 timed runs, `gcc`/`g++` 15.2.0, `rustc` 1.98.1, `vxc` 0.0.7 (`e647c8ca1`). Vx median vs C median: `01_sieve` 142.9 vs 140.6 ms, `02_nbody` 584.9 vs 993.5, `03_matmul` 23.0 vs 25.9, `04_mandelbrot` 90.0 vs 972.3, `05_quicksort` 137.6 vs 142.2, `06_sha256` 370.3 vs 424.3, `07_hashmap` 184.5 vs 186.6, `08_binary_trees` 42.1 vs 270.0, `09_json_parse` 14.2 vs 15.8, `10_dijkstra` 134.7 vs 147.6, `11_fft` 57.6 vs 102.1, `12_raytrace` 6.0 vs 17.9, `13_lz77` 57.7 vs 55.5, `14_blake3` 28.0 vs 159.3, `15_regex_nfa` 362.0 vs 454.7, `16_mt_mandelbrot` 59.0 vs 283.9, `17_mt_matmul` 45.0 vs 42.5, `18_mt_raytrace` 27.6 vs 105.8, `19_mt_blake3` 11.0 vs 37.8, `20_mt_binary_trees` 10.4 vs 128.3.

## [0.6.1] - 2026-12-29

### Added
- **Standardized Peak RSS memory benchmark (`scripts/memory_bench.py`, `results/memory_20lang.json`, `langbench.org/memory/`, `GET /api/memory`):** Measures exact kernel-reported Peak Resident Set Size (`ru_maxrss` in KiB) across all 20 languages and 20 equal workloads using a minimal native `vfork()` + `execvp()` + `wait4()` probe (avoiding Linux Python `fork()` `hiwater_rss` inheritance) across 3 interleaved runs per cell (`1,200` Peak RSS observations) with exact `RESULT=` parity verification on every run. Anchored to `C (gcc -O3)` at `1.000x` (`Score 100.0`), where lower Peak RSS is better, with All 20, Small Baseline (4), Heavy Memory (9), ST (15), and MT (5) scope views plus a full 20×20 Peak RSS matrix.
  - **20-Language Peak RSS Summary (`AMD Ryzen 9 7950X`, Linux `x86_64`, 3 interleaved runs/cell, lower is better):** `#1 Metal (0.725x, Score 137.9, med 5,014 KiB)`, `#2 Koru (0.931x, 107.5)`, `#3 C (1.000x, 100.0, med 6,372 KiB)`, `#4 Sweat (1.007x, 99.3)`, `#5 H --no-gc (1.021x, 97.9, med 6,488 KiB)`, `#6 Zig (1.046x, 95.6)`, `#7 Fire (1.073x, 93.2)`, `#8 Blood (1.095x, 91.3)`, `#9 Rust (1.179x, 84.8)`, `#10 HV (1.190x, 84.0)`, `#11 C++ (1.362x, 73.4)`, `#12 D (1.419x, 70.5)`, `#13 V (1.540x, 64.9)`, `#14 Go (2.403x, 41.6)`, `#15 Alien (2.613x, 38.3)`, `#16 OCaml (2.649x, 37.7)`, `#17 Ruby (4.557x, 21.9)`, `#18 C# (6.622x, 15.1)`, `#19 Scala (14.681x, 6.8)`, `#20 PHP (25.919x, 3.9)`.
- **Equal-program code conciseness suite (`conciseness/01_log_report/`, `scripts/conciseness.py`, `results/conciseness.json`, `langbench.org/conciseness/`, `GET /api/conciseness`):** Implemented a practical CSV service log analyzer and compact JSON report generator (`input.csv`, 309 lines on `stdin`; `expected.txt` exact byte-for-byte parity) across all 20 languages using clean idiomatic formatting (no golfing, anti-golf max line-length check <= 140 chars, stdlib only). Ranks languages by comment-stripped non-blank SLOC alongside non-whitespace bytes, lexical tokens, and raw lines (`#1 Ruby 65 SLOC / 434 tokens`, `#2 PHP 81`, `#3 C# 87`, `#4 D 88`, `#5 Scala 92`, `#6 C++ 99`, `#7 OCaml 100`, `#8 Rust 117`, `#9 Fire 118`, `#10 Go 125`, `#11 C 128`, `#12 Koru 130`, `#13 Zig 133`, `#14 V 138`, `#15 Alien 146`, `#16 H 167 SLOC / 847 tokens`, `#17 HV 171 SLOC / 943 tokens`, `#18 Blood 182`, `#19 Sweat 251`, `#20 Metal 328`).
- **Windows PowerShell installer (`scripts/install.ps1`):** Added PowerShell installation (`irm https://raw.githubusercontent.com/hlangdev/hbench/main/scripts/install.ps1 | iex` and `.\scripts\install.ps1 -Local`) building and installing `hlbench.exe`, `hlbench-gui.exe`, `benchmarks/`, and `conciseness/`, adding `bin` to the user `PATH`, and creating a Start Menu shortcut.
- **Directional cross-document page transitions (`site/src/layouts/Base.astro`, `site/src/styles/global.css`):** Added `@view-transition` navigation with `<link rel="expect" href="#main-content" blocking="render">`, render-blocking theme and `pagereveal`/`pageswap` directional type setup (`nav-forward`, `nav-backward`, `drill-in`, `drill-out`), gliding active nav pill, GPU-composited fallback entrance animation, and `prefers-reduced-motion` support.
- **Structured workload metadata (`benchmarks/workloads.json`):** Extracted workload descriptions from `README.md` into `benchmarks/workloads.json` so `scripts/build_site_data.py` reads structured JSON directly.
- Added a logo/trademark ownership and non-endorsement disclaimer to the shared `langbench.org` footer (`site/src/layouts/Base.astro`, `site/src/styles/global.css`) and `THIRD_PARTY_NOTICES.txt`.

### Changed
- **Cloudflare Workers Builds auto-deploy & CI verification:** Configured Cloudflare Workers Builds on `langbench` (`hlangdev/hbench`) to run `python3 scripts/build_site_data.py && npm --prefix site ci && npm --prefix site run build` before `npx wrangler deploy` (and previews), and converted `.github/workflows/deploy-site.yml` into a build-verification CI workflow.
- **Static `README.md`:** Cleaned up [README.md](README.md) to remain permanently static without hardcoded language counts, enumerated language lists, or per-language flag tables, and added the Windows PowerShell install section.
- **Documentation & tests:** Updated [METHODOLOGY.md](METHODOLOGY.md), `site/src/pages/methodology.astro`, [CONTRIBUTING.md](CONTRIBUTING.md) (including Windows PowerShell steps), `site/src/pages/submit.astro`, `site/src/pages/languages/[id].astro`, [AGENTS.md](AGENTS.md), `Makefile`, `scripts/install.sh`, and `tests/test_harness.py`. Bumped `hlbench` and `hlbench-gui` to `0.6.1`.

## [0.6.0] - 2026-12-29

### Added
- **Worker security hardening (`langbench.org`):** Routed all `langbench.org` responses through `site/worker/index.js` (`run_worker_first: true`) to attach `Strict-Transport-Security`, `Content-Security-Policy` (page, SVG, and API policies), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Cross-Origin-Opener-Policy`, added a 64-entry cap on `POST /api/verify-parity`, and added top-level error handling.
- **Open benchmark website (`site/`, `langbench.org`, Build `12-29-26`) with Astro, freestanding H WebAssembly, and Cloudflare Workers:** Added a static multi-page Astro site (`site/src/{components/LangIcon.astro,layouts,pages,styles}/`, pre-rendering `/` rankings with C as the default `1.000x` / `100.0` control and official verbatim logos for all 20 languages under `site/public/logos/` attributed in `THIRD_PARTY_NOTICES.txt`, `/methodology/`, `/workloads/`, `/submit/`, 20 `/languages/<id>/` pages, 20 `/workloads/<id>/` pages, and `/404.html`), a freestanding `@[nogc]` H WebAssembly scoring and parity engine (`site/src/wasm/langbench_core.hln` compiled via `hlc --target wasm32-unknown-unknown --no-gc --freestanding -O3` to `site/public/wasm/langbench_core.wasm`), a Cloudflare Worker JSON API (`site/worker/index.js`, `wrangler.jsonc`, `.github/workflows/deploy-site.yml`), a verified 3-pass 20-language cold + steady-state dataset (`results/3pass_20lang.json`, Build `12-29-26`, tested on AMD Ryzen 9 7950X on Linux `x86_64`), `scripts/build_site_data.py`, standardized language-submission rules in [CONTRIBUTING.md](CONTRIBUTING.md), and GitHub Issue Forms (`.github/ISSUE_TEMPLATE/{add-language.yml,config.yml}`). Supports equal-weight All-20, Compute-18, Balanced 50/50 ST/MT, ST-15, and MT-5 ranking views, full dynamic Control baseline rebasing (including per-pass 3-pass spread recalculation in H WASM), runtime tier filters, H WASM `RESULT=` parity verification (`POST /api/verify-parity`), standardized GitHub language submission issue flow, and read-only JSON endpoints (`/api/health`, `/api/results`, `/api/languages`, `/api/workloads`, `/api/expected`). Also enforced `umask 077` and `chmod -R go-rwx` on Blood staging directories in `src/runner.hln` and `scripts/run.py` for Blood `0.0.26` `k2-cache` permission checks.
- Added [CONTRIBUTING.md](CONTRIBUTING.md) and a **Contributing** section in [README.md](README.md) documenting build/test commands, `RESULT=` parity checks, language/workload integration steps, the BSD-3-Clause contribution notice, and PR guidelines.
- **Experimental Koru (`koru`) benchmark ports (`20/20`, `experimental/koru` branch):** Added provisional `benchmarks/*/bench.kz` ports (`~tor` + `~proc ...|zig`, staged under `build/koru_<bench>/`, compiled via `koruc -OReleaseFast` with `KORU_ZIG` targeting Zig `0.15.2`) across all 20 workloads with `20/20` exact `RESULT=` parity (`koruc 0.1.7`, `80c22da`). Kept on `experimental/koru` so upstream Koru maintainers can integrate or replace them with their own implementations. Wired `koru` into `scripts/run.py`, `scripts/chart.py`, `src/runner.hln`, `src/chart.hln`, `src/main.hln`, `src/levenshtein.hln` (`20x20 = 400` matrices, `190` MST edge slots, `19` MST edges, `20x20 = 400` source files), `src/gui.hln`, and `tests/{runner_test,levenshtein_test,test_harness.py}`.
- **Fire (`fire`) benchmark ports (`20/20`) and 19-language suite wiring:** Completed Fire coverage across all 20 workloads by rewriting `benchmarks/01_sieve/bench.fire` with native `Bit.*` operations (resolving a Z3 proof timeout) and adding `benchmarks/06_sha256/bench.fire` through `benchmarks/20_mt_binary_trees/bench.fire` (keeping `02_nbody`–`05_quicksort` and Blood intact). Verified `20/20` exact `RESULT=` parity against `benchmarks/expected.json` via `hlbench check --langs fire` (`fire 0.0.3.12`, Linux `x86_64`, `fire build --fast`). Port details and Fire `0.0.3.12` limits: flat index arenas in `08_binary_trees` and `20_mt_binary_trees` (no recursive heap pointers), pre-sized 4M-slot open-addressing table (`100,663,296` bytes) in `07_hashmap`, iterative stack-based parser in `09_json_parse` (no mutual recursion), pure `f64` 12-term Taylor `cos`/`sin` in `11_fft` (no trig in `Float.*`), and `parFor` workers on `16`–`20` capped at `MAX_THREADS = 8` in Fire `0.0.3.12` `runtime/heap.c` (vs 16 threads in other ports). Wired `fire` into default `--langs` with `--fast` (`src/runner.hln`, `scripts/run.py`), updated the interactive menu banner to 19 languages (`src/main.hln`), expanded the Levenshtein engine and GUI to 19 languages (`src/levenshtein.hln`, `src/gui.hln`: `19x19 = 361` matrices, `171` MST edge slots, `18` MST edges, `20x19 = 380` source files, `--` line comment stripping for Fire), and updated `tests/runner_test.hln`, `tests/levenshtein_test.hln`, `tests/gui_test.hln`, and `tests/test_harness.py`.
- Chart generator (`hlbench chart`, `hlbench --chart`, `scripts/chart.py`, `scripts/run.py`): Added `--theme <name|path>` supporting all 17 shared `hlgui` `ThemePack` GUI presets (including `h-daylight`, `h-obsidian`, `hv-daylight`, `hv-midnight`, `h-wave`, `h-workbench`, and all 11 legacy presets) and custom `.toml`/`.json` theme files, updated H (`#ea4335`) and HV (`#1a73e8`) brand chart colors, and defaulted charts to `h-obsidian` when available (`src/chart.hln`, `src/main.hln`, `src/runner.hln`, `scripts/chart.py`, `scripts/run.py`).
- Native GUI (`hlbench gui` / `hlbench-gui`): Added `--theme <name>` CLI option and live header theme cycling across all available `hlgui` presets (defaulting to `h-obsidian` / `h-daylight` when running against 17-preset `hlgui`, falling back cleanly on 11-preset lockfiles), with theme-driven graph canvas background and corner radius (`src/gui.hln`, `src/main.hln`, `src/gui_main.hln`).

### Fixed
- **Blood `0.0.26` store directory permissions:** Enforced `0700` permissions on Blood staging and `.blood/store` directories in `scripts/run.py` and `src/runner.hln` to satisfy Blood `0.0.26`'s store-ownership check.

### Changed
- Replaced Python (`py`, `benchmarks/*/bench.py`) with **OCaml (`ocaml`, `benchmarks/*/bench.ml`, `20/20`)** compiled via `ocamlopt -O2 -nodynlink` (staged in `build/` so `.cmi`/`.cmx`/`.o` artifacts stay out of `benchmarks/`) using OCaml 5 `Domain.spawn` for multi-threaded workloads (`16`–`20`), updating `src/runner.hln`, `src/chart.hln`, `src/levenshtein.hln` (nested `(* ... *)` comments and `'a` type-variable handling), `src/gui.hln`, `src/main.hln`, `scripts/run.py`, `scripts/chart.py`, `METHODOLOGY.md`, and test suites.
- Auto-detect Ruby YJIT support in `src/runner.hln` and `scripts/run.py`, running `ruby --yjit --yjit-call-threshold=1` when YJIT is enabled in the installed Ruby binary (with fallback to plain `ruby` on builds without YJIT).
- Converted all 20 H benchmarks (`benchmarks/*/bench.hln`) to pure `@[nogc]` H using `std/arena_util`, `Heap.alloc`/`Heap.free` (for binary trees), `struct MinHeap` (for Dijkstra), and OS threads (`pthread_create` / Win32 `CreateThread`), and updated both `src/runner.hln` and `scripts/run.py` to compile H workloads (cold and `--steady`) with `hlc -O3 --no-gc`.
- Check runtime results against fixed reference outputs (`benchmarks/expected.json`), including single-language runs, rejecting missing or duplicate `RESULT=` lines and checking additional warmup results as well as timed results.
- Rotate interleaved cold-process timing order by default in both runners (`--interleave`); retain consecutive sampling through `--grouped`. Record the measurement boundary, verification and additional warmup counts, and scheduling policy in JSON.
- Calculate chart geometric-mean aggregates on workloads shared by every active language, retain individual heatmap measurements, list zero-coverage compilers as `N/A` without poisoning active aggregates, and display `N/A` without numeric ranks when no shared workload exists. Native baseline aggregates also use complete rows across all selected languages.
- Require `ext-parallel` for PHP MT measurements while retaining standalone serial fallbacks. Discover `.NET` SDK roots through `dotnet --list-sdks` and report compilation setup failures cleanly.
- Fail compile-time comparisons on output mismatches and retain raw compilation samples (`samples_ms`). Document measurement boundaries and caveats in [METHODOLOGY.md](METHODOLOGY.md).

### Full 18-Language Interleaved Run (`hlbench`, Linux `x86_64`, 20 benchmarks)

Recorded with `hlbench all --interleave --warmup 1 --runs 5 --compile-time --binary-size` (`1` warmup + `5` interleaved timed runs; `20/20` exact `RESULT=` parity across all 18 languages) on Linux `x86_64` (`AMD Ryzen 9 7950X 16-Core Processor`). Compilers: `gcc (Debian 14.2.0-19) 14.2.0`, `g++ (Debian 14.2.0-19) 14.2.0`, `zig 0.17.1`, `rustc 1.101.0 (4fe83d837 2026-12-22)`, `LDC 1.43.0`, `V 0.5.3 c5e0272`, `go1.27.5 linux/amd64`, `.NET 11.0.101`, `hlc 0.5.3` (`--no-gc`), `hvc 0.0.4`, `alien`, `metal x86_64`, `sweat 1.2.4`, `blood 0.0.22`, `scalac 3.10.1`, `ocamlopt 5.3.0`, `ruby 4.0.10 (+YJIT +PRISM)`, `PHP 8.6.0 (cli, ZTS, OPcache tracing JIT + ext-parallel)`.

| Rank | Language | vs Fastest (All 20) | vs C (All 20) | vs C ST (`01`–`15`) | vs C MT (`16`–`20`) | Fastest in Row | Median Compile | Median Size |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **H (`hlc --no-gc`)** | **`1.282x`** | **`0.989x`** | `0.999x` | `0.959x` | 3 | `97.7 ms` | `26.4 KiB` |
| 2 | C (`gcc`) | `1.296x` | `1.000x` | `1.000x` | `1.000x` | 3 | `60.2 ms` | `15.9 KiB` |
| 3 | **HV (`hvc`)** | **`1.310x`** | `1.011x` | `0.969x` | `1.150x` | 0 | `89.8 ms` | `247.4 KiB` |
| 4 | Zig (`zig`) | `1.312x` | `1.012x` | `1.045x` | `0.920x` | 3 | `8351.6 ms` | `3972.9 KiB` |
| 5 | Rust (`rustc`) | `1.345x` | `1.038x` | `1.022x` | `1.089x` | 0 | `85.2 ms` | `4503.2 KiB` |
| 6 | Blood (`blood`) | `1.350x` | `1.041x` | `1.031x` | `1.075x` | 3 | `1195.9 ms` | `112.6 KiB` |
| 7 | C++ (`g++`) | `1.360x` | `1.050x` | `1.057x` | `1.028x` | 0 | `208.0 ms` | `16.9 KiB` |
| 8 | D (`ldc2`) | `1.686x` | `1.301x` | `1.042x` | `2.534x` | 2 | `101.6 ms` | `627.9 KiB` |
| 9 | V (`v -prod`) | `1.692x` | `1.306x` | `1.244x` | `1.510x` | 0 | `200.1 ms` | `792.8 KiB` |
| 10 | Alien (`alien`) | `1.715x` | `1.323x` | `1.399x` | `1.121x` | 6 | `53.6 ms` | `91.0 KiB` |
| 11 | Go (`go`) | `1.885x` | `1.455x` | `1.406x` | `1.613x` | 0 | `80.6 ms` | `2310.6 KiB` |
| 12 | OCaml (`ocamlopt`) | `2.864x` | `2.210x` | `2.158x` | `2.374x` | 0 | `86.5 ms` | `1241.3 KiB` |
| 13 | C# (`.NET`) | `3.375x` | `2.605x` | `2.215x` | `4.234x` | 0 | `358.8 ms` | `5.5 KiB` |
| 14 | Scala (`scalac`) | `3.839x` | `2.963x` | `2.441x` | `5.294x` | 0 | `1159.7 ms` | `7.5 KiB` |
| 15 | Sweat (`sweat`) | `3.948x` | `3.047x` | `2.694x` | `4.409x` | 0 | `6.5 ms` | `16.1 KiB` |
| 16 | Metal (`metal`) | `4.763x` | `3.676x` | `3.522x` | `4.177x` | 0 | `1.3 ms` | `6.4 KiB` |
| 17 | PHP (`php`) | `9.180x` | `7.084x` | `6.966x` | `7.452x` | 0 | `44.1 ms` | `3.8 KiB` |
| 18 | Ruby (`ruby +YJIT`) | `45.503x` | `35.116x` | `36.887x` | `30.297x` | 0 | `4.7 ms` | `2.6 KiB` |

## [0.5.0] - 2026-12-23

### Added / Changed
- **C++ (`cpp`), Scala (`scala`), Python (`py`), Ruby (`rb`), and PHP (`php`) benchmark ports (`20/20` each):** Added 100 standalone implementations (`benchmarks/*/bench.{cpp,scala,py,rb,php}`) across all 20 benchmarks (C++20 with `std::thread`, Scala 3 with `java.lang.Thread` and direct JVM classpath execution, pure Python 3 with `os.fork()`/`os.pipe()` workers and `ThreadPoolExecutor` fallback, pure Ruby 3 with `Process.fork`/`IO.pipe` workers and `Thread` fallback, and pure PHP 8 with OPcache tracing JIT and `ext-parallel` 16-worker execution). Verified 20/20 exact `RESULT=` parity against C for C++ (`g++ 14.2.0`), Scala (`scalac 3.10.1` / OpenJDK `25`), Python (`3.13.5`), Ruby (`3.3.14`), and PHP (`8.6.0 ZTS`). Wired all five languages into native `hlbench` (`src/runner.hln`, `src/main.hln`, `src/chart.hln`), `scripts/run.py`, `scripts/chart.py`, the 18-language Levenshtein engine and GUI (`src/levenshtein.hln`, `src/gui.hln`, expanding matrices to `18x18 = 324` and MST edge buffers to `153`, `20x18 = 360` files), `README.md`, and test suites (`tests/gui_test.hln`, `tests/levenshtein_test.hln`, `tests/runner_test.hln`, `tests/test_harness.py`).
- **Built-in SVG chart generator (`hlbench chart` & `scripts/chart.py`):** Added pure-H zero-dependency SVG chart generation (`src/chart.hln`, invoked via `hlbench chart <results.json> [--out-dir <dir>] [--title <text>]` or `--chart <dir>` on run commands) plus `scripts/chart.py` (stdlib SVG output, optional `--png` via `pycairo`) and `--chart <dir>` on `scripts/run.py`. Both read `hlbench --json` and `scripts/run.py --json` reports and write `hbench_geomean.svg`, `hbench_heatmap.svg`, and `index.html`.
- **Blood (`blood`) benchmark ports (`20/20`):** Added standalone Blood implementations (`benchmarks/01_sieve/bench.blood` .. `benchmarks/20_mt_binary_trees/bench.blood`, using `std.tasks.PoolTasks` for `16`–`20`, built with `blood build --release --opt 3`) verified 20/20 exact `RESULT=` parity against C under `blood 0.0.19`. Wired `blood` into `scripts/run.py`, native `hlbench` (`src/runner.hln`, `src/main.hln`), the 13-language Levenshtein engine and GUI (`src/levenshtein.hln`, `src/gui.hln`, expanding matrix arrays to `13x13 = 169` and MST edge buffers to `78`), and test suites (`tests/gui_test.hln`, `tests/levenshtein_test.hln`, `tests/runner_test.hln`, `tests/test_harness.py`).

## [0.4.0] - 2026-12-19

### Added / Changed
- **Metal (`metl`) and Sweat (`swt`) benchmark ports (`20/20`):** Added Metal (`benchmarks/01_sieve/bench.metl` .. `benchmarks/20_mt_binary_trees/bench.metl`, built with `metal build <src> --io [--workers] --opt -o <out>`) and Sweat (`benchmarks/01_sieve/bench.swt` .. `benchmarks/20_mt_binary_trees/bench.swt`, built with `sweat build <src> --release -o <out>`) implementations across all 20 benchmarks. Updated default `--langs` in both native `hlbench` (`src/runner.hln`, `src/main.hln`) and `scripts/run.py` to `c,zig,rs,d,v,go,cs,h,aln,metl,swt`.
- **Optional Fire (`fire`) benchmark ports (`5/20`):** Added Fire implementations for `01_sieve` through `05_quicksort` (`benchmarks/01_sieve/bench.fire` .. `benchmarks/05_quicksort/bench.fire`, built with `fire build <src> -o <out>`). Fire is selectable via `--langs fire` and is not part of the default 11-language list or the Levenshtein/GUI dataset.
- **11-language Levenshtein engine and GUI:** Expanded `src/levenshtein.hln` and `src/gui.hln` from 9 to 11 languages (`20x11 = 220` source files, `11x11` distance matrix, `10` MST edges), adding `#` and `//` comment stripping for `metl` and `//` and `/* */` stripping for `swt`. Updated `tests/levenshtein_test.hln` and `tests/runner_test.hln`.
- **Expanded native `hlbench` CLI flags, stats, and export options (`src/runner.hln`, `src/main.hln`):**
  - Added `--interleave` (round-robin timed runs across languages), `--no-rebuild` (reuse existing binaries in `build/`), `--compile-time` (measure and print per-language compile time in ms), `--binary-size` (print emitted binary size in KiB, using `.dll` for C#), `--json <path>` (export metadata, compilers, summary stats, raw samples, and geomeans), `--csv <path>` (export summary statistics CSV), and `--baseline <old.json>` (show percentage delta vs a prior `--json` report).
  - Added sample mean, sample standard deviation (`sd`, `n-1`), linearly interpolated 95th percentile (`p95`), per-benchmark ratio vs the first selected language, and a `Geomean (vs <base_lang>)` summary row.
  - Added Linux `/proc/cpuinfo` `model name` CPU detection in run headers and JSON exports, and set Metal's version label in `hlbench` to `metal x86_64 (no --version flag)` (`scripts/run.py` runs `metal --help`).
  - These flags, statistics, CSV/baseline exports, CPU detection, and geomean summaries are in native `hlbench` only; `scripts/run.py` retains `--json` and median/min/max reporting.
- **Steady-state in-process runtime (`--steady`):** Added `--steady` to `scripts/run.py` and native `hlbench` (`src/runner.hln`, `src/main.hln`) for C, H, and Alien, wrapping each benchmark's entry point in `build/` without modifying benchmark sources (preserving Levenshtein distance purity) and measuring each iteration with `CLOCK_MONOTONIC` behind non-inlining call barriers while verifying `RESULT=` determinism on every iteration.
- **Replaced C3 with Zig (`zig`):** Removed all 20 `bench.c3` implementations and added all 20 idiomatic Zig implementations (`benchmarks/01_sieve/bench.zig` .. `benchmarks/20_mt_binary_trees/bench.zig`, compiled with `zig build-exe -O ReleaseFast`, verified 20/20 exact `RESULT=` parity against C under Zig `0.17.1`), updating `scripts/run.py`, `src/runner.hln`, `src/main.hln`, `src/levenshtein.hln`, and test suites.
- **Organization migration (`hlangdev`):** Updated repository, Homebrew tap (`hlangdev/hlang`), installer, and `hllibs` dependency URLs (`h.toml`, `h.lock` bumped to `hlangdev/hllibs v0.5.0`) and updated `README.md` to a static, neutral project overview.

### Full 11-Language Interleaved Run (`hlbench`, Linux `x86_64`, 20 benchmarks)

Recorded with `hlbench all --langs c,zig,rs,d,v,go,cs,h,aln,metl,swt --interleave --warmup 1 --runs 5 --compile-time --binary-size` (`1` warmup + `5` interleaved timed runs; `20/20` exact `RESULT=` parity) on Linux `7.3.4+deb13-amd64` `x86_64` (`AMD Ryzen 9 7950X 16-Core Processor`). Compilers: `gcc (Debian 14.2.0-19) 14.2.0`, `zig 0.17.1`, `rustc 1.100.1 (20ddd0171 2026-11-25)`, `LDC 1.43.0`, `V 0.5.3 c5e0272`, `go1.27.5 linux/amd64`, `.NET 10.0.405`, `hlc 0.5.0` (`ce653bf`), `alien`, `metal x86_64`, `sweat 1.1.2`.

| Rank | Language | All 20 Geomean | ST (`01`–`15`) | MT (`16`–`20`) | Fastest in Row | Median Compile | Median Size |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Zig (`zig`) | `0.987x` | `1.024x` | `0.882x` | 4 | `8094.9 ms` | `3972.9 KiB` |
| 2 | **H (`hlc`)** | **`0.990x`** | `0.956x` | `1.100x` | 1 | `55.0 ms` | `120.2 KiB` |
| 3 | C (`gcc`) | `1.000x` | `1.000x` | `1.000x` | 3 | `56.9 ms` | `15.9 KiB` |
| 4 | Rust (`rustc`) | `1.043x` | `1.029x` | `1.085x` | 1 | `82.6 ms` | `4391.4 KiB` |
| 5 | D (`ldc2`) | `1.301x` | `1.042x` | `2.530x` | 2 | `98.1 ms` | `627.9 KiB` |
| 6 | V (`v -prod`) | `1.302x` | `1.230x` | `1.544x` | 2 | `146.1 ms` | `792.8 KiB` |
| 7 | Go (`go`) | `1.497x` | `1.437x` | `1.694x` | 0 | `73.6 ms` | `2310.6 KiB` |
| 8 | Alien (`alien`) | `1.548x` | `1.511x` | `1.663x` | 6 | `48.4 ms` | `89.1 KiB` |
| 9 | C# (`.NET`) | `2.640x` | `2.237x` | `4.338x` | 0 | `357.1 ms` | `5.5 KiB` |
| 10 | Sweat (`sweat`) | `3.554x` | `2.818x` | `7.133x` | 0 | `7.9 ms` | `17.5 KiB` |
| 11 | Metal (`metal`) | `3.739x` | `3.531x` | `4.439x` | 1 | `1.1 ms` | `6.4 KiB` |

Note: C# binary size is managed IL `.dll` only (excludes .NET runtime); Metal uses static arenas/free-lists on `08_binary_trees` and `20_mt_binary_trees`.

### Steady-State Sample Run (C vs H vs Alien, Linux x86_64, 20 benchmarks, 2 passes)

Recorded across 2 independent passes of `python3 scripts/run.py --steady --langs c,h,aln --warmup 2 --runs 10` (`2` in-process warmup + `10` timed in-process runs per pass = `20` timed samples per language per benchmark; `20/20` exact `RESULT=` parity across all 1,200 timed iterations; values are combined 20-sample medians in milliseconds) on Linux `7.3.4+deb13-amd64` `x86_64` (AMD Ryzen 9 7950X, 16 cores / 32 threads). Compilers: `gcc (Debian 14.2.0-19) 14.2.0` (`-O3 -std=c11 -pthread -lm`), `hlc 0.5.0` (`-O3`), and `alien` git `bdce9247` (`-O2 --out-elf`). Overall geometric mean vs C (`1.00x`): H `1.00x` (ST `0.92x`, MT `1.28x`), C `1.00x`, Alien `1.53x` (ST `1.50x`, MT `1.64x`). Head-to-head: H wins `13/20` vs Alien (`1.53x` faster geomean) and `13/20` vs C.

| Benchmark | C (`gcc`) | **H (`hlc`)** | Alien (`alien`) | H / C | Alien / H |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `01_sieve` | 80.11 ms | **64.63 ms** | 110.73 ms | 0.81x | 1.71x |
| `02_nbody` | 833.90 ms | 742.71 ms | **499.22 ms** | 0.89x | 0.67x |
| `03_matmul` | 16.78 ms | 16.51 ms | **13.88 ms** | 0.98x | 0.84x |
| `04_mandelbrot` | 763.78 ms | 814.81 ms | **737.50 ms** | 1.07x | 0.91x |
| `05_quicksort` | 85.15 ms | **82.92 ms** | 207.96 ms | 0.97x | 2.51x |
| `06_sha256` | **274.18 ms** | 322.78 ms | 1074.49 ms | 1.18x | 3.33x |
| `07_hashmap` | **105.93 ms** | 107.48 ms | 398.43 ms | 1.01x | 3.71x |
| `08_binary_trees` | 146.51 ms | 80.59 ms | **37.73 ms** | 0.55x | 0.47x |
| `09_json_parse` | 7.91 ms | **7.52 ms** | 25.61 ms | 0.95x | 3.41x |
| `10_dijkstra` | 83.00 ms | **82.07 ms** | 88.14 ms | 0.99x | 1.07x |
| `11_fft` | 78.48 ms | 65.02 ms | **60.32 ms** | 0.83x | 0.93x |
| `12_raytrace` | 15.43 ms | **14.42 ms** | 25.25 ms | 0.93x | 1.75x |
| `13_lz77` | 31.02 ms | **30.98 ms** | 55.15 ms | 1.00x | 1.78x |
| `14_blake3` | **123.65 ms** | 134.66 ms | 561.05 ms | 1.09x | 4.17x |
| `15_regex_nfa` | 377.12 ms | **294.87 ms** | 773.40 ms | 0.78x | 2.62x |
| `16_mt_mandelbrot` | 205.34 ms | 218.06 ms | **201.11 ms** | 1.06x | 0.92x |
| `17_mt_matmul` | 16.54 ms | **13.52 ms** | 16.23 ms | 0.82x | 1.20x |
| `18_mt_raytrace` | 66.70 ms | **64.33 ms** | 259.36 ms | 0.96x | 4.03x |
| `19_mt_blake3` | **17.76 ms** | 21.94 ms | 89.95 ms | 1.24x | 4.10x |
| `20_mt_binary_trees` | 37.59 ms | 127.16 ms | **23.64 ms** | 3.38x | 0.19x |

### Full-Suite Sample Run (All 9 Languages, Linux x86_64, 20 benchmarks × 9 languages, 2 passes)

Recorded across 2 independent passes of `python3 scripts/run.py --langs c,c3,rs,d,v,go,cs,h,aln --warmup 1 --runs 5` (`1` warmup + `5` timed runs per pass = `10` timed samples per language per benchmark; `20/20` exact 9-way `RESULT=` parity; values are combined 10-sample medians in milliseconds) on Linux `7.3.4+deb13-amd64` `x86_64` (AMD Ryzen 9 7950X, 16 cores / 32 threads). Compilers: `gcc (Debian 14.2.0-19) 14.2.0` (`-O3 -std=c11 -pthread -lm`), `c3c 0.8.7` (`compile -O3`), `rustc 1.100.1` (`-C opt-level=3`), `ldc2 1.43.0` (`-O3 -release -boundscheck=off`), `V 0.5.3 c5e0272` (`-prod`), `go 1.27.5` (`go build`), `.NET 10.0.405` (`csc.dll -optimize+`), `alien` git `bdce9247` (`-O2 --out-elf`), and `hlc 0.5.0` (`-O3`). Overall geometric mean vs C (`1.00x`): C `1.00x`, H `1.03x` (ST `0.97x`, MT `1.24x`), Rust `1.03x`, C3 `1.14x`, V `1.30x`, D `1.30x`, Go `1.46x`, Alien `1.53x`, C# `2.61x`.

| Benchmark | C (`gcc`) | C3 (`c3c`) | Rust (`rustc`) | D (`ldc2`) | V (`v -prod`) | Go (`go`) | C# (`.NET`) | Alien (`alien`) | **H (`hlc`)** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `01_sieve` | 83.95 ms | 76.09 ms | 67.49 ms | 68.77 ms | 83.78 ms | 108.56 ms | 120.72 ms | 110.99 ms | **68.77 ms** |
| `02_nbody` | 765.87 ms | 752.47 ms | 877.28 ms | 755.66 ms | 3231.93 ms | 1881.25 ms | 1025.82 ms | 502.36 ms | **742.79 ms** |
| `03_matmul` | 17.82 ms | 19.90 ms | 18.61 ms | 19.81 ms | 18.06 ms | 53.16 ms | 55.16 ms | 14.45 ms | **18.56 ms** |
| `04_mandelbrot` | 769.13 ms | 815.58 ms | 816.83 ms | 821.15 ms | 771.98 ms | 773.93 ms | 836.91 ms | 742.84 ms | **820.44 ms** |
| `05_quicksort` | 88.84 ms | 86.48 ms | 89.42 ms | 85.98 ms | 90.07 ms | 91.74 ms | 145.22 ms | 210.87 ms | **87.45 ms** |
| `06_sha256` | 282.80 ms | 630.42 ms | 316.29 ms | 331.07 ms | 298.28 ms | 331.77 ms | 400.00 ms | 1078.22 ms | **329.51 ms** |
| `07_hashmap` | 125.35 ms | 118.49 ms | 128.99 ms | 112.60 ms | 109.92 ms | 126.84 ms | 144.76 ms | 428.74 ms | **110.95 ms** |
| `08_binary_trees` | 137.37 ms | 202.38 ms | 161.23 ms | 284.48 ms | 142.18 ms | 204.94 ms | 167.97 ms | 44.06 ms | **130.41 ms** |
| `09_json_parse` | 9.71 ms | 9.05 ms | 9.58 ms | 9.17 ms | 9.35 ms | 12.33 ms | 101.14 ms | 28.51 ms | **8.75 ms** |
| `10_dijkstra` | 89.10 ms | 73.01 ms | 85.16 ms | 85.69 ms | 257.02 ms | 94.68 ms | 142.19 ms | 97.72 ms | **87.21 ms** |
| `11_fft` | 80.07 ms | 71.15 ms | 72.45 ms | 71.78 ms | 81.86 ms | 97.04 ms | 103.77 ms | 62.34 ms | **71.59 ms** |
| `12_raytrace` | 16.67 ms | 21.91 ms | 15.70 ms | 20.68 ms | 23.49 ms | 19.93 ms | 198.34 ms | 27.17 ms | **16.27 ms** |
| `13_lz77` | 33.62 ms | 48.25 ms | 34.87 ms | 34.79 ms | 47.21 ms | 46.03 ms | 77.86 ms | 59.26 ms | **33.71 ms** |
| `14_blake3` | 125.78 ms | 242.54 ms | 153.70 ms | 144.67 ms | 130.21 ms | 379.87 ms | 1275.29 ms | 563.59 ms | **140.64 ms** |
| `15_regex_nfa` | 380.15 ms | 285.77 ms | 366.33 ms | 246.92 ms | 382.73 ms | 429.15 ms | 430.78 ms | 781.30 ms | **309.01 ms** |
| `16_mt_mandelbrot` | 205.86 ms | 217.68 ms | 219.57 ms | 220.18 ms | 209.78 ms | 209.79 ms | 242.46 ms | 206.38 ms | **220.99 ms** |
| `17_mt_matmul` | 16.89 ms | 15.01 ms | 16.10 ms | 20.22 ms | 16.49 ms | 25.89 ms | 74.81 ms | 20.51 ms | **16.03 ms** |
| `18_mt_raytrace` | 72.11 ms | 88.59 ms | 67.42 ms | 83.08 ms | 102.19 ms | 87.47 ms | 275.49 ms | 268.17 ms | **67.64 ms** |
| `19_mt_blake3` | 20.87 ms | 39.54 ms | 27.78 ms | 28.21 ms | 22.06 ms | 68.55 ms | 216.23 ms | 91.88 ms | **25.02 ms** |
| `20_mt_binary_trees` | 52.63 ms | 59.20 ms | 55.60 ms | 3344.28 ms | 289.35 ms | 107.87 ms | 378.98 ms | 29.17 ms | **133.15 ms** |

## [0.3.0] - 2026-12-18

### Added
- Added **Alien** (`aln`, `alien --file bench.aln -O2 --out-elf ...`) as a 9th benchmark language across all 20 benchmarks ([`benchmarks/*/bench.aln`](benchmarks/01_sieve/bench.aln)), with exact `RESULT=` parity verified against C and H, wired into [`scripts/run.py`](scripts/run.py), [`src/runner.hln`](src/runner.hln), [`src/main.hln`](src/main.hln), [`src/levenshtein.hln`](src/levenshtein.hln) (9×9 matrix, `;` comment stripping and Lisp quote handling), [`src/gui.hln`](src/gui.hln), and the H/Python test suites.
- Added Homebrew tap formula support (`buntatoes/tap/hbench`), `hlpkg install` remote dependency manifest (`h.toml` + `h.lock` pinned to `hllibs v0.4.2`), POSIX `curl` installer ([`scripts/install.sh`](scripts/install.sh)), and desktop launcher/icon assets ([`assets/hlbench-gui.desktop`](assets/hlbench-gui.desktop), [`assets/hbench.svg`](assets/hbench.svg)) registering `hlbench-gui` into the user's applications directory (`$XDG_DATA_HOME/applications` on Linux/FreeBSD, `~/Applications/hlbench-gui.app` or `/Applications/hlbench-gui.app` on macOS).
- Expanded unit and integration tests covering large multi-word Myers parity (`>256` bytes), all-language comment stripping, full 20×9 dataset/MDS/MST scope views, runner target resolution/CSV/median helpers (`tests/runner_test.hln`), headless dark/light PPM rendering (`tests/gui_test.hln`), and CLI/Python harness/installer checks (`tests/test_harness.py`).

### Full-Suite Sample Run (H vs Alien vs C, Linux x86_64, 20 benchmarks × 3 languages, 2 passes)

Recorded across 2 independent passes of `python3 scripts/run.py --langs c,h,aln --warmup 1 --runs 5` (`1` warmup + `5` timed runs per pass = `10` timed samples per language per benchmark; values are combined 10-sample medians in milliseconds, `20/20` exact `RESULT=` parity) on Linux `7.3.4+deb13-amd64` `x86_64` (AMD Ryzen 9 7950X, 16 cores / 32 threads). Compilers: `gcc (Debian 14.2.0-19) 14.2.0` (`-O3 -std=c11 -pthread -lm`), `hlc 0.5.0` (`-O3`), `alien` git `bdce9247` (`-O2 --out-elf`). Geometric mean: H is `1.50x` faster than Alien overall (`1.57x` ST, `1.33x` MT; H wins `13/20`, Alien wins `7/20`), `1.04x` of `gcc -O3` (Alien `1.56x` of `gcc -O3`).

| Benchmark | C (`gcc`) | H (`hlc`) | Alien (`alien`) | Alien / H | H Pass 1 / Pass 2 | Alien Pass 1 / Pass 2 | Parity Checksum |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `01_sieve` | 83.55 ms | **70.14 ms** | 112.00 ms | 1.60x | 69.30 / 70.35 ms | 112.33 / 111.53 ms | `RESULT=5761455:17422162` |
| `02_nbody` | 761.74 ms | 742.37 ms | **503.75 ms** | 0.68x | 745.98 / 739.27 ms | 504.81 / 499.32 ms | `RESULT=-169031665` |
| `03_matmul` | 17.66 ms | 18.58 ms | **14.48 ms** | 0.78x | 18.60 / 18.53 ms | 14.49 / 14.48 ms | `RESULT=26242188:15750000` |
| `04_mandelbrot` | 771.30 ms | 821.61 ms | **745.04 ms** | 0.91x | 821.28 / 822.50 ms | 745.34 / 744.42 ms | `RESULT=1594960:14681621457362101993` |
| `05_quicksort` | 89.83 ms | **88.13 ms** | 217.08 ms | 2.46x | 88.15 / 87.56 ms | 217.90 / 216.40 ms | `RESULT=1:19606741146561:9231308693830019223:18446737634249660920` |
| `06_sha256` | 280.97 ms | **332.85 ms** | 1084.28 ms | 3.26x | 330.50 / 333.36 ms | 1082.37 / 1085.96 ms | `RESULT=52bc53846995fd9be5576e1806b9aa336ed6c8a7ca6dba6ee19ca791617d1a53` |
| `07_hashmap` | 120.69 ms | **121.80 ms** | 444.19 ms | 3.65x | 122.11 / 121.51 ms | 444.84 / 443.55 ms | `RESULT=1500000:1500000:5625008250000` |
| `08_binary_trees` | 136.15 ms | 126.87 ms | **47.01 ms** | 0.37x | 124.45 / 131.66 ms | 45.01 / 47.60 ms | `RESULT=262143:14592688:131071` |
| `09_json_parse` | 9.78 ms | **8.52 ms** | 29.79 ms | 3.50x | 8.38 / 8.78 ms | 32.34 / 28.02 ms | `RESULT=200000:3250000:4999950000:4999950000:66666` |
| `10_dijkstra` | 87.17 ms | **89.17 ms** | 98.51 ms | 1.10x | 83.48 / 91.05 ms | 96.21 / 99.24 ms | `RESULT=1301433947 4191` |
| `11_fft` | 81.00 ms | 71.68 ms | **62.25 ms** | 0.87x | 71.42 / 72.08 ms | 61.25 / 62.38 ms | `RESULT=3998720:789757` |
| `12_raytrace` | 16.69 ms | **16.36 ms** | 27.13 ms | 1.66x | 16.45 / 16.18 ms | 26.51 / 27.22 ms | `RESULT=9817260:12124669:15460613` |
| `13_lz77` | 33.27 ms | **33.63 ms** | 61.44 ms | 1.83x | 33.12 / 33.72 ms | 60.32 / 63.26 ms | `RESULT=1843973:6235489784869813101` |
| `14_blake3` | 126.94 ms | **140.50 ms** | 561.19 ms | 3.99x | 136.79 / 141.69 ms | 557.11 / 566.08 ms | `RESULT=4ec337e3aad2c0aaa15e0b62f2e7d10c41aba0c3a4fa48f439e41c686e797ca7` |
| `15_regex_nfa` | 384.12 ms | **309.14 ms** | 782.53 ms | 2.53x | 309.19 / 308.88 ms | 781.23 / 785.70 ms | `RESULT=99806:12534607399846086761` |
| `16_mt_mandelbrot` | 206.10 ms | 219.97 ms | **206.01 ms** | 0.94x | 219.94 / 220.48 ms | 205.82 / 206.51 ms | `RESULT=6380124:1738002543:16431120539883852268` |
| `17_mt_matmul` | 18.33 ms | **16.38 ms** | 22.09 ms | 1.35x | 17.29 / 16.00 ms | 20.70 / 24.30 ms | `RESULT=2000000:148533203` |
| `18_mt_raytrace` | 70.54 ms | **64.27 ms** | 266.91 ms | 4.15x | 65.07 / 63.83 ms | 264.81 / 269.66 ms | `RESULT=39265129:48494499:61838188` |
| `19_mt_blake3` | 19.91 ms | **25.55 ms** | 93.26 ms | 3.65x | 24.20 / 26.32 ms | 87.76 / 95.76 ms | `RESULT=7e55f4b606e0aa92765d4bddc23eedee246c3007f5f09ea69c06433f806f1d2c:4276244280556121230` |
| `20_mt_binary_trees` | 51.98 ms | 135.88 ms | **29.17 ms** | 0.21x | 138.34 / 135.80 ms | 28.44 / 29.53 ms | `RESULT=262143:29185376:131071` |

### Changed
- Updated `resolve_hbench_root` in [`src/levenshtein.hln`](src/levenshtein.hln) to discover installed `benchmarks/` data under `<prefix>/share/hbench` and `$XDG_DATA_HOME/hbench`, updated [`Makefile`](Makefile) `PREFIX` default to `$(HOME)/.local` with share/desktop installation and unified `test` target, and documented installation options in [`README.md`](README.md).
- Changed project license from MIT-CMU to BSD-3-Clause ([LICENSE](LICENSE)).

### Full-Suite Sample Run (hlc 0.5.0 vs gcc 14.2.0, Linux x86_64, 20 benchmarks × 2 languages, 2 passes)

Recorded across 2 independent passes of `python3 scripts/run.py --langs c,h --warmup 1 --runs 5` (`10` timed samples per language per benchmark; values are combined 10-sample medians in milliseconds). Compilers: `gcc (Debian 14.2.0-19) 14.2.0` (`-O3 -std=c11 -pthread -lm`), `hlc 0.5.0` (`-O3`).

| Benchmark | C (`gcc`) | H (`hlc`) | Parity Checksum |
| :--- | ---: | ---: | :--- |
| `01_sieve` | 84.64 ms | 71.86 ms | `RESULT=5761455:17422162` |
| `02_nbody` | 764.25 ms | 756.80 ms | `RESULT=-169031665` |
| `03_matmul` | 18.06 ms | 18.96 ms | `RESULT=26242188:15750000` |
| `04_mandelbrot` | 772.47 ms | 821.96 ms | `RESULT=1594960:14681621457362101993` |
| `05_quicksort` | 90.07 ms | 88.55 ms | `RESULT=1:19606741146561:9231308693830019223:18446737634249660920` |
| `06_sha256` | 282.58 ms | 330.88 ms | `RESULT=52bc53846995fd9be5576e1806b9aa336ed6c8a7ca6dba6ee19ca791617d1a53` |
| `07_hashmap` | 124.39 ms | 121.12 ms | `RESULT=1500000:1500000:5625008250000` |
| `08_binary_trees` | 136.91 ms | 143.02 ms | `RESULT=262143:14592688:131071` |
| `09_json_parse` | 9.84 ms | 8.72 ms | `RESULT=200000:3250000:4999950000:4999950000:66666` |
| `10_dijkstra` | 96.54 ms | 94.46 ms | `RESULT=1301433947 4191` |
| `11_fft` | 80.54 ms | 72.33 ms | `RESULT=3998720:789757` |
| `12_raytrace` | 16.47 ms | 16.34 ms | `RESULT=9817260:12124669:15460613` |
| `13_lz77` | 33.88 ms | 34.45 ms | `RESULT=1843973:6235489784869813101` |
| `14_blake3` | 126.57 ms | 142.02 ms | `RESULT=4ec337e3aad2c0aaa15e0b62f2e7d10c41aba0c3a4fa48f439e41c686e797ca7` |
| `15_regex_nfa` | 386.20 ms | 313.28 ms | `RESULT=99806:12534607399846086761` |
| `16_mt_mandelbrot` | 208.29 ms | 221.18 ms | `RESULT=6380124:1738002543:16431120539883852268` |
| `17_mt_matmul` | 19.93 ms | 16.94 ms | `RESULT=2000000:148533203` |
| `18_mt_raytrace` | 85.14 ms | 72.30 ms | `RESULT=39265129:48494499:61838188` |
| `19_mt_blake3` | 25.00 ms | 27.85 ms | `RESULT=7e55f4b606e0aa92765d4bddc23eedee246c3007f5f09ea69c06433f806f1d2c:4276244280556121230` |
| `20_mt_binary_trees` | 53.16 ms | 136.19 ms | `RESULT=262143:29185376:131071` |

## [0.2.1] - 2026-12-11

### Fixed
- Eliminated `hlbench-gui` flicker on Wayland by rendering into a private offscreen shadow framebuffer with atomic blit before `window_present`, gating presentation on `wl_callback.done` and free `wl_shm` back buffers, deferring input reset until after frame consumption, damping Force-layout micro-jitter, synchronizing right-panel edge hover, and avoiding node-label overlap on edge distance pills ([`src/gui.hln`](src/gui.hln)).

## [0.2.0] - 2026-12-11

### Full-Suite Sample Run (hlc 0.4.0 / 0.4.0-RC, Linux x86_64, 20 benchmarks × 8 languages, 2 passes)

Recorded across 2 independent passes of `python3 scripts/run.py --warmup 1 --runs 5` (`10` timed samples per language per benchmark; values are combined 10-sample medians in milliseconds). Compilers: `gcc 16.2.1` (`-O3 -std=c11 -pthread -lm`), `c3c 0.8.6` (`compile -O3`), `rustc 1.100.1` (`-C opt-level=3`), `ldc2 1.43.0` (`-O3 -release -boundscheck=off`), `V 0.5.3` (`-prod`), `go 1.27.4` (`go build`), `.NET 10.0.114` (`csc.dll -optimize+`), `hlc 0.4.0` (`-O3`).

| Benchmark | C (`gcc`) | C3 (`c3c`) | Rust (`rustc`) | D (`ldc2`) | V (`v -prod`) | Go (`go`) | C# (`.NET`) | H (`hlc`) | Parity Checksum |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `01_sieve` | 69.08 ms | 75.10 ms | 68.61 ms | 69.22 ms | 71.67 ms | 111.13 ms | 122.84 ms | 71.37 ms | `RESULT=5761455:17422162` |
| `02_nbody` | 747.30 ms | 755.37 ms | 876.35 ms | 751.10 ms | 1862.12 ms | 1902.44 ms | 1025.81 ms | 742.62 ms | `RESULT=-169031665` |
| `03_matmul` | 17.52 ms | 19.59 ms | 18.06 ms | 19.17 ms | 18.80 ms | 56.60 ms | 57.67 ms | 18.72 ms | `RESULT=26242188:15750000` |
| `04_mandelbrot` | 770.30 ms | 817.14 ms | 817.77 ms | 820.97 ms | 769.06 ms | 765.93 ms | 837.06 ms | 818.14 ms | `RESULT=1594960:14681621457362101993` |
| `05_quicksort` | 92.33 ms | 91.16 ms | 94.70 ms | 89.70 ms | 92.48 ms | 95.40 ms | 150.21 ms | 91.02 ms | `RESULT=1:19606741146561:9231308693830019223:18446737634249660920` |
| `06_sha256` | 292.34 ms | 619.77 ms | 312.71 ms | 327.52 ms | 293.98 ms | 330.19 ms | 394.76 ms | 328.44 ms | `RESULT=52bc53846995fd9be5576e1806b9aa336ed6c8a7ca6dba6ee19ca791617d1a53` |
| `07_hashmap` | 144.51 ms | 144.59 ms | 156.71 ms | 145.46 ms | 147.18 ms | 172.35 ms | 183.59 ms | 144.20 ms | `RESULT=1500000:1500000:5625008250000` |
| `08_binary_trees` | 179.75 ms | 255.10 ms | 258.28 ms | 325.04 ms | 118.65 ms | 232.12 ms | 171.45 ms | 142.88 ms | `RESULT=262143:14592688:131071` |
| `09_json_parse` | 11.21 ms | 10.91 ms | 11.09 ms | 11.16 ms | 11.93 ms | 14.63 ms | 108.46 ms | 11.73 ms | `RESULT=200000:3250000:4999950000:4999950000:66666` |
| `10_dijkstra` | 84.70 ms | 69.44 ms | 87.01 ms | 88.19 ms | 208.80 ms | 104.74 ms | 146.55 ms | 83.29 ms | `RESULT=1301433947 4191` |
| `11_fft` | 80.35 ms | 70.42 ms | 71.23 ms | 69.68 ms | 91.21 ms | 79.48 ms | 94.65 ms | 70.44 ms | `RESULT=3998720:789757` |
| `12_raytrace` | 16.34 ms | 21.80 ms | 15.38 ms | 20.44 ms | 22.69 ms | 20.20 ms | 201.43 ms | 14.95 ms | `RESULT=9817260:12124669:15460613` |
| `13_lz77` | 44.24 ms | 55.63 ms | 42.36 ms | 41.36 ms | 58.52 ms | 54.84 ms | 89.52 ms | 42.82 ms | `RESULT=1843973:6235489784869813101` |
| `14_blake3` | 132.31 ms | 242.58 ms | 153.27 ms | 145.43 ms | 131.60 ms | 381.10 ms | 1270.73 ms | 138.85 ms | `RESULT=4ec337e3aad2c0aaa15e0b62f2e7d10c41aba0c3a4fa48f439e41c686e797ca7` |
| `15_regex_nfa` | 377.52 ms | 288.46 ms | 374.10 ms | 250.06 ms | 379.81 ms | 435.73 ms | 432.89 ms | 294.66 ms | `RESULT=99806:12534607399846086761` |
| `16_mt_mandelbrot` | 207.02 ms | 219.45 ms | 220.50 ms | 221.45 ms | 213.96 ms | 215.70 ms | 243.62 ms | 220.59 ms | `RESULT=6380124:1738002543:16431120539883852268` |
| `17_mt_matmul` | 20.70 ms | 17.53 ms | 20.96 ms | 20.18 ms | 22.26 ms | 35.93 ms | 89.21 ms | 21.04 ms | `RESULT=2000000:148533203` |
| `18_mt_raytrace` | 85.52 ms | 100.99 ms | 81.19 ms | 101.74 ms | 116.10 ms | 93.21 ms | 280.31 ms | 70.35 ms | `RESULT=39265129:48494499:61838188` |
| `19_mt_blake3` | 23.81 ms | 43.24 ms | 28.09 ms | 27.49 ms | 22.90 ms | 70.33 ms | 214.34 ms | 27.84 ms | `RESULT=7e55f4b606e0aa92765d4bddc23eedee246c3007f5f09ea69c06433f806f1d2c:4276244280556121230` |
| `20_mt_binary_trees` | 67.86 ms | 79.32 ms | 76.50 ms | 3101.95 ms | 336.87 ms | 111.09 ms | 401.75 ms | 78.58 ms | `RESULT=262143:29185376:131071` |

*Notes:* C# timings include `.NET` startup and tiered JIT overhead on each invocation. In `08_binary_trees` and `20_mt_binary_trees`, C and C3 call `malloc`/`free` and Rust drops `Box<Node>`, while H (`runtime/hl_gc.hln`), D, V, Go, and C# use garbage collection.

### Changed
- Changed project license from MIT to MIT-CMU ([LICENSE](LICENSE)).
- Added `-pthread` to the C compiler invocation and `--suite` (`all`, `st`, `mt`) suite selection to [`scripts/run.py`](scripts/run.py).

### Added
- Native **H** CLI launcher (`hlbench`) and native desktop GUI (`hlbench-gui`) built on `hlgui`, `hlgraphics`, and `hlwin` ([`Makefile`](Makefile), [`h.toml`](h.toml), [`src/main.hln`](src/main.hln), [`src/gui_main.hln`](src/gui_main.hln), [`src/gui.hln`](src/gui.hln), [`src/levenshtein.hln`](src/levenshtein.hln), [`src/runner.hln`](src/runner.hln), [`tests/levenshtein_test.hln`](tests/levenshtein_test.hln)):
  - `hlbench` provides an interactive terminal menu and direct commands (`all`, `st`, `mt`, numbered/range/name selection, `check`, `list`, `lev`, `gui`) that compile, verify `RESULT=` parity, and time benchmarks across all 8 languages natively in H.
  - Exact multi-word 64-bit Myers bit-parallel Levenshtein distance engine across all 20 benchmarks × 8 languages (`160` source files) for three metrics (lexical token, comment/whitespace-normalized char, and raw char), with 2D Classical MDS and Kruskal MST.
  - Native Wayland/X11 desktop GUI (`hlbench gui` / `hlbench-gui`) featuring interactive Force-directed, 2D MDS, and Radial layouts with node dragging and edge selection, All / MST / Top-2 / Threshold filters, synchronized 8×8 heatmap matrix, per-benchmark inspector, dark/light themes, and `--headless` PPM export.
- 5 multi-threaded cross-language benchmarks (`benchmarks/16_mt_mandelbrot` through `benchmarks/20_mt_binary_trees`) running 16 worker threads using each language's standard threading library (`pthread` in C, `std::thread` in C3, `std::thread::scope` in Rust, `core.thread` in D, `spawn` and `sync.WaitGroup` in V, `sync.WaitGroup` in Go, `System.Threading.Thread` in C#, and `std/thread` in H) with deterministic `RESULT=` parity verification:
  - `16_mt_mandelbrot` — Row-striped `4096x4096` Mandelbrot fractal (`max_iter = 256`) with per-row FNV-1a checksum and total inside/iteration counts
  - `17_mt_matmul` — Dense `1024x1024` `f64` (`i-k-j`) matrix multiplication split across 64-row blocks
  - `18_mt_raytrace` — Row-striped `1024x1024` 3D sphere + checkerboard plane ray tracer (`4x4` subpixel sampling, up to 4 reflection bounces)
  - `19_mt_blake3` — Parallel pure-language BLAKE3 hashing over `256 MiB` (`64` independent `4 MiB` Merkle trees)
  - `20_mt_binary_trees` — Multi-threaded binary tree allocation churn (`depth 4..16`, `2` rounds across `16` threads; GC in H/D/V/Go/C# vs manual/RAII in C/C3/Rust)
- Compile-time scaling benchmark harness (`scripts/bench_compile.py`) comparing **C (`gcc`/`clang`)**, **V (`v`)**, **Go (`go`)**, **Rust (`rustc`)**, and **H (`hlc`)** across both existing `hbench` kernels and generated multi-thousand-line workloads (`200` to `20,000` LOC) with mandatory `RESULT=` parity verification.
- 5 new cross-language benchmarks (`benchmarks/11_fft` through `benchmarks/15_regex_nfa`) with deterministic `RESULT=` parity verification:
  - `11_fft` — In-place radix-2 Cooley-Tukey 1D FFT (`N = 262,144`, `12` passes)
  - `12_raytrace` — 3D sphere + checkerboard plane ray tracer (`512x512`, shadow rays, up to 4 reflection bounces)
  - `13_lz77` — Hash-table LZ77 compression + full round-trip decompression and FNV-1a verification over a `16 MiB` deterministic corpus
  - `14_blake3` — Pure-language streaming BLAKE3 Merkle-tree hashing over `128 MiB` (`128 x 1 MiB`)
  - `15_regex_nfa` — Thompson NFA bytecode VM (`.*(err|warn)[0-9]+:[a-z]+(dx|vk)[0-9a-f]+`) across `400,000` synthetic lines
- **C3** (`c3c`), **Rust** (`rustc`), **Go** (`go`), and **C#** (`.NET`) implementations (`bench.c3`, `bench.rs`, `bench.go`, `bench.cs`) across all benchmarks and harness support in `scripts/run.py`.

### Multi-Threaded Sample Run (Linux x86_64, 5 benchmarks × 8 languages, 3 passes, 16 threads)

Recorded across 3 independent passes of `python3 scripts/run.py --suite mt --langs c,c3,rs,d,v,go,cs,h --warmup 1 --runs 5` (`15` timed samples per language per benchmark; values are combined 15-sample medians in milliseconds). Compilers: `gcc 16.2.1` (`-O3 -std=c11 -pthread -lm`), `c3c 0.8.6` (`compile -O3`), `rustc 1.100.1` (`-C opt-level=3`), `ldc2 1.43.0` (`-O3 -release -boundscheck=off`), `V 0.5.3` (`-prod`), `go 1.27.4` (`go build`), `.NET 10.0.114` (`csc.dll -optimize+`), `hlc 0.3.3` (`-O3`).

| Benchmark | C (`gcc`) | C3 (`c3c`) | Rust (`rustc`) | D (`ldc2`) | V (`v -prod`) | Go (`go`) | C# (`.NET`) | H (`hlc`) | Parity Checksum |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `16_mt_mandelbrot` | 205.88 ms | 217.88 ms | 222.04 ms | 220.96 ms | 208.96 ms | 212.26 ms | 240.39 ms | 220.82 ms | `RESULT=6380124:1738002543:16431120539883852268` |
| `17_mt_matmul` | 19.73 ms | 17.68 ms | 19.99 ms | 19.54 ms | 21.48 ms | 30.30 ms | 85.41 ms | 17.70 ms | `RESULT=2000000:148533203` |
| `18_mt_raytrace` | 71.50 ms | 87.70 ms | 69.75 ms | 84.52 ms | 98.01 ms | 91.36 ms | 274.97 ms | 64.65 ms | `RESULT=39265129:48494499:61838188` |
| `19_mt_blake3` | 22.39 ms | 37.32 ms | 28.95 ms | 27.42 ms | 22.43 ms | 65.66 ms | 217.69 ms | 23.37 ms | `RESULT=7e55f4b606e0aa92765d4bddc23eedee246c3007f5f09ea69c06433f806f1d2c:4276244280556121230` |
| `20_mt_binary_trees` | 63.71 ms | 77.67 ms | 73.21 ms | 2976.81 ms | 296.81 ms | 107.92 ms | 374.16 ms | 76.82 ms | `RESULT=262143:29185376:131071` |

*Notes:* In `20_mt_binary_trees`, C and C3 call `malloc`/`free` and Rust drops `Box<Node>`, while D, V, Go, C#, and H use garbage collection across 16 allocator threads.

### Single-Threaded Sample Run (Linux x86_64, 15 benchmarks × 8 languages, 3 passes)

Recorded across 3 independent passes of `python3 scripts/run.py --suite st --langs c,c3,rs,d,v,go,cs,h --warmup 1 --runs 5` (`15` timed samples per language per benchmark; values are combined 15-sample medians in milliseconds). Compilers: `gcc 16.2.1` (`-O3 -std=c11 -pthread -lm`), `c3c 0.8.6` (`compile -O3`), `rustc 1.100.1` (`-C opt-level=3`), `ldc2 1.43.0` (`-O3 -release -boundscheck=off`), `V 0.5.3` (`-prod`), `go 1.27.4` (`go build`), `.NET 10.0.114` (`csc.dll -optimize+`), `hlc 0.3.3` (`-O3`).

| Benchmark | C (`gcc`) | C3 (`c3c`) | Rust (`rustc`) | D (`ldc2`) | V (`v -prod`) | Go (`go`) | C# (`.NET`) | H (`hlc`) | Parity Checksum |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `01_sieve` | 68.36 ms | 73.91 ms | 67.29 ms | 68.41 ms | 69.47 ms | 110.99 ms | 120.77 ms | 66.95 ms | `RESULT=5761455:17422162` |
| `02_nbody` | 743.62 ms | 747.38 ms | 871.99 ms | 738.41 ms | 1853.39 ms | 1882.30 ms | 1023.34 ms | 751.92 ms | `RESULT=-169031665` |
| `03_matmul` | 17.32 ms | 19.45 ms | 18.02 ms | 18.97 ms | 18.73 ms | 55.77 ms | 55.15 ms | 18.58 ms | `RESULT=26242188:15750000` |
| `04_mandelbrot` | 766.41 ms | 814.94 ms | 814.76 ms | 818.06 ms | 769.45 ms | 766.32 ms | 832.37 ms | 818.23 ms | `RESULT=1594960:14681621457362101993` |
| `05_quicksort` | 90.48 ms | 89.52 ms | 93.05 ms | 89.65 ms | 89.56 ms | 95.39 ms | 147.15 ms | 88.85 ms | `RESULT=1:19606741146561:9231308693830019223:18446737634249660920` |
| `06_sha256` | 290.37 ms | 611.15 ms | 311.94 ms | 324.48 ms | 290.60 ms | 329.40 ms | 391.82 ms | 327.07 ms | `RESULT=52bc53846995fd9be5576e1806b9aa336ed6c8a7ca6dba6ee19ca791617d1a53` |
| `07_hashmap` | 143.57 ms | 144.49 ms | 153.42 ms | 146.05 ms | 148.32 ms | 172.29 ms | 182.26 ms | 147.54 ms | `RESULT=1500000:1500000:5625008250000` |
| `08_binary_trees` | 180.19 ms | 254.24 ms | 257.13 ms | 284.81 ms | 117.51 ms | 227.38 ms | 171.52 ms | 136.47 ms | `RESULT=262143:14592688:131071` |
| `09_json_parse` | 11.24 ms | 11.18 ms | 10.90 ms | 10.84 ms | 11.69 ms | 13.86 ms | 104.37 ms | 11.53 ms | `RESULT=200000:3250000:4999950000:4999950000:66666` |
| `10_dijkstra` | 82.43 ms | 71.23 ms | 82.87 ms | 88.83 ms | 213.75 ms | 106.22 ms | 136.68 ms | 82.52 ms | `RESULT=1301433947 4191` |
| `11_fft` | 79.20 ms | 68.68 ms | 70.92 ms | 70.07 ms | 87.32 ms | 92.58 ms | 91.81 ms | 70.64 ms | `RESULT=3998720:789757` |
| `12_raytrace` | 15.72 ms | 21.27 ms | 14.99 ms | 20.36 ms | 22.57 ms | 20.01 ms | 198.53 ms | 14.80 ms | `RESULT=9817260:12124669:15460613` |
| `13_lz77` | 44.66 ms | 55.52 ms | 42.68 ms | 40.87 ms | 58.32 ms | 55.35 ms | 86.63 ms | 43.10 ms | `RESULT=1843973:6235489784869813101` |
| `14_blake3` | 131.92 ms | 241.36 ms | 151.53 ms | 144.70 ms | 130.76 ms | 379.00 ms | 1251.99 ms | 136.78 ms | `RESULT=4ec337e3aad2c0aaa15e0b62f2e7d10c41aba0c3a4fa48f439e41c686e797ca7` |
| `15_regex_nfa` | 369.23 ms | 283.90 ms | 365.85 ms | 246.53 ms | 372.16 ms | 428.89 ms | 426.22 ms | 290.74 ms | `RESULT=99806:12534607399846086761` |

### Compile-Time Scaling Sample Run (Linux x86_64, 3 Ascending Sweeps)

Recorded across 3 ascending sweeps of `python3 scripts/bench_compile.py --langs c,clang,v,go,rs,h,h_c --mode both --suite scale --scales 10,50,125,250,500,1000 --warmup 1 --runs 1` (each unit emits 1 distinct 3-field `u64` struct, 1 branching bitwise loop function, and 1 dispatch call in `main`, seeded from runtime `argc`/`os.Args`/`hl_argc()` so `-O3` cannot constant-fold the call chain; exact `RESULT=` parity verified on every scale and sweep). Compilers: `gcc 16.2.1`, `clang 23.1.5`, `V 0.5.3` (`-nocache`), `go 1.27.4` (pre-warmed stdlib `GOCACHE`), `rustc 1.100.1`, `hlc 0.3.3` (LLVM and `--backend c`).

**Debug (`gcc -O0`, `clang -O0`, `v -nocache`, `go build -gcflags=all=-N -l`, `rustc -C opt-level=0`, `hlc -O0`, `hlc --backend c -O0`):**

| Scale | Units | C (`gcc`) | C (`clang`) | V (`v`) | Go (`go`) | Rust (`rustc`) | H (`hlc`) | H (`--backend c`) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `200 LOC` | 10 | 35.4 ms | 43.2 ms | 301.2 ms | 131.1 ms | 56.9 ms | 28.0 ms | 54.9 ms |
| `1k LOC` | 50 | 53.6 ms | 48.7 ms | 321.9 ms | 137.2 ms | 74.5 ms | 34.9 ms | 93.4 ms |
| `2.5k LOC` | 125 | 94.2 ms | 60.1 ms | 358.4 ms | 151.0 ms | 108.4 ms | 48.7 ms | 164.7 ms |
| `5k LOC` | 250 | 152.9 ms | 76.3 ms | 435.2 ms | 168.8 ms | 162.0 ms | 73.3 ms | 288.8 ms |
| `10k LOC` | 500 | 275.7 ms | 113.1 ms | 578.6 ms | 210.0 ms | 277.3 ms | 129.7 ms | 548.7 ms |
| `20k LOC` | 1000 | 529.1 ms | 187.1 ms | 888.6 ms | 289.6 ms | 507.2 ms | 254.7 ms | 1075.3 ms |

**Release (`gcc -O3`, `clang -O3`, `v -nocache -prod`, `go build`, `rustc -C opt-level=3`, `hlc -O3`, `hlc --backend c -O3`):**

| Scale | Units | C (`gcc`) | C (`clang`) | V (`v`) | Go (`go`) | Rust (`rustc`) | H (`hlc`) | H (`--backend c`) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `200 LOC` | 10 | 62.5 ms | 63.0 ms | 965.7 ms | 136.9 ms | 90.5 ms | 47.6 ms | 79.6 ms |
| `1k LOC` | 50 | 175.1 ms | 131.7 ms | 1109.2 ms | 147.6 ms | 188.1 ms | 127.1 ms | 198.6 ms |
| `2.5k LOC` | 125 | 402.0 ms | 284.7 ms | 1421.2 ms | 176.3 ms | 414.4 ms | 259.3 ms | 432.6 ms |
| `5k LOC` | 250 | 907.6 ms | 588.9 ms | 1991.4 ms | 221.8 ms | 876.5 ms | 553.0 ms | 956.8 ms |
| `10k LOC` | 500 | 1833.7 ms | 1406.0 ms | 3115.1 ms | 342.7 ms | 2366.5 ms | 1356.3 ms | 1927.2 ms |
| `20k LOC` | 1000 | 3911.4 ms | 4098.6 ms | 5726.6 ms | 302.3 ms | 8070.3 ms | 4088.1 ms | 4105.1 ms |

## [0.1.0] - 2026-12-06

### Added
- Initial 10-benchmark cross-language suite comparing **H** (`.hln`), **C**, **D**, and **V** with mandatory deterministic `RESULT=` parity verification:
  - `01_sieve` — Odd-only bit-packed Sieve of Eratosthenes (`N = 100,000,000`)
  - `02_nbody` — 5-body gravitational N-body simulation (`20,000,000` steps)
  - `03_matmul` — Dense `512x512` `f64` `i-k-j` matrix multiplication
  - `04_mandelbrot` — `2048x2048` Mandelbrot fractal (`max_iter = 256`) + FNV-1a checksum
  - `05_quicksort` — Iterative Hoare quicksort + insertion cutoff (`2,000,000` `u64`s)
  - `06_sha256` — Pure-language streaming SHA-256 over `128 MiB`
  - `07_hashmap` — Open-addressing linear-probing hash table churn (`1.5M` insert, `500k` delete, `500k` insert, `2M` lookup)
  - `08_binary_trees` — Heap-allocated binary tree churn (`depth 4..16`; GC in H/D/V vs `malloc`/`free` in C)
  - `09_json_parse` — Recursive-descent JSON parser over `100,000` synthetic records (`~15 MiB`)
  - `10_dijkstra` — Sparse directed graph shortest paths (`200,000` nodes, `1,200,000` edges, 3 sources, binary min-heap)
- Cross-language harness [`scripts/run.py`](scripts/run.py) supporting parity-only checks, configurable warmup/run counts, median/min/max reporting, and JSON output.
- MIT license ([LICENSE](LICENSE)) and static project overview ([README.md](README.md)).

### Baseline Sample Run (Linux x86_64)

Recorded with `python3 scripts/run.py --warmup 1 --runs 5` (`5` timed runs after `1` warmup; values are medians in milliseconds). Compilers: `gcc 16.2.1` (`-O3 -std=c11 -lm`), `ldc2 1.43.0` (`-O3 -release -boundscheck=off`), `V 0.5.3` (`-prod`), `hlc 0.3.0` (`-O3`).

| Benchmark | C (`gcc`) | D (`ldc2`) | V (`v -prod`) | H (`hlc`) | Parity Checksum |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `01_sieve` | 69.63 ms | 68.43 ms | 70.42 ms | 70.73 ms | `RESULT=5761455:17422162` |
| `02_nbody` | 749.75 ms | 751.03 ms | 1857.48 ms | 746.12 ms | `RESULT=-169031665` |
| `03_matmul` | 17.90 ms | 19.52 ms | 18.91 ms | 18.83 ms | `RESULT=26242188:15750000` |
| `04_mandelbrot` | 772.20 ms | 824.42 ms | 772.98 ms | 824.38 ms | `RESULT=1594960:14681621457362101993` |
| `05_quicksort` | 92.24 ms | 92.37 ms | 93.03 ms | 91.71 ms | `RESULT=1:19606741146561:9231308693830019223:18446737634249660920` |
| `06_sha256` | 296.29 ms | 329.08 ms | 294.85 ms | 326.48 ms | `RESULT=52bc53846995fd9be5576e1806b9aa336ed6c8a7ca6dba6ee19ca791617d1a53` |
| `07_hashmap` | 149.98 ms | 146.33 ms | 152.12 ms | 148.08 ms | `RESULT=1500000:1500000:5625008250000` |
| `08_binary_trees` | 180.57 ms | 292.48 ms | 116.48 ms | 1529.09 ms | `RESULT=262143:14592688:131071` |
| `09_json_parse` | 11.59 ms | 10.89 ms | 11.93 ms | 11.65 ms | `RESULT=200000:3250000:4999950000:4999950000:66666` |
| `10_dijkstra` | 90.00 ms | 88.72 ms | 213.05 ms | 87.95 ms | `RESULT=1301433947 4191` |

*Notes:* In `08_binary_trees`, C uses manual `malloc`/`free` while H, D, and V rely on garbage collection; H's collector (`runtime/hl_gc.hln`) is the primary bottleneck on high-churn object graphs. Sample numbers reflect one machine and compiler snapshot and will vary by CPU and toolchain version.
