#!/usr/bin/env python3
"""Integration and harness tests for hbench Python scripts, native binaries, and installer."""

import os
import json
from unittest.mock import patch
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import bench_compile  # noqa: E402
import conciseness
import chart as bench_chart
import run as bench_run  # noqa: E402


class TestHbenchHarness(unittest.TestCase):
    def test_balanced_sample_order(self):
        langs = ["c", "h", "rs"]
        orders = [bench_run.sample_order(langs, r) for r in range(6)]
        for lang in langs:
            for pos in range(3):
                self.assertEqual(sum(o[pos] == lang for o in orders), 2)
        self.assertEqual(bench_run.sample_order([], 0), [])

    def test_shared_workload_rankings(self):
        data = {"benchmarks": {
            "a": {"timings_ms": {"c": {"median": 10}, "h": {"median": 20}}},
            "b": {"timings_ms": {"c": {"median": 1000}}},
        }}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "results.json"
            path.write_text(json.dumps(data))
            rows, benches, langs, matrix, meta = bench_chart.load_hbench_data(path)
            self.assertEqual(meta["shared_workloads"], 1)
            self.assertEqual([(r[0], r[1]) for r in rows], [("C", 1.0), ("H", 2.0)])
            self.assertEqual(len(benches), 2)
            # Zero-coverage declared compiler should be listed as N/A without poisoning active languages
            data["compilers"] = {"c": "test", "h": "test", "rs": "test"}
            path.write_text(json.dumps(data))
            rows, _, _, _, meta = bench_chart.load_hbench_data(path)
            self.assertEqual(meta["shared_workloads"], 1)
            self.assertEqual([(r[0], r[1]) for r in rows], [("C", 1.0), ("H", 2.0), ("Rust", 0.0)])
            # Truly disjoint active languages produce 0 shared workloads and no numeric ranks
            disjoint = {
                "compilers": {"c": "test", "h": "test"},
                "benchmarks": {
                    "one": {"timings_ms": {"c": {"median": 10}}},
                    "two": {"timings_ms": {"h": {"median": 20}}},
                },
            }
            path.write_text(json.dumps(disjoint))
            rows, _, _, _, meta = bench_chart.load_hbench_data(path)
            self.assertEqual(meta["shared_workloads"], 0)
            self.assertTrue(all(row[1] == 0.0 for row in rows))
            bench_chart.generate_charts(path, Path(td) / "chart")
            gm_svg = (Path(td) / "chart" / "hbench_geomean.svg").read_text(encoding="utf-8")
            self.assertIn("N/A — no shared workloads", gm_svg)
            self.assertNotIn(" 1. ", gm_svg)

    def test_wrong_agreement_rejected(self):
        with self.assertRaises(ValueError):
            bench_run.validate_results({"c": "RESULT=wrong", "h": "RESULT=wrong"}, "RESULT=right")

    def test_compile_mismatch_fails(self):
        args = ["bench_compile", "--langs", "c,h", "--suite", "scale", "--scales", "1", "--runs", "1"]
        with patch.object(sys, "argv", args), patch.object(bench_compile, "measure_compile", side_effect=[(1, 1, 1, "RESULT=1", [1]), (1, 1, 1, "RESULT=2", [1])]):
            self.assertEqual(bench_compile.main(), 1)

    def test_php_parallel_preflight(self):
        with patch.object(bench_run.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaisesRegex(ValueError, "ext-parallel"):
                bench_run.check_parallel_support(["php"], [Path("16_mt_mandelbrot")])
            bench_run.check_parallel_support(["php"], [Path("01_sieve")])

    def test_discover_benchmarks(self) -> None:
        all_b = bench_run.discover_benchmarks([], "all")
        st_b = bench_run.discover_benchmarks([], "st")
        mt_b = bench_run.discover_benchmarks([], "mt")
        self.assertEqual(len(all_b), 20)
        self.assertEqual(len(st_b), 15)
        self.assertEqual(len(mt_b), 5)
        filtered = bench_run.discover_benchmarks(["blake3"], "all")
        self.assertEqual([p.name for p in filtered], ["14_blake3", "19_mt_blake3"])

    def test_dew_spec_uses_prove_strict_and_mt_workers(self) -> None:
        specs = bench_run.get_lang_specs("gcc")
        dew = specs["dew"]
        cmd = dew["compile"](Path("bench.dew"), Path("bench_dew"))
        self.assertIn("--prove-strict", cmd)
        self.assertEqual(dew.get("env", {}).get("DEW_TASK_WORKERS"), "16")

    def test_run_py_check_only_c_and_h(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,h",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_run_py_check_only_with_c3(self) -> None:
        if not shutil.which("c3c"):
            self.skipTest("requires c3c compiler in PATH")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,c3,h",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_vx_toolchain_honors_environment_overrides(self) -> None:
        with patch.dict(os.environ, {"VX_HOME": "/opt/vx", "PATH": "/nonexistent"}, clear=True):
            vx = bench_run.vx_toolchain()
        self.assertEqual(vx["home"], "/opt/vx")
        self.assertEqual(vx["vxc"], str(Path("/opt/vx") / "bin" / "vxc"))
        with patch.dict(os.environ, {"VXC": "/opt/other/vxc", "PATH": "/nonexistent"}, clear=True):
            self.assertEqual(bench_run.vx_toolchain()["vxc"], "/opt/other/vxc")
        specs = bench_run.get_lang_specs("gcc")
        self.assertEqual(specs["vx"]["ext"], "vx")
        self.assertEqual(specs["vx"]["label"], "Vx (vxc)")
        cmd = specs["vx"]["compile"](Path("bench.vx"), Path("out"))
        self.assertEqual(cmd[1:], ["-O3", "--action", "emit-exe", "bench.vx", "-o", "out"])

    def test_run_py_check_only_with_vx(self) -> None:
        vxc = bench_run.vx_toolchain()["vxc"]
        if not (shutil.which(vxc) or os.access(vxc, os.X_OK)):
            self.skipTest("requires vxc (VXC, on PATH, or VX_HOME/bin/vxc)")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,vx",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_run_py_check_only_with_zig(self) -> None:
        if not shutil.which("zig"):
            self.skipTest("requires zig compiler in PATH")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,zig,h",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_run_py_check_only_with_hv(self) -> None:
        if not shutil.which("hvc"):
            self.skipTest("requires hvc compiler in PATH")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,h,hv",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_run_py_check_only_with_blood(self) -> None:
        if not shutil.which("blood"):
            self.skipTest("requires blood compiler in PATH")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,h,blood",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_run_py_check_only_with_fire(self) -> None:
        if not shutil.which("fire"):
            self.skipTest("requires fire compiler in PATH")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,h,fire",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_koru_sources_and_staging(self):
        spec = bench_run.get_lang_specs("cc")["koru"]
        self.assertEqual(spec["ext"], "k")
        root = ROOT / "benchmarks"
        for name in json.loads((root / "expected.json").read_text()):
            self.assertTrue((root / name / "bench.k").is_file(), name)
            self.assertFalse((root / name / "bench.kz").exists(), name)
        report = conciseness.make_conciseness_specs("cc")["koru"]
        self.assertEqual(report["ext"], "k")
        with tempfile.TemporaryDirectory() as td:
            build = Path(td)
            for task, src in (
                (spec, root / "01_sieve" / "bench.k"),
                (report, ROOT / "conciseness" / "01_log_report" / "prog.k"),
            ):
                legacy = build / f"koru_{src.parent.name}" / src.with_suffix(".kz").name
                legacy.parent.mkdir()
                legacy.touch()
                cmd = task["compile"](src, build / "out")
                staged = build / f"koru_k_{src.parent.name}" / src.name
                self.assertTrue(legacy.exists())
                self.assertFalse(list(staged.parent.glob("*.kz")))
                self.assertIn(str(staged.parent.resolve()), cmd)
                self.assertEqual(staged.read_bytes(), src.read_bytes())
                self.assertIn(src.name, cmd)
                with self.assertRaises(ValueError):
                    task["compile"](src.with_suffix(".kz"), build / "out")
            self.assertEqual(len(list(build.rglob("*.kz"))), 2)

    def test_koru_rejects_mixed_sources_before_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "bench.k"
            src.touch()
            (src.parent / "helper.kz").touch()
            with self.assertRaisesRegex(ValueError, "helper.kz"):
                bench_run.build_koru(src, src.parent / "out")
            self.assertFalse(any(src.parent.glob("koru_*")))

    def test_koru_rejects_kz_before_cache_reuse(self):
        if not shutil.which("koruc"):
            self.skipTest("requires koruc compiler in PATH")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(SCRIPTS_DIR, root / "scripts")
            bench = root / "benchmarks" / "01_sieve"
            bench.mkdir(parents=True)
            shutil.copy(ROOT / "benchmarks" / "expected.json", bench.parent)
            (bench / "helper.kz").touch()
            (root / "build").mkdir()
            (root / "build" / "01_sieve_koru_k").touch()
            commands = [
                [str(ROOT / "build" / "hlbench"), "check", "1", "--langs", "koru",
                 "--no-rebuild", "--dir", tmp],
                [sys.executable, "scripts/memory_bench.py", "--langs", "koru",
                 "--only", "01_sieve", "--no-rebuild"],
                [sys.executable, "scripts/run.py", "--langs", "koru",
                 "--only", "01_sieve", "--check-only"],
            ]
            for mixed in (False, True):
                if mixed:
                    (bench / "bench.k").touch()
                for cmd in commands:
                    with self.subTest(mixed=mixed, command=cmd):
                        result = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("helper.kz", result.stderr)

    def test_koru_binary_does_not_reuse_old_build(self):
        build = Path("build")
        self.assertEqual(bench_run.benchmark_binary(build, "01_sieve", "koru"), build / "01_sieve_koru_k")
        self.assertEqual(bench_run.benchmark_binary(build, "01_sieve", "c"), build / "01_sieve_c")

    def test_run_py_check_only_with_koru(self) -> None:
        if not shutil.which("koruc"):
            self.skipTest("requires koruc compiler in PATH")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                "c,h,koru",
                "--only",
                "01_sieve",
                "--only",
                "17_mt_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)

    def test_run_py_check_only_with_cpp_scala_ocaml_rb_php(self) -> None:
        langs = ["c"]
        if shutil.which("g++"):
            langs.append("cpp")
        if shutil.which("scalac"):
            langs.append("scala")
        if shutil.which("ocamlopt"):
            langs.append("ocaml")
        if shutil.which("ruby"):
            langs.append("rb")
        if shutil.which("php"):
            langs.append("php")
        if len(langs) == 1:
            self.skipTest("requires at least one of g++, scalac, ocamlopt, ruby, php in PATH")
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "run.py"),
                "--langs",
                ",".join(langs),
                "--only",
                "01_sieve",
                "--only",
                "03_matmul",
                "--check-only",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
        self.assertIn("parity   : OK (RESULT=26242188:15750000)", proc.stdout)

    def test_chart_generation_cli(self) -> None:
        import json
        import tempfile

        sample = {
            "platform": "Linux x86_64",
            "cpu": "Test CPU",
            "mode": "cold",
            "warmup": 1,
            "runs": 2,
            "benchmarks": {
                "01_sieve": {"timings_ms": {"c": {"median": 10.0}, "h": {"median": 9.0}, "blood": {"median": 12.0}}},
                "02_nbody": {"timings_ms": {"c": {"median": 20.0}, "h": {"median": 20.0}}},
            },
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            jpath = td_path / "results.json"
            jpath.write_text(json.dumps(sample), encoding="utf-8")

            # Test Python zero-dep SVG chart generator with hlgui ThemePack preset + PNG
            py_out = td_path / "py_charts"
            proc_py = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "chart.py"), str(jpath), "--out-dir", str(py_out), "--title", "Smoke", "--theme", "cinema", "--png"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(proc_py.returncode, 0, proc_py.stdout + "\n" + proc_py.stderr)
            gm_py_txt = (py_out / "hbench_geomean.svg").read_text(encoding="utf-8")
            self.assertIn("<svg ", gm_py_txt)
            self.assertIn("#0a0a0c", gm_py_txt)
            self.assertIn("Cinema", gm_py_txt)
            self.assertIn("01_sieve", (py_out / "hbench_heatmap.svg").read_text(encoding="utf-8"))
            self.assertTrue((py_out / "index.html").is_file())

            # Test pure-H built-in `hlbench chart` command with --theme
            h_out = td_path / "h_charts"
            proc_h = subprocess.run(
                [str(ROOT / "build" / "hlbench"), "chart", str(jpath), "--out-dir", str(h_out), "--title", "Smoke", "--theme", "telemetry"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(proc_h.returncode, 0, proc_h.stdout + "\n" + proc_h.stderr)
            gm_h_txt = (h_out / "hbench_geomean.svg").read_text(encoding="utf-8")
            self.assertIn("<svg ", gm_h_txt)
            self.assertIn("#07080a", gm_h_txt)
            self.assertIn("Telemetry", gm_h_txt)
            self.assertIn("02_nbody", (h_out / "hbench_heatmap.svg").read_text(encoding="utf-8"))
            self.assertTrue((h_out / "index.html").is_file())

    def test_run_py_steady_mode_c_h(self) -> None:
        if not shutil.which("gcc") or not shutil.which("hlc"):
            self.skipTest("requires gcc and hlc in PATH")
        with tempfile.TemporaryDirectory(prefix="hbench_test_steady_") as td:
            out_json = Path(td) / "steady.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run.py"),
                    "--steady",
                    "--langs",
                    "c,h",
                    "--only",
                    "01_sieve",
                    "--only",
                    "17_mt_matmul",
                    "--warmup",
                    "1",
                    "--runs",
                    "2",
                    "--json",
                    str(out_json),
                ],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            self.assertIn("Settings : mode=steady", proc.stdout)
            self.assertIn("## Summary (Steady-State Median ms)", proc.stdout)
            self.assertIn("parity   : OK (RESULT=5761455:17422162)", proc.stdout)
            self.assertIn("parity   : OK (RESULT=2000000:148533203)", proc.stdout)
            self.assertTrue(out_json.is_file())

            data = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(data["mode"], "steady")
            for bname in ("01_sieve", "17_mt_matmul"):
                for lang in ("c", "h"):
                    samples = data["benchmarks"][bname]["timings_ms"][lang]["samples"]
                    self.assertEqual(len(samples), 2)
                    self.assertTrue(all(s > 0.0 for s in samples))

        hlbench = ROOT / "build" / "hlbench"
        if hlbench.is_file():
            hproc = subprocess.run(
                [
                    str(hlbench),
                    "1",
                    "17",
                    "--steady",
                    "--langs",
                    "c,h",
                    "--warmup",
                    "1",
                    "--runs",
                    "2",
                ],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(hproc.returncode, 0, hproc.stdout + "\n" + hproc.stderr)
            self.assertIn("Settings : mode=steady", hproc.stdout)
            self.assertIn("## Summary (Steady-State Median ms)", hproc.stdout)
            self.assertIn("parity   : OK (RESULT=5761455:17422162)", hproc.stdout)
            self.assertIn("parity   : OK (RESULT=2000000:148533203)", hproc.stdout)

    def test_bench_compile_scale_parity(self) -> None:
        if not shutil.which("clang") or not shutil.which("gcc") or not shutil.which("hlc"):
            self.skipTest("requires gcc, clang, and hlc")
        with tempfile.TemporaryDirectory(prefix="hbench_test_compile_") as td:
            out_json = Path(td) / "compile.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "bench_compile.py"),
                    "--langs",
                    "c,clang,h,h_c",
                    "--mode",
                    "debug",
                    "--suite",
                    "scale",
                    "--scales",
                    "10",
                    "--warmup",
                    "0",
                    "--runs",
                    "1",
                    "--json",
                    str(out_json),
                ],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            self.assertIn("parity             : OK", proc.stdout)
            self.assertTrue(out_json.is_file())

    def test_hlbench_cli_and_gui_headless(self) -> None:
        hlbench = ROOT / "build" / "hlbench"
        hlbench_gui = ROOT / "build" / "hlbench-gui"
        self.assertTrue(hlbench.is_file(), "build/hlbench missing")
        self.assertTrue(hlbench_gui.is_file(), "build/hlbench-gui missing")

        ver = subprocess.run(
            [str(hlbench), "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        self.assertIn("hlbench ", ver.stdout)

        lst = subprocess.run(
            [str(hlbench), "list"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        self.assertIn("01_sieve", lst.stdout)
        self.assertIn("20_mt_binary_trees", lst.stdout)

        lev = subprocess.run(
            [str(hlbench), "lev", "--metric", "token", "--scope", "mt"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        self.assertIn("Multi-Threaded (16-20)", lev.stdout)

        chk = subprocess.run(
            [str(hlbench), "check", "1", "--langs", "c,h"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        self.assertIn("parity   : OK (RESULT=5761455:17422162)", chk.stdout)

        with tempfile.TemporaryDirectory(prefix="hbench_test_gui_") as td:
            ppm = Path(td) / "gui.ppm"
            gui_proc = subprocess.run(
                [
                    str(hlbench_gui),
                    "--dir",
                    str(ROOT),
                    "--headless",
                    str(ppm),
                    "--light",
                    "--layout",
                    "mds",
                    "--tab",
                    "1",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True,
            )
            self.assertIn("HLBENCH_GUI_HEADLESS_OK", gui_proc.stdout)
            raw = ppm.read_bytes()
            self.assertTrue(raw.startswith(b"P6\n1280 820\n255\n"))
            self.assertEqual(len(raw), 16 + 1280 * 820 * 3)

    def test_install_script_and_desktop_registration(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hbench_test_inst_") as td:
            tpath = Path(td)
            prefix = tpath / "prefix"
            xdg_data = tpath / "xdg_data"
            env = os.environ.copy()
            env["XDG_DATA_HOME"] = str(xdg_data)

            proc = subprocess.run(
                [
                    "sh",
                    str(SCRIPTS_DIR / "install.sh"),
                    "--local",
                    "--offline",
                    "--prefix",
                    str(prefix),
                ],
                cwd=ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            self.assertTrue((prefix / "bin" / "hlbench").is_file())
            self.assertTrue((prefix / "bin" / "hlbench-gui").is_file())
            self.assertTrue((prefix / "share" / "hbench" / "benchmarks" / "01_sieve" / "bench.hln").is_file())

            desktop_file = xdg_data / "applications" / "hlbench-gui.desktop"
            icon_file = xdg_data / "icons" / "hicolor" / "scalable" / "apps" / "hbench.svg"
            self.assertTrue(desktop_file.is_file())
            self.assertTrue(icon_file.is_file())
            desktop_txt = desktop_file.read_text(encoding="utf-8")
            self.assertIn(f"Exec={prefix / 'bin' / 'hlbench-gui'}", desktop_txt)
            self.assertIn(f"TryExec={prefix / 'bin' / 'hlbench-gui'}", desktop_txt)

            if shutil.which("desktop-file-validate"):
                subprocess.run(
                    ["desktop-file-validate", str(desktop_file)],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )

            # Verify installed binary finds share/hbench/benchmarks from an unrelated cwd
            outside_env = env.copy()
            outside_env.pop("HBENCH_DIR", None)
            lst = subprocess.run(
                [str(prefix / "bin" / "hlbench"), "list"],
                cwd="/tmp",
                env=outside_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True,
            )
            self.assertIn("Total: 20 benchmarks", lst.stdout)

    def test_workloads_json_and_powershell_installer(self) -> None:
        workloads = json.loads((ROOT / "benchmarks" / "workloads.json").read_text(encoding="utf-8"))
        expected = json.loads((ROOT / "benchmarks" / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual([w["id"] for w in workloads], sorted(expected.keys()))
        ps1 = SCRIPTS_DIR / "install.ps1"
        self.assertTrue(ps1.is_file())
        ps_text = ps1.read_text(encoding="utf-8")
        self.assertIn("hlbench.exe", ps_text)
        self.assertIn("hlbench-gui.exe", ps_text)

    def test_conciseness_and_memory_harnesses(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import conciseness as conc

        # Comment stripping must preserve string literals containing comment tokens
        c_sample = '/* block */\nint x = 1; // trailing\nconst char *s = "a // b # c";\n\n'
        stripped = conc.strip_comments(c_sample, "c")
        self.assertNotIn("block", stripped)
        self.assertNotIn("trailing", stripped)
        self.assertIn('"a // b # c"', stripped)

        c3_sample = '<* doc drop *>\n/* outer /* inner */ outer */\nString s = "<* keep *> // keep"; // line drop\n'
        c3_stripped = conc.strip_comments(c3_sample, "c3")
        self.assertNotIn("drop", c3_stripped)
        self.assertNotIn("inner", c3_stripped)
        self.assertNotIn("outer", c3_stripped)
        self.assertIn('"<* keep *> // keep"', c3_stripped)

        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "conciseness.py"), "--langs", "c,h", "--check-only"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        self.assertIn("PASS", proc.stdout)

        mproc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "memory_bench.py"),
                "--langs",
                "c,h",
                "--only",
                "01_sieve",
                "--runs",
                "1",
                "--no-rebuild",
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(mproc.returncode, 0, mproc.stdout + "\n" + mproc.stderr)
        self.assertIn("Peak RSS Memory Footprint Ranking", mproc.stdout)


if __name__ == "__main__":
    unittest.main()
