#!/usr/bin/env python3
"""Standardized cross-language Peak RSS memory benchmark harness for hbench.

Measures exact kernel-reported peak Resident Set Size (Peak RSS in KiB) for
every language across the standardized hbench workloads using a minimal native
vfork() + execvp() + wait4() probe (avoiding Python fork() hiwater_rss
inheritance), verifying exact RESULT= checksum parity on every invocation.
Lower Peak RSS is better.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "benchmarks"
BUILD_DIR = ROOT / "build"

sys.path.insert(0, str(ROOT / "scripts"))
import run as bench_run  # noqa: E402
import chart as bench_chart  # noqa: E402

DEFAULT_LANGS = [
    "c", "cpp", "c3", "zig", "rs", "d", "v", "go", "cs", "scala",
    "h", "hv", "swt", "blood", "ocaml", "rb", "php", "fire", "koru",
    "nim", "ts", "fs", "hs", "kt", "swift", "dart", "ex",
    "dew", "mach", "vx",
]

RSS_PROBE_C = r"""#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    pid_t pid = vfork();
    if (pid == 0) {
        execvp(argv[1], &argv[1]);
        _exit(127);
    }
    if (pid < 0) return 126;
    int status = 0;
    struct rusage ru;
    if (wait4(pid, &status, 0, &ru) < 0) return 125;
    fprintf(stderr, "\nHBENCH_MAXRSS=%ld\n", ru.ru_maxrss);
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    return 128 + WTERMSIG(status);
}
"""


def ensure_rss_probe(cc: str) -> Path:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    src = BUILD_DIR / "hbench_rss_probe.c"
    exe = BUILD_DIR / "hbench_rss_probe"
    if not exe.is_file() or not src.is_file() or src.read_text(encoding="utf-8") != RSS_PROBE_C:
        src.write_text(RSS_PROBE_C, encoding="utf-8")
        subprocess.run([cc, "-O2", str(src), "-o", str(exe)], check=True)
    return exe


def run_measure_rss_kib(probe: Path, cmd: list[str], env: dict[str, str], timeout_s: int = 1200) -> tuple[int, str, str, int]:
    """Run cmd through the native vfork/wait4 probe and return (rc, stdout, stderr, max_rss_kib)."""
    proc = subprocess.run(
        [str(probe), *cmd],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout_s,
    )
    rss_raw = -1
    clean_err: list[str] = []
    for line in proc.stderr.splitlines():
        if line.startswith("HBENCH_MAXRSS="):
            try:
                rss_raw = int(line.split("=", 1)[1].strip())
            except ValueError:
                pass
        else:
            clean_err.append(line)
    if rss_raw < 0:
        raise RuntimeError(f"RSS probe did not report HBENCH_MAXRSS for {cmd}: {proc.stderr!r}")
    rss_kib = rss_raw // 1024 if sys.platform == "darwin" else rss_raw
    return proc.returncode, proc.stdout, "\n".join(clean_err), rss_kib


def geomean(vals: list[float]) -> float:
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def main() -> int:
    ap = argparse.ArgumentParser(description="Measure standardized Peak RSS (KiB) across hbench workloads.")
    ap.add_argument("--langs", default=None, help="Comma-separated language IDs (default: all 20)")
    ap.add_argument("--only", default=None, help="Comma-separated workload IDs (default: all 20)")
    ap.add_argument("--runs", type=int, default=3, help="Measured runs per (language, workload) cell (default: 3)")
    ap.add_argument("--cc", default="gcc", help="C compiler (default: gcc)")
    ap.add_argument("--no-rebuild", action="store_true", help="Reuse existing compiled binaries in build/")
    ap.add_argument("--json", type=Path, default=None, help="Write JSON snapshot to this path")
    args = ap.parse_args()

    if args.runs < 1:
        print("--runs must be >= 1", file=sys.stderr)
        return 2

    probe = ensure_rss_probe(args.cc)
    specs = bench_run.get_lang_specs(args.cc)
    langs = [x.strip() for x in args.langs.split(",") if x.strip()] if args.langs else list(DEFAULT_LANGS)
    for lid in langs:
        if lid not in specs:
            print(f"Unknown language ID: {lid}", file=sys.stderr)
            return 2

    expected_map = json.loads((BENCH_DIR / "expected.json").read_text(encoding="utf-8"))
    benches = sorted(d for d in BENCH_DIR.iterdir() if d.is_dir() and d.name in expected_map)
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        benches = [b for b in benches if b.name in wanted]
    if not benches:
        print("No matching workloads found.", file=sys.stderr)
        return 1

    bench_run.check_parallel_support(langs, benches)

    compilers = {lid: bench_run.detect_version(specs[lid]["version_cmd"]) for lid in langs}
    rss_matrix: dict[str, dict[str, int]] = {}
    rss_samples: dict[str, dict[str, list[int]]] = {}

    for bdir in benches:
        wid = bdir.name
        expected = expected_map[wid]
        print(f"\n[{wid}] measuring Peak RSS ({args.runs} interleaved runs)...", flush=True)

        run_cmds: dict[str, tuple[list[str], dict[str, str]]] = {}
        for lid in langs:
            spec = specs[lid]
            src = bdir / f"bench.{spec['ext']}"
            if lid == "koru":
                try:
                    bench_run.check_koru_source(src)
                except ValueError as exc:
                    print(exc, file=sys.stderr)
                    return 1
            if lid == "koru" and not src.is_file():
                print(f"  [koru] MISSING {src}", file=sys.stderr)
                return 1
            out_bin = bench_run.benchmark_binary(BUILD_DIR, wid, lid)
            env = os.environ.copy()
            env.update(spec.get("env", {}))

            need_build = not args.no_rebuild
            if args.no_rebuild:
                if lid in ("rb", "php", "ts"):
                    need_build = False
                elif lid in ("cs", "fs"):
                    need_build = not out_bin.with_suffix(".dll").is_file()
                elif lid in ("scala", "kt"):
                    need_build = not out_bin.with_suffix(".jar").is_file()
                elif lid == "ex":
                    need_build = not (out_bin.parent / f"{out_bin.name}_beam" / "Elixir.Bench.beam").is_file()
                else:
                    need_build = not out_bin.is_file()

            if need_build and spec["compile"] is not None:
                comp_cmd = spec["compile"](src, out_bin)
                comp = subprocess.run(comp_cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=180)
                if comp.returncode != 0:
                    print(f"  FAIL compile {lid}/{wid}: {(comp.stderr or comp.stdout).strip()[:200]}", file=sys.stderr)
                    return 1

            run_cmds[lid] = (spec["run"](src, out_bin), env)

        cell_samples: dict[str, list[int]] = {lid: [] for lid in langs}
        for r_idx in range(args.runs):
            order = bench_run.sample_order(langs, r_idx)
            for lid in order:
                cmd, env = run_cmds[lid]
                rc, stdout, stderr, rss_kib = run_measure_rss_kib(probe, cmd, env)
                lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
                actual = lines[-1] if len(lines) == 1 else ""
                if rc != 0 or actual != expected:
                    print(
                        f"  FAIL parity {lid}/{wid} (rc={rc}, actual={actual!r}, expected={expected!r}, stderr={stderr.strip()[:120]!r})",
                        file=sys.stderr,
                    )
                    return 1
                cell_samples[lid].append(rss_kib)

        rss_matrix[wid] = {lid: int(round(statistics.median(cell_samples[lid]))) for lid in langs}
        rss_samples[wid] = cell_samples
        best_l = min(rss_matrix[wid], key=rss_matrix[wid].get)
        c_kib = rss_matrix[wid].get("c", rss_matrix[wid][best_l])
        print(
            f"  lowest: {bench_chart.LANG_PRETTY.get(best_l, best_l)} ({rss_matrix[wid][best_l]:,} KiB)  "
            f"| C: {c_kib:,} KiB",
            flush=True,
        )

    w_ids = [b.name for b in benches]
    print("\n=== Peak RSS Memory Footprint Ranking (Lower is Better) ===")
    print(f"{'#':>3}  {'Language':<10} {'Geomean vs C':>13} {'Score (C=100)':>14} {'Median KiB':>11} {'Max KiB':>11}")
    print("-" * 68)
    ranked = []
    for lid in langs:
        vals = [rss_matrix[w][lid] for w in w_ids]
        c_ratios = [rss_matrix[w][lid] / max(1, rss_matrix[w]["c"]) for w in w_ids] if "c" in langs else [1.0]
        gm = geomean(c_ratios)
        ranked.append((gm, lid, int(round(statistics.median(vals))), max(vals)))
    ranked.sort(key=lambda t: t[0])
    for idx, (gm, lid, med_kib, max_kib) in enumerate(ranked, 1):
        name = bench_chart.LANG_PRETTY.get(lid, lid)
        print(f"{idx:>3}  {name:<10} {gm:>12.3f}x {100.0/gm:>14.1f} {med_kib:>11,} {max_kib:>11,}")

    if args.json:
        snapshot = {
            "schema_version": 1,
            "metric": "peak_rss_kib",
            "measurement": "Native vfork()+execvp()+wait4() kernel ru_maxrss (KiB), median of interleaved runs with exact RESULT= parity",
            "platform": f"{platform.system().lower()} {platform.machine()}",
            "cpu": bench_run.cpu_model(),
            "runs_per_cell": args.runs,
            "interleaved": True,
            "control_lang": "c",
            "compilers": compilers,
            "rss_matrix_kib": rss_matrix,
            "rss_samples_kib": rss_samples,
        }
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json} ({args.json.stat().st_size:,} B)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
