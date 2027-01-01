#!/usr/bin/env python3
"""Compile, parity-check, and time the hbench suite across active languages."""

import argparse
import glob
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "benchmarks"
BUILD_DIR = ROOT / "build"

STEADY_LANGS = ("c", "h", "hv")


def sample_order(langs: list[str], round_index: int) -> list[str]:
    """Rotate the first language each round; reverse alternate complete cycles."""
    if not langs:
        return []
    n = len(langs)
    start = round_index % n
    direction = -1 if (round_index // n) % 2 else 1
    return [langs[(start + direction * i) % n] for i in range(n)]


def cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def validate_results(results: dict[str, str], expected: str) -> None:
    if not expected or any(value != expected for value in results.values()):
        raise ValueError(f"expected {expected!r}, got {results}")


def check_parallel_support(langs: list[str], benches: list[Path]) -> None:
    if "php" in langs and any("_mt_" in b.name for b in benches):
        proc = subprocess.run(
            ["php", "-r", "exit(class_exists('parallel\\\\Runtime') ? 0 : 1);"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        if proc.returncode:
            raise ValueError("PHP MT measurements require ext-parallel; the standalone serial fallback is not a parallel benchmark")

STEADY_C_DRIVER = """#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

extern int hbench_steady_entry(void);

static long long hbench_mono_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (long long)ts.tv_sec * 1000000000LL + (long long)ts.tv_nsec;
}

int main(int argc, char **argv) {
    int warmup = argc >= 3 ? atoi(argv[1]) : 1;
    int runs = argc >= 3 ? atoi(argv[2]) : 5;
    if (warmup < 0) warmup = 0;
    if (runs < 1) runs = 1;
    for (int w = 0; w < warmup; w++) {
        int rc = hbench_steady_entry();
        if (rc != 0) return rc;
    }
    for (int r = 0; r < runs; r++) {
        long long t0 = hbench_mono_ns();
        int rc = hbench_steady_entry();
        long long t1 = hbench_mono_ns();
        if (rc != 0) return rc;
        printf("STEADY_NS=%lld\\n", t1 - t0);
    }
    return 0;
}
"""

STEADY_H_PRELUDE = (
    'import "std/process" as hbench_steady_proc\n'
    'import "std/str" as hbench_steady_str\n'
    'import "std/time" as hbench_steady_time\n\n'
)

STEADY_H_DRIVER = """

def main() -> I32
  argv = hbench_steady_proc.args()
  warmup: I32 = 1
  runs: I32 = 5
  if argv.len >= 3
    w_opt = hbench_steady_str.parse_i64(argv[1])
    r_opt = hbench_steady_str.parse_i64(argv[2])
    if w_opt != nil and w_opt >= 0
      warmup = w_opt.to_i32
    end
    if r_opt != nil and r_opt > 0
      runs = r_opt.to_i32
    end
  end
  fn_slot: Fn() -> I32 = &hbench_steady_entry
  fn_ptr = &fn_slot
  w: I32 = 0
  while w < warmup
    cb = fn_ptr.volatile_load()
    rc = cb()
    if rc != 0
      return rc
    end
    w += 1
  end
  r: I32 = 0
  while r < runs
    cb = fn_ptr.volatile_load()
    t0 = hbench_steady_time.monotonic_ns()
    rc = cb()
    t1 = hbench_steady_time.monotonic_ns()
    if rc != 0
      return rc
    end
    puts("STEADY_NS=#{t1 - t0}")
    r += 1
  end
  0
end
"""

STEADY_HV_PRELUDE = (
    '@[opaque]\nextern "C" def hbench_steady_argc() -> I32 = "hl_argc"\n'
    '@[opaque]\nextern "C" def hbench_steady_argv(idx: I32) -> Ptr[U8] = "hl_argv"\n'
    '@[opaque]\nextern "C" def hbench_steady_mono_ns() -> I64 = "hl_time_monotonic_ns"\n\n'
)

STEADY_HV_DRIVER = """

@[nogc]
def hbench_steady_parse_i32(p: Ptr[U8], fallback: I32) -> I32
  if bitcast[Usize](p) == 0
    return fallback
  end
  v: I32 = 0
  i: Usize = 0
  have: Bool = false
  while p[i] != 0
    c = p[i]
    if c >= 48 and c <= 57
      v = v * 10 + (c - 48).to_i32
      have = true
    else
      return fallback
    end
    i += 1
  end
  if !have
    return fallback
  end
  v
end

def main() -> I32
  argc = hbench_steady_argc()
  warmup: I32 = 1
  runs: I32 = 5
  if argc >= 3
    w_val = hbench_steady_parse_i32(hbench_steady_argv(1), -1)
    r_val = hbench_steady_parse_i32(hbench_steady_argv(2), -1)
    if w_val >= 0
      warmup = w_val
    end
    if r_val > 0
      runs = r_val
    end
  end
  fn_slot = &hbench_steady_entry
  fn_ptr = &fn_slot
  w: I32 = 0
  while w < warmup
    cb = fn_ptr.volatile_load()
    rc = cb()
    if rc != 0
      return rc
    end
    w += 1
  end
  r: I32 = 0
  while r < runs
    cb = fn_ptr.volatile_load()
    t0 = hbench_steady_mono_ns()
    rc = cb()
    t1 = hbench_steady_mono_ns()
    if rc != 0
      return rc
    end
    puts("STEADY_NS=#{t1 - t0}")
    r += 1
  end
  0
end
"""

def detect_version(cmd: list[str]) -> str:
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=10)
        return out.strip().splitlines()[0].strip()
    except Exception:
        return "unavailable"


def find_dotnet_csc() -> tuple[str | None, list[str]]:
    dotnet_bin = shutil.which("dotnet")
    if not dotnet_bin:
        return None, []
    roots = [Path("/usr/share/dotnet"), Path("/usr/lib/dotnet"), Path(dotnet_bin).resolve().parent]
    try:
        sdks = subprocess.check_output([dotnet_bin, "--list-sdks"], text=True, timeout=10)
        for line in sdks.splitlines():
            match = re.search(r"\[([^]]+)\]", line)
            if match:
                roots.append(Path(match.group(1)).parent)
    except (OSError, subprocess.SubprocessError):
        pass
    for root in roots:
        cscs = sorted(glob.glob(str(root / "sdk" / "*" / "Roslyn" / "bincore" / "csc.dll")))
        refs = sorted(glob.glob(str(root / "packs" / "Microsoft.NETCore.App.Ref" / "*" / "ref" / "net*")))
        if cscs and refs:
            ref_dlls = sorted(glob.glob(str(Path(refs[-1]) / "*.dll")))
            return cscs[-1], ref_dlls
    return None, []


def find_dotnet_fsc() -> tuple[str | None, str | None, list[str]]:
    dotnet_bin = shutil.which("dotnet")
    if not dotnet_bin:
        return None, None, []
    roots = [Path("/usr/share/dotnet"), Path("/usr/lib/dotnet"), Path(dotnet_bin).resolve().parent]
    try:
        sdks = subprocess.check_output([dotnet_bin, "--list-sdks"], text=True, timeout=10)
        for line in sdks.splitlines():
            match = re.search(r"\[([^]]+)\]", line)
            if match:
                roots.append(Path(match.group(1)).parent)
    except (OSError, subprocess.SubprocessError):
        pass
    for root in roots:
        fscs = sorted(glob.glob(str(root / "sdk" / "*" / "FSharp" / "fsc.dll")))
        refs = sorted(glob.glob(str(root / "packs" / "Microsoft.NETCore.App.Ref" / "*" / "ref" / "net*")))
        if fscs and refs:
            fsc = fscs[-1]
            fscore = str(Path(fsc).parent / "FSharp.Core.dll")
            ref_dlls = sorted(glob.glob(str(Path(refs[-1]) / "*.dll")))
            return fsc, fscore, ref_dlls
    return None, None, []


def find_scala_cp() -> str | None:
    if not shutil.which("java"):
        return None
    roots: list[Path] = []
    for name in ("scalac", "scala"):
        bin_p = shutil.which(name)
        if not bin_p:
            continue
        p = Path(bin_p)
        try:
            roots.append(p.resolve().parent.parent)
        except OSError:
            pass
        try:
            raw = p.read_bytes()[:512].decode("latin-1", errors="ignore")
            m = re.search(r'exec\s+"([^"]+)"', raw)
            if m:
                roots.append(Path(m.group(1)).parent.parent)
        except OSError:
            pass
    roots.extend([Path("/usr/share/scala"), Path("/usr/lib/scala")])
    for root in roots:
        jars: list[str] = []
        lib_dir = root / "lib"
        if lib_dir.is_dir():
            for jf in sorted(lib_dir.glob("scala*.jar")):
                if (jf.name.startswith("scala3-library") or jf.name.startswith("scala-library")) and "sources" not in jf.name and "javadoc" not in jf.name:
                    jars.append(str(jf))
        m2 = root / "maven2" / "org" / "scala-lang"
        if m2.is_dir():
            for art in ("scala3-library_3", "scala-library"):
                adir = m2 / art
                if adir.is_dir():
                    vers = sorted(d for d in adir.iterdir() if d.is_dir())
                    if vers:
                        for jf in sorted(vers[-1].glob("*.jar")):
                            if "sources" not in jf.name and "javadoc" not in jf.name:
                                jars.append(str(jf))
        if jars:
            return ":".join(dict.fromkeys(jars))
    return None


def has_ruby_yjit() -> bool:
    if not shutil.which("ruby"):
        return False
    try:
        proc = subprocess.run(
            ["ruby", "--yjit", "-e", "exit(defined?(RubyVM::YJIT) && RubyVM::YJIT.enabled? ? 0 : 1)"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
        )
        return proc.returncode == 0
    except Exception:
        return False


def benchmark_binary(build_dir: Path, name: str, lang: str) -> Path:
    # Keep pure Koru builds separate from binaries cached before the port.
    suffix = "koru_k" if lang == "koru" else lang
    return build_dir / f"{name}_{suffix}"


def check_koru_source(src: Path) -> None:
    if src.suffix != ".k":
        raise ValueError(f"Expected a pure Koru source file: {src}")
    for forbidden in src.parent.glob("*.kz"):
        raise ValueError(f"Pure Koru benchmarks reject {forbidden}")


def build_koru(src: Path, out: Path) -> list[str]:
    check_koru_source(src)
    stage = out.parent / f"koru_k_{src.parent.name}"
    stage.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, stage / src.name)
    return [
        "sh", "-c",
        'cd "$1" && koruc build "$2" -OReleaseFast && cp a.out "$3" && chmod +x "$3"',
        "build-koru", str(stage.resolve()), src.name, str(out.resolve()),
    ]


def vx_toolchain() -> dict[str, str]:
    """Locate the Vx compiler of an installed release toolchain.

    VXC names the compiler; otherwise `vxc` on PATH, then VX_HOME/bin/vxc (VX_HOME defaults to
    ~/.vx, where the release installer puts it). Release toolchains bundle their LLVM.
    """
    home = Path(os.environ.get("VX_HOME", str(Path.home() / ".vx"))).expanduser()
    vxc = os.environ.get("VXC") or shutil.which("vxc") or str(home / "bin" / "vxc")
    return {"home": str(home), "vxc": vxc}


def get_lang_specs(cc: str) -> dict[str, dict]:
    cxx = "clang++" if "clang" in cc else "g++"
    csc_dll, cs_refs = find_dotnet_csc()
    fsc_dll, fscore_dll, fs_refs = find_dotnet_fsc()
    scala_cp = find_scala_cp()
    rb_yjit = has_ruby_yjit()
    cs_tfm = "net10.0"
    cs_fw_ver = "10.0.0"
    if cs_refs:
        tfm_dir = Path(cs_refs[0]).parent.name
        if tfm_dir.startswith("net"):
            cs_tfm = tfm_dir
            cs_fw_ver = tfm_dir[3:] + ".0"

    def build_cs(src: Path, out: Path) -> list[str]:
        if not csc_dll or not cs_refs:
            raise RuntimeError("dotnet Roslyn csc.dll or Microsoft.NETCore.App.Ref not found")
        dll_path = out.with_suffix(".dll")
        rc_path = out.with_suffix(".runtimeconfig.json")
        rc = {
            "runtimeOptions": {
                "tfm": cs_tfm,
                "framework": {
                    "name": "Microsoft.NETCore.App",
                    "version": cs_fw_ver,
                },
            }
        }
        rc_path.write_text(json.dumps(rc), encoding="utf-8")
        cmd = ["dotnet", csc_dll, "-nologo", "-optimize+", "-target:exe", f"-out:{dll_path}"]
        cmd.extend(f"-r:{r}" for r in cs_refs)
        cmd.append(str(src))
        return cmd

    def build_fs(src: Path, out: Path) -> list[str]:
        if not fsc_dll or not fscore_dll or not fs_refs:
            raise RuntimeError("dotnet F# fsc.dll or Microsoft.NETCore.App.Ref not found")
        dll_path = out.with_suffix(".dll")
        rc_path = out.with_suffix(".runtimeconfig.json")
        rc = {
            "runtimeOptions": {
                "tfm": cs_tfm,
                "framework": {
                    "name": "Microsoft.NETCore.App",
                    "version": cs_fw_ver,
                },
            }
        }
        rc_path.write_text(json.dumps(rc), encoding="utf-8")
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fscore_dll, out.parent / "FSharp.Core.dll")
        cmd = [
            "dotnet", fsc_dll, "--nologo", "--optimize+", "--target:exe",
            "--targetprofile:netcore", f"--out:{dll_path}", f"-r:{fscore_dll}", "--noframework",
        ]
        cmd.extend(f"-r:{r}" for r in fs_refs)
        cmd.append(str(src))
        return cmd

    def build_nim(src: Path, out: Path) -> list[str]:
        cache_dir = BUILD_DIR / f"nimcache_{out.name}"
        cache_dir.mkdir(parents=True, exist_ok=True)
        return [
            "nim", "c", "-d:release", "--hints:off", "--warnings:off",
            "--threads:on", f"--nimcache:{cache_dir}", f"-o:{out}", str(src),
        ]

    def build_ex(src: Path, out: Path) -> list[str]:
        beam_dir = out.parent / f"{out.name}_beam"
        beam_dir.mkdir(parents=True, exist_ok=True)
        return ["elixirc", "--ignore-module-conflict", "-o", str(beam_dir), str(src)]

    def find_mach_std() -> Path | None:
        env_dir = os.environ.get("MACH_STD_DIR")
        if env_dir and Path(env_dir).is_dir():
            return Path(env_dir)
        mach_bin = shutil.which("mach")
        if mach_bin:
            cand = Path(mach_bin).resolve().parent / "std" / "src"
            if cand.is_dir():
                return cand
        for cand in (
            Path.home() / ".local" / "opt" / "mach" / "std" / "src",
            Path("/usr/local/share/mach/std/src"),
        ):
            if cand.is_dir():
                return cand
        return None

    mach_std_dir = find_mach_std()

    def build_mach(src: Path, out: Path) -> list[str]:
        stage_dir = out.parent / f"mach_{out.name}"
        stage_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, stage_dir / "bench.mach")
        std_flag = f"--source 'std={mach_std_dir}' " if mach_std_dir else ""
        return [
            "sh",
            "-c",
            f"cd '{stage_dir}' && mach build -O --no-debug {std_flag}-o bench_out bench.mach && cp bench_out '{out.resolve()}' && chmod +x '{out.resolve()}'",
        ]

    def build_hs(src: Path, out: Path) -> list[str]:
        odir = BUILD_DIR / f"hs_{out.name}"
        odir.mkdir(parents=True, exist_ok=True)
        return [
            "ghc", "-O2", "-threaded", "-rtsopts",
            "-outputdir", str(odir), str(src), "-o", str(out),
        ]

    def build_ocaml(src: Path, out: Path) -> list[str]:
        staged_ml = out.with_suffix(".ml")
        shutil.copyfile(src, staged_ml)
        return ["ocamlopt", "-O2", "-nodynlink", str(staged_ml), "-o", str(out)]

    def build_blood(src: Path, out: Path) -> list[str]:
        stage_dir = BUILD_DIR / f"blood_{src.parent.name}"
        src_dir = stage_dir / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        (stage_dir / "package.blood").write_text(
            'Package { name: "bench", entry: "bench.main" }\n', encoding="utf-8"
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
            f"umask 077 && chmod -R go-rwx '{stage_dir}' && cd '{stage_dir}' && blood build --db '{db_dir}' bench.main --release --opt 3 -o '{out.resolve()}'",
        ]

    vx = vx_toolchain()

    return {
        "c": {
            "label": f"C ({cc})",
            "ext": "c",
            "tool": cc,
            "version_cmd": [cc, "--version"],
            "compile": lambda src, out: [cc, "-O3", "-std=c23", "-pthread", str(src), "-lm", "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "cpp": {
            "label": f"C++ ({cxx})",
            "ext": "cpp",
            "tool": cxx,
            "version_cmd": [cxx, "--version"],
            "compile": lambda src, out: [cxx, "-O3", "-std=c++26", "-pthread", str(src), "-lm", "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "zig": {
            "label": "Zig (zig)",
            "ext": "zig",
            "tool": "zig",
            "version_cmd": ["zig", "version"],
            "compile": lambda src, out: [
                "zig",
                "build-exe",
                "-O",
                "ReleaseFast",
                "--cache-dir",
                "/tmp/hbench_zigcache",
                "--global-cache-dir",
                "/tmp/hbench_zigcache",
                str(src),
                f"-femit-bin={out}",
            ],
            "run": lambda src, out: [str(out)],
        },
        "rs": {
            "label": "Rust (rustc)",
            "ext": "rs",
            "tool": "rustc",
            "version_cmd": ["rustc", "--version"],
            "compile": lambda src, out: ["rustc", "-C", "opt-level=3", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "d": {
            "label": "D (ldc2)",
            "ext": "d",
            "tool": "ldc2",
            "version_cmd": ["ldc2", "--version"],
            "compile": lambda src, out: [
                "ldc2",
                "-O3",
                "-release",
                "-boundscheck=off",
                str(src),
                f"-of={out}",
            ],
            "run": lambda src, out: [str(out)],
        },
        "v": {
            "label": "V (v -prod)",
            "ext": "v",
            "tool": "v",
            "version_cmd": ["v", "version"],
            "compile": lambda src, out: ["v", "-prod", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "go": {
            "label": "Go (go)",
            "ext": "go",
            "tool": "go",
            "version_cmd": ["go", "version"],
            "compile": lambda src, out: ["go", "build", "-o", str(out), str(src)],
            "run": lambda src, out: [str(out)],
            "env": {"GO111MODULE": "off", "GOCACHE": "/tmp/hbench_gocache"},
        },
        "cs": {
            "label": "C# (.NET)",
            "ext": "cs",
            "tool": "dotnet",
            "version_cmd": ["dotnet", "--version"],
            "compile": build_cs,
            "run": lambda src, out: ["dotnet", str(out.with_suffix(".dll"))],
            "env": {"DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1"},
        },
        "h": {
            "label": "H (hlc --no-gc)",
            "ext": "hln",
            "tool": "hlc",
            "version_cmd": ["hlc", "--version"],
            "compile": lambda src, out: ["hlc", "-O3", "--no-gc", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "hv": {
            "label": "HV (hvc)",
            "ext": "hlv",
            "tool": "hvc",
            "version_cmd": ["hvc", "--version"],
            "compile": lambda src, out: ["hvc", "build", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "swt": {
            "label": "Sweat (sweat)",
            "ext": "swt",
            "tool": "sweat",
            "version_cmd": ["sweat", "--version"],
            "compile": lambda src, out: ["sweat", "build", str(src), "--release", "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "fire": {
            "label": "Fire (fire)",
            "ext": "fire",
            "tool": "fire",
            "version_cmd": ["fire", "--version"],
            "compile": lambda src, out: ["fire", "build", str(src), "--fast", "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "koru": {
            "label": "Koru (koruc)",
            "ext": "k",
            "tool": "koruc",
            "version_cmd": ["koruc", "--version"],
            "compile": build_koru,
            "run": lambda src, out: [str(out)],
        },
        "blood": {
            "label": "Blood (blood)",
            "ext": "blood",
            "tool": "blood",
            "version_cmd": ["blood", "--version"],
            "compile": build_blood,
            "run": lambda src, out: [str(out)],
        },
        "scala": {
            "label": "Scala (scalac)",
            "ext": "scala",
            "tool": "scalac",
            "version_cmd": ["scalac", "-version"],
            "compile": lambda src, out: ["scalac", "-d", str(out.with_suffix(".jar")), str(src)],
            "run": lambda src, out: (
                ["java", "-cp", f"{out.with_suffix('.jar')}:{scala_cp}", "Bench"]
                if scala_cp
                else ["scala", "run", "--jar", str(out.with_suffix(".jar")), "--main-class", "Bench"]
            ),
        },
        "ocaml": {
            "label": "OCaml (ocamlopt)",
            "ext": "ml",
            "tool": "ocamlopt",
            "version_cmd": ["ocamlopt", "-version"],
            "compile": build_ocaml,
            "run": lambda src, out: [str(out)],
        },
        "rb": {
            "label": "Ruby (ruby)",
            "ext": "rb",
            "tool": "ruby",
            "version_cmd": ["ruby", "--yjit", "--version"] if rb_yjit else ["ruby", "--version"],
            "compile": lambda src, out: ["ruby", "-c", str(src)],
            "run": lambda src, out: (
                ["ruby", "--yjit", "--yjit-call-threshold=1", str(src)] if rb_yjit else ["ruby", str(src)]
            ),
        },
        "php": {
            "label": "PHP (php)",
            "ext": "php",
            "tool": "php",
            "version_cmd": ["php", "--version"],
            "compile": lambda src, out: ["php", "-l", str(src)],
            "run": lambda src, out: [
                "php",
                "-d",
                "opcache.enable_cli=1",
                "-d",
                "opcache.jit=tracing",
                "-d",
                "opcache.jit_buffer_size=64M",
                "-d",
                "memory_limit=-1",
                str(src),
            ],
        },
        "nim": {
            "label": "Nim (nim)",
            "ext": "nim",
            "tool": "nim",
            "version_cmd": ["nim", "--version"],
            "compile": build_nim,
            "run": lambda src, out: [str(out)],
        },
        "ts": {
            "label": "TypeScript (node)",
            "ext": "ts",
            "tool": "node",
            "version_cmd": ["node", "-v"],
            "compile": lambda src, out: [
                "node",
                "-e",
                "import('node:fs').then(f=>import('node:module').then(m=>m.stripTypeScriptTypes(f.readFileSync(process.argv[1],'utf8'))))",
                str(src),
            ],
            "run": lambda src, out: ["node", str(src)],
        },
        "fs": {
            "label": "F# (.NET)",
            "ext": "fs",
            "tool": "dotnet",
            "version_cmd": ["dotnet", "--version"],
            "compile": build_fs,
            "run": lambda src, out: ["dotnet", str(out.with_suffix(".dll"))],
            "env": {"DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1"},
        },
        "hs": {
            "label": "Haskell (ghc)",
            "ext": "hs",
            "tool": "ghc",
            "version_cmd": ["ghc", "--version"],
            "compile": build_hs,
            "run": lambda src, out: (
                [str(out), "+RTS", "-N16", "-RTS"] if "_mt_" in src.parent.name else [str(out)]
            ),
        },
        "kt": {
            "label": "Kotlin (kotlinc)",
            "ext": "kt",
            "tool": "kotlinc",
            "version_cmd": ["kotlinc", "-version"],
            "compile": lambda src, out: [
                "kotlinc", str(src), "-include-runtime", "-d", str(out.with_suffix(".jar")),
            ],
            "run": lambda src, out: ["java", "-jar", str(out.with_suffix(".jar"))],
        },
        "swift": {
            "label": "Swift (swiftc)",
            "ext": "swift",
            "tool": "swiftc",
            "version_cmd": ["swiftc", "--version"],
            "compile": lambda src, out: ["swiftc", "-O", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "dart": {
            "label": "Dart (dart)",
            "ext": "dart",
            "tool": "dart",
            "version_cmd": ["dart", "--version"],
            "compile": lambda src, out: ["dart", "compile", "exe", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "ex": {
            "label": "Elixir (elixir)",
            "ext": "ex",
            "tool": "elixir",
            "version_cmd": ["elixir", "-e", 'IO.puts("Elixir #{System.version()} (OTP #{System.otp_release()})")'],
            "compile": build_ex,
            "run": lambda src, out: ["elixir", "-pa", str(out.parent / f"{out.name}_beam"), "-e", "Bench.main()"],
        },
        "dew": {
            "label": "Dewdrop (dew)",
            "ext": "dew",
            "tool": "dew",
            "version_cmd": ["dew", "--version"],
            "compile": lambda src, out: ["dew", "build", "--opt", "release", "--prove-strict", "-o", str(out), str(src)],
            "run": lambda src, out: [str(out)],
            "env": {"DEW_TASK_WORKERS": "16"},
        },
        "mach": {
            "label": "Mach (mach)",
            "ext": "mach",
            "tool": "mach",
            "version_cmd": ["mach", "--version"],
            "compile": build_mach,
            "run": lambda src, out: [str(out)],
        },
        "c3": {
            "label": "C3 (c3c)",
            "ext": "c3",
            "tool": "c3c",
            "version_cmd": ["c3c", "--version"],
            "compile": lambda src, out: ["c3c", "compile", "-O3", "-g0", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
        "vx": {
            "label": "Vx (vxc)",
            "ext": "vx",
            "tool": vx["vxc"],
            "version_cmd": [vx["vxc"], "--version"],
            "compile": lambda src, out: [vx["vxc"], "-O3", "--action", "emit-exe", str(src), "-o", str(out)],
            "run": lambda src, out: [str(out)],
        },
    }


def run_cmd(cmd: list[str], env: dict[str, str]) -> tuple[float, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    results = [line.strip() for line in proc.stdout.splitlines() if line.startswith("RESULT=")]
    if len(results) != 1 or results[0] == "RESULT=":
        raise RuntimeError(f"expected exactly one nonempty RESULT= line, got {results!r}")
    return elapsed_ms, results[0]


def compile_steady_lang(
    lang: str,
    cc: str,
    bname: str,
    src: Path,
    out_bin: Path,
    env: dict[str, str],
) -> tuple[bool, str]:
    if lang == "c":
        drv_path = BUILD_DIR / "_hbench_steady_c.c"
        if not drv_path.is_file() or drv_path.read_text(encoding="utf-8") != STEADY_C_DRIVER:
            drv_path.write_text(STEADY_C_DRIVER, encoding="utf-8")
        unit_obj = BUILD_DIR / f"{bname}_c_steady_unit.o"
        cmd1 = [cc, "-O3", "-std=c23", "-pthread", "-Dmain=hbench_steady_entry", "-c", str(src), "-o", str(unit_obj)]
        p1 = subprocess.run(cmd1, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if p1.returncode != 0:
            return False, f"COMPILE FAILED: {' '.join(cmd1)}\n{p1.stdout}{p1.stderr}".strip()
        cmd2 = [cc, "-O3", "-std=c23", "-pthread", str(unit_obj), str(drv_path), "-lm", "-o", str(out_bin)]
        p2 = subprocess.run(cmd2, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if p2.returncode != 0:
            return False, f"COMPILE FAILED: {' '.join(cmd2)}\n{p2.stdout}{p2.stderr}".strip()
        return True, ""

    if lang == "h":
        text = src.read_text(encoding="utf-8")
        replaced, count = re.subn(
            r"(?m)^def main\(\) -> I32\b",
            '@[export("hbench_steady_entry")]\ndef hbench_steady_entry() -> I32',
            text,
            count=1,
        )
        if count != 1:
            return False, f"cannot locate 'def main() -> I32' in {src}"
        drv_path = BUILD_DIR / "_hbench_steady_c.c"
        if not drv_path.is_file() or drv_path.read_text(encoding="utf-8") != STEADY_C_DRIVER:
            drv_path.write_text(STEADY_C_DRIVER, encoding="utf-8")
        wrapped_src = BUILD_DIR / f"{bname}_h_steady.hln"
        unit_obj = BUILD_DIR / f"{bname}_h_steady_unit.o"
        wrapped_src.write_text(replaced, encoding="utf-8")
        cmd1 = ["hlc", "-c", "-O3", "--no-gc", str(wrapped_src), "-o", str(unit_obj)]
        p1 = subprocess.run(cmd1, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if p1.returncode != 0:
            return False, f"COMPILE FAILED: {' '.join(cmd1)}\n{p1.stdout}{p1.stderr}".strip()
        cmd2 = [cc, "-O3", "-std=c23", "-pthread", str(unit_obj), str(drv_path), "-lm", "-o", str(out_bin)]
        p2 = subprocess.run(cmd2, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if p2.returncode != 0:
            return False, f"COMPILE FAILED: {' '.join(cmd2)}\n{p2.stdout}{p2.stderr}".strip()
        return True, ""

    if lang == "hv":
        text = src.read_text(encoding="utf-8")
        replaced, count = re.subn(
            r"(?m)^def main\(\) -> I32\b",
            "def hbench_steady_entry() -> I32",
            text,
            count=1,
        )
        if count != 1:
            return False, f"cannot locate 'def main() -> I32' in {src}"
        wrapped_src = BUILD_DIR / f"{bname}_hv_steady.hlv"
        wrapped_src.write_text(STEADY_HV_PRELUDE + replaced + STEADY_HV_DRIVER, encoding="utf-8")
        cmd = ["hvc", "build", str(wrapped_src), "-o", str(out_bin)]
        proc = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            return False, f"COMPILE FAILED: {' '.join(cmd)}\n{proc.stdout}{proc.stderr}".strip()
        return True, ""

    return False, f"steady mode not supported for language '{lang}'"


def run_steady_cmd(
    out_bin: Path,
    env: dict[str, str],
    warmup: int,
    runs: int,
) -> tuple[list[float], str]:
    cmd = [str(out_bin), str(warmup), str(runs)]
    proc = subprocess.run(
        cmd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    results: list[str] = []
    samples_ms: list[float] = []
    for raw in proc.stdout.splitlines():
        line = raw.strip()
        if line.startswith("RESULT="):
            results.append(line)
        elif line.startswith("STEADY_NS="):
            ns_val = int(line.split("=", 1)[1])
            samples_ms.append(ns_val / 1_000_000.0)
    expected_results = warmup + runs
    if len(results) != expected_results:
        raise RuntimeError(
            f"{cmd} emitted {len(results)} RESULT= lines, expected {expected_results}"
        )
    if len(set(results)) != 1:
        raise RuntimeError(f"{cmd} produced nondeterministic in-process results: {set(results)}")
    if len(samples_ms) != runs:
        raise RuntimeError(
            f"{cmd} emitted {len(samples_ms)} STEADY_NS= lines, expected {runs}"
        )
    return samples_ms, results[0]


def discover_benchmarks(filters: list[str], suite: str = "all") -> list[Path]:
    dirs = sorted(p for p in BENCH_DIR.iterdir() if p.is_dir())
    if suite != "all":
        filtered = []
        for d in dirs:
            prefix = d.name.split("_", 1)[0]
            if not prefix.isdigit():
                continue
            num = int(prefix)
            if suite == "st" and 1 <= num <= 15:
                filtered.append(d)
            elif suite == "mt" and num >= 16:
                filtered.append(d)
        dirs = filtered
    if not filters:
        return dirs
    out = []
    for d in dirs:
        if any(f in d.name for f in filters):
            out.append(d)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Run hbench cross-language benchmark suite.")
    parser.add_argument(
        "--langs",
        default="c,cpp,c3,zig,rs,d,v,go,cs,scala,h,hv,swt,blood,ocaml,rb,php,fire,koru,nim,ts,fs,hs,kt,swift,dart,ex,dew,mach,vx",
        help="Comma-separated languages (c,cpp,c3,zig,rs,d,v,go,cs,scala,h,hv,swt,blood,ocaml,rb,php,fire,koru,nim,ts,fs,hs,kt,swift,dart,ex,dew,mach,vx)",
    )
    parser.add_argument("--cc", default="gcc", help="C compiler binary (default: gcc)")
    parser.add_argument(
        "--suite",
        choices=["all", "st", "mt"],
        default="all",
        help="Benchmark suite to run: all, st (01..15), or mt (16..20)",
    )
    parser.add_argument("--only", action="append", default=[], help="Filter benchmark directory names")
    parser.add_argument("--warmup", type=int, default=1, help="Warmup runs per binary (default: 1)")
    parser.add_argument("--runs", type=int, default=5, help="Timed runs per binary (default: 5)")
    parser.add_argument(
        "--steady",
        action="store_true",
        help="Run steady-state in-process warmup and timed iterations (supported for: c, h, hv)",
    )
    parser.add_argument("--interleave", dest="interleave", action="store_true", default=True, help="Rotate language order between timed rounds (default)")
    parser.add_argument("--grouped", dest="interleave", action="store_false", help="Run all samples of each language consecutively")
    parser.add_argument("--check-only", action="store_true", help="Compile and parity-check only")
    parser.add_argument("--json", dest="json_out", help="Write raw JSON results to file")
    parser.add_argument("--chart", dest="chart_dir", help="Generate SVG charts (and PNG if pycairo is installed) into directory")
    parser.add_argument("--theme", default="dark", help="Chart theme preset or .toml/.json theme file (default: dark)")
    args = parser.parse_args()

    if args.warmup < 0:
        print("error: --warmup must be >= 0", file=sys.stderr)
        return 2
    if args.runs < 1:
        print("error: --runs must be >= 1", file=sys.stderr)
        return 2

    specs = get_lang_specs(args.cc)
    langs = [x.strip().lower() for x in args.langs.split(",") if x.strip()]
    if not langs or len(set(langs)) != len(langs):
        parser.error("--langs must be nonempty and contain no duplicates")
    for lang in langs:
        if lang not in specs:
            print(f"error: unknown language '{lang}'", file=sys.stderr)
            return 2
        if args.steady and lang not in STEADY_LANGS:
            print(
                f"error: --steady is currently supported for: {', '.join(STEADY_LANGS)} (got '{lang}')",
                file=sys.stderr,
            )
            return 2
        if shutil.which(specs[lang]["tool"]) is None:
            print(f"error: compiler '{specs[lang]['tool']}' not found in PATH", file=sys.stderr)
            return 2

    benches = discover_benchmarks(args.only, args.suite)
    if not benches:
        print("error: no benchmarks matched", file=sys.stderr)
        return 2

    try:
        expected = json.loads((BENCH_DIR / "expected.json").read_text())
        if any(not isinstance(expected.get(b.name), str) or not expected[b.name].startswith("RESULT=") for b in benches):
            raise ValueError("missing reference result for a selected benchmark")
        check_parallel_support(langs, benches)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    base_env = os.environ.copy()
    base_env.setdefault("TMPDIR", "/tmp")

    mode_name = "steady" if args.steady else "cold"
    versions = {lang: detect_version(specs[lang]["version_cmd"]) for lang in langs}
    print(f"Platform : {platform.system()} {platform.machine()}")
    print(f"CPU      : {cpu_model()}")
    for lang in langs:
        print(f"Compiler : {specs[lang]['label']} -> {versions[lang]}")
    print(f"Settings : mode={mode_name}, suite={args.suite}, warmup={args.warmup}, runs={args.runs}")
    print("Measure  : in-process iterations" if args.steady else "Measure  : full process lifetime, including startup and JIT compilation")
    print("Order    : grouped in-process sessions" if args.steady else ("Order    : rotating interleaved rounds" if args.interleave else "Order    : grouped"))
    print()

    summary = {
        "platform": f"{platform.system()} {platform.machine()}",
        "cpu": cpu_model(),
        "mode": mode_name,
        "measurement": "in_process" if args.steady else "process_lifetime",
        "order": "grouped_sessions" if args.steady else ("rotating" if args.interleave else "grouped"),
        "interleaved": args.interleave and not args.steady,
        "verification_runs": 0 if args.steady else 1,
        "additional_warmup_runs": args.warmup if args.steady else max(0, args.warmup - 1),
        "reference_checked": True,
        "compilers": versions,
        "suite": args.suite,
        "warmup": args.warmup,
        "runs": args.runs,
        "benchmarks": {},
    }

    failures = 0
    for bdir in benches:
        bname = bdir.name
        print(f"=== {bname} ===", flush=True)
        run_cmds: dict[str, tuple[list[str], dict[str, str]]] = {}
        steady_bins: dict[str, tuple[Path, dict[str, str]]] = {}
        compile_ok = True
        for lang in langs:
            spec = specs[lang]
            src = bdir / f"bench.{spec['ext']}"
            if lang == "koru":
                try:
                    check_koru_source(src)
                except ValueError as exc:
                    print(exc, file=sys.stderr)
                    return 1
            if not src.exists():
                print(f"  [{lang}] MISSING {src.name}", file=sys.stderr)
                compile_ok = False
                failures += 1
                continue
            if args.steady or spec["compile"] is not None:
                print(f"  [{lang}] compiling", flush=True)
            lang_env = base_env.copy()
            lang_env.update(spec.get("env", {}))
            if args.steady:
                out_bin = BUILD_DIR / f"{bname}_{lang}_steady"
                ok, err_msg = compile_steady_lang(lang, args.cc, bname, src, out_bin, lang_env)
                if not ok:
                    print(f"  [{lang}] {err_msg}", file=sys.stderr)
                    compile_ok = False
                    failures += 1
                    continue
                steady_bins[lang] = (out_bin, lang_env)
            else:
                out_bin = benchmark_binary(BUILD_DIR, bname, lang)
                if spec["compile"] is not None:
                    try:
                        cmd = spec["compile"](src, out_bin)
                    except (OSError, RuntimeError) as exc:
                        print(f"  [{lang}] COMPILE SETUP FAILED: {exc}", file=sys.stderr)
                        compile_ok = False
                        failures += 1
                        continue
                    proc = subprocess.run(cmd, env=lang_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    if proc.returncode != 0:
                        print(f"  [{lang}] COMPILE FAILED: {' '.join(cmd)}", file=sys.stderr)
                        if proc.stdout.strip():
                            print(proc.stdout.strip(), file=sys.stderr)
                        if proc.stderr.strip():
                            print(proc.stderr.strip(), file=sys.stderr)
                        compile_ok = False
                        failures += 1
                        continue
                run_cmds[lang] = (spec["run"](src, out_bin), lang_env)

        if not compile_ok:
            continue

        if args.steady:
            eff_warmup = 0 if args.check_only else args.warmup
            eff_runs = 2 if args.check_only else args.runs
            results_seen: dict[str, str] = {}
            samples_by_lang: dict[str, list[float]] = {}
            run_ok = True
            for lang in langs:
                out_bin, lang_env = steady_bins[lang]
                try:
                    samples, res = run_steady_cmd(out_bin, lang_env, eff_warmup, eff_runs)
                    results_seen[lang] = res
                    samples_by_lang[lang] = samples
                except Exception as exc:
                    print(f"  [{lang}] RUN FAILED: {exc}", file=sys.stderr)
                    run_ok = False
                    failures += 1

            if not run_ok:
                continue

            unique = set(results_seen.values())
            if unique != {expected[bname]}:
                print(f"  PARITY MISMATCH in {bname}:", file=sys.stderr)
                print(f"    expected: {expected[bname]}", file=sys.stderr)
                for lang, res in results_seen.items():
                    print(f"    {lang}: {res}", file=sys.stderr)
                failures += 1
                continue

            canonical = next(iter(unique))
            print(f"  parity   : OK ({canonical})", flush=True)
            if args.check_only:
                continue

            b_entry = {"result": canonical, "timings_ms": {}}
            for lang in langs:
                samples = samples_by_lang[lang]
                med = statistics.median(samples)
                mn = min(samples)
                mx = max(samples)
                b_entry["timings_ms"][lang] = {
                    "median": med,
                    "min": mn,
                    "max": mx,
                    "mean": statistics.mean(samples),
                    "stddev": statistics.stdev(samples) if len(samples) > 1 else 0.0,
                    "samples": samples,
                }
                print(f"  {lang:3s}      : median={med:9.2f} ms  min={mn:9.2f} ms  max={mx:9.2f} ms", flush=True)
            summary["benchmarks"][bname] = b_entry
            continue

        # Mandatory parity check before timing (counts as 1st warmup run)
        results_seen: dict[str, str] = {}
        first_timings: dict[str, float] = {}
        parity_ok = True
        for lang in langs:
            try:
                ms, res = run_cmd(*run_cmds[lang])
                results_seen[lang] = res
                first_timings[lang] = ms
            except Exception as exc:
                print(f"  [{lang}] RUN FAILED: {exc}", file=sys.stderr)
                parity_ok = False
                failures += 1

        if not parity_ok:
            continue

        unique = set(results_seen.values())
        if unique != {expected[bname]}:
            print(f"  PARITY MISMATCH in {bname}:", file=sys.stderr)
            print(f"    expected: {expected[bname]}", file=sys.stderr)
            for lang, res in results_seen.items():
                print(f"    {lang}: {res}", file=sys.stderr)
            failures += 1
            continue

        canonical = next(iter(unique))
        print(f"  parity   : OK ({canonical})", flush=True)
        if args.check_only:
            continue

        b_entry = {"result": canonical, "timings_ms": {}}
        samples_by_lang = {lang: [] for lang in langs}
        failed_langs: set[str] = set()
        if args.interleave:
            for w in range(max(0, args.warmup - 1)):
                for lang in sample_order(langs, w):
                    if lang in failed_langs:
                        continue
                    try:
                        _, res = run_cmd(*run_cmds[lang])
                        validate_results({lang: res}, canonical)
                    except Exception as exc:
                        print(f"  [{lang}] WARMUP FAILED: {exc}", file=sys.stderr)
                        failed_langs.add(lang)
                        failures += 1
            orders = [sample_order(langs, r) for r in range(args.runs)]
            b_entry["execution_order"] = orders
            for order in orders:
                for lang in order:
                    if lang in failed_langs:
                        continue
                    try:
                        ms, res = run_cmd(*run_cmds[lang])
                        validate_results({lang: res}, canonical)
                        samples_by_lang[lang].append(ms)
                    except Exception as exc:
                        print(f"  [{lang}] TIMED RUN FAILED: {exc}", file=sys.stderr)
                        failed_langs.add(lang)
                        failures += 1
        else:
            orders = [[lang] for lang in langs for _ in range(args.runs)]
            b_entry["execution_order"] = orders
            for lang in langs:
                for _ in range(max(0, args.warmup - 1)):
                    try:
                        _, res = run_cmd(*run_cmds[lang])
                        validate_results({lang: res}, canonical)
                    except Exception as exc:
                        print(f"  [{lang}] WARMUP FAILED: {exc}", file=sys.stderr)
                        failed_langs.add(lang)
                        failures += 1
                        break
                if lang in failed_langs:
                    continue
                for _ in range(args.runs):
                    try:
                        ms, res = run_cmd(*run_cmds[lang])
                        validate_results({lang: res}, canonical)
                        samples_by_lang[lang].append(ms)
                    except Exception as exc:
                        print(f"  [{lang}] TIMED RUN FAILED: {exc}", file=sys.stderr)
                        failed_langs.add(lang)
                        failures += 1
                        break
        for lang in langs:
            samples = samples_by_lang[lang]
            if lang not in failed_langs and len(samples) == args.runs:
                med, mn, mx = statistics.median(samples), min(samples), max(samples)
                b_entry["timings_ms"][lang] = {
                    "median": med, "min": mn, "max": mx,
                    "mean": statistics.mean(samples),
                    "stddev": statistics.stdev(samples) if len(samples) > 1 else 0.0,
                    "samples": samples,
                }
                print(f"  {lang:3s}      : median={med:9.2f} ms  min={mn:9.2f} ms  max={mx:9.2f} ms", flush=True)
        summary["benchmarks"][bname] = b_entry

    if not args.check_only and summary["benchmarks"]:
        title = "## Summary (Steady-State Median ms)" if args.steady else "## Summary (Median ms)"
        print(f"\n{title}\n")
        header = "| Benchmark | " + " | ".join(specs[l]["label"] for l in langs) + " |"
        sep = "| :--- | " + " | ".join("---:" for _ in langs) + " |"
        print(header)
        print(sep)
        for bname, entry in summary["benchmarks"].items():
            cells = []
            for l in langs:
                t = entry["timings_ms"].get(l)
                cells.append(f"{t['median']:.2f} ms" if t else "ERR")
            print(f"| `{bname}` | " + " | ".join(cells) + " |")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    if args.chart_dir:
        chart_out = Path(args.chart_dir)
        chart_out.mkdir(parents=True, exist_ok=True)
        chart_json = Path(args.json_out) if args.json_out else (chart_out / "hbench_results.json")
        if not args.json_out:
            chart_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import chart as chart_mod  # noqa: PLC0415

        chart_mod.generate_charts(chart_json, chart_out, want_png=True, theme_spec=args.theme)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
