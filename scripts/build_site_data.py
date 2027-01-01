#!/usr/bin/env python3
"""Build verified 3-pass benchmark dataset for langbench.org.

Can ingest raw 3-pass cold/steady hlbench JSON exports (--ingest-dir <dir>) into
results/3pass_20lang.json, and deterministically builds site/src/data/benchmarks.json
and site/public/data.json from results/3pass_20lang.json + benchmarks/workloads.json
+ benchmarks/expected.json.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import re
import statistics
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import chart as bench_chart  # noqa: E402

EXCLUDED_ACTIVE_LANGS = {"aln", "metl", "lua", "cr"}

LANG_META = {
    "c": {"name": "C", "ext": "c", "tier": "Native AOT", "flags": "gcc -O3 -std=c23 -pthread -lm", "memory": "Manual (malloc/free)", "note": "Control baseline (1.000x / 100.0). Baseline x86_64 without -march=native.", "repo": "https://github.com/gcc-mirror/gcc"},
    "cpp": {"name": "C++", "ext": "cpp", "tier": "Native AOT", "flags": "g++ -O3 -std=c++26 -pthread -lm", "memory": "Manual / RAII", "note": "C++26 with std::thread for parallel workloads.", "repo": "https://github.com/gcc-mirror/gcc"},
    "c3": {"name": "C3", "ext": "c3", "tier": "Native AOT", "flags": "c3c compile -O3 -g0", "memory": "Manual (malloc/free)", "note": "C ABI-compatible LLVM 23 AOT language; -O3 implies --safe=no (unchecked bounds) with strict FP math and emits 256-bit AVX (%ymm, default --x86cpu=avx1, no AVX2/AVX-512/FMA); -g0 omits debug sections.", "repo": "https://github.com/c3lang/c3c"},
    "zig": {"name": "Zig", "ext": "zig", "tier": "Native AOT", "flags": "zig build-exe -O ReleaseFast", "memory": "Manual allocator", "note": "ReleaseFast native builds.", "repo": "https://github.com/ziglang/zig"},
    "rs": {"name": "Rust", "ext": "rs", "tier": "Native AOT", "flags": "rustc -C opt-level=3", "memory": "Ownership / Box", "note": "Bounds checks enabled by default.", "repo": "https://github.com/rust-lang/rust"},
    "d": {"name": "D", "ext": "d", "tier": "Native AOT", "flags": "ldc2 -O3 -release -boundscheck=off", "memory": "GC (-boundscheck=off)", "note": "LDC LLVM backend; GC contention affects 20_mt_binary_trees.", "repo": "https://github.com/ldc-developers/ldc"},
    "v": {"name": "V", "ext": "v", "tier": "Native AOT", "flags": "v -prod", "memory": "GC / autofree", "note": "Compiled with v -prod.", "repo": "https://github.com/vlang/v"},
    "go": {"name": "Go", "ext": "go", "tier": "Native AOT", "flags": "go build", "memory": "Concurrent GC", "note": "Bounds checks enabled; goroutines for parallel workloads.", "repo": "https://github.com/golang/go"},
    "cs": {"name": "C#", "ext": "cs", "tier": "Managed / JIT", "flags": "csc.dll -optimize+ / dotnet", "memory": "Generational GC", "note": "Cold runs include .NET startup and JIT; size is managed .dll only.", "repo": "https://github.com/dotnet/roslyn"},
    "scala": {"name": "Scala", "ext": "scala", "tier": "Managed / JIT", "flags": "scalac / java -cp", "memory": "JVM GC", "note": "Cold runs include JVM startup and JIT; size is .jar only.", "repo": "https://github.com/scala/scala3"},
    "h": {"name": "H", "ext": "hln", "tier": "Native AOT", "flags": "hlc -O3 --no-gc", "memory": "Manual (--no-gc, @[nogc])", "note": "No GC linked; Heap.alloc/Heap.free for binary trees.", "repo": "https://github.com/hlangdev/h-lang"},
    "hv": {"name": "HV", "ext": "hlv", "tier": "Native AOT", "flags": "hvc build", "memory": "GC in dual-plane sandbox", "note": "Runs inside HV Broker/Target seccomp-bpf + Landlock sandbox on every timed run.", "repo": "https://github.com/hlangdev/hv-lang"},
    "aln": {"name": "Alien", "ext": "aln", "tier": "Native AOT", "flags": "alien --file bench.aln -O2 --out-elf", "memory": "GC / Managed", "note": "Zero-libc ELF64; emits AVX2/FMA3 by default on x86_64.", "repo": "https://github.com/alienlang/alien"},
    "metl": {"name": "Metal", "ext": "metl", "tier": "Native AOT", "flags": "metal build --io [--workers] --opt", "memory": "Static arena (08/20)", "note": "Uses static arenas/free-lists without heap malloc on binary trees.", "repo": "https://github.com/ParkerrDev/metal-lang"},
    "swt": {"name": "Sweat", "ext": "swt", "tier": "Native AOT", "flags": "sweat build --release", "memory": "Ownership / Box", "note": "Self-hosted compiler with bounds checks enabled; emits 512-bit AVX-512 (%zmm) by default on AVX-512 x86_64 hosts.", "repo": "https://github.com/taserob/sweat-lang"},
    "blood": {"name": "Blood", "ext": "blood", "tier": "Native AOT", "flags": "blood build --release --opt 3", "memory": "Ownership / Box", "note": "Bounds/ownership checks enabled; std.tasks.PoolTasks for parallel workloads.", "repo": "https://github.com/anomalyco/blood"},
    "ocaml": {"name": "OCaml", "ext": "ml", "tier": "Native AOT", "flags": "ocamlopt -O2 -nodynlink", "memory": "GC (OCaml 5 domains)", "note": "Allocates distinct tree nodes at every depth; Domain.spawn for parallel workloads.", "repo": "https://github.com/ocaml/ocaml"},
    "rb": {"name": "Ruby", "ext": "rb", "tier": "Scripting", "flags": "ruby --yjit --yjit-call-threshold=1", "memory": "GC (+YJIT)", "note": "Startup and YJIT included; Process.fork workers for MT; size is script only.", "repo": "https://github.com/ruby/ruby"},
    "php": {"name": "PHP", "ext": "php", "tier": "Scripting", "flags": "php -d opcache.jit=tracing (ZTS + ext-parallel)", "memory": "Refcount + cycle GC", "note": "Tracing JIT + ext-parallel for MT; size is script only.", "repo": "https://github.com/php/php-src"},
    "fire": {"name": "Fire", "ext": "fire", "tier": "Native AOT", "flags": "fire build --fast", "memory": "Index-arena ByteBuf", "note": "Flat index arenas on binary trees; parFor thread pool caps below 16 threads.", "repo": "https://github.com/justrach/firelang"},
    "koru": {"name": "Koru", "ext": "k", "tier": "Native AOT", "flags": "koruc build bench.k -OReleaseFast", "memory": "Explicit / checked ownership", "note": "Koru source compiled via the Zig backend.", "repo": "https://github.com/korulang/koru"},
    "nim": {"name": "Nim", "ext": "nim", "tier": "Native AOT", "flags": "nim c -d:release --threads:on", "memory": "ORC (ARC + cycle collector)", "note": "Compiles to C with Nim 2.4 ORC memory management and native OS threads.", "repo": "https://github.com/nim-lang/Nim"},
    "lua": {"name": "Lua", "ext": "lua", "tier": "Scripting", "flags": "lua (5.5.1)", "memory": "Incremental/generational GC", "note": "Reference PUC-Rio Lua 5.5.1 interpreter; child lua worker processes via io.popen for MT; size is script only.", "repo": "https://github.com/lua/lua"},
    "ts": {"name": "TypeScript", "ext": "ts", "tier": "Managed / JIT", "flags": "node (native TS strip-types)", "memory": "V8 Generational GC", "note": "Runs TypeScript natively on Node.js 26 V8 with worker_threads for MT; size is script only.", "repo": "https://github.com/microsoft/TypeScript"},
    "fs": {"name": "F#", "ext": "fs", "tier": "Managed / JIT", "flags": "fsc.dll --optimize+ / dotnet", "memory": "Generational GC (.NET)", "note": "Cold runs include .NET startup and JIT; size is managed .dll only.", "repo": "https://github.com/dotnet/fsharp"},
    "hs": {"name": "Haskell", "ext": "hs", "tier": "Native AOT", "flags": "ghc -O2 -threaded -rtsopts", "memory": "Generational GC (GHC RTS)", "note": "Compiled with GHC 9.14.2; MT workloads run with +RTS -N16 -RTS.", "repo": "https://github.com/ghc/ghc"},
    "kt": {"name": "Kotlin", "ext": "kt", "tier": "Managed / JIT", "flags": "kotlinc -include-runtime / java -jar", "memory": "JVM GC", "note": "Cold runs include JVM startup and JIT; size is .jar with Kotlin stdlib.", "repo": "https://github.com/JetBrains/kotlin"},
    "swift": {"name": "Swift", "ext": "swift", "tier": "Native AOT", "flags": "swiftc -O", "memory": "ARC", "note": "Swift 6.4.4 native release builds with ARC and OS threads for MT.", "repo": "https://github.com/swiftlang/swift"},
    "dart": {"name": "Dart", "ext": "dart", "tier": "Native AOT", "flags": "dart compile exe", "memory": "Generational GC (Dart AOT)", "note": "Ahead-of-time native snapshot executable via dart compile exe; Isolates for MT.", "repo": "https://github.com/dart-lang/sdk"},
    "cr": {"name": "Crystal", "ext": "cr", "tier": "Native AOT", "flags": "crystal build --release --no-debug", "memory": "Boehm GC", "note": "Crystal 1.22.3 LLVM AOT release builds with parallel execution contexts for MT.", "repo": "https://github.com/crystal-lang/crystal"},
    "ex": {"name": "Elixir", "ext": "ex", "tier": "Managed / JIT", "flags": "elixirc / elixir (OTP 29 JIT)", "memory": "Per-process BEAM GC", "note": "Precompiled BEAM bytecode running on Erlang/OTP 29 JIT with Task.async_stream for MT; size is .beam only.", "repo": "https://github.com/elixir-lang/elixir"},
    "dew": {"name": "Dewdrop", "ext": "dew", "tier": "Native AOT", "flags": "dew build --opt release --prove-strict", "memory": "Checked arrays / regions (zero-GC)", "note": "Self-hosted direct-to-SSA compiler emitting static zero-libc x86-64-v3 (AVX2/FMA) binaries; --prove-strict certifies zero-assume formal invariants for Pass D bounds/guard elision, recursive Array-backed free-list node pools on 08/20, and portable scoped spawn/join with DEW_TASK_WORKERS=16 for MT.", "repo": "https://github.com/dewdrop-org/dewdrop"},
    "mach": {"name": "Mach", "ext": "mach", "tier": "Native AOT", "flags": "mach build -O --no-debug", "memory": "Manual (zero-GC)", "note": "Self-hosted compiler and linker with zero-libc Mach stdlib targeting native x86_64.", "repo": "https://github.com/briar-systems/mach"},
    "vx": {"name": "Vx", "ext": "vx", "tier": "Native AOT", "flags": "vxc -O3", "memory": "Ownership / RefArena (08/20)", "note": "LLVM 22 AOT (release toolchain, vxc --action emit-exe); targets the host CPU by default (AVX2/AVX-512 on x86_64); hot loops use unchecked indexing.", "repo": "https://github.com/vx-lang/Vx"},
}


def load_workloads() -> list[dict]:
    items = json.loads((ROOT / "benchmarks" / "workloads.json").read_text(encoding="utf-8"))
    expected = json.loads((ROOT / "benchmarks" / "expected.json").read_text(encoding="utf-8"))
    out = []
    for item in items:
        wid = item["id"]
        out.append({
            "id": wid,
            "name": item["name"],
            "stress_area": item["stress_area"],
            "threading": item.get("threading", "multi-threaded" if "_mt_" in wid else "single-threaded"),
            "expected_result": expected[wid],
        })
    return out


def geomean(vals: list[float]) -> float:
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def clean_version(raw: str) -> str:
    s = raw.strip().rstrip(":")
    s = re.sub(r"^C3 Compiler Version:\s+", "C3 Compiler Version: ", s)
    s = re.sub(r"\s*\(ZTS zig sh: zig: command not found\)", " (ZTS)", s)
    s = re.sub(r"\b(\d+\.\d+\.\d+)\.(\d+)\b", r"\1-\2", s)
    return s


def ingest_passes(ingest_dir: Path, build_id: str | None = None) -> dict:
    def load_pass_group(prefix: str) -> list[dict]:
        matches = sorted(
            ingest_dir.glob(f"{prefix}*.json"),
            key=lambda p: int(re.search(r"(\d+)$", p.stem).group(1)) if re.search(r"(\d+)$", p.stem) else 0,
        )
        if not matches:
            raise FileNotFoundError(f"No {prefix}*.json files found in {ingest_dir}")
        return [json.loads(p.read_text(encoding="utf-8")) for p in matches]

    cold = load_pass_group("cold_pass")
    steady = load_pass_group("steady_pass")
    res_dir = ROOT / "results"
    prev_path = res_dir / "3pass_20lang.json"
    prev_snap = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.is_file() else {}
    meta_path = ingest_dir / "compile_size_meta.json"
    ext_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}

    benches = list(cold[0]["benchmarks"].keys())
    langs = list(cold[0]["benchmarks"][benches[0]]["timings_ms"].keys())
    s_langs = list(steady[0]["benchmarks"][benches[0]]["timings_ms"].keys())

    cold_matrix: dict[str, dict[str, float]] = {}
    cold_pass_medians: dict[str, dict[str, list[float]]] = {}
    compile_ms_by_lang: dict[str, list[float]] = {l: [] for l in langs}
    size_kib_by_lang: dict[str, list[float]] = {l: [] for l in langs}

    for b in benches:
        cold_matrix[b] = {}
        cold_pass_medians[b] = {}
        for l in langs:
            samples: list[float] = []
            p_meds: list[float] = []
            for p in cold:
                t = p["benchmarks"][b]["timings_ms"][l]
                samples.extend(t["samples"])
                p_meds.append(round(float(t["median"]), 3))
            cold_matrix[b][l] = round(statistics.median(samples), 3)
            if len(cold) == 1 and len(samples) >= 2:
                cold_pass_medians[b][l] = [round(float(s), 3) for s in samples]
            else:
                cold_pass_medians[b][l] = p_meds
            t0 = cold[0]["benchmarks"][b]["timings_ms"][l]
            if "compile_ms" in t0:
                compile_ms_by_lang[l].append(float(t0["compile_ms"]))
            if "binary_bytes" in t0:
                size_kib_by_lang[l].append(float(t0["binary_bytes"]) / 1024.0)

    median_compile_ms: dict[str, float] = {}
    median_size_kib: dict[str, float] = {}
    for l in langs:
        if len(compile_ms_by_lang[l]) == len(benches):
            median_compile_ms[l] = round(statistics.median(compile_ms_by_lang[l]), 1)
        elif l in ext_meta.get("compile_ms", {}):
            median_compile_ms[l] = round(float(ext_meta["compile_ms"][l]), 1)
        elif l in prev_snap.get("median_compile_ms", {}):
            median_compile_ms[l] = round(float(prev_snap["median_compile_ms"][l]), 1)
        else:
            raise KeyError(f"Missing compile_ms for language '{l}'")
        if len(size_kib_by_lang[l]) == len(benches):
            median_size_kib[l] = round(statistics.median(size_kib_by_lang[l]), 1)
        elif l in ext_meta.get("size_kib", {}):
            median_size_kib[l] = round(float(ext_meta["size_kib"][l]), 1)
        elif l in prev_snap.get("median_size_kib", {}):
            median_size_kib[l] = round(float(prev_snap["median_size_kib"][l]), 1)
        else:
            raise KeyError(f"Missing binary_bytes/size_kib for language '{l}'")

    steady_matrix: dict[str, dict[str, float]] = {}
    for b in benches:
        steady_matrix[b] = {}
        for l in s_langs:
            samples = []
            for p in steady:
                samples.extend(p["benchmarks"][b]["timings_ms"][l]["samples"])
            steady_matrix[b][l] = round(statistics.median(samples), 3)

    snapshot = {
        "schema_version": 2,
        "build_id": build_id or prev_snap.get("build_id", "01-01-27"),
        "platform": cold[0]["platform"],
        "cpu": cold[0]["cpu"],
        "passes": len(cold),
        "cold_passes": len(cold),
        "steady_passes": len(steady),
        "cold_warmup_per_pass": int(cold[0]["warmup"]),
        "cold_runs_per_pass": int(cold[0]["runs"]),
        "steady_warmup_per_pass": int(steady[0]["warmup"]),
        "steady_runs_per_pass": int(steady[0]["runs"]),
        "interleaved": bool(cold[0]["interleaved"]),
        "control_lang": "c",
        "compilers": {l: clean_version(cold[0]["compilers"][l]) for l in langs},
        "median_compile_ms": median_compile_ms,
        "median_size_kib": median_size_kib,
        "cold_matrix_ms": cold_matrix,
        "cold_pass_medians_ms": cold_pass_medians,
        "steady_langs": s_langs,
        "steady_matrix_ms": steady_matrix,
    }
    res_dir.mkdir(parents=True, exist_ok=True)
    out_path = res_dir / "3pass_20lang.json"
    out_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size} B)")
    return snapshot


def build_dataset(snapshot: dict) -> dict:
    workloads_meta = load_workloads()
    w_ids = [w["id"] for w in workloads_meta]
    st_ids = [w["id"] for w in workloads_meta if w["threading"] == "single-threaded"]
    mt_ids = [w["id"] for w in workloads_meta if w["threading"] == "multi-threaded"]
    comp18_ids = [wid for wid in w_ids if wid not in ("08_binary_trees", "20_mt_binary_trees")]

    matrix_ms = {
        w: {lid: v for lid, v in row.items() if lid not in EXCLUDED_ACTIVE_LANGS}
        for w, row in snapshot["cold_matrix_ms"].items()
    }
    pass_meds = {
        w: {lid: v for lid, v in row.items() if lid not in EXCLUDED_ACTIVE_LANGS}
        for w, row in snapshot["cold_pass_medians_ms"].items()
    }
    lang_ids = [lid for lid in snapshot["compilers"].keys() if lid not in EXCLUDED_ACTIVE_LANGS]

    cold_passes = int(snapshot.get("cold_passes", snapshot.get("passes", 1)))
    steady_passes = int(snapshot.get("steady_passes", snapshot.get("passes", 3)))

    # Compute rankings with C as 1.000x (Score 100.0) control
    lang_records = []
    for lid in lang_ids:
        meta = LANG_META[lid]
        all20 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in w_ids])
        st15 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in st_ids])
        mt5 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in mt_ids])
        bal5050 = math.sqrt(st15 * mt5)
        comp18 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in comp18_ids])

        spread_slices = min(len(pass_meds[w][lid]) for w in w_ids)
        pass_all20 = []
        for p_idx in range(spread_slices):
            pass_all20.append(
                geomean([pass_meds[w][lid][p_idx] / pass_meds[w]["c"][p_idx] for w in w_ids])
            )

        wins = sum(1 for w in w_ids if min(matrix_ms[w], key=matrix_ms[w].get) == lid)

        lang_records.append({
            "id": lid,
            "name": meta["name"],
            "ext": meta["ext"],
            "color": bench_chart.LANG_HEX[meta["name"]],
            "tier": meta["tier"],
            "flags": meta["flags"],
            "version": snapshot["compilers"][lid],
            "memory": meta["memory"],
            "note": meta["note"],
            "repo": meta["repo"],
            "is_control": lid == "c",
            "geomean_vs_c": round(all20, 4),
            "score_c100": round(100.0 / all20, 1),
            "pass_min_vs_c": round(min(pass_all20), 4),
            "pass_max_vs_c": round(max(pass_all20), 4),
            "balanced_st_mt_vs_c": round(bal5050, 4),
            "compute18_vs_c": round(comp18, 4),
            "st_vs_c": round(st15, 4),
            "mt_vs_c": round(mt5, 4),
            "fastest_in_row": wins,
            "median_compile_ms": snapshot["median_compile_ms"][lid],
            "median_size_kib": snapshot["median_size_kib"][lid],
            "coverage": len(w_ids),
        })

    lang_records.sort(key=lambda r: r["geomean_vs_c"])
    for idx, rec in enumerate(lang_records, 1):
        rec["rank_vs_c"] = idx

    workloads = []
    for w in workloads_meta:
        wid = w["id"]
        best_id, best_ms = min(matrix_ms[wid].items(), key=lambda kv: kv[1])
        best_name = LANG_META[best_id]["name"]
        workloads.append({
            **w,
            "fastest_lang_id": best_id,
            "fastest_lang": best_name,
            "fastest_ms": best_ms,
        })

    steady_langs = [lid for lid in snapshot["steady_langs"] if lid not in EXCLUDED_ACTIVE_LANGS]
    steady_ms = {
        w: {lid: v for lid, v in row.items() if lid not in EXCLUDED_ACTIVE_LANGS}
        for w, row in snapshot["steady_matrix_ms"].items()
    }
    steady_summary = []
    for lid in steady_langs:
        a20 = geomean([steady_ms[w][lid] / steady_ms[w]["c"] for w in w_ids])
        st = geomean([steady_ms[w][lid] / steady_ms[w]["c"] for w in st_ids])
        mt = geomean([steady_ms[w][lid] / steady_ms[w]["c"] for w in mt_ids])
        c18 = geomean([steady_ms[w][lid] / steady_ms[w]["c"] for w in comp18_ids])
        steady_summary.append({
            "id": lid,
            "name": LANG_META[lid]["name"],
            "color": bench_chart.LANG_HEX[LANG_META[lid]["name"]],
            "geomean_vs_c": round(a20, 4),
            "score_c100": round(100.0 / a20, 1),
            "compute18_vs_c": round(c18, 4),
            "st_vs_c": round(st, 4),
            "mt_vs_c": round(mt, 4),
        })
    steady_summary.sort(key=lambda r: r["geomean_vs_c"])

    total_cold = len(lang_records) * len(workloads) * cold_passes * snapshot["cold_runs_per_pass"]
    total_steady = len(steady_langs) * len(workloads) * steady_passes * snapshot["steady_runs_per_pass"]

    conciseness_data = None
    conc_path = ROOT / "results" / "conciseness.json"
    if conc_path.is_file():
        raw_conc = json.loads(conc_path.read_text(encoding="utf-8"))
        enriched_tasks = []
        for task in raw_conc.get("tasks", []):
            enriched_entries = []
            for e in task.get("entries", []):
                lid = e["id"]
                if lid in EXCLUDED_ACTIVE_LANGS:
                    continue
                meta = LANG_META.get(lid, {})
                enriched_entries.append({
                    **e,
                    "color": bench_chart.LANG_HEX.get(meta.get("name", e["name"]), "#94a3b8"),
                    "tier": meta.get("tier", "Unknown"),
                    "ext": meta.get("ext", ""),
                    "memory": meta.get("memory", ""),
                    "repo": meta.get("repo", ""),
                    "is_control": lid == "c",
                })
            for idx, entry in enumerate(enriched_entries, 1):
                entry["rank"] = idx
            enriched_tasks.append({**task, "entries": enriched_entries})
        conciseness_data = {
            "schema_version": raw_conc.get("schema_version", 1),
            "metric_primary": raw_conc.get("metric_primary", "sloc"),
            "metrics": raw_conc.get("metrics", ["sloc", "non_ws_bytes", "tokens", "raw_lines"]),
            "rules": raw_conc.get("rules", []),
            "tasks": enriched_tasks,
        }

    memory_data = None
    mem_path = ROOT / "results" / "memory_20lang.json"
    if mem_path.is_file():
        raw_mem = json.loads(mem_path.read_text(encoding="utf-8"))
        rss_mat = {
            w: {lid: v for lid, v in row.items() if lid not in EXCLUDED_ACTIVE_LANGS}
            for w, row in raw_mem["rss_matrix_kib"].items()
        }
        mem_w_ids = [wid for wid in w_ids if wid in rss_mat]
        mem_st_ids = [wid for wid in mem_w_ids if "_mt_" not in wid]
        mem_mt_ids = [wid for wid in mem_w_ids if "_mt_" in wid]
        small_ids = [wid for wid in ("01_sieve", "02_nbody", "04_mandelbrot", "12_raytrace") if wid in rss_mat]
        heavy_ids = [
            wid for wid in (
                "06_sha256", "07_hashmap", "08_binary_trees", "09_json_parse",
                "10_dijkstra", "13_lz77", "14_blake3", "19_mt_blake3", "20_mt_binary_trees",
            )
            if wid in rss_mat
        ]
        mem_lang_ids = [lid for lid in lang_ids if all(lid in rss_mat[w] for w in mem_w_ids)]
        mem_records = []
        for lid in mem_lang_ids:
            meta = LANG_META[lid]
            vals = [rss_mat[w][lid] for w in mem_w_ids]
            all_r = geomean([rss_mat[w][lid] / max(1, rss_mat[w]["c"]) for w in mem_w_ids])
            st_r = geomean([rss_mat[w][lid] / max(1, rss_mat[w]["c"]) for w in mem_st_ids]) if mem_st_ids else all_r
            mt_r = geomean([rss_mat[w][lid] / max(1, rss_mat[w]["c"]) for w in mem_mt_ids]) if mem_mt_ids else all_r
            sm_r = geomean([rss_mat[w][lid] / max(1, rss_mat[w]["c"]) for w in small_ids]) if small_ids else all_r
            hv_r = geomean([rss_mat[w][lid] / max(1, rss_mat[w]["c"]) for w in heavy_ids]) if heavy_ids else all_r
            wins = sum(1 for w in mem_w_ids if min(rss_mat[w], key=rss_mat[w].get) == lid)
            mem_records.append({
                "id": lid,
                "name": meta["name"],
                "color": bench_chart.LANG_HEX[meta["name"]],
                "tier": meta["tier"],
                "memory": meta["memory"],
                "repo": meta["repo"],
                "is_control": lid == "c",
                "geomean_vs_c": round(all_r, 4),
                "score_c100": round(100.0 / all_r, 1),
                "small_vs_c": round(sm_r, 4),
                "heavy_vs_c": round(hv_r, 4),
                "st_vs_c": round(st_r, 4),
                "mt_vs_c": round(mt_r, 4),
                "median_rss_kib": int(round(statistics.median(vals))),
                "max_rss_kib": max(vals),
                "min_rss_kib": min(vals),
                "lowest_in_row": wins,
            })
        mem_records.sort(key=lambda r: (r["geomean_vs_c"], r["median_rss_kib"]))
        for idx, rec in enumerate(mem_records, 1):
            rec["rank_vs_c"] = idx

        mem_workloads = []
        for w in workloads_meta:
            wid = w["id"]
            if wid not in rss_mat:
                continue
            best_id, best_kib = min(rss_mat[wid].items(), key=lambda kv: kv[1])
            mem_workloads.append({
                "id": wid,
                "name": w["name"],
                "threading": w["threading"],
                "lowest_lang_id": best_id,
                "lowest_lang": LANG_META[best_id]["name"],
                "lowest_kib": best_kib,
                "c_kib": rss_mat[wid]["c"],
            })

        memory_data = {
            "schema_version": raw_mem.get("schema_version", 1),
            "metric": "peak_rss_kib",
            "measurement": raw_mem.get("measurement", "Linux kernel os.wait4() ru_maxrss (KiB)"),
            "platform": raw_mem.get("platform", snapshot["platform"]),
            "cpu": raw_mem.get("cpu", snapshot["cpu"]),
            "runs_per_cell": raw_mem.get("runs_per_cell", 3),
            "total_samples": len(mem_records) * len(mem_workloads) * raw_mem.get("runs_per_cell", 3),
            "control_lang": "c",
            "control_label": "C (gcc -O3)",
            "languages": mem_records,
            "workloads": mem_workloads,
            "rss_matrix_kib": rss_mat,
        }

    spread_label = f"{cold_passes}-pass" if cold_passes > 1 else f"{cold_passes * snapshot['cold_runs_per_pass']}-run"

    return {
        "schema_version": 3,
        "site": {
            "domain": "langbench.org",
            "title": "langbench.org",
            "repo": "https://github.com/hlangdev/hbench",
            "license": "BSD-3-Clause",
        },
        "run": {
            "build_id": snapshot.get("build_id", "01-01-27"),
            "passes": cold_passes,
            "cold_passes": cold_passes,
            "steady_passes": steady_passes,
            "cold_warmup_per_pass": snapshot["cold_warmup_per_pass"],
            "cold_runs_per_pass": snapshot["cold_runs_per_pass"],
            "cold_samples_per_cell": cold_passes * snapshot["cold_runs_per_pass"],
            "total_cold_samples": total_cold,
            "steady_warmup_per_pass": snapshot["steady_warmup_per_pass"],
            "steady_runs_per_pass": snapshot["steady_runs_per_pass"],
            "steady_samples_per_cell": steady_passes * snapshot["steady_runs_per_pass"],
            "total_steady_samples": total_steady,
            "control_lang": "c",
            "control_label": "C (gcc -O3)",
            "cpu": snapshot["cpu"],
            "os": snapshot["platform"],
            "parity": f"{len(workloads)}/{len(workloads)} exact RESULT= parity across all {len(lang_records)} languages",
            "disclaimer": "Synthetic microbenchmarks are not indicative of real-world application performance. Results reflect one Linux x86_64 machine (AMD Ryzen 9 7950X) and one toolchain snapshot; real applications vary by architecture, I/O, libraries, hardware, OS, and compiler flags.",
        },
        "caveats": [
            "Cold runs measure full process lifetime, including startup, runtime init, and JIT warmup.",
            "C (gcc -O3 -std=c23 -pthread -lm) is fixed as the 1.000x (Score 100.0) control on every workload.",
            "Only languages with 20/20 verified RESULT= output parity receive a rank.",
            "08_binary_trees and 20_mt_binary_trees use different memory strategies across languages: manual/RAII heap (C, C++, C3, Zig, H --no-gc, Koru, Mach), Box ownership (Rust, Blood, Sweat), ARC/ORC (Swift, Nim), checked Array<U32> free-list node pools (Dewdrop), flat index arenas (Fire), cleared RefArenas (Vx), and GC/managed runtimes (HV, D, V, Go, Haskell, Dart, OCaml, Kotlin, C#, F#, Scala, TypeScript, PHP, Elixir, Ruby). Use the Compute 18 view to exclude them.",
            "Default release flags differ in ISA and safety defaults: Sweat (1.3.2) and Zig (-O ReleaseFast) emit 512-bit AVX-512 (%zmm) by default on the Ryzen 9 7950X host, Dewdrop (0.9.0) emits 256-bit x86-64-v3 (AVX2/FMA) by default, C3 (0.8.7) emits 256-bit AVX (%ymm, default --x86cpu=avx1) with unchecked bounds (-O3 implies --safe=no), and Vx (0.0.8) compiles for the host CPU (no baseline x86_64 flag; AVX2/AVX-512 where available), while C, C++, H (--no-gc), HV, Rust, and Mach (8.30.0) target baseline x86_64 SSE2. Rust, Go, C#, F#, Kotlin, Swift, Blood, and Sweat keep bounds checks on, Dewdrop uses --prove-strict zero-assume safe array proofs, and C, C++, C3, H (--no-gc), D (-boundscheck=off), Zig, Mach, and Vx use unchecked compute indexing.",
            "Parallel workloads request 16 workers; Fire's parFor pool caps at 8 threads, and Koru (koruc 0.1.7) currently compiles .kz ports containing inline Zig blocks.",
            "HV runs inside its Dual-Plane Broker/Target seccomp-bpf + Landlock sandbox on every timed run.",
            "Reported binary sizes for C# (.dll), F# (.dll), Kotlin (.jar), Scala (.jar), Elixir (.beam), TypeScript (.ts), PHP (.php), and Ruby (.rb) exclude the shared runtime/VM.",
            f"Small gaps (~1-2%) fall within run-to-run noise; inspect the {spread_label} [min-max] spread before treating close ranks as distinct.",
        ],
        "languages": lang_records,
        "workloads": workloads,
        "matrix_ms": matrix_ms,
        "pass_medians_ms": pass_meds,
        "steady": {
            "summary": steady_summary,
            "matrix_ms": steady_ms,
        },
        "memory": memory_data,
        "conciseness": conciseness_data,
    }


FILE_DESCRIPTIONS = {
    "data.json": "Combined site dataset (all suites & metadata)",
    "3pass.json": "Raw cold & steady timing snapshot",
    "memory.json": "Peak RSS memory dataset (ru_maxrss KiB)",
    "conciseness.json": "Equal-program code conciseness dataset",
    "summary.csv": "Spreadsheet table export (Speed, Memory, Conciseness)",
    "SHA256SUMS.txt": "SHA-256 integrity checksums for all files",
}


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def build_summary_csv(data: dict) -> bytes:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    mem_by_id = {m["id"]: m for m in (data.get("memory") or {}).get("languages", [])}
    conc_tasks = (data.get("conciseness") or {}).get("tasks") or []
    conc_by_id = {c["id"]: c for c in (conc_tasks[0].get("entries", []) if conc_tasks else [])}
    writer.writerow([
        "speed_rank", "id", "name", "tier",
        "geomean_vs_c", "score_c100", "pass_min_vs_c", "pass_max_vs_c",
        "st_vs_c", "mt_vs_c", "compute18_vs_c", "balanced_st_mt_vs_c",
        "fastest_in_row", "median_compile_ms", "median_size_kib",
        "mem_rank", "mem_geomean_vs_c", "mem_median_rss_kib",
        "concise_rank", "concise_sloc", "concise_tokens",
        "version", "flags",
    ])
    for l in data["languages"]:
        lid = l["id"]
        m = mem_by_id.get(lid)
        c = conc_by_id.get(lid)
        writer.writerow([
            l["rank_vs_c"], lid, l["name"], l["tier"],
            l["geomean_vs_c"], l["score_c100"], l["pass_min_vs_c"], l["pass_max_vs_c"],
            l["st_vs_c"], l["mt_vs_c"], l["compute18_vs_c"], l["balanced_st_mt_vs_c"],
            l["fastest_in_row"], l["median_compile_ms"], l["median_size_kib"],
            m["rank_vs_c"] if m else "",
            m["geomean_vs_c"] if m else "",
            m["median_rss_kib"] if m else "",
            c["rank"] if c else "",
            c["sloc"] if c else "",
            c["tokens"] if c else "",
            l.get("version", ""),
            l.get("flags", ""),
        ])
    return buf.getvalue().encode("utf-8")


def build_deterministic_tar_gz(archive_id: str, members: list[tuple[str, bytes]]) -> bytes:
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tf:
            for name, payload in sorted(members, key=lambda kv: kv[0]):
                ti = tarfile.TarInfo(name=f"langbench-{archive_id}/{name}")
                ti.size = len(payload)
                ti.mode = 0o644
                ti.uid = 0
                ti.gid = 0
                ti.uname = ""
                ti.gname = ""
                ti.mtime = 0
                tf.addfile(ti, io.BytesIO(payload))
    return raw.getvalue()


def build_archive() -> dict | None:
    arch_src = ROOT / "results" / "archive"
    meta_path = arch_src / "builds.json"
    if not meta_path.is_file():
        return None

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    pub_arch = ROOT / "site" / "public" / "archive"
    pub_arch.mkdir(parents=True, exist_ok=True)
    src_data = ROOT / "site" / "src" / "data"
    src_data.mkdir(parents=True, exist_ok=True)

    manifest_builds = []
    for entry in meta["builds"]:
        bid = entry["id"]
        in_dir = arch_src / bid
        out_dir = pub_arch / bid
        out_dir.mkdir(parents=True, exist_ok=True)

        data_bytes = (in_dir / "data.json").read_bytes()
        data_obj = json.loads(data_bytes.decode("utf-8"))
        summary_csv = build_summary_csv(data_obj)

        file_blobs: list[tuple[str, bytes]] = []
        for fname in entry["files"]:
            file_blobs.append((fname, (in_dir / fname).read_bytes()))
        file_blobs.append(("summary.csv", summary_csv))

        checksum_lines = [f"{sha256_bytes(blob)}  {fname}" for fname, blob in file_blobs]
        sums_bytes = ("\n".join(checksum_lines) + "\n").encode("utf-8")
        file_blobs.append(("SHA256SUMS.txt", sums_bytes))

        bundle_bytes = build_deterministic_tar_gz(bid, file_blobs)
        bundle_name = f"langbench-{bid}.tar.gz"

        files_meta = []
        for fname, blob in file_blobs:
            (out_dir / fname).write_bytes(blob)
            files_meta.append({
                "name": fname,
                "url": f"/archive/{bid}/{fname}",
                "download_name": f"langbench-{bid}-{fname}",
                "description": FILE_DESCRIPTIONS.get(fname, fname),
                "bytes": len(blob),
                "sha256": sha256_bytes(blob),
            })

        (out_dir / bundle_name).write_bytes(bundle_bytes)

        run_info = data_obj.get("run", {})
        langs = data_obj.get("languages", [])
        mem = data_obj.get("memory")
        conc = data_obj.get("conciseness")
        conc_entries = ((conc or {}).get("tasks") or [{}])[0].get("entries", []) if conc else []

        top_speed = [
            {"id": l["id"], "name": l["name"], "geomean_vs_c": l["geomean_vs_c"], "score_c100": l["score_c100"]}
            for l in langs[:3]
        ]
        top_memory = [
            {"id": m["id"], "name": m["name"], "geomean_vs_c": m["geomean_vs_c"], "median_rss_kib": m["median_rss_kib"]}
            for m in ((mem or {}).get("languages") or [])[:3]
        ]
        top_concise = [
            {"id": c["id"], "name": c["name"], "sloc": c["sloc"], "tokens": c["tokens"]}
            for c in conc_entries[:3]
        ]
        h_lang = next((l for l in langs if l["id"] == "h"), None)
        hv_lang = next((l for l in langs if l["id"] == "hv"), None)

        manifest_builds.append({
            "id": bid,
            "build_id": entry.get("build_id", run_info.get("build_id", "")),
            "date": entry["date"],
            "title": entry["title"],
            "label": entry.get("label", "Archived"),
            "is_current": bool(entry.get("is_current", False)),
            "summary": entry.get("summary", ""),
            "cpu": run_info.get("cpu", "AMD Ryzen 9 7950X 16-Core Processor"),
            "os": run_info.get("os", "linux x86_64"),
            "language_count": len(langs),
            "workload_count": len(data_obj.get("workloads", [])),
            "cold_samples": run_info.get("total_cold_samples", 0),
            "steady_samples": run_info.get("total_steady_samples", 0),
            "memory_samples": (mem or {}).get("total_samples", 0),
            "has_memory": bool(mem),
            "has_conciseness": bool(conc),
            "top_speed": top_speed,
            "top_memory": top_memory,
            "top_concise": top_concise,
            "h_summary": {"rank": h_lang["rank_vs_c"], "geomean_vs_c": h_lang["geomean_vs_c"], "version": h_lang.get("version", "")} if h_lang else None,
            "hv_summary": {"rank": hv_lang["rank_vs_c"], "geomean_vs_c": hv_lang["geomean_vs_c"], "version": hv_lang.get("version", "")} if hv_lang else None,
            "bundle": {
                "name": bundle_name,
                "url": f"/archive/{bid}/{bundle_name}",
                "bytes": len(bundle_bytes),
                "sha256": sha256_bytes(bundle_bytes),
            },
            "files": files_meta,
            "release_url": entry.get("release_url"),
            "source_tarball_url": entry.get("source_tarball_url"),
        })

    manifest = {
        "schema_version": 1,
        "site": "langbench.org",
        "builds": manifest_builds,
        "older_releases": meta.get("older_releases", []),
    }
    manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    (pub_arch / "manifest.json").write_text(manifest_text, encoding="utf-8")
    (src_data / "archive.json").write_text(manifest_text, encoding="utf-8")
    print(f"Built build archive ({len(manifest_builds)} builds, {len(manifest_text)} B manifest).")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ingest-dir", type=Path, default=None, help="Directory with cold_pass*.json (e.g. cold_pass1.json) and steady_pass{1..3}.json")
    ap.add_argument("--build-id", type=str, default=None, help="Override build_id (e.g. 01-01-27)")
    args = ap.parse_args()

    snap_path = ROOT / "results" / "3pass_20lang.json"
    if args.ingest_dir is not None:
        snapshot = ingest_passes(args.ingest_dir, build_id=args.build_id)
    else:
        snapshot = json.loads(snap_path.read_text(encoding="utf-8"))
        if args.build_id:
            snapshot["build_id"] = args.build_id

    dataset = build_dataset(snapshot)
    src_data = ROOT / "site" / "src" / "data"
    pub_dir = ROOT / "site" / "public"
    src_data.mkdir(parents=True, exist_ok=True)
    pub_dir.mkdir(parents=True, exist_ok=True)

    json_text = json.dumps(dataset, indent=2, ensure_ascii=False) + "\n"
    (src_data / "benchmarks.json").write_text(json_text, encoding="utf-8")
    (pub_dir / "data.json").write_text(json_text, encoding="utf-8")
    print(
        f"Built site dataset ({len(json_text)} B): {len(dataset['languages'])} languages, "
        f"{len(dataset['workloads'])} workloads, {dataset['run']['total_cold_samples']} cold samples, "
        f"{dataset['run']['total_steady_samples']} steady samples."
    )
    build_archive()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
