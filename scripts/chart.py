#!/usr/bin/env python3
"""Generate dark-slate SVG (and optional PNG via pycairo) charts from hbench JSON results."""

from __future__ import annotations

import argparse
import html
import json
import math
import statistics
import sys
from pathlib import Path

BG = "#111319"
PANEL = "#1a1d26"
GRID = "#333847"
TEXT = "#edf0f5"
MUTED = "#9ea8bd"

LANG_PRETTY = {
    "c": "C",
    "zig": "Zig",
    "rs": "Rust",
    "d": "D",
    "v": "V",
    "go": "Go",
    "cs": "C#",
    "h": "H",
    "hv": "HV",
    "blood": "Blood",
    "cpp": "C++",
    "scala": "Scala",
    "py": "Python",
    "rb": "Ruby",
    "php": "PHP",
    "aln": "Alien",
    "metl": "Metal",
    "swt": "Sweat",
    "fire": "Fire",
}

LANG_HEX = {
    "H": "#f2404d",
    "HV": "#3d8ff5",
    "Blood": "#a3144d",
    "C++": "#3b82f6",
    "Scala": "#dc322f",
    "Python": "#3776ab",
    "Ruby": "#cc342d",
    "PHP": "#777bb4",
    "C": "#94a3b8",
    "Zig": "#f7a32e",
    "Rust": "#de703d",
    "D": "#b0424f",
    "V": "#59ade0",
    "Go": "#00add8",
    "C#": "#8c5cdb",
    "Alien": "#6bd980",
    "Metal": "#33d19e",
    "Sweat": "#b8cc4a",
    "Fire": "#f97316",
}


def hex_rgb(color: str) -> tuple[float, float, float]:
    c = color.lstrip("#")
    return (int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0)


def color_for(name: str) -> str:
    return LANG_HEX.get(name, "#73b3e6")


def ratio_color(ratio: float) -> str:
    t = min(1.0, max(0.0, math.log(max(ratio, 1.0)) / math.log(4.0)))
    if t < 0.5:
        u = t * 2.0
        r = 0.14 + 0.72 * u
        g = 0.62 - 0.05 * u
        b = 0.36 - 0.22 * u
    else:
        u = (t - 0.5) * 2.0
        r = 0.86 - 0.10 * u
        g = 0.57 - 0.38 * u
        b = 0.14 + 0.08 * u
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def load_hbench_data(json_path: Path):
    data = json.loads(json_path.read_text(encoding="utf-8"))
    raw_b = data.get("benchmarks", {})
    benches: list[str] = []
    lang_map: dict[str, dict[str, float]] = {LANG_PRETTY.get(k, k): {} for k in data.get("compilers", {})}

    if isinstance(raw_b, dict):
        items = list(raw_b.items())
    elif isinstance(raw_b, list):
        items = [(it.get("benchmark") or it.get("name") or "?", it) for it in raw_b]
    else:
        items = []

    for bname, item in items:
        benches.append(bname)
        timings = item.get("timings_ms") or item.get("timings") or {}
        if isinstance(timings, dict):
            for lk, info in timings.items():
                ms = None
                if isinstance(info, dict):
                    ms = info.get("median")
                    if ms is None:
                        ms = info.get("median_ms") or info.get("mean") or info.get("min")
                    if ms is None and isinstance(info.get("samples"), list) and info["samples"]:
                        ms = statistics.median(info["samples"])
                elif isinstance(info, (int, float)):
                    ms = float(info)
                if ms is not None and math.isfinite(float(ms)) and float(ms) > 0.0:
                    label = LANG_PRETTY.get(lk, lk)
                    lang_map.setdefault(label, {})[bname] = float(ms)

    benches = sorted(dict.fromkeys(benches))
    common_benches = [b for b in benches if any(b in lang_map[l] for l in lang_map)]
    fastest_per_b = {
        b: min(lang_map[l][b] for l in lang_map if b in lang_map[l])
        for b in common_benches
    }

    active_langs = [l for l in lang_map if lang_map[l]]
    shared = [b for b in common_benches if active_langs and all(b in lang_map[l] for l in active_langs)]
    geomeans: list[tuple[str, float, str]] = []
    for lang in sorted(lang_map.keys()):
        cov = len(lang_map[lang])
        if cov > 0 and shared:
            ratios = [lang_map[lang][b] / fastest_per_b[b] for b in shared]
            gm = math.exp(sum(math.log(r) for r in ratios) / len(ratios))
            if len(shared) == len(common_benches):
                extra = f"{cov}/{len(common_benches)} workloads"
            else:
                extra = f"{len(shared)} shared; {cov}/{len(common_benches)} workloads"
        elif cov == 0:
            gm = 0.0
            extra = f"N/A — 0/{len(common_benches)} workloads"
        else:
            gm = 0.0
            extra = "N/A — no shared workloads"
        geomeans.append((lang, gm, extra))

    geomeans.sort(key=lambda x: (0, x[1], x[0]) if x[1] > 0.0 else (1, 0.0, x[0]))
    ordered_langs = [l for l, _, _ in geomeans]

    matrix: list[list[float | None]] = []
    for b in common_benches:
        row: list[float | None] = []
        for l in ordered_langs:
            if b in lang_map[l] and b in fastest_per_b:
                row.append(lang_map[l][b] / fastest_per_b[b])
            else:
                row.append(None)
        matrix.append(row)

    meta = {
        "platform": str(data.get("platform") or ""),
        "cpu": str(data.get("cpu") or ""),
        "mode": str(data.get("mode") or "cold"),
        "warmup": data.get("warmup", 1),
        "runs": data.get("runs", 1),
        "shared_workloads": len(shared),
    }
    return geomeans, common_benches, ordered_langs, matrix, meta


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def render_geomean_svg(
    title: str,
    subtitle: str,
    rows: list[tuple[str, float, str]],
    footnote: str,
) -> str:
    w = 1280
    bar_h = 34
    gap = 12
    top = 110
    bottom = 86
    left = 230
    right = 185
    h = top + len(rows) * (bar_h + gap) + bottom
    px, py = 28, top - 16
    pw, ph = w - 56, len(rows) * (bar_h + gap) + 28
    plot_x = left
    plot_w = w - left - right
    max_val = max(1.0, max((v for _, v, _ in rows), default=1.0))
    hi = max_val * 1.12
    step = 10 ** math.floor(math.log10(max(hi / 5.0, 1e-6)))
    for m in (1, 2, 5, 10):
        if hi / (step * m) <= 7:
            step *= m
            break
    ticks = [i * step for i in range(0, int(hi / step) + 2) if i * step <= hi]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">',
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<text x="40" y="48" fill="{TEXT}" font-family="system-ui,sans-serif" font-size="26" font-weight="700">{esc(title)}</text>',
        f'<text x="40" y="74" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="14">{esc(subtitle)}</text>',
        f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="12" fill="{PANEL}"/>',
    ]

    for tv in ticks:
        tx = plot_x + (tv / hi) * plot_w
        lines.append(f'<line x1="{tx:.1f}" y1="{py + 8}" x2="{tx:.1f}" y2="{py + ph - 8}" stroke="{GRID}" stroke-width="1"/>')
        lines.append(f'<text x="{tx:.1f}" y="{py + ph + 18}" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="11" text-anchor="middle">{tv:g}</text>')

    rank = 0
    for i, (label, val, extra) in enumerate(rows):
        y = top + i * (bar_h + gap)
        if val > 0.0:
            rank += 1
            bw = max(6.0, (val / hi) * plot_w)
            lines.append(f'<text x="44" y="{y + bar_h * 0.66:.1f}" fill="{TEXT}" font-family="system-ui,sans-serif" font-size="14" font-weight="400">{rank:>2}. {esc(label)}</text>')
            lines.append(f'<rect x="{plot_x}" y="{y + 3}" width="{bw:.1f}" height="{bar_h - 6}" rx="5" fill="{color_for(label)}"/>')
            vtxt = f"{val:.3f}x  ({extra})" if extra else f"{val:.3f}x"
            lines.append(f'<text x="{plot_x + bw + 10:.1f}" y="{y + bar_h * 0.66:.1f}" fill="{TEXT}" font-family="system-ui,sans-serif" font-size="13">{esc(vtxt)}</text>')
        else:
            lines.append(f'<text x="44" y="{y + bar_h * 0.66:.1f}" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="14" font-weight="400"> —  {esc(label)}</text>')
            vtxt = extra if extra else "N/A — no shared workloads"
            lines.append(f'<text x="{plot_x + 4:.1f}" y="{y + bar_h * 0.66:.1f}" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="13">{esc(vtxt)}</text>')

    if footnote:
        lines.append(f'<text x="40" y="{h - 18}" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="11.5">{esc(footnote)}</text>')
    lines.append("</svg>\n")
    return "\n".join(lines)


def render_heatmap_svg(
    title: str,
    subtitle: str,
    langs: list[str],
    benches: list[str],
    matrix: list[list[float | None]],
    footnote: str,
) -> str:
    cw = 92
    ch = 28
    left = 190
    top = 115
    right = 40
    bottom = 64
    w = left + len(langs) * cw + right
    h = top + len(benches) * ch + bottom

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">',
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<text x="36" y="46" fill="{TEXT}" font-family="system-ui,sans-serif" font-size="24" font-weight="700">{esc(title)}</text>',
        f'<text x="36" y="70" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="13">{esc(subtitle)}</text>',
    ]

    for j, lg in enumerate(langs):
        cx = left + j * cw + cw / 2
        lines.append(f'<text x="{cx:.1f}" y="{top - 12}" fill="{TEXT}" font-family="system-ui,sans-serif" font-size="12" font-weight="700" text-anchor="middle">{esc(lg)}</text>')

    for i, bn in enumerate(benches):
        ry = top + i * ch
        lines.append(f'<text x="36" y="{ry + ch * 0.68:.1f}" fill="{TEXT}" font-family="system-ui,sans-serif" font-size="12">{esc(bn)}</text>')
        for j in range(len(langs)):
            rx = left + j * cw
            ratio = matrix[i][j]
            if ratio is None:
                lines.append(f'<rect x="{rx + 2}" y="{ry + 2}" width="{cw - 4}" height="{ch - 4}" rx="4" fill="#24262e"/>')
                lines.append(f'<text x="{rx + cw / 2:.1f}" y="{ry + ch * 0.68:.1f}" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="11.5" text-anchor="middle">—</text>')
                continue
            fw = "700" if ratio <= 1.01 else "400"
            lines.append(f'<rect x="{rx + 2}" y="{ry + 2}" width="{cw - 4}" height="{ch - 4}" rx="4" fill="{ratio_color(ratio)}"/>')
            lines.append(f'<text x="{rx + cw / 2:.1f}" y="{ry + ch * 0.68:.1f}" fill="#0f1217" font-family="system-ui,sans-serif" font-size="11.5" font-weight="{fw}" text-anchor="middle">{ratio:.2f}x</text>')

    if footnote:
        lines.append(f'<text x="36" y="{h - 18}" fill="{MUTED}" font-family="system-ui,sans-serif" font-size="11.5">{esc(footnote)}</text>')
    lines.append("</svg>\n")
    return "\n".join(lines)


def write_cairo_pngs(
    out_dir: Path,
    title_gm: str,
    sub_gm: str,
    geomeans: list[tuple[str, float, str]],
    title_hm: str,
    sub_hm: str,
    langs: list[str],
    benches: list[str],
    matrix: list[list[float | None]],
    footnote: str,
) -> bool:
    try:
        import cairo  # type: ignore
    except ImportError:
        return False

    def rr(ctx, x, y, w, h, r):
        r = min(r, w / 2.0, h / 2.0)
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        ctx.close_path()

    # Geomean PNG
    w, bar_h, gap, top, bottom, left, right = 1280, 34, 12, 110, 86, 230, 185
    h = top + len(geomeans) * (bar_h + gap) + bottom
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(*hex_rgb(BG))
    ctx.paint()
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(26)
    ctx.set_source_rgb(*hex_rgb(TEXT))
    ctx.move_to(40, 48)
    ctx.show_text(title_gm)
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(14)
    ctx.set_source_rgb(*hex_rgb(MUTED))
    ctx.move_to(40, 74)
    ctx.show_text(sub_gm)
    px, py, pw, ph = 28, top - 16, w - 56, len(geomeans) * (bar_h + gap) + 28
    rr(ctx, px, py, pw, ph, 12)
    ctx.set_source_rgb(*hex_rgb(PANEL))
    ctx.fill()
    hi = max(1.0, max((v for _, v, _ in geomeans), default=1.0)) * 1.12
    plot_w = w - left - right
    step = 10 ** math.floor(math.log10(max(hi / 5.0, 1e-6)))
    for m in (1, 2, 5, 10):
        if hi / (step * m) <= 7:
            step *= m
            break
    ctx.set_line_width(1.0)
    ctx.set_font_size(11)
    for i in range(0, int(hi / step) + 2):
        tv = i * step
        if tv > hi:
            break
        tx = left + (tv / hi) * plot_w
        ctx.set_source_rgb(*hex_rgb(GRID))
        ctx.move_to(tx, py + 8)
        ctx.line_to(tx, py + ph - 8)
        ctx.stroke()
        lbl = f"{tv:g}"
        ext = ctx.text_extents(lbl)
        ctx.set_source_rgb(*hex_rgb(MUTED))
        ctx.move_to(tx - ext.width / 2, py + ph + 18)
        ctx.show_text(lbl)
    rank = 0
    for i, (label, val, extra) in enumerate(geomeans):
        y = top + i * (bar_h + gap)
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        if val > 0.0:
            rank += 1
            ctx.set_font_size(14)
            ctx.set_source_rgb(*hex_rgb(TEXT))
            ctx.move_to(44, y + bar_h * 0.66)
            ctx.show_text(f"{rank:>2}. {label}")
            bw = max(6.0, (val / hi) * plot_w)
            rr(ctx, left, y + 3, bw, bar_h - 6, 5)
            ctx.set_source_rgb(*hex_rgb(color_for(label)))
            ctx.fill()
            ctx.set_font_size(13)
            ctx.set_source_rgb(*hex_rgb(TEXT))
            ctx.move_to(left + bw + 10, y + bar_h * 0.66)
            ctx.show_text(f"{val:.3f}x  ({extra})")
        else:
            ctx.set_font_size(14)
            ctx.set_source_rgb(*hex_rgb(MUTED))
            ctx.move_to(44, y + bar_h * 0.66)
            ctx.show_text(f" —  {label}")
            ctx.set_font_size(13)
            ctx.move_to(left + 4, y + bar_h * 0.66)
            ctx.show_text(extra if extra else "N/A — no shared workloads")
    if footnote:
        ctx.set_font_size(11.5)
        ctx.set_source_rgb(*hex_rgb(MUTED))
        ctx.move_to(40, h - 18)
        ctx.show_text(footnote)
    surf.write_to_png(str(out_dir / "hbench_geomean.png"))
    surf.finish()

    # Heatmap PNG
    cw, ch, left, top, right, bottom = 92, 28, 190, 115, 40, 64
    hw = left + len(langs) * cw + right
    hh = top + len(benches) * ch + bottom
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, hw, hh)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(*hex_rgb(BG))
    ctx.paint()
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(24)
    ctx.set_source_rgb(*hex_rgb(TEXT))
    ctx.move_to(36, 46)
    ctx.show_text(title_hm)
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(13)
    ctx.set_source_rgb(*hex_rgb(MUTED))
    ctx.move_to(36, 70)
    ctx.show_text(sub_hm)
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(12)
    for j, lg in enumerate(langs):
        cx = left + j * cw + cw / 2
        ext = ctx.text_extents(lg)
        ctx.set_source_rgb(*hex_rgb(TEXT))
        ctx.move_to(cx - ext.width / 2, top - 12)
        ctx.show_text(lg)
    for i, bn in enumerate(benches):
        ry = top + i * ch
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(12)
        ctx.set_source_rgb(*hex_rgb(TEXT))
        ctx.move_to(36, ry + ch * 0.68)
        ctx.show_text(bn)
        for j in range(len(langs)):
            rx = left + j * cw
            ratio = matrix[i][j]
            if ratio is None:
                rr(ctx, rx + 2, ry + 2, cw - 4, ch - 4, 4)
                ctx.set_source_rgb(*hex_rgb("#24262e"))
                ctx.fill()
                ext = ctx.text_extents("—")
                ctx.set_source_rgb(*hex_rgb(MUTED))
                ctx.move_to(rx + cw / 2 - ext.width / 2, ry + ch * 0.68)
                ctx.show_text("—")
                continue
            rr(ctx, rx + 2, ry + 2, cw - 4, ch - 4, 4)
            ctx.set_source_rgb(*hex_rgb(ratio_color(ratio)))
            ctx.fill()
            txt = f"{ratio:.2f}x"
            ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if ratio <= 1.01 else cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(11.5)
            ctx.set_source_rgb(*hex_rgb("#0f1217"))
            ext = ctx.text_extents(txt)
            ctx.move_to(rx + cw / 2 - ext.width / 2, ry + ch * 0.68)
            ctx.show_text(txt)
    if footnote:
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(11.5)
        ctx.set_source_rgb(*hex_rgb(MUTED))
        ctx.move_to(36, hh - 18)
        ctx.show_text(footnote)
    surf.write_to_png(str(out_dir / "hbench_heatmap.png"))
    surf.finish()
    return True


def generate_charts(json_path: Path, out_dir: Path, title_prefix: str = "hbench", want_png: bool = False) -> list[Path]:
    geomeans, benches, langs, matrix, meta = load_hbench_data(json_path)
    if not geomeans or not benches:
        raise ValueError(f"no benchmark timings found in {json_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    runs_lbl = f"{meta['runs']} timed run" if meta["runs"] == 1 else f"{meta['runs']} timed runs"
    sub_gm = f"Lower is better (1.00x = fastest on every workload)  •  {meta['warmup']} warmup, {runs_lbl}  •  {meta['shared_workloads']} shared / {len(benches)} total workloads"
    sub_hm = f"Green = fastest  •  Amber ~ 1.8x  •  Red >= 3.5x  •  {meta['warmup']} warmup, {runs_lbl}"
    foot_parts = [p for p in (meta["platform"], meta["cpu"], f"mode={meta['mode']}") if p]
    footnote = "  •  ".join(foot_parts)

    gm_svg = render_geomean_svg(f"{title_prefix} — Geometric Mean on Shared Workloads", sub_gm, geomeans, footnote)
    hm_svg = render_heatmap_svg(f"{title_prefix} — Per-Workload Slowdown vs Fastest (1.00x)", sub_hm, langs, benches, matrix, footnote)

    gm_path = out_dir / "hbench_geomean.svg"
    hm_path = out_dir / "hbench_heatmap.svg"
    idx_path = out_dir / "index.html"
    gm_path.write_text(gm_svg, encoding="utf-8")
    hm_path.write_text(hm_svg, encoding="utf-8")
    idx_path.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{esc(title_prefix)} Charts</title>"
        "<style>body{background:#111319;color:#edf0f5;font-family:system-ui,sans-serif;max-width:1320px;margin:2rem auto;padding:0 1.5rem}"
        "img{max-width:100%;height:auto;border-radius:10px;margin:1rem 0;border:1px solid #2a2f3d}</style></head><body>"
        f"<h1>{esc(title_prefix)} Charts</h1>"
        f"<p>{esc(footnote)}</p>"
        "<img src='hbench_geomean.svg' alt='Geometric mean chart'>"
        "<img src='hbench_heatmap.svg' alt='Per-workload heatmap'>"
        "</body></html>\n",
        encoding="utf-8",
    )
    written = [gm_path, hm_path, idx_path]

    if want_png:
        ok = write_cairo_pngs(
            out_dir,
            f"{title_prefix} — Geometric Mean on Shared Workloads",
            sub_gm,
            geomeans,
            f"{title_prefix} — Per-Workload Slowdown vs Fastest (1.00x)",
            sub_hm,
            langs,
            benches,
            matrix,
            footnote,
        )
        if not ok:
            print("warning: pycairo not installed; wrote SVG charts only", file=sys.stderr)
        else:
            written.extend([out_dir / "hbench_geomean.png", out_dir / "hbench_heatmap.png"])
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SVG (and optional PNG) charts from hbench JSON results.")
    parser.add_argument("json_path", type=Path, help="Path to hbench JSON output (from scripts/run.py or hlbench --json)")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (default: same directory as json_path)")
    parser.add_argument("--title", default="hbench", help="Chart title prefix (default: hbench)")
    parser.add_argument("--png", action="store_true", help="Also emit PNG files when pycairo is installed")
    args = parser.parse_args()

    out_dir = args.out_dir if args.out_dir is not None else args.json_path.resolve().parent
    written = generate_charts(args.json_path, out_dir, args.title, args.png)
    for p in written:
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
