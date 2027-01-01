# hbench Synthetic Benchmarks (30 Languages)

> **Disclaimer:** These are **synthetic microbenchmarks**, not real-world applications. Numbers come from one Linux `x86_64` machine (`AMD Ryzen 9 7950X`) and one toolchain snapshot; results will differ across CPUs, OSes, compiler versions, flags, and real application workloads.

For harness rules and scoring details, see [`METHODOLOGY.md`](METHODOLOGY.md). Interactive tables, per-workload matrices, and control-baseline switching live at [langbench.org](https://langbench.org). Language-specific benchmark logs are maintained in:

- **H** (`hlc 0.5.6`): [langbench.org](https://langbench.org) ([`hlangdev/h-lang`](https://github.com/hlangdev/h-lang))
- **HV** (`hvc 0.1.3`): [`hlangdev/hv-lang`](https://github.com/hlangdev/hv-lang) — [`BENCHMARKS.md`](https://github.com/hlangdev/hv-lang/blob/main/BENCHMARKS.md)

---

## Full 30-Language Interleaved Suite (Build `01-02-27`)

### Methodology & Caveats

- **Suite:** 20 synthetic workloads across **30 languages** (`01_sieve`–`15_regex_nfa` single-threaded; `16_mt_mandelbrot`–`20_mt_binary_trees` parallel).
- **Parity check:** Every binary or script prints a deterministic `RESULT=...` checksum verified against `benchmarks/expected.json` (`20/20 exact RESULT= parity across all 30 languages`).
- **Speed sampling:** `1` interleaved cold pass × (`1` warmup + `3` timed runs) = `3` timed cold samples per `(language, workload)` cell (`1,800` total cold samples), measuring full process wall-clock lifetime including startup and JIT compilation where applicable. Control baseline is `C (gcc -O3)` anchored at `1.000x` (`Score 100.0`).
- **Steady-state sampling:** `3` passes × (`2` warmups + `5` timed runs) = `15` timed samples per cell (`900` total steady samples) for C, H, and HV, reported separately from cold rankings.
- **Memory sampling:** `python3 scripts/memory_bench.py --runs 3` across all 30 languages × 20 workloads (`1,800` Peak RSS observations) using a minimal native `vfork()` + `execvp()` + `wait4()` probe (`ru_maxrss` in KiB). Lower Peak RSS is better.
- **Conciseness suite:** `python3 scripts/conciseness.py` on `conciseness/01_log_report` (equal CSV access-log analyzer & JSON report across all 30 languages, idiomatic formatting, 0 anti-golf warnings, exact byte-for-byte `expected.txt` and `edge_expected.txt` parity). H uses standard `hlc -O2` for conciseness and `hlc -O3 --no-gc` for speed and memory.
- **Platform & Hardware:** `Linux x86_64`, `AMD Ryzen 9 7950X 16-Core Processor`.
- **Limits and implementation differences:**
  - Cold runs measure full process lifetime, including startup, runtime init, and JIT warmup.
  - C (gcc -O3 -std=c23 -pthread -lm) is fixed as the 1.000x (Score 100.0) control on every workload.
  - Only languages with 20/20 verified RESULT= output parity receive a rank.
  - 08_binary_trees and 20_mt_binary_trees use different memory strategies across languages: manual/RAII heap (C, C++, C3, Zig, H --no-gc, Koru, Mach), Box ownership (Rust, Blood, Sweat), ARC/ORC (Swift, Nim), checked Array<U32> free-list node pools (Dewdrop), flat index arenas (Fire), cleared RefArenas (Vx), and GC/managed runtimes (HV, D, V, Go, Haskell, Dart, OCaml, Kotlin, C#, F#, Scala, TypeScript, PHP, Elixir, Ruby). Use the Compute 18 view to exclude them.
  - Default release flags differ in ISA and safety defaults: Sweat (1.3.2) and Zig (-O ReleaseFast) emit 512-bit AVX-512 (%zmm) by default on the Ryzen 9 7950X host, Dewdrop (0.9.0) emits 256-bit x86-64-v3 (AVX2/FMA) by default, C3 (0.8.7) emits 256-bit AVX (%ymm, default --x86cpu=avx1) with unchecked bounds (-O3 implies --safe=no), and Vx (0.0.8) compiles for the host CPU (no baseline x86_64 flag; AVX2/AVX-512 where available), while C, C++, H (--no-gc), HV, Rust, and Mach (8.30.0) target baseline x86_64 SSE2. Rust, Go, C#, F#, Kotlin, Swift, Blood, and Sweat keep bounds checks on, Dewdrop uses --prove-strict zero-assume safe array proofs, and C, C++, C3, H (--no-gc), D (-boundscheck=off), Zig, Mach, and Vx use unchecked compute indexing.
  - Parallel workloads request 16 workers; Fire's parFor pool caps at 8 threads, and Koru (koruc 0.1.7) currently compiles .kz ports containing inline Zig blocks.
  - HV runs inside its Dual-Plane Broker/Target seccomp-bpf + Landlock sandbox on every timed run.
  - Reported binary sizes for C# (.dll), F# (.dll), Kotlin (.jar), Scala (.jar), Elixir (.beam), TypeScript (.ts), PHP (.php), and Ruby (.rb) exclude the shared runtime/VM.
  - Small gaps (~1-2%) fall within run-to-run noise; inspect the 3-run [min-max] spread before treating close ranks as distinct.

### Toolchain Versions

| Language | Compiler & Flags | Version |
| :--- | :--- | :--- |
| **Sweat** | `sweat build --release` | `sweat 1.3.2 (self-hosted, Tase Technologies)` |
| **Vx** | `vxc -O3` | `vxc 0.0.8 (3afdf182)` |
| **Koru** | `koruc -OReleaseFast` | `koruc 0.1.7` |
| **Mach** | `mach build -O --no-debug` | `8.30.0` |
| **Zig** | `zig build-exe -O ReleaseFast` | `0.17.1` |
| **H** | `hlc -O3 --no-gc` | `hlc 0.5.6` |
| **C** | `gcc -O3 -std=c23 -pthread -lm` | `gcc (GCC) 16.2.0` |
| **HV** | `hvc build` | `hvc 0.1.3` |
| **C++** | `g++ -O3 -std=c++26 -pthread -lm` | `g++ (GCC) 16.2.0` |
| **Rust** | `rustc -C opt-level=3` | `rustc 1.101.0 (4fe83d837 2026-12-22)` |
| **Blood** | `blood build --release --opt 3` | `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` |
| **Swift** | `swiftc -O` | `Swift version 6.4.4 (swift-6.4.4-RELEASE)` |
| **Dewdrop** | `dew build --opt release --prove-strict` | `dewdrop 0.9.0 (self-hosted)` |
| **C3** | `c3c compile -O3 -g0` | `C3 Compiler Version: 0.8.7` |
| **Nim** | `nim c -d:release --threads:on` | `Nim Compiler Version 2.4.4 [Linux: amd64]` |
| **D** | `ldc2 -O3 -release -boundscheck=off` | `LDC - the LLVM D compiler (1.43.0)` |
| **V** | `v -prod` | `V 0.5.3 c5e0272` |
| **Go** | `go build` | `go version go1.27.5 linux/amd64` |
| **Haskell** | `ghc -O2 -threaded -rtsopts` | `The Glorious Glasgow Haskell Compilation System, version 9.14.2` |
| **Dart** | `dart compile exe` | `Dart SDK version: 3.14.5 (stable) (Tue Dec 22 00:00:35 2026 -0800) on "linux_x64"` |
| **OCaml** | `ocamlopt -O2 -nodynlink` | `5.5.2` |
| **Kotlin** | `kotlinc -include-runtime / java -jar` | `info: kotlinc-jvm 2.5.0 (JRE 25.0.5-1+2-LTS)` |
| **C#** | `csc.dll -optimize+ / dotnet` | `11.0.101` |
| **F#** | `fsc.dll --optimize+ / dotnet` | `11.0.101` |
| **Scala** | `scalac / java -cp` | `Scala compiler version 3.10.1 -- Copyright 2002-2026, LAMP/EPFL` |
| **Fire** | `fire build --fast` | `fire 0.0.3-15` |
| **TypeScript** | `node (native TS strip-types)` | `v26.15.1` |
| **PHP** | `php -d opcache.jit=tracing (ZTS + ext-parallel)` | `PHP 8.6.1 (cli) (built: Dec 30 2026 00:59:48) (ZTS)` |
| **Elixir** | `elixirc / elixir (OTP 29 JIT)` | `Elixir 1.20.5 (OTP 29)` |
| **Ruby** | `ruby --yjit --yjit-call-threshold=1` | `ruby 4.1.0 (2026-12-30) +YJIT +PRISM [x86_64-linux]` |

### Speed Rankings (Cold Interleaved Geomean vs C `gcc -O3` = `1.000x`, Lower Is Faster)

| Rank | Language | All 20 vs C | Score (`C=100`) | 3-Run Spread | ST (`01`–`15`) | MT (`16`–`20`) | Compute 18 | Balanced 50/50 | Fastest in Row | Median Compile | Median Size |
| ---: | :--- | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Sweat | `0.633x` | `158.0` | `0.630x`–`0.648x` | `0.675x` | `0.521x` | `0.641x` | `0.593x` | 8 | `3.2 ms` | `12.2 KiB` |
| 2 | Vx | `0.874x` | `114.4` | `0.870x`–`0.875x` | `0.917x` | `0.755x` | `1.029x` | `0.832x` | 2 | `641.7 ms` | `28.8 KiB` |
| 3 | Koru | `0.908x` | `110.2` | `0.909x`–`0.924x` | `0.968x` | `0.749x` | `0.926x` | `0.851x` | 4 | `8362.7 ms` | `75.8 KiB` |
| 4 | Mach | `0.956x` | `104.6` | `0.953x`–`0.963x` | `0.965x` | `0.928x` | `0.986x` | `0.946x` | 1 | `405.2 ms` | `72.6 KiB` |
| 5 | Zig | `0.980x` | `102.0` | `0.979x`–`1.007x` | `1.019x` | `0.873x` | `1.019x` | `0.943x` | 3 | `8254.7 ms` | `3972.9 KiB` |
| 6 | **H (`hlc --no-gc`)** | `0.994x` | `100.6` | `0.987x`–`1.010x` | `1.004x` | `0.966x` | `0.985x` | `0.984x` | 0 | `96.5 ms` | `30.3 KiB` |
| 7 | C | `1.000x` | `100.0` | `1.000x`–`1.000x` | `1.000x` | `1.000x` | `1.000x` | `1.000x` | 0 | `74.4 ms` | `15.8 KiB` |
| 8 | **HV (`hvc`)** | `1.008x` | `99.2` | `1.008x`–`1.020x` | `0.977x` | `1.106x` | `1.018x` | `1.040x` | 0 | `161.2 ms` | `271.7 KiB` |
| 9 | C++ | `1.017x` | `98.3` | `1.011x`–`1.028x` | `1.021x` | `1.006x` | `1.010x` | `1.014x` | 0 | `354.3 ms` | `17.6 KiB` |
| 10 | Rust | `1.028x` | `97.3` | `1.028x`–`1.038x` | `1.025x` | `1.035x` | `1.020x` | `1.030x` | 0 | `91.2 ms` | `4503.2 KiB` |
| 11 | Blood | `1.053x` | `94.9` | `1.046x`–`1.059x` | `1.054x` | `1.051x` | `1.013x` | `1.053x` | 0 | `344.7 ms` | `117.6 KiB` |
| 12 | Swift | `1.108x` | `90.3` | `1.102x`–`1.125x` | `1.094x` | `1.150x` | `1.054x` | `1.122x` | 0 | `311.6 ms` | `23.8 KiB` |
| 13 | Dewdrop | `1.138x` | `87.9` | `1.120x`–`1.160x` | `1.245x` | `0.868x` | `1.058x` | `1.039x` | 0 | `27.9 ms` | `83.5 KiB` |
| 14 | C3 | `1.162x` | `86.1` | `1.150x`–`1.171x` | `1.140x` | `1.231x` | `1.149x` | `1.184x` | 1 | `875.7 ms` | `112.7 KiB` |
| 15 | Nim | `1.215x` | `82.3` | `1.206x`–`1.217x` | `1.280x` | `1.040x` | `1.361x` | `1.154x` | 0 | `979.0 ms` | `74.4 KiB` |
| 16 | D | `1.306x` | `76.6` | `1.262x`–`1.325x` | `1.055x` | `2.481x` | `1.023x` | `1.617x` | 1 | `105.9 ms` | `627.9 KiB` |
| 17 | V | `1.315x` | `76.1` | `1.297x`–`1.337x` | `1.243x` | `1.556x` | `1.228x` | `1.391x` | 0 | `213.1 ms` | `792.8 KiB` |
| 18 | Go | `1.495x` | `66.9` | `1.470x`–`1.498x` | `1.446x` | `1.653x` | `1.462x` | `1.546x` | 0 | `81.8 ms` | `2310.6 KiB` |
| 19 | Haskell | `1.722x` | `58.1` | `1.692x`–`1.741x` | `1.530x` | `2.454x` | `1.941x` | `1.938x` | 0 | `542.7 ms` | `1387.0 KiB` |
| 20 | Dart | `1.892x` | `52.9` | `1.883x`–`1.918x` | `1.645x` | `2.876x` | `1.941x` | `2.175x` | 0 | `629.1 ms` | `6411.7 KiB` |
| 21 | OCaml | `2.154x` | `46.4` | `2.120x`–`2.185x` | `2.162x` | `2.131x` | `2.557x` | `2.146x` | 0 | `99.6 ms` | `2750.7 KiB` |
| 22 | Kotlin | `2.271x` | `44.0` | `2.255x`–`2.276x` | `1.876x` | `4.029x` | `2.538x` | `2.749x` | 0 | `2268.0 ms` | `5806.2 KiB` |
| 23 | C# | `2.593x` | `38.6` | `2.586x`–`2.600x` | `2.208x` | `4.202x` | `2.542x` | `3.046x` | 0 | `361.6 ms` | `5.5 KiB` |
| 24 | F# | `2.800x` | `35.7` | `2.781x`–`2.840x` | `2.408x` | `4.401x` | `2.769x` | `3.255x` | 0 | `641.9 ms` | `8.5 KiB` |
| 25 | Scala | `2.933x` | `34.1` | `2.882x`–`2.952x` | `2.446x` | `5.057x` | `3.167x` | `3.517x` | 0 | `1146.9 ms` | `7.5 KiB` |
| 26 | Fire | `3.133x` | `31.9` | `3.101x`–`3.168x` | `2.600x` | `5.482x` | `3.822x` | `3.775x` | 0 | `99.5 ms` | `40.2 KiB` |
| 27 | TypeScript | `3.479x` | `28.7` | `3.462x`–`3.486x` | `3.010x` | `5.369x` | `3.597x` | `4.020x` | 0 | `34.5 ms` | `4.0 KiB` |
| 28 | PHP | `7.072x` | `14.1` | `7.036x`–`7.228x` | `7.041x` | `7.166x` | `6.766x` | `7.104x` | 0 | `44.6 ms` | `3.8 KiB` |
| 29 | Elixir | `17.707x` | `5.6` | `17.680x`–`17.823x` | `18.234x` | `16.216x` | `22.219x` | `17.195x` | 0 | `268.2 ms` | `9.4 KiB` |
| 30 | Ruby | `20.794x` | `4.8` | `20.636x`–`21.193x` | `21.832x` | `17.966x` | `26.183x` | `19.805x` | 0 | `5.0 ms` | `2.6 KiB` |

### Peak RSS Memory Footprint Rankings (`3` Interleaved Runs/Cell, Lower Is Better)

| Rank | Language | All 20 vs C | Score (`C=100`) | Small Baseline | Heavy Memory | Median RSS | Max RSS | Lowest in Row |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Sweat | `0.663x` | `150.8` | `0.666x` | `0.615x` | `4,096 KiB` | `104,144 KiB` | 8 |
| 2 | Mach | `0.727x` | `137.6` | `0.667x` | `0.645x` | `4,964 KiB` | `104,416 KiB` | 5 |
| 3 | Dewdrop | `0.727x` | `137.5` | `0.629x` | `0.739x` | `4,096 KiB` | `107,664 KiB` | 4 |
| 4 | Koru | `0.851x` | `117.5` | `0.781x` | `0.800x` | `5,420 KiB` | `105,780 KiB` | 0 |
| 5 | C3 | `0.892x` | `112.0` | `0.749x` | `0.940x` | `6,380 KiB` | `107,716 KiB` | 0 |
| 6 | Nim | `0.956x` | `104.6` | `1.005x` | `0.885x` | `5,800 KiB` | `133,352 KiB` | 0 |
| 7 | Zig | `0.959x` | `104.2` | `0.675x` | `0.802x` | `7,470 KiB` | `105,108 KiB` | 2 |
| 8 | **H (`hlc --no-gc`)** | `0.976x` | `102.4` | `0.927x` | `0.966x` | `6,330 KiB` | `107,872 KiB` | 0 |
| 9 | Fire | `0.990x` | `101.0` | `0.973x` | `1.040x` | `7,270 KiB` | `99,492 KiB` | 1 |
| 10 | C | `1.000x` | `100.0` | `1.000x` | `1.000x` | `6,500 KiB` | `107,968 KiB` | 0 |
| 11 | Blood | `1.009x` | `99.1` | `0.942x` | `1.024x` | `6,830 KiB` | `132,256 KiB` | 0 |
| 12 | Rust | `1.095x` | `91.3` | `1.098x` | `1.050x` | `7,016 KiB` | `108,272 KiB` | 0 |
| 13 | **HV (`hvc`)** | `1.102x` | `90.7` | `1.135x` | `1.061x` | `6,632 KiB` | `107,716 KiB` | 0 |
| 14 | D | `1.279x` | `78.2` | `1.292x` | `1.287x` | `7,356 KiB` | `125,632 KiB` | 0 |
| 15 | C++ | `1.435x` | `69.7` | `1.759x` | `1.259x` | `8,108 KiB` | `109,276 KiB` | 0 |
| 16 | V | `1.470x` | `68.0` | `1.536x` | `1.479x` | `8,472 KiB` | `109,456 KiB` | 0 |
| 17 | Vx | `1.585x` | `63.1` | `2.273x` | `1.274x` | `8,672 KiB` | `110,268 KiB` | 0 |
| 18 | Go | `2.156x` | `46.4` | `2.583x` | `1.660x` | `13,956 KiB` | `139,312 KiB` | 0 |
| 19 | Haskell | `2.213x` | `45.2` | `2.956x` | `1.486x` | `10,852 KiB` | `115,320 KiB` | 0 |
| 20 | OCaml | `2.417x` | `41.4` | `2.522x` | `1.739x` | `14,228 KiB` | `111,196 KiB` | 0 |
| 21 | Swift | `2.431x` | `41.1` | `3.868x` | `1.865x` | `12,782 KiB` | `116,268 KiB` | 0 |
| 22 | Dart | `2.639x` | `37.9` | `3.015x` | `2.282x` | `12,122 KiB` | `308,112 KiB` | 0 |
| 23 | Ruby | `3.999x` | `25.0` | `7.980x` | `2.408x` | `23,216 KiB` | `186,332 KiB` | 0 |
| 24 | C# | `6.440x` | `15.5` | `13.076x` | `4.346x` | `36,066 KiB` | `164,936 KiB` | 0 |
| 25 | F# | `6.948x` | `14.4` | `14.898x` | `4.444x` | `40,110 KiB` | `167,924 KiB` | 0 |
| 26 | Kotlin | `11.730x` | `8.5` | `21.569x` | `8.691x` | `63,726 KiB` | `414,200 KiB` | 0 |
| 27 | Scala | `13.388x` | `7.5` | `25.977x` | `9.584x` | `74,814 KiB` | `411,520 KiB` | 0 |
| 28 | TypeScript | `20.269x` | `4.9` | `30.639x` | `12.030x` | `88,794 KiB` | `809,160 KiB` | 0 |
| 29 | Elixir | `21.679x` | `4.6` | `34.328x` | `15.661x` | `116,490 KiB` | `772,132 KiB` | 0 |
| 30 | PHP | `24.124x` | `4.1` | `44.356x` | `14.758x` | `129,348 KiB` | `1,160,056 KiB` | 0 |

### Equal-Program Code Conciseness (`conciseness/01_log_report`, Lower SLOC Is Shorter)

| Rank | Language | SLOC | vs C | Non-WS Bytes | Tokens | Raw Lines | Max Line |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Sweat | `63` | `0.38x` | `1,506` | `563` | `68` | `118` |
| 2 | Ruby | `65` | `0.40x` | `1,190` | `434` | `76` | `75` |
| 3 | F# | `67` | `0.41x` | `1,989` | `619` | `75` | `126` |
| 4 | Elixir | `77` | `0.47x` | `1,853` | `688` | `93` | `108` |
| 5 | PHP | `81` | `0.49x` | `1,702` | `608` | `89` | `82` |
| 6 | Haskell | `85` | `0.52x` | `2,546` | `832` | `97` | `115` |
| 7 | Nim | `88` | `0.54x` | `1,684` | `601` | `97` | `80` |
| 8 | D | `89` | `0.54x` | `1,983` | `734` | `97` | `111` |
| 9 | C# | `90` | `0.55x` | `2,370` | `795` | `98` | `131` |
| 10 | Kotlin | `91` | `0.56x` | `2,038` | `692` | `98` | `117` |
| 11 | Dart | `104` | `0.63x` | `1,929` | `672` | `116` | `79` |
| 12 | TypeScript | `110` | `0.67x` | `1,995` | `739` | `125` | `88` |
| 13 | Swift | `110` | `0.67x` | `2,253` | `696` | `120` | `116` |
| 14 | Scala | `114` | `0.69x` | `2,421` | `885` | `122` | `105` |
| 15 | OCaml | `118` | `0.72x` | `2,501` | `822` | `124` | `122` |
| 16 | C++ | `120` | `0.73x` | `3,035` | `1,186` | `133` | `110` |
| 17 | Go | `125` | `0.76x` | `2,192` | `733` | `135` | `75` |
| 18 | Rust | `136` | `0.83x` | `2,562` | `993` | `145` | `129` |
| 19 | Fire | `148` | `0.90x` | `3,569` | `1,300` | `165` | `112` |
| 20 | C3 | `149` | `0.91x` | `2,742` | `999` | `162` | `114` |
| 21 | Koru | `152` | `0.93x` | `4,065` | `1,455` | `166` | `119` |
| 22 | Zig | `155` | `0.94x` | `3,926` | `1,484` | `167` | `100` |
| 23 | V | `162` | `0.99x` | `2,496` | `829` | `172` | `109` |
| 24 | C | `164` | `1.00x` | `3,962` | `1,614` | `178` | `97` |
| 25 | H | `168` | `1.02x` | `2,556` | `851` | `178` | `110` |
| 26 | HV | `172` | `1.05x` | `2,682` | `947` | `185` | `110` |
| 27 | Vx | `201` | `1.23x` | `3,947` | `1,689` | `217` | `127` |
| 28 | Dewdrop | `210` | `1.28x` | `4,690` | `1,883` | `231` | `106` |
| 29 | Blood | `225` | `1.37x` | `4,169` | `1,725` | `239` | `107` |
| 30 | Mach | `233` | `1.42x` | `4,820` | `2,101` | `251` | `113` |

### H (`0.5.6 --no-gc`) and HV (`0.1.3`) vs C Breakdown (3-Sample Cold Medians)

| Benchmark | C (`gcc`) | H (`hlc --no-gc`) | H / C | HV (`hvc`) | HV / C | Parity Checksum |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `01_sieve` | 72.23 ms | **73.89 ms** | `1.02x` | **70.61 ms** | `0.98x` | `RESULT=5761455:17422162` |
| `02_nbody` | 748.25 ms | **758.44 ms** | `1.01x` | **758.51 ms** | `1.01x` | `RESULT=-169031665` |
| `03_matmul` | 17.95 ms | **18.57 ms** | `1.03x` | **19.53 ms** | `1.09x` | `RESULT=26242188:15750000` |
| `04_mandelbrot` | 771.33 ms | **822.23 ms** | `1.07x` | **824.33 ms** | `1.07x` | `RESULT=1594960:14681621457362101993` |
| `05_quicksort` | 91.51 ms | **87.74 ms** | `0.96x` | **90.47 ms** | `0.99x` | `RESULT=1:19606741146561:9231308693830019223:18446737634249660920` |
| `06_sha256` | 293.30 ms | **332.06 ms** | `1.13x` | **338.01 ms** | `1.15x` | `RESULT=52bc53846995fd9be5576e1806b9aa336ed6c8a7ca6dba6ee19ca791617d1a53` |
| `07_hashmap` | 118.47 ms | **118.78 ms** | `1.00x` | **117.43 ms** | `0.99x` | `RESULT=1500000:1500000:5625008250000` |
| `08_binary_trees` | 140.76 ms | **155.41 ms** | `1.10x` | **83.45 ms** | `0.59x` | `RESULT=262143:14592688:131071` |
| `09_json_parse` | 9.54 ms | **9.55 ms** | `1.00x` | **10.49 ms** | `1.10x` | `RESULT=200000:3250000:4999950000:4999950000:66666` |
| `10_dijkstra` | 89.53 ms | **92.64 ms** | `1.03x` | **91.36 ms** | `1.02x` | `RESULT=1301433947 4191` |
| `11_fft` | 80.46 ms | **72.91 ms** | `0.91x` | **73.08 ms** | `0.91x` | `RESULT=3998720:789757` |
| `12_raytrace` | 16.47 ms | **16.36 ms** | `0.99x` | **17.21 ms** | `1.04x` | `RESULT=9817260:12124669:15460613` |
| `13_lz77` | 37.46 ms | **35.92 ms** | `0.96x` | **36.19 ms** | `0.97x` | `RESULT=1843973:6235489784869813101` |
| `14_blake3` | 135.16 ms | **142.54 ms** | `1.05x` | **142.42 ms** | `1.05x` | `RESULT=4ec337e3aad2c0aaa15e0b62f2e7d10c41aba0c3a4fa48f439e41c686e797ca7` |
| `15_regex_nfa` | 382.07 ms | **310.58 ms** | `0.81x` | **322.32 ms** | `0.84x` | `RESULT=99806:12534607399846086761` |
| `16_mt_mandelbrot` | 207.72 ms | **220.41 ms** | `1.06x` | **220.99 ms** | `1.06x` | `RESULT=6380124:1738002543:16431120539883852268` |
| `17_mt_matmul` | 20.32 ms | **16.08 ms** | `0.79x` | **18.54 ms** | `0.91x` | `RESULT=2000000:148533203` |
| `18_mt_raytrace` | 66.90 ms | **65.74 ms** | `0.98x` | **75.08 ms** | `1.12x` | `RESULT=39265129:48494499:61838188` |
| `19_mt_blake3` | 24.21 ms | **23.19 ms** | `0.96x` | **25.59 ms** | `1.06x` | `RESULT=7e55f4b606e0aa92765d4bddc23eedee246c3007f5f09ea69c06433f806f1d2c:4276244280556121230` |
| `20_mt_binary_trees` | 52.89 ms | **56.15 ms** | `1.06x` | **75.98 ms** | `1.44x` | `RESULT=262143:29185376:131071` |

## Reproducing Locally

```bash
git clone https://github.com/hlangdev/hbench.git
cd hbench
make build
./build/hlbench all --compile-time --binary-size --warmup 1 --runs 3 --interleave --json results.json
python3 scripts/memory_bench.py --runs 3 --json results/memory_20lang.json
python3 scripts/conciseness.py --json results/conciseness.json
```
