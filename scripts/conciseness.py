#!/usr/bin/env python3
"""Compile, parity-check, and measure SLOC / tokens / non-whitespace bytes
for hbench's equal-program conciseness suite (conciseness/<task>/prog.<ext>).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONCISE_DIR = ROOT / "conciseness"
BUILD_DIR = ROOT / "build" / "conciseness"

sys.path.insert(0, str(ROOT / "scripts"))
import run as bench_run  # noqa: E402
import chart as bench_chart  # noqa: E402

# Comment syntax groups per language ID
COMMENT_STYLE: dict[str, dict] = {
    "c":     {"line": ["//"], "block": [("/*", "*/")], "nested": False},
    "cpp":   {"line": ["//"], "block": [("/*", "*/")], "nested": False},
    "c3":    {"line": ["//"], "block": [("/*", "*/"), ("<*", "*>")], "nested": True},
    "k1":    {"line": ["//"], "block": [], "nested": False},
    "zig":   {"line": ["//"], "block": [], "nested": False},
    "rs":    {"line": ["//"], "block": [("/*", "*/")], "nested": True},
    "d":     {"line": ["//"], "block": [("/*", "*/"), ("/+", "+/")], "nested": True},
    "v":     {"line": ["//"], "block": [("/*", "*/")], "nested": True},
    "go":    {"line": ["//"], "block": [("/*", "*/")], "nested": False},
    "cs":    {"line": ["//"], "block": [("/*", "*/")], "nested": False},
    "scala": {"line": ["//"], "block": [("/*", "*/")], "nested": True},
    "h":     {"line": ["#"],  "block": [], "nested": False},
    "hv":    {"line": ["#"],  "block": [], "nested": False},
    "swt":   {"line": ["//"], "block": [("/*", "*/")], "nested": True},
    "blood": {"line": ["//"], "block": [("/*", "*/")], "nested": True},
    "ocaml": {"line": [],     "block": [("(*", "*)")], "nested": True},
    "rb":    {"line": ["#"],  "block": [], "nested": False},
    "php":   {"line": ["//", "#"], "block": [("/*", "*/")], "nested": False},
    "fire":  {"line": ["--"], "block": [], "nested": False},
    "koru":  {"line": ["//"], "block": [], "nested": False},
    "nim":   {"line": ["#"],  "block": [("#[", "]#")], "nested": True},
    "ts":    {"line": ["//"], "block": [("/*", "*/")], "nested": False},
    "fs":    {"line": ["//"], "block": [("(*", "*)")], "nested": True},
    "hs":    {"line": ["--"], "block": [("{-", "-}")], "nested": True},
    "kt":    {"line": ["//"], "block": [("/*", "*/")], "nested": True},
    "swift": {"line": ["//"], "block": [("/*", "*/")], "nested": True},
    "dart":  {"line": ["//"], "block": [("/*", "*/")], "nested": False},
    "ex":    {"line": ["#"],  "block": [], "nested": False},
    "dew":   {"line": ["//"], "block": [("/*", "*/")], "nested": False},
    "mach":  {"line": ["#"],  "block": [], "nested": False},
}

DEFAULT_ORDER = [
    "c", "cpp", "c3", "k1", "zig", "rs", "d", "v", "go", "cs", "scala",
    "h", "hv", "swt", "blood", "ocaml", "rb", "php", "fire", "koru",
    "nim", "ts", "fs", "hs", "kt", "swift", "dart", "ex",
    "dew", "mach",
]

TOKEN_RE = re.compile(
    r'"(?:\\.|[^"\\])*"'
    r"|'(?:\\.|[^'\\])*'"
    r"|`[^`]*`"
    r"|[A-Za-z_$@][A-Za-z0-9_$\-]*"
    r"|[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?"
    r"|<<=|>>=|<=|>=|==|!=|&&|\|\||->|=>|::|\.\.\.?|\+=|-=|\*=|/=|%=|:=|\?\?"
    r"|[^\s]"
)

J_TOKEN_RE = re.compile(
    r"'(?:''|[^'])*'"
    r"|[A-Za-z][A-Za-z0-9_]*[.:]?"
    r"|_?[0-9]+(?:\.[0-9]+)?(?:e_?[0-9]+)?"
    r"|[^\s][.:]?"
)


def strip_comments(source: str, lang: str) -> str:
    """Strip line and block comments while preserving string/char literals and newlines."""
    style = COMMENT_STYLE.get(lang, {"line": ["//"], "block": [("/*", "*/")], "nested": False})
    line_markers: list[str] = style["line"]
    block_markers: list[tuple[str, str]] = style["block"]
    nested: bool = style["nested"]

    # In J, `"` is the rank conjunction, not a string delimiter.
    double_quote_strings = lang != "j"
    # Languages where single quote starts a char/string literal (not OCaml/Rust/Haskell/F# type/lifetime)
    single_quote_strings = lang not in ("ocaml", "rs", "hs", "fs")
    # Languages with backtick raw/template strings
    backtick_strings = lang in ("go", "d", "v", "ts", "k1")

    out: list[str] = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]

        # Double-quoted string literal
        if ch == '"' and double_quote_strings:
            out.append(ch)
            i += 1
            while i < n:
                c = source[i]
                out.append(c)
                i += 1
                if c == "\\" and i < n:
                    out.append(source[i])
                    i += 1
                elif c == '"':
                    break
            continue

        # Single-quoted literal
        if ch == "'" and single_quote_strings:
            out.append(ch)
            i += 1
            while i < n:
                c = source[i]
                out.append(c)
                i += 1
                if lang == "j":
                    if c == "'":
                        if i < n and source[i] == "'":
                            out.append(source[i])
                            i += 1
                        else:
                            break
                elif c == "\\" and i < n:
                    out.append(source[i])
                    i += 1
                elif c == "'":
                    break
            continue

        # Backtick raw string
        if ch == "`" and backtick_strings:
            out.append(ch)
            i += 1
            while i < n:
                c = source[i]
                out.append(c)
                i += 1
                if c == "`":
                    break
            continue

        # Block comments
        matched_block = False
        for start_m, end_m in block_markers:
            if source.startswith(start_m, i):
                i += len(start_m)
                depth = 1
                while i < n and depth > 0:
                    if nested and source.startswith(start_m, i):
                        depth += 1
                        i += len(start_m)
                    elif source.startswith(end_m, i):
                        depth -= 1
                        i += len(end_m)
                    else:
                        if source[i] == "\n":
                            out.append("\n")
                        i += 1
                matched_block = True
                break
        if matched_block:
            continue

        # Line comments
        matched_line = False
        for lm in line_markers:
            if source.startswith(lm, i):
                # Avoid treating H string interpolation "#{" inside non-strings (already handled),
                # and in Ruby/PHP/H "#" is comment outside strings.
                while i < n and source[i] != "\n":
                    i += 1
                matched_line = True
                break
        if matched_line:
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def analyze_source(path: Path, lang: str) -> dict:
    raw = path.read_text(encoding="utf-8")
    raw_lines = len(raw.splitlines())
    stripped = strip_comments(raw, lang)
    code_lines = [ln for ln in stripped.splitlines() if ln.strip()]
    sloc = len(code_lines)
    non_ws_bytes = sum(len(re.sub(r"\s+", "", ln).encode("utf-8")) for ln in code_lines)
    tok_re = J_TOKEN_RE if lang == "j" else TOKEN_RE
    tokens = sum(len(tok_re.findall(ln)) for ln in code_lines)
    max_line_len = max((len(ln.rstrip("\r\n")) for ln in raw.splitlines()), default=0)
    tokens_per_sloc = round(tokens / sloc, 2) if sloc > 0 else 0.0

    warnings: list[str] = []
    if max_line_len > 140:
        warnings.append(f"max_line_len={max_line_len} > 140")

    return {
        "file": str(path.relative_to(ROOT)),
        "raw_lines": raw_lines,
        "sloc": sloc,
        "non_ws_bytes": non_ws_bytes,
        "tokens": tokens,
        "tokens_per_sloc": tokens_per_sloc,
        "max_line_len": max_line_len,
        "anti_golf_warnings": warnings,
    }


def make_conciseness_specs(cc: str) -> dict[str, dict]:
    specs = bench_run.get_lang_specs(cc)

    # For conciseness (not speed benchmarking), H compiles with standard hlc -O2
    # so idiomatic H code can use std/fs + std/io + std/str + std/map naturally.
    specs["h"] = {
        **specs["h"],
        "label": "H (hlc)",
        "compile": lambda src, out: ["hlc", "-O2", str(src), "-o", str(out)],
    }

    # For conciseness (not speed benchmarking), Dewdrop compiles without --prove-strict
    # so prog.dew stays an apples-to-apples code-size comparison without proof annotations.
    specs["dew"] = {
        **specs["dew"],
        "compile": lambda src, out: ["dew", "build", "--opt", "release", "-o", str(out), str(src)],
    }

    # Override Blood and Koru staging to use conciseness build dir and prog.<ext>
    def build_koru(src: Path, out: Path) -> list[str]:
        stage_dir = BUILD_DIR / f"koru_{src.parent.name}"
        stage_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, stage_dir / "prog.kz")
        return [
            "sh",
            "-c",
            f"cd '{stage_dir}' && koruc -OReleaseFast prog.kz && cp a.out '{out.resolve()}' && chmod +x '{out.resolve()}'",
        ]

    def build_blood(src: Path, out: Path) -> list[str]:
        stage_dir = BUILD_DIR / f"blood_{src.parent.name}"
        src_dir = stage_dir / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        (stage_dir / "package.blood").write_text(
            'Package { name: "prog", entry: "prog.main" }\n', encoding="utf-8"
        )
        shutil.copyfile(src, src_dir / "main.blood")
        db_dir = stage_dir / ".blood" / "store"
        db_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(stage_dir, 0o700)
        os.chmod(db_dir.parent, 0o700)
        os.chmod(db_dir, 0o700)
        return [
            "sh",
            "-c",
            f"umask 077 && chmod -R go-rwx '{stage_dir}' && cd '{stage_dir}' && blood build --db '{db_dir}' prog.main --release --opt 3 -o '{out.resolve()}'",
        ]

    specs["koru"] = {**specs["koru"], "compile": build_koru}
    specs["blood"] = {**specs["blood"], "compile": build_blood}

    # Scala main class name: Prog
    scala_cp = bench_run.find_scala_cp()
    specs["scala"] = {
        **specs["scala"],
        "run": lambda src, out: (
            ["java", "-cp", f"{out.with_suffix('.jar')}:{scala_cp}", "Prog"]
            if scala_cp
            else ["scala", "run", "--jar", str(out.with_suffix(".jar")), "--main-class", "Prog"]
        ),
    }

    # Elixir main module: Prog
    specs["ex"] = {
        **specs["ex"],
        "run": lambda src, out: ["elixir", "-pa", str(out.parent / f"{out.name}_beam"), "-e", "Prog.main()"],
    }

    return specs


def discover_tasks(only: list[str] | None) -> list[Path]:
    if not CONCISE_DIR.is_dir():
        return []
    tasks = sorted(d for d in CONCISE_DIR.iterdir() if d.is_dir() and (d / "input.csv").is_file())
    if only:
        wanted = set(only)
        tasks = [t for t in tasks if t.name in wanted]
    return tasks


def run_task(task_dir: Path, langs: list[str], specs: dict[str, dict], check_edges: bool = True) -> dict:
    input_text = (task_dir / "input.csv").read_text(encoding="utf-8")
    expected = (task_dir / "expected.txt").read_text(encoding="utf-8").strip()
    out_dir = BUILD_DIR / task_dir.name
    out_dir.mkdir(parents=True, exist_ok=True)

    entries: list[dict] = []
    failures: list[str] = []

    for lid in langs:
        spec = specs[lid]
        src = task_dir / f"prog.{spec['ext']}"
        if not src.is_file():
            failures.append(f"{lid}: missing {src.name}")
            continue

        metrics = analyze_source(src, lid)
        env = os.environ.copy()
        env.update(spec.get("env", {}))
        out_bin = out_dir / f"prog_{lid}"

        # Compile / syntax-check
        if spec["compile"] is not None:
            comp_cmd = spec["compile"](src, out_bin)
            comp = subprocess.run(comp_cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=180)
            if comp.returncode != 0:
                err_msg = (comp.stderr or comp.stdout).strip().splitlines()[:5]
                failures.append(f"{lid}: compile failed ({comp.returncode}): {' | '.join(err_msg)}")
                entries.append({
                    "id": lid,
                    "name": bench_chart.LANG_PRETTY.get(lid, lid),
                    "parity": False,
                    "error": "compile_failed",
                    **metrics,
                })
                continue

        # Run with input.csv on stdin
        run_cmd = spec["run"](src, out_bin)
        proc = subprocess.run(
            run_cmd,
            input=input_text,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=60,
        )
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        actual = lines[-1] if len(lines) == 1 else (f"<got {len(lines)} lines: {lines[:2]}>")
        ok = proc.returncode == 0 and actual == expected
        if not ok:
            failures.append(
                f"{lid}: parity failed (rc={proc.returncode}, stderr={proc.stderr.strip()[:120]!r})\n"
                f"  expected: {expected[:120]}\n"
                f"  actual:   {actual[:120]}"
            )
        if check_edges and ok:
            edge_in = task_dir / "edge_input.csv"
            edge_exp = task_dir / "edge_expected.txt"
            if edge_in.is_file() and edge_exp.is_file():
                e_exp = edge_exp.read_text(encoding="utf-8").strip()
                e_proc = subprocess.run(
                    run_cmd,
                    input=edge_in.read_text(encoding="utf-8"),
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=60,
                )
                e_lines = [ln.strip() for ln in e_proc.stdout.splitlines() if ln.strip()]
                e_act = e_lines[-1] if len(e_lines) == 1 else (f"<got {len(e_lines)} lines: {e_lines[:2]}>")
                if e_proc.returncode != 0 or e_act != e_exp:
                    ok = False
                    failures.append(
                        f"{lid}: edge parity failed (rc={e_proc.returncode}, stderr={e_proc.stderr.strip()[:120]!r})\n"
                        f"  expected: {e_exp[:120]}\n"
                        f"  actual:   {e_act[:120]}"
                    )

        entries.append({
            "id": lid,
            "name": bench_chart.LANG_PRETTY.get(lid, lid),
            "parity": ok,
            **metrics,
        })

    # Rank passing entries by SLOC asc, then non_ws_bytes asc, then tokens asc, then name asc
    passing = [e for e in entries if e["parity"]]
    passing.sort(key=lambda e: (e["sloc"], e["non_ws_bytes"], e["tokens"], e["name"]))
    c_entry = next((e for e in passing if e["id"] == "c"), None)
    c_sloc = c_entry["sloc"] if c_entry else (passing[0]["sloc"] if passing else 1)

    for idx, e in enumerate(passing, 1):
        e["rank"] = idx
        e["sloc_vs_c"] = round(e["sloc"] / c_sloc, 3)

    failed_entries = [e for e in entries if not e["parity"]]
    for e in failed_entries:
        e["rank"] = None
        e["sloc_vs_c"] = None

    return {
        "id": task_dir.name,
        "name": "Service Log Analyzer & JSON Report",
        "description": "Parse CSV access logs from stdin, validate & reject malformed rows, filter prod non-health traffic, aggregate per-service stats with sorted P95 latency, multi-key sort services, and emit compact JSON.",
        "input_lines": len(input_text.splitlines()),
        "input_bytes": len(input_text.encode("utf-8")),
        "expected_result": expected,
        "c_sloc": c_sloc,
        "entries": passing + failed_entries,
        "failures": failures,
    }


def print_table(task_result: dict) -> None:
    print(f"\n=== {task_result['id']}: {task_result['name']} ===")
    print(f"{'#':>3}  {'Language':<10} {'SLOC':>5} {'vs C':>6} {'Bytes':>6} {'Tokens':>6} {'Raw':>5} {'MaxLn':>5} {'Parity':<6} {'File'}")
    print("-" * 82)
    for e in task_result["entries"]:
        rank = str(e["rank"]) if e["rank"] is not None else "-"
        ratio = f"{e['sloc_vs_c']:.2f}x" if e["sloc_vs_c"] is not None else "N/A"
        parity = "PASS" if e["parity"] else "FAIL"
        warn = f"  WARN: {', '.join(e['anti_golf_warnings'])}" if e["anti_golf_warnings"] else ""
        print(
            f"{rank:>3}  {e['name']:<10} {e['sloc']:>5} {ratio:>6} {e['non_ws_bytes']:>6} "
            f"{e['tokens']:>6} {e['raw_lines']:>5} {e['max_line_len']:>5} {parity:<6} {e['file']}{warn}"
        )


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify and rank equal-program code conciseness across languages.")
    ap.add_argument("--langs", default=None, help="Comma-separated language IDs (default: all 29)")
    ap.add_argument("--only", default=None, help="Comma-separated task IDs (default: all tasks in conciseness/)")
    ap.add_argument("--cc", default="gcc", help="C compiler (default: gcc)")
    ap.add_argument("--check-only", action="store_true", help="Verify parity and print metrics without writing JSON")
    ap.add_argument("--check-edges", dest="check_edges", action="store_true", default=True, help="Verify edge_input.csv against edge_expected.txt (enabled by default)")
    ap.add_argument("--no-check-edges", dest="check_edges", action="store_false", help="Skip edge_input.csv verification")
    ap.add_argument("--json", type=Path, default=None, help="Write JSON results to this path")
    args = ap.parse_args()

    specs = make_conciseness_specs(args.cc)
    langs = [x.strip() for x in args.langs.split(",") if x.strip()] if args.langs else list(DEFAULT_ORDER)
    for lid in langs:
        if lid not in specs:
            print(f"Unknown language ID: {lid}", file=sys.stderr)
            return 2

    only = [x.strip() for x in args.only.split(",") if x.strip()] if args.only else None
    tasks = discover_tasks(only)
    if not tasks:
        print("No conciseness tasks found under conciseness/", file=sys.stderr)
        return 1

    all_tasks = []
    all_failures: list[str] = []
    for t in tasks:
        res = run_task(t, langs, specs, check_edges=args.check_edges)
        print_table(res)
        all_tasks.append({k: v for k, v in res.items() if k != "failures"})
        all_failures.extend(res["failures"])

    if args.json and not args.check_only:
        payload = {
            "schema_version": 1,
            "metric_primary": "sloc",
            "metrics": ["sloc", "non_ws_bytes", "tokens", "raw_lines"],
            "rules": [
                "Standard idiomatic formatting only (no semicolon packing or code-golf tricks).",
                "SLOC counts non-blank lines after stripping language-specific comments.",
                "Non-whitespace bytes and lexical tokens are computed on comment-stripped source.",
                "Every program reads input.csv (and edge_input.csv when present) from stdin and must match expected output byte-for-byte.",
            ],
            "tasks": all_tasks,
        }
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json}")

    if all_failures:
        print("\nFAILURES:", file=sys.stderr)
        for f in all_failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
