#!/usr/bin/env python3
"""Build verified 3-pass benchmark dataset for langbench.org.

Can ingest raw 3-pass cold/steady hlbench JSON exports (--ingest-dir <dir>) into
results/3pass_20lang.json, and deterministically builds site/src/data/benchmarks.json
and site/public/data.json from results/3pass_20lang.json + benchmarks/workloads.json
+ benchmarks/expected.json.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import chart as bench_chart  # noqa: E402

LANG_META = {
    "c": {"name": "C", "ext": "c", "tier": "Native AOT", "flags": "gcc -O3 -std=c11 -pthread -lm", "memory": "Manual (malloc/free)", "note": "Control baseline (1.000x / 100.0). Baseline x86_64 without -march=native."},
    "cpp": {"name": "C++", "ext": "cpp", "tier": "Native AOT", "flags": "g++ -O3 -std=c++20 -pthread -lm", "memory": "Manual / RAII", "note": "C++20 with std::thread for parallel workloads."},
    "zig": {"name": "Zig", "ext": "zig", "tier": "Native AOT", "flags": "zig build-exe -O ReleaseFast", "memory": "Manual allocator", "note": "ReleaseFast native builds."},
    "rs": {"name": "Rust", "ext": "rs", "tier": "Native AOT", "flags": "rustc -C opt-level=3", "memory": "Ownership / Box", "note": "Bounds checks enabled by default."},
    "d": {"name": "D", "ext": "d", "tier": "Native AOT", "flags": "ldc2 -O3 -release -boundscheck=off", "memory": "GC (-boundscheck=off)", "note": "LDC LLVM backend; GC contention affects 20_mt_binary_trees."},
    "v": {"name": "V", "ext": "v", "tier": "Native AOT", "flags": "v -prod", "memory": "GC / autofree", "note": "Compiled with v -prod."},
    "go": {"name": "Go", "ext": "go", "tier": "Native AOT", "flags": "go build", "memory": "Concurrent GC", "note": "Bounds checks enabled; goroutines for parallel workloads."},
    "cs": {"name": "C#", "ext": "cs", "tier": "Managed / JIT", "flags": "csc.dll -optimize+ / dotnet", "memory": "Generational GC", "note": "Cold runs include .NET startup and JIT; size is managed .dll only."},
    "scala": {"name": "Scala", "ext": "scala", "tier": "Managed / JIT", "flags": "scalac / java -cp", "memory": "JVM GC", "note": "Cold runs include JVM startup and JIT; size is .jar only."},
    "h": {"name": "H", "ext": "hln", "tier": "Native AOT", "flags": "hlc -O3 --no-gc", "memory": "Manual (--no-gc, @[nogc])", "note": "No GC linked; Heap.alloc/Heap.free for binary trees."},
    "hv": {"name": "HV", "ext": "hlv", "tier": "Native AOT", "flags": "hvc build", "memory": "GC in dual-plane sandbox", "note": "Runs inside HV Broker/Target seccomp-bpf + Landlock sandbox on every timed run."},
    "aln": {"name": "Alien", "ext": "aln", "tier": "Native AOT", "flags": "alien --file bench.aln -O2 --out-elf", "memory": "GC / Managed", "note": "Zero-libc ELF64; emits AVX2/FMA3 by default on x86_64."},
    "metl": {"name": "Metal", "ext": "metl", "tier": "Native AOT", "flags": "metal build --io [--workers] --opt", "memory": "Static arena (08/20)", "note": "Uses static arenas/free-lists without heap malloc on binary trees."},
    "swt": {"name": "Sweat", "ext": "swt", "tier": "Native AOT", "flags": "sweat build --release", "memory": "Ownership / Box", "note": "Self-hosted compiler with bounds checks enabled."},
    "blood": {"name": "Blood", "ext": "blood", "tier": "Native AOT", "flags": "blood build --release --opt 3", "memory": "Ownership / Box", "note": "Bounds/ownership checks enabled; std.tasks.PoolTasks for parallel workloads."},
    "ocaml": {"name": "OCaml", "ext": "ml", "tier": "Native AOT", "flags": "ocamlopt -O2 -nodynlink", "memory": "GC (OCaml 5 domains)", "note": "Allocates distinct tree nodes at every depth; Domain.spawn for parallel workloads."},
    "rb": {"name": "Ruby", "ext": "rb", "tier": "Scripting", "flags": "ruby --yjit --yjit-call-threshold=1", "memory": "GC (+YJIT)", "note": "Startup and YJIT included; Process.fork workers for MT; size is script only."},
    "php": {"name": "PHP", "ext": "php", "tier": "Scripting", "flags": "php -d opcache.jit=tracing (ZTS + ext-parallel)", "memory": "Refcount + cycle GC", "note": "Tracing JIT + ext-parallel for MT; size is script only."},
    "fire": {"name": "Fire", "ext": "fire", "tier": "Native AOT", "flags": "fire build --fast", "memory": "Index-arena ByteBuf", "note": "Flat index arenas on binary trees; parFor thread pool caps below 16 threads."},
    "koru": {"name": "Koru", "ext": "kz", "tier": "Native AOT", "flags": "koruc -OReleaseFast", "memory": "Manual / Zig backend", "note": "Compiles via koruc targeting Zig ReleaseFast."},
    "vx": {"name": "Vx", "ext": "vx", "tier": "Native AOT", "flags": "vxc -O3", "memory": "Ownership / RefArena (08/20)", "note": "LLVM backend; targets the host CPU by default (AVX2/AVX-512 on x86_64); hot loops use unchecked indexing."},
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
    s = re.sub(r"\s*\(ZTS zig sh: zig: command not found\)", " (ZTS)", s)
    return s


def ingest_passes(ingest_dir: Path) -> dict:
    cold = [json.loads((ingest_dir / f"cold_pass{i}.json").read_text(encoding="utf-8")) for i in (1, 2, 3)]
    steady = [json.loads((ingest_dir / f"steady_pass{i}.json").read_text(encoding="utf-8")) for i in (1, 2, 3)]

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
            cold_pass_medians[b][l] = p_meds
            t0 = cold[0]["benchmarks"][b]["timings_ms"][l]
            compile_ms_by_lang[l].append(float(t0["compile_ms"]))
            size_kib_by_lang[l].append(float(t0["binary_bytes"]) / 1024.0)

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
        "platform": cold[0]["platform"],
        "cpu": cold[0]["cpu"],
        "passes": 3,
        "cold_warmup_per_pass": int(cold[0]["warmup"]),
        "cold_runs_per_pass": int(cold[0]["runs"]),
        "steady_warmup_per_pass": int(steady[0]["warmup"]),
        "steady_runs_per_pass": int(steady[0]["runs"]),
        "interleaved": bool(cold[0]["interleaved"]),
        "control_lang": "c",
        "compilers": {l: clean_version(cold[0]["compilers"][l]) for l in langs},
        "median_compile_ms": {l: round(statistics.median(compile_ms_by_lang[l]), 1) for l in langs},
        "median_size_kib": {l: round(statistics.median(size_kib_by_lang[l]), 1) for l in langs},
        "cold_matrix_ms": cold_matrix,
        "cold_pass_medians_ms": cold_pass_medians,
        "steady_langs": s_langs,
        "steady_matrix_ms": steady_matrix,
    }
    res_dir = ROOT / "results"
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

    matrix_ms = snapshot["cold_matrix_ms"]
    pass_meds = snapshot["cold_pass_medians_ms"]
    lang_ids = list(snapshot["compilers"].keys())

    # Compute rankings with C as 1.000x (Score 100.0) control
    lang_records = []
    for lid in lang_ids:
        meta = LANG_META[lid]
        all20 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in w_ids])
        st15 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in st_ids])
        mt5 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in mt_ids])
        bal5050 = math.sqrt(st15 * mt5)
        comp18 = geomean([matrix_ms[w][lid] / matrix_ms[w]["c"] for w in comp18_ids])

        pass_all20 = []
        for p_idx in range(snapshot["passes"]):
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

    steady_langs = snapshot["steady_langs"]
    steady_ms = snapshot["steady_matrix_ms"]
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

    total_cold = len(lang_records) * len(workloads) * snapshot["passes"] * snapshot["cold_runs_per_pass"]
    total_steady = len(steady_langs) * len(workloads) * snapshot["passes"] * snapshot["steady_runs_per_pass"]

    conciseness_data = None
    conc_path = ROOT / "results" / "conciseness.json"
    if conc_path.is_file():
        raw_conc = json.loads(conc_path.read_text(encoding="utf-8"))
        enriched_tasks = []
        for task in raw_conc.get("tasks", []):
            enriched_entries = []
            for e in task.get("entries", []):
                lid = e["id"]
                meta = LANG_META.get(lid, {})
                enriched_entries.append({
                    **e,
                    "color": bench_chart.LANG_HEX.get(meta.get("name", e["name"]), "#94a3b8"),
                    "tier": meta.get("tier", "Unknown"),
                    "ext": meta.get("ext", ""),
                    "memory": meta.get("memory", ""),
                    "is_control": lid == "c",
                })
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
        rss_mat = raw_mem["rss_matrix_kib"]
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

    return {
        "schema_version": 3,
        "site": {
            "domain": "langbench.org",
            "title": "langbench.org",
            "repo": "https://github.com/hlangdev/hbench",
            "license": "BSD-3-Clause",
        },
        "run": {
            "build_id": snapshot.get("build_id", "12-29-26"),
            "passes": snapshot["passes"],
            "cold_warmup_per_pass": snapshot["cold_warmup_per_pass"],
            "cold_runs_per_pass": snapshot["cold_runs_per_pass"],
            "cold_samples_per_cell": snapshot["passes"] * snapshot["cold_runs_per_pass"],
            "total_cold_samples": total_cold,
            "steady_warmup_per_pass": snapshot["steady_warmup_per_pass"],
            "steady_runs_per_pass": snapshot["steady_runs_per_pass"],
            "steady_samples_per_cell": snapshot["passes"] * snapshot["steady_runs_per_pass"],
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
            "C (gcc -O3 -std=c11 -pthread -lm) is fixed as the 1.000x (Score 100.0) control in every pass and every workload.",
            "Only languages with 20/20 verified RESULT= output parity receive a rank.",
            "08_binary_trees and 20_mt_binary_trees use different memory strategies across languages: manual/RAII (C, C++, Zig, H --no-gc, Koru), Box ownership (Rust, Blood, Sweat), static arenas (Metal), flat index arenas (Fire), cleared RefArenas (Vx), and GC/managed runtimes (HV, Alien, D, V, Go, C#, Scala, OCaml, PHP, Ruby). Use the Compute 18 view to exclude them.",
            "Default release flags differ in ISA and safety defaults: Alien emits AVX2/FMA3 on x86_64; Vx compiles for the host CPU (AVX2/AVX-512 where available); Rust, Go, C#, Blood, Alien, and Sweat keep bounds checks on while C, C++, H (--no-gc), and D (-boundscheck=off) use unchecked compute indexing.",
            "HV runs inside its Dual-Plane Broker/Target seccomp-bpf + Landlock sandbox on every timed run.",
            "Reported binary sizes for C# (.dll), Scala (.jar), PHP (.php), and Ruby (.rb) exclude the shared runtime/VM.",
            "Small gaps (~1-2%) fall within run-to-run noise; inspect the 3-pass [min-max] spread before treating close ranks as distinct.",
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ingest-dir", type=Path, default=None, help="Directory with cold_pass{1..3}.json and steady_pass{1..3}.json")
    args = ap.parse_args()

    snap_path = ROOT / "results" / "3pass_20lang.json"
    if args.ingest_dir is not None:
        snapshot = ingest_passes(args.ingest_dir)
    else:
        snapshot = json.loads(snap_path.read_text(encoding="utf-8"))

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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
