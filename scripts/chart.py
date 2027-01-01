#!/usr/bin/env python3
"""Generate themed SVG (and optional PNG via pycairo) charts from hbench JSON results.

Supports all 11 built-in hlgui ThemePack presets as well as custom TOML/JSON theme files.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import statistics
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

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
    "c3": "C3",
    "scala": "Scala",
    "ocaml": "OCaml",
    "rb": "Ruby",
    "php": "PHP",
    "aln": "Alien",
    "metl": "Metal",
    "swt": "Sweat",
    "fire": "Fire",
    "koru": "Koru",
    "nim": "Nim",
    "lua": "Lua",
    "ts": "TypeScript",
    "fs": "F#",
    "hs": "Haskell",
    "kt": "Kotlin",
    "swift": "Swift",
    "dart": "Dart",
    "cr": "Crystal",
    "ex": "Elixir",
    "dew": "Dewdrop",
    "mach": "Mach",
    "vx": "Vx",
}

LANG_HEX = {
    "H": "#e62429",
    "HV": "#00d4a1",
    "Blood": "#a3144d",
    "C++": "#3b82f6",
    "C3": "#6366f1",
    "Scala": "#dc322f",
    "OCaml": "#ec6813",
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
    "Koru": "#14b8a6",
    "Nim": "#eab308",
    "Lua": "#2c5aa0",
    "TypeScript": "#3178c6",
    "F#": "#30b9db",
    "Haskell": "#8f6ac8",
    "Kotlin": "#7f52ff",
    "Swift": "#f05138",
    "Dart": "#00b4ab",
    "Crystal": "#776791",
    "Elixir": "#8847b9",
    "Dewdrop": "#1b8a4b",
    "Mach": "#e11d90",
    "Vx": "#7dd3fc",
}


@dataclass(frozen=True)
class ThemePack:
    name: str
    slug: str
    bg: str
    bg_bottom: str
    panel_bg: str
    panel_header_bg: str
    panel_border: str
    panel_highlight: str
    panel_highlight_alpha: float
    text: str
    text_muted: str
    accent: str
    accent_end: str
    surface: str
    success: str
    warning: str
    danger: str
    shadow: str
    shadow_alpha: float
    corner_radius: int
    border_width: int
    panel_padding: int
    item_gap: int
    shadow_blur: int
    heading_font: str  # "sans" | "serif" | "mono"
    body_font: str     # "sans" | "serif" | "mono"
    show_accent_bar: bool
    is_dark: bool


THEME_PRESETS: dict[str, ThemePack] = {
    "dark": ThemePack(
        name="Dark", slug="dark",
        bg="#0a0a0c", bg_bottom="#0a0a0c", panel_bg="#101116", panel_header_bg="#161820",
        panel_border="#252832", panel_highlight="#ffffff", panel_highlight_alpha=26 / 255,
        text="#f4f4f6", text_muted="#a3abb9", accent="#e62429", accent_end="#ff4d52",
        surface="#161820", success="#00c495", warning="#c99638", danger="#cf3238",
        shadow="#000000", shadow_alpha=140 / 255, corner_radius=12, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=0, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "light": ThemePack(
        name="Light", slug="light",
        bg="#eef2f7", bg_bottom="#e2e8f0", panel_bg="#ffffff", panel_header_bg="#f8fafc",
        panel_border="#cbd5e1", panel_highlight="#ffffff", panel_highlight_alpha=210 / 255,
        text="#0f172a", text_muted="#475569", accent="#0284c7", accent_end="#6366f1",
        surface="#f1f5f9", success="#059669", warning="#d97706", danger="#dc2626",
        shadow="#0f172a", shadow_alpha=34 / 255, corner_radius=10, border_width=1,
        panel_padding=16, item_gap=8, shadow_blur=10, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=False,
    ),
    "midnight": ThemePack(
        name="Midnight", slug="midnight",
        bg="#0b0f19", bg_bottom="#0f172a", panel_bg="#151d2f", panel_header_bg="#1a243a",
        panel_border="#26334d", panel_highlight="#ffffff", panel_highlight_alpha=20 / 255,
        text="#f8fafc", text_muted="#94a3b8", accent="#38bdf8", accent_end="#818cf8",
        surface="#1b263b", success="#34d399", warning="#fbbf24", danger="#fb7185",
        shadow="#020617", shadow_alpha=135 / 255, corner_radius=10, border_width=1,
        panel_padding=16, item_gap=8, shadow_blur=10, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "warm-paper": ThemePack(
        name="Warm Paper", slug="warm-paper",
        bg="#faf7f2", bg_bottom="#f2ece2", panel_bg="#ffffff", panel_header_bg="#fdfbf7",
        panel_border="#e2d9cc", panel_highlight="#ffffff", panel_highlight_alpha=230 / 255,
        text="#1f1915", text_muted="#6b6056", accent="#2e6f40", accent_end="#3d8b55",
        surface="#f4efe6", success="#2e6f40", warning="#c87a28", danger="#c24b36",
        shadow="#1f1915", shadow_alpha=26 / 255, corner_radius=10, border_width=1,
        panel_padding=16, item_gap=8, shadow_blur=10, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=False,
    ),
    "high-contrast": ThemePack(
        name="High Contrast", slug="high-contrast",
        bg="#000000", bg_bottom="#05070b", panel_bg="#0a0d14", panel_header_bg="#111827",
        panel_border="#f8fafc", panel_highlight="#ffffff", panel_highlight_alpha=70 / 255,
        text="#ffffff", text_muted="#e2e8f0", accent="#00e5ff", accent_end="#38f8ff",
        surface="#141a26", success="#00e676", warning="#ffea00", danger="#ff5252",
        shadow="#000000", shadow_alpha=210 / 255, corner_radius=6, border_width=2,
        panel_padding=16, item_gap=8, shadow_blur=0, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "cinema": ThemePack(
        name="Cinema", slug="cinema",
        bg="#0a0a0c", bg_bottom="#0a0a0c", panel_bg="#101116", panel_header_bg="#161820",
        panel_border="#252832", panel_highlight="#ffffff", panel_highlight_alpha=26 / 255,
        text="#f4f4f6", text_muted="#a3abb9", accent="#e62429", accent_end="#00d4a1",
        surface="#161820", success="#00c495", warning="#c99638", danger="#cf3238",
        shadow="#000000", shadow_alpha=140 / 255, corner_radius=12, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=6, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "bauhaus": ThemePack(
        name="Bauhaus", slug="bauhaus",
        bg="#faf9f4", bg_bottom="#f2f1ec", panel_bg="#ffffff", panel_header_bg="#f5f4ef",
        panel_border="#1b1c19", panel_highlight="#ffffff", panel_highlight_alpha=0.0,
        text="#1b1c19", text_muted="#5b5b5b", accent="#e11d48", accent_end="#be0037",
        surface="#efeee9", success="#15803d", warning="#b45309", danger="#ba1a1a",
        shadow="#1b1c19", shadow_alpha=18 / 255, corner_radius=0, border_width=2,
        panel_padding=16, item_gap=8, shadow_blur=0, heading_font="mono", body_font="sans",
        show_accent_bar=False, is_dark=False,
    ),
    "linen": ThemePack(
        name="Linen", slug="linen",
        bg="#faf2ed", bg_bottom="#f4ece7", panel_bg="#fffbf8", panel_header_bg="#f7efea",
        panel_border="#ddd2c9", panel_highlight="#ffffff", panel_highlight_alpha=210 / 255,
        text="#1e1b18", text_muted="#6e5d55", accent="#dc2626", accent_end="#b70011",
        surface="#efe7e1", success="#00714e", warning="#d97706", danger="#ba1a1a",
        shadow="#1e1b18", shadow_alpha=28 / 255, corner_radius=10, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=8, heading_font="serif", body_font="sans",
        show_accent_bar=True, is_dark=False,
    ),
    "telemetry": ThemePack(
        name="Telemetry", slug="telemetry",
        bg="#07080a", bg_bottom="#0d0e11", panel_bg="#121316", panel_header_bg="#1a1c1f",
        panel_border="#2a353a", panel_highlight="#00e5ff", panel_highlight_alpha=22 / 255,
        text="#e3e2e6", text_muted="#849396", accent="#00e5ff", accent_end="#00b8d4",
        surface="#1a1c1f", success="#34d399", warning="#fec931", danger="#ff5165",
        shadow="#000000", shadow_alpha=180 / 255, corner_radius=4, border_width=1,
        panel_padding=12, item_gap=6, shadow_blur=4, heading_font="mono", body_font="mono",
        show_accent_bar=True, is_dark=True,
    ),
    "bento": ThemePack(
        name="Bento", slug="bento",
        bg="#0d0e13", bg_bottom="#121318", panel_bg="#181920", panel_header_bg="#1f2028",
        panel_border="#2e303a", panel_highlight="#ffffff", panel_highlight_alpha=26 / 255,
        text="#f3f2f8", text_muted="#94a1a8", accent="#e11d74", accent_end="#06b6d4",
        surface="#23252f", success="#14b8a6", warning="#fbbf24", danger="#f43f5e",
        shadow="#04060c", shadow_alpha=150 / 255, corner_radius=14, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=14, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "monochrome": ThemePack(
        name="Monochrome", slug="monochrome",
        bg="#0e0e0f", bg_bottom="#131314", panel_bg="#171718", panel_header_bg="#1e1e20",
        panel_border="#2c2c2e", panel_highlight="#ffffff", panel_highlight_alpha=14 / 255,
        text="#e8e6e7", text_muted="#8e8e94", accent="#e11d48", accent_end="#be0037",
        surface="#1f1f21", success="#74d8bd", warning="#d4a359", danger="#e11d48",
        shadow="#000000", shadow_alpha=170 / 255, corner_radius=4, border_width=1,
        panel_padding=16, item_gap=8, shadow_blur=4, heading_font="mono", body_font="sans",
        show_accent_bar=False, is_dark=True,
    ),
    "h-daylight": ThemePack(
        name="H Daylight", slug="h-daylight",
        bg="#f8f8fa", bg_bottom="#f1f2f5", panel_bg="#ffffff", panel_header_bg="#f4f5f8",
        panel_border="#e2e5ec", panel_highlight="#ffffff", panel_highlight_alpha=235 / 255,
        text="#0f1116", text_muted="#5a6270", accent="#e62429", accent_end="#ff4d52",
        surface="#f1f2f6", success="#008b69", warning="#b45309", danger="#e62429",
        shadow="#0a0a0c", shadow_alpha=22 / 255, corner_radius=18, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=6, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=False,
    ),
    "h-obsidian": ThemePack(
        name="H Obsidian", slug="h-obsidian",
        bg="#0a0a0c", bg_bottom="#0a0a0c", panel_bg="#101116", panel_header_bg="#161820",
        panel_border="#252832", panel_highlight="#ffffff", panel_highlight_alpha=26 / 255,
        text="#f4f4f6", text_muted="#a3abb9", accent="#e62429", accent_end="#ff4d52",
        surface="#161820", success="#00c495", warning="#c99638", danger="#cf3238",
        shadow="#000000", shadow_alpha=140 / 255, corner_radius=16, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=6, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "hv-daylight": ThemePack(
        name="HV Daylight", slug="hv-daylight",
        bg="#f7f9f9", bg_bottom="#eef2f1", panel_bg="#ffffff", panel_header_bg="#f2f5f4",
        panel_border="#dce3e1", panel_highlight="#ffffff", panel_highlight_alpha=235 / 255,
        text="#0f1413", text_muted="#4e5d5a", accent="#008b69", accent_end="#00d4a1",
        surface="#edf3f1", success="#008b69", warning="#b45309", danger="#e62429",
        shadow="#0a0e0d", shadow_alpha=22 / 255, corner_radius=18, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=6, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=False,
    ),
    "hv-midnight": ThemePack(
        name="HV Midnight", slug="hv-midnight",
        bg="#0a0a0c", bg_bottom="#0a0a0c", panel_bg="#101116", panel_header_bg="#161820",
        panel_border="#252832", panel_highlight="#00d4a1", panel_highlight_alpha=36 / 255,
        text="#f4f4f6", text_muted="#a3abb9", accent="#00d4a1", accent_end="#2ae8ba",
        surface="#161820", success="#00c495", warning="#c99638", danger="#cf3238",
        shadow="#000000", shadow_alpha=140 / 255, corner_radius=16, border_width=1,
        panel_padding=18, item_gap=10, shadow_blur=6, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "h-wave": ThemePack(
        name="H Wave", slug="h-wave",
        bg="#0d0e13", bg_bottom="#0b0c10", panel_bg="#14161e", panel_header_bg="#1b1e28",
        panel_border="#282c38", panel_highlight="#e62429", panel_highlight_alpha=36 / 255,
        text="#f4f4f6", text_muted="#a3abb9", accent="#e62429", accent_end="#ff4d52",
        surface="#1b1e28", success="#00c495", warning="#c99638", danger="#cf3238",
        shadow="#000000", shadow_alpha=145 / 255, corner_radius=16, border_width=1,
        panel_padding=14, item_gap=8, shadow_blur=6, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=True,
    ),
    "h-workbench": ThemePack(
        name="H Workbench", slug="h-workbench",
        bg="#f8f8fa", bg_bottom="#f1f2f5", panel_bg="#ffffff", panel_header_bg="#f4f5f8",
        panel_border="#e2e5ec", panel_highlight="#ffffff", panel_highlight_alpha=240 / 255,
        text="#0f1116", text_muted="#5a6270", accent="#e62429", accent_end="#ff4d52",
        surface="#f1f2f6", success="#008b69", warning="#b45309", danger="#e62429",
        shadow="#0a0a0c", shadow_alpha=22 / 255, corner_radius=20, border_width=1,
        panel_padding=20, item_gap=10, shadow_blur=6, heading_font="sans", body_font="sans",
        show_accent_bar=True, is_dark=False,
    ),
}

THEME_ALIASES = {
    "slate": "dark",
    "warm_paper": "warm-paper",
    "paper": "warm-paper",
    "warm": "warm-paper",
    "high_contrast": "high-contrast",
    "hc": "high-contrast",
    "contrast": "high-contrast",
    "grading": "cinema",
    "cinema-grading": "cinema",
    "swiss": "bauhaus",
    "neo-swiss": "bauhaus",
    "neo_swiss": "bauhaus",
    "espresso": "linen",
    "warm-linen": "linen",
    "warm_linen": "linen",
    "aerospace": "telemetry",
    "f1": "telemetry",
    "jewel": "bento",
    "bento-jewel": "bento",
    "mono": "monochrome",
    "leica": "monochrome",
    "h_daylight": "h-daylight",
    "h-light": "h-daylight",
    "h-expressive-light": "h-daylight",
    "osmium-light": "h-daylight",
    "h_obsidian": "h-obsidian",
    "h-dark": "h-obsidian",
    "h-expressive-dark": "h-obsidian",
    "h-constellation": "h-obsidian",
    "h-studio-hub": "h-obsidian",
    "hv_daylight": "hv-daylight",
    "hv-light": "hv-daylight",
    "vigil-daylight": "hv-daylight",
    "hv-policy": "hv-daylight",
    "hv_midnight": "hv-midnight",
    "hv-dark": "hv-midnight",
    "vigil-midnight": "hv-midnight",
    "hv-sandbox": "hv-midnight",
    "h_wave": "h-wave",
    "wave": "h-wave",
    "audio-studio": "h-wave",
    "daw": "h-wave",
    "h_workbench": "h-workbench",
    "workbench": "h-workbench",
    "h-bento": "h-workbench",
}


def parse_hex_rgba(raw: str) -> tuple[str, float] | None:
    s = raw.strip().lstrip("#")
    if len(s) == 6:
        try:
            int(s, 16)
            return f"#{s.lower()}", 1.0
        except ValueError:
            return None
    if len(s) == 8:
        try:
            int(s, 16)
            return f"#{s[:6].lower()}", int(s[6:8], 16) / 255.0
        except ValueError:
            return None
    return None


def resolve_theme(spec: str | None) -> ThemePack:
    if not spec or not spec.strip():
        return THEME_PRESETS["dark"]
    key = spec.strip().lower()
    key = THEME_ALIASES.get(key, key)
    if key in THEME_PRESETS:
        return THEME_PRESETS[key]
    fpath = Path(spec)
    if fpath.is_file():
        raw_txt = fpath.read_text(encoding="utf-8")
        if fpath.suffix.lower() == ".json" or raw_txt.lstrip().startswith("{"):
            doc = json.loads(raw_txt)
        else:
            doc = tomllib.loads(raw_txt)
        base_name = str(doc.get("base", "dark")).strip().lower()
        base = THEME_PRESETS.get(THEME_ALIASES.get(base_name, base_name), THEME_PRESETS["dark"])
        vals = dict(base.__dict__)
        if doc.get("name"):
            vals["name"] = str(doc["name"]).strip()
            vals["slug"] = str(doc.get("slug") or vals["name"].lower().replace(" ", "-"))
        colors_src = {k: v for k, v in doc.items() if isinstance(v, str)}
        if isinstance(doc.get("colors"), dict):
            colors_src.update(doc["colors"])
        for ck in (
            "bg", "bg_bottom", "panel_bg", "panel_header_bg", "panel_border",
            "text", "text_muted", "accent", "accent_end", "surface",
            "success", "warning", "danger",
        ):
            if ck in colors_src:
                parsed = parse_hex_rgba(str(colors_src[ck]))
                if parsed:
                    vals[ck] = parsed[0]
        for ak, a_field in (("panel_highlight", "panel_highlight_alpha"), ("shadow", "shadow_alpha")):
            if ak in colors_src:
                parsed = parse_hex_rgba(str(colors_src[ak]))
                if parsed:
                    vals[ak] = parsed[0]
                    vals[a_field] = parsed[1]
        style_src = dict(doc)
        if isinstance(doc.get("style"), dict):
            style_src.update(doc["style"])
        for ik in ("corner_radius", "border_width", "panel_padding", "item_gap", "shadow_blur"):
            if isinstance(style_src.get(ik), int):
                vals[ik] = int(style_src[ik])
        for bk in ("show_accent_bar", "is_dark"):
            if isinstance(style_src.get(bk), bool):
                vals[bk] = bool(style_src[bk])
        if isinstance(style_src.get("font"), str) and style_src["font"].lower() in ("sans", "serif", "mono"):
            vals["heading_font"] = style_src["font"].lower()
            vals["body_font"] = style_src["font"].lower()
        for fk in ("heading_font", "body_font"):
            if isinstance(style_src.get(fk), str) and style_src[fk].lower() in ("sans", "serif", "mono"):
                vals[fk] = style_src[fk].lower()
        return ThemePack(**vals)
    valid = "|".join(THEME_PRESETS.keys())
    raise ValueError(f"unknown theme '{spec}' (expected {valid} or a .toml/.json theme file)")


def hex_rgb(color: str) -> tuple[float, float, float]:
    c = color.lstrip("#")
    return (int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0)


def lerp_hex(a: str, b: str, t: float) -> str:
    t = min(1.0, max(0.0, t))
    ra, ga, ba = hex_rgb(a)
    rb, gb, bb = hex_rgb(b)
    r = int(round((ra + (rb - ra) * t) * 255.0))
    g = int(round((ga + (gb - ga) * t) * 255.0))
    bl = int(round((ba + (bb - ba) * t) * 255.0))
    return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, bl)):02x}"


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def contrast_ink(color: str) -> str:
    r, g, b = hex_rgb(color)
    lum = 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)
    return "#f4f4f6" if lum < 0.179 else "#0a0a0c"


def muted_ink_for(theme: ThemePack) -> str:
    if theme.is_dark and theme.slug in ("dark", "cinema", "h-obsidian", "hv-midnight", "h-wave"):
        return "#7a8290"
    return theme.text_muted


def svg_font_stack(kind: str, heading: bool = False) -> str:
    if kind == "serif":
        return "Georgia,'Times New Roman',serif"
    if kind == "mono":
        return "'JetBrains Mono','Fira Code',ui-monospace,SFMono-Regular,Menlo,monospace"
    if heading:
        return "'Inter Display','Inter',system-ui,-apple-system,'Segoe UI',sans-serif"
    return "'Inter',system-ui,-apple-system,'Segoe UI',sans-serif"


def cairo_font_family(kind: str, heading: bool = False) -> str:
    if kind == "serif":
        return "Serif"
    if kind == "mono":
        return "JetBrains Mono"
    return "Inter Display" if heading else "Inter"


def color_for(name: str) -> str:
    return LANG_HEX.get(name, "#73b3e6")


def ratio_color(ratio: float, theme: ThemePack) -> str:
    t = min(1.0, max(0.0, math.log(max(ratio, 1.0)) / math.log(4.0)))
    if t < 0.5:
        return lerp_hex(theme.success, theme.warning, t * 2.0)
    return lerp_hex(theme.warning, theme.danger, (t - 0.5) * 2.0)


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


def svg_defs(theme: ThemePack, card_x: int = 24, card_y: int = 20, card_w: int = 1272, card_h: int = 600) -> list[str]:
    cr = theme.corner_radius
    out = [
        "<defs>",
        f'  <linearGradient id="bgGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{theme.bg}"/><stop offset="100%" stop-color="{theme.bg_bottom}"/></linearGradient>',
        f'  <linearGradient id="accentGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{theme.accent}"/><stop offset="100%" stop-color="{theme.accent_end}"/></linearGradient>',
        f'  <clipPath id="cardClip"><rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="{cr}"/></clipPath>',
    ]
    if theme.shadow_blur > 0:
        out.append(
            f'  <filter id="cardShadow" x="-8%" y="-8%" width="116%" height="120%">'
            f'<feDropShadow dx="0" dy="4" stdDeviation="{theme.shadow_blur * 0.55:.1f}" '
            f'flood-color="{theme.shadow}" flood-opacity="{theme.shadow_alpha:.2f}"/></filter>'
        )
    out.append("</defs>")
    return out


def render_geomean_svg(
    title: str,
    subtitle: str,
    rows: list[tuple[str, float, str]],
    footnote: str,
    theme: ThemePack | None = None,
) -> str:
    theme = theme or THEME_PRESETS["dark"]
    hfont = svg_font_stack(theme.heading_font, heading=True)
    bfont = svg_font_stack(theme.body_font)
    mfont = svg_font_stack("mono")
    ink_foot = muted_ink_for(theme)

    w = 1320
    card_x, card_y = 24, 20
    card_w = w - 48
    pad = max(16, theme.panel_padding)
    header_h = 80
    bar_h = 34
    gap = max(10, theme.item_gap + 2)
    top = card_y + pad + header_h + 20
    left = 232
    right = 264
    plot_h = len(rows) * (bar_h + gap)
    footer_h = 46
    card_h = pad + header_h + 20 + plot_h + 30 + footer_h
    h = card_y * 2 + card_h

    plot_x = left
    plot_w = w - left - right
    cr = theme.corner_radius
    bar_rx = min(5, cr)
    bw_card = max(1, theme.border_width)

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
        *svg_defs(theme, card_x, card_y, card_w, card_h),
        f'<rect width="{w}" height="{h}" fill="url(#bgGrad)"/>',
    ]
    sh = ' filter="url(#cardShadow)"' if theme.shadow_blur > 0 else ""
    div_y = card_y + pad + header_h
    lines.append(
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="{cr}" '
        f'fill="{theme.panel_bg}" stroke="{theme.panel_border}" stroke-width="{bw_card}"{sh}/>'
    )
    lines.append(
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{div_y - card_y}" '
        f'fill="{theme.panel_header_bg}" clip-path="url(#cardClip)"/>'
    )
    lines.append(
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="{cr}" '
        f'fill="none" stroke="{theme.panel_border}" stroke-width="{bw_card}"/>'
    )
    if theme.panel_highlight_alpha > 0 and bw_card <= 1:
        lines.append(
            f'<line x1="{card_x + cr + 2}" y1="{card_y + 1}" x2="{card_x + card_w - cr - 2}" y2="{card_y + 1}" '
            f'stroke="{theme.panel_highlight}" stroke-opacity="{theme.panel_highlight_alpha:.2f}" stroke-width="1"/>'
        )

    hx, hy = card_x + pad + 6, card_y + pad + 6
    title_x = hx
    if theme.show_accent_bar:
        abar_rx = 0 if cr == 0 else 2
        lines.append(f'<rect x="{hx}" y="{hy + 2}" width="4" height="44" rx="{abar_rx}" fill="url(#accentGrad)"/>')
        title_x = hx + 16

    badge_w = max(84, len(theme.name) * 8 + 34)
    badge_x = card_x + card_w - pad - 6 - badge_w
    badge_y = hy + 9
    pill_rx = min(6, cr)
    title_fs = 21
    avail_t = max(200, badge_x - title_x - 24)
    while title_fs > 15 and len(title) * title_fs * 0.56 > avail_t:
        title_fs -= 1

    lines.append(f'<text x="{title_x}" y="{hy + 22}" fill="{theme.text}" font-family="{hfont}" font-size="{title_fs}" font-weight="700" letter-spacing="-0.02em">{esc(title)}</text>')
    lines.append(f'<text x="{title_x}" y="{hy + 44}" fill="{theme.text_muted}" font-family="{bfont}" font-size="13">{esc(subtitle)}</text>')

    lines.append(f'<rect x="{badge_x}" y="{badge_y}" width="{badge_w}" height="26" rx="{pill_rx}" fill="{theme.panel_bg}" stroke="{theme.panel_border}" stroke-width="1"/>')
    lines.append(f'<circle cx="{badge_x + 14}" cy="{badge_y + 13}" r="3.5" fill="{theme.accent}"/>')
    lines.append(f'<text x="{badge_x + 25}" y="{badge_y + 17}" fill="{theme.text_muted}" font-family="{mfont}" font-size="11" font-weight="600">{esc(theme.name)}</text>')

    lines.append(f'<line x1="{card_x}" y1="{div_y}" x2="{card_x + card_w}" y2="{div_y}" stroke="{theme.panel_border}" stroke-width="1"/>')

    grid_top, grid_bot = top - 6, top + plot_h
    for tv in ticks:
        tx = plot_x + (tv / hi) * plot_w
        lines.append(f'<line x1="{tx:.1f}" y1="{grid_top}" x2="{tx:.1f}" y2="{grid_bot}" stroke="{theme.panel_border}" stroke-width="1" stroke-opacity="0.65"/>')
        lines.append(f'<text x="{tx:.1f}" y="{grid_bot + 19}" fill="{ink_foot}" font-family="{mfont}" font-size="11" text-anchor="middle">{tv:g}x</text>')
    if 1.0 <= hi:
        ref_x = plot_x + (1.0 / hi) * plot_w
        ref_col = "#00d4a1" if theme.is_dark and theme.slug in ("dark", "cinema", "h-obsidian", "hv-midnight") else theme.accent
        lines.append(f'<line x1="{ref_x:.1f}" y1="{grid_top}" x2="{ref_x:.1f}" y2="{grid_bot}" stroke="{ref_col}" stroke-width="1.2" stroke-dasharray="4 4" stroke-opacity="0.6"/>')

    rank = 0
    for i, (label, val, extra) in enumerate(rows):
        y = top + i * (bar_h + gap)
        ty = y + bar_h * 0.64
        is_h = label == "H"
        is_hv = label == "HV"
        is_hero = is_h or is_hv
        lw = "700" if is_hero else "500"
        if is_hero:
            tint = "#e62429" if is_h else "#00d4a1"
            lines.append(f'<rect x="{card_x + pad - 2}" y="{y}" width="{card_w - pad * 2 + 4}" height="{bar_h}" rx="6" fill="{tint}" fill-opacity="0.12" stroke="{tint}" stroke-opacity="0.28" stroke-width="1"/>')
        if val > 0.0:
            rank += 1
            bw = max(6.0, (val / hi) * plot_w)
            lbl_col = theme.text if is_hero else theme.text_muted
            val_col = theme.text if is_hero else theme.text_muted
            lines.append(f'<rect x="{plot_x}" y="{y + 5}" width="{plot_w:.1f}" height="{bar_h - 10}" rx="{bar_rx}" fill="{theme.surface}" fill-opacity="0.7"/>')
            lines.append(f'<text x="{hx + 4}" y="{ty:.1f}" fill="{lbl_col}" font-family="{bfont}" font-size="13.5" font-weight="{lw}">{rank:>2}. {esc(label)}</text>')
            lines.append(f'<rect x="{plot_x}" y="{y + 5}" width="{bw:.1f}" height="{bar_h - 10}" rx="{bar_rx}" fill="{color_for(label)}"/>')
            vtxt = f"{val:.3f}x  ({extra})" if extra else f"{val:.3f}x"
            lines.append(f'<text x="{plot_x + bw + 12:.1f}" y="{ty:.1f}" fill="{val_col}" font-family="{mfont}" font-size="12" font-weight="{lw}">{esc(vtxt)}</text>')
        else:
            lines.append(f'<text x="{hx + 4}" y="{ty:.1f}" fill="{ink_foot}" font-family="{bfont}" font-size="13.5" font-weight="400"> —  {esc(label)}</text>')
            vtxt = extra if extra else "N/A — no shared workloads"
            lines.append(f'<text x="{plot_x + 4:.1f}" y="{ty:.1f}" fill="{ink_foot}" font-family="{mfont}" font-size="12">{esc(vtxt)}</text>')

    fdiv_y = card_y + card_h - footer_h
    lines.append(f'<line x1="{card_x}" y1="{fdiv_y}" x2="{card_x + card_w}" y2="{fdiv_y}" stroke="{theme.panel_border}" stroke-width="1"/>')
    if footnote:
        lines.append(f'<text x="{hx}" y="{fdiv_y + 27}" fill="{ink_foot}" font-family="{mfont}" font-size="11">{esc(footnote)}</text>')
    lines.append(f'<text x="{card_x + card_w - pad - 6}" y="{fdiv_y + 27}" fill="{ink_foot}" font-family="{mfont}" font-size="11" text-anchor="end">hbench  •  {esc(theme.name)}</text>')
    lines.append("</svg>\n")
    return "\n".join(lines)


def render_heatmap_svg(
    title: str,
    subtitle: str,
    langs: list[str],
    benches: list[str],
    matrix: list[list[float | None]],
    footnote: str,
    theme: ThemePack | None = None,
) -> str:
    theme = theme or THEME_PRESETS["dark"]
    hfont = svg_font_stack(theme.heading_font, heading=True)
    bfont = svg_font_stack(theme.body_font)
    mfont = svg_font_stack("mono")
    ink_foot = muted_ink_for(theme)

    cw, ch = 88, 30
    card_x, card_y = 24, 20
    pad = max(16, theme.panel_padding)
    header_h = 80
    col_hdr_h = 36
    footer_h = 46
    left = card_x + pad + 186
    right = card_x + pad + 20
    w = max(980, left + len(langs) * cw + right)
    card_w = w - 48
    top = card_y + pad + header_h + col_hdr_h + 14
    card_h = pad + header_h + col_hdr_h + 14 + len(benches) * ch + 20 + footer_h
    h = card_y * 2 + card_h

    cr = theme.corner_radius
    cell_rx = min(4, cr)
    bw_card = max(1, theme.border_width)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">',
        *svg_defs(theme, card_x, card_y, card_w, card_h),
        f'<rect width="{w}" height="{h}" fill="url(#bgGrad)"/>',
    ]
    sh = ' filter="url(#cardShadow)"' if theme.shadow_blur > 0 else ""
    div_y = card_y + pad + header_h
    lines.append(
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="{cr}" '
        f'fill="{theme.panel_bg}" stroke="{theme.panel_border}" stroke-width="{bw_card}"{sh}/>'
    )
    lines.append(
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{div_y - card_y}" '
        f'fill="{theme.panel_header_bg}" clip-path="url(#cardClip)"/>'
    )
    lines.append(
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="{cr}" '
        f'fill="none" stroke="{theme.panel_border}" stroke-width="{bw_card}"/>'
    )
    if theme.panel_highlight_alpha > 0 and bw_card <= 1:
        lines.append(
            f'<line x1="{card_x + cr + 2}" y1="{card_y + 1}" x2="{card_x + card_w - cr - 2}" y2="{card_y + 1}" '
            f'stroke="{theme.panel_highlight}" stroke-opacity="{theme.panel_highlight_alpha:.2f}" stroke-width="1"/>'
        )

    hx, hy = card_x + pad + 6, card_y + pad + 6
    title_x = hx
    if theme.show_accent_bar:
        abar_rx = 0 if cr == 0 else 2
        lines.append(f'<rect x="{hx}" y="{hy + 2}" width="4" height="44" rx="{abar_rx}" fill="url(#accentGrad)"/>')
        title_x = hx + 16

    badge_w = max(84, len(theme.name) * 8 + 34)
    badge_x = card_x + card_w - pad - 6 - badge_w
    badge_y = hy + 9
    pill_rx = min(6, cr)
    title_fs = 21
    avail_t = max(200, badge_x - title_x - 24)
    while title_fs > 15 and len(title) * title_fs * 0.56 > avail_t:
        title_fs -= 1

    lines.append(f'<text x="{title_x}" y="{hy + 22}" fill="{theme.text}" font-family="{hfont}" font-size="{title_fs}" font-weight="700" letter-spacing="-0.02em">{esc(title)}</text>')
    lines.append(f'<text x="{title_x}" y="{hy + 44}" fill="{theme.text_muted}" font-family="{bfont}" font-size="13">{esc(subtitle)}</text>')

    lines.append(f'<rect x="{badge_x}" y="{badge_y}" width="{badge_w}" height="26" rx="{pill_rx}" fill="{theme.panel_bg}" stroke="{theme.panel_border}" stroke-width="1"/>')
    lines.append(f'<circle cx="{badge_x + 14}" cy="{badge_y + 13}" r="3.5" fill="{theme.accent}"/>')
    lines.append(f'<text x="{badge_x + 25}" y="{badge_y + 17}" fill="{theme.text_muted}" font-family="{mfont}" font-size="11" font-weight="600">{esc(theme.name)}</text>')

    lines.append(f'<line x1="{card_x}" y1="{div_y}" x2="{card_x + card_w}" y2="{div_y}" stroke="{theme.panel_border}" stroke-width="1"/>')

    for j, lg in enumerate(langs):
        cx = left + j * cw + cw / 2
        is_h = lg == "H"
        is_hv = lg == "HV"
        tcol = "#ff4d52" if is_h else ("#2ae8ba" if is_hv else theme.text_muted)
        if is_h or is_hv:
            lines.append(f'<rect x="{left + j * cw + 2}" y="{top - 32}" width="{cw - 4}" height="{len(benches) * ch + 34}" rx="5" fill="{color_for(lg)}" fill-opacity="0.08" stroke="{color_for(lg)}" stroke-opacity="0.32" stroke-width="1"/>')
        lines.append(f'<text x="{cx:.1f}" y="{top - 16}" fill="{tcol}" font-family="{hfont}" font-size="12" font-weight="700" text-anchor="middle">{esc(lg)}</text>')
        lines.append(f'<rect x="{cx - 18:.1f}" y="{top - 10}" width="36" height="3" rx="1.5" fill="{color_for(lg)}"/>')

    for i, bn in enumerate(benches):
        ry = top + i * ch
        ty = ry + ch * 0.66
        if i % 2 == 1:
            lines.append(f'<rect x="{card_x + pad}" y="{ry}" width="{card_w - pad * 2}" height="{ch}" rx="3" fill="{theme.surface}" fill-opacity="0.45"/>')
        lines.append(f'<text x="{hx}" y="{ty:.1f}" fill="{theme.text_muted}" font-family="{mfont}" font-size="12">{esc(bn)}</text>')
        for j in range(len(langs)):
            rx = left + j * cw
            ratio = matrix[i][j]
            if ratio is None:
                lines.append(f'<rect x="{rx + 2}" y="{ry + 2}" width="{cw - 4}" height="{ch - 4}" rx="{cell_rx}" fill="{theme.surface}"/>')
                lines.append(f'<text x="{rx + cw / 2:.1f}" y="{ty:.1f}" fill="{ink_foot}" font-family="{mfont}" font-size="11.5" text-anchor="middle">—</text>')
                continue
            ccol = ratio_color(ratio, theme)
            ink = contrast_ink(ccol)
            fw = "700" if ratio <= 1.01 else "500"
            lines.append(f'<rect x="{rx + 2}" y="{ry + 2}" width="{cw - 4}" height="{ch - 4}" rx="{cell_rx}" fill="{ccol}"/>')
            lines.append(f'<text x="{rx + cw / 2:.1f}" y="{ty:.1f}" fill="{ink}" font-family="{mfont}" font-size="11.5" font-weight="{fw}" text-anchor="middle">{ratio:.2f}x</text>')

    fdiv_y = card_y + card_h - footer_h
    lines.append(f'<line x1="{card_x}" y1="{fdiv_y}" x2="{card_x + card_w}" y2="{fdiv_y}" stroke="{theme.panel_border}" stroke-width="1"/>')
    if footnote:
        lines.append(f'<text x="{hx}" y="{fdiv_y + 27}" fill="{ink_foot}" font-family="{mfont}" font-size="11">{esc(footnote)}</text>')
    lines.append(f'<text x="{card_x + card_w - pad - 6}" y="{fdiv_y + 27}" fill="{ink_foot}" font-family="{mfont}" font-size="11" text-anchor="end">hbench  •  {esc(theme.name)}</text>')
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
    theme: ThemePack | None = None,
) -> bool:
    try:
        import cairo  # type: ignore
    except ImportError:
        return False

    theme = theme or THEME_PRESETS["dark"]
    hf = cairo_font_family(theme.heading_font, heading=True)
    bf = cairo_font_family(theme.body_font, heading=False)
    mf = "JetBrains Mono"
    ink_foot = muted_ink_for(theme)

    def rr(ctx, x, y, w, h, r):
        r = min(float(r), w / 2.0, h / 2.0)
        if r <= 0.0:
            ctx.rectangle(x, y, w, h)
            return
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        ctx.close_path()

    def draw_card_chrome(ctx, w, h, card_x, card_y, card_w, card_h, pad, header_h, title, subtitle, title_size):
        bg_pat = cairo.LinearGradient(0, 0, 0, h)
        bg_pat.add_color_stop_rgb(0.0, *hex_rgb(theme.bg))
        bg_pat.add_color_stop_rgb(1.0, *hex_rgb(theme.bg_bottom))
        ctx.set_source(bg_pat)
        ctx.paint()

        cr = theme.corner_radius
        if theme.shadow_blur > 0:
            sr, sg, sb = hex_rgb(theme.shadow)
            steps = max(3, theme.shadow_blur // 2)
            for s in range(steps, 0, -1):
                spread = s * 1.4
                alpha = (theme.shadow_alpha / (steps + 1)) * (1.0 - (s - 1) / (steps + 1.5))
                rr(ctx, card_x - spread * 0.5, card_y + 4 - spread * 0.3, card_w + spread, card_h + spread, cr + spread * 0.4)
                ctx.set_source_rgba(sr, sg, sb, alpha)
                ctx.fill()

        div_y = card_y + pad + header_h
        # Card base surface
        rr(ctx, card_x, card_y, card_w, card_h, cr)
        ctx.set_source_rgb(*hex_rgb(theme.panel_bg))
        ctx.fill()

        # Header band clipped to card rounded rectangle
        ctx.save()
        rr(ctx, card_x, card_y, card_w, card_h, cr)
        ctx.clip()
        ctx.rectangle(card_x, card_y, card_w, div_y - card_y)
        ctx.set_source_rgb(*hex_rgb(theme.panel_header_bg))
        ctx.fill()
        ctx.restore()

        # Hairline outer card border
        rr(ctx, card_x, card_y, card_w, card_h, cr)
        ctx.set_source_rgb(*hex_rgb(theme.panel_border))
        ctx.set_line_width(max(1.0, float(theme.border_width)))
        ctx.stroke()

        if theme.panel_highlight_alpha > 0 and theme.border_width <= 1:
            hr, hg, hb = hex_rgb(theme.panel_highlight)
            ctx.set_source_rgba(hr, hg, hb, theme.panel_highlight_alpha)
            ctx.set_line_width(1.0)
            ctx.move_to(card_x + cr + 2, card_y + 1.5)
            ctx.line_to(card_x + card_w - cr - 2, card_y + 1.5)
            ctx.stroke()

        hx, hy = card_x + pad + 6, card_y + pad + 6
        title_x = hx
        if theme.show_accent_bar:
            a_pat = cairo.LinearGradient(0, hy + 2, 0, hy + 46)
            a_pat.add_color_stop_rgb(0.0, *hex_rgb(theme.accent))
            a_pat.add_color_stop_rgb(1.0, *hex_rgb(theme.accent_end))
            rr(ctx, hx, hy + 2, 4, 44, 0 if cr == 0 else 2.0)
            ctx.set_source(a_pat)
            ctx.fill()
            title_x = hx + 16

        # Theme pill badge (measured first so title never overlaps)
        ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(11.0)
        bext = ctx.text_extents(theme.name)
        badge_w = max(84.0, bext.width + 38.0)
        badge_x = card_x + card_w - pad - 6 - badge_w
        badge_y = hy + 9
        rr(ctx, badge_x, badge_y, badge_w, 26, min(6, cr))
        ctx.set_source_rgb(*hex_rgb(theme.panel_bg))
        ctx.fill_preserve()
        ctx.set_source_rgb(*hex_rgb(theme.panel_border))
        ctx.set_line_width(1.0)
        ctx.stroke()
        ctx.arc(badge_x + 14, badge_y + 13, 3.5, 0, 2 * math.pi)
        ctx.set_source_rgb(*hex_rgb(theme.accent))
        ctx.fill()
        ctx.set_source_rgb(*hex_rgb(theme.text_muted))
        ctx.move_to(badge_x + 25, badge_y + 17)
        ctx.show_text(theme.name)

        avail_title = max(200.0, badge_x - title_x - 24.0)
        ts = float(title_size)
        ctx.select_font_face(hf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(ts)
        while ts > 14.0 and ctx.text_extents(title).width > avail_title:
            ts -= 1.0
            ctx.set_font_size(ts)
        ctx.set_source_rgb(*hex_rgb(theme.text))
        ctx.move_to(title_x, hy + 22)
        ctx.show_text(title)

        ctx.select_font_face(bf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(13)
        ctx.set_source_rgb(*hex_rgb(theme.text_muted))
        ctx.move_to(title_x, hy + 44)
        ctx.show_text(subtitle)

        ctx.set_source_rgb(*hex_rgb(theme.panel_border))
        ctx.set_line_width(1.0)
        ctx.move_to(card_x, div_y + 0.5)
        ctx.line_to(card_x + card_w, div_y + 0.5)
        ctx.stroke()
        return hx

    # Geomean PNG
    w = 1320
    card_x, card_y = 24, 20
    card_w = w - 48
    pad = max(16, theme.panel_padding)
    header_h = 80
    bar_h = 34
    gap = max(10, theme.item_gap + 2)
    top = card_y + pad + header_h + 20
    left, right = 232, 264
    plot_h = len(geomeans) * (bar_h + gap)
    footer_h = 46
    card_h = pad + header_h + 20 + plot_h + 30 + footer_h
    h = card_y * 2 + card_h

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    hx = draw_card_chrome(ctx, w, h, card_x, card_y, card_w, card_h, pad, header_h, title_gm, sub_gm, 21)

    hi = max(1.0, max((v for _, v, _ in geomeans), default=1.0)) * 1.12
    plot_w = w - left - right
    step = 10 ** math.floor(math.log10(max(hi / 5.0, 1e-6)))
    for m in (1, 2, 5, 10):
        if hi / (step * m) <= 7:
            step *= m
            break

    grid_top, grid_bot = top - 6, top + plot_h
    pr, pg, pb = hex_rgb(theme.panel_border)
    ctx.set_line_width(1.0)
    ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(11)
    for i in range(0, int(hi / step) + 2):
        tv = i * step
        if tv > hi:
            break
        tx = left + (tv / hi) * plot_w
        ctx.set_source_rgba(pr, pg, pb, 0.65)
        ctx.move_to(tx, grid_top)
        ctx.line_to(tx, grid_bot)
        ctx.stroke()
        lbl = f"{tv:g}x"
        ext = ctx.text_extents(lbl)
        ctx.set_source_rgb(*hex_rgb(ink_foot))
        ctx.move_to(tx - ext.width / 2, grid_bot + 19)
        ctx.show_text(lbl)

    if 1.0 <= hi:
        ref_x = left + (1.0 / hi) * plot_w
        ref_col = "#00d4a1" if theme.is_dark and theme.slug in ("dark", "cinema", "h-obsidian", "hv-midnight") else theme.accent
        ar, ag, ab = hex_rgb(ref_col)
        ctx.save()
        ctx.set_dash([4.0, 4.0])
        ctx.set_line_width(1.2)
        ctx.set_source_rgba(ar, ag, ab, 0.60)
        ctx.move_to(ref_x, grid_top)
        ctx.line_to(ref_x, grid_bot)
        ctx.stroke()
        ctx.restore()

    bar_rx = min(5, theme.corner_radius)
    sr, sg, sb = hex_rgb(theme.surface)
    rank = 0
    for i, (label, val, extra) in enumerate(geomeans):
        y = top + i * (bar_h + gap)
        ty = y + bar_h * 0.64
        is_h = label == "H"
        is_hv = label == "HV"
        is_hero = is_h or is_hv
        wt = cairo.FONT_WEIGHT_BOLD if is_hero else cairo.FONT_WEIGHT_NORMAL
        if is_hero:
            hr, hg, hb = hex_rgb("#e62429" if is_h else "#00d4a1")
            rr(ctx, card_x + pad - 2, y, card_w - pad * 2 + 4, bar_h, 6)
            ctx.set_source_rgba(hr, hg, hb, 0.12)
            ctx.fill_preserve()
            ctx.set_source_rgba(hr, hg, hb, 0.28)
            ctx.set_line_width(1.0)
            ctx.stroke()
        if val > 0.0:
            rank += 1
            rr(ctx, left, y + 5, plot_w, bar_h - 10, bar_rx)
            ctx.set_source_rgba(sr, sg, sb, 0.70)
            ctx.fill()

            ctx.select_font_face(bf, cairo.FONT_SLANT_NORMAL, wt)
            ctx.set_font_size(13.5)
            ctx.set_source_rgb(*hex_rgb(theme.text if is_hero else theme.text_muted))
            ctx.move_to(hx + 4, ty)
            ctx.show_text(f"{rank:>2}. {label}")

            bw = max(6.0, (val / hi) * plot_w)
            rr(ctx, left, y + 5, bw, bar_h - 10, bar_rx)
            ctx.set_source_rgb(*hex_rgb(color_for(label)))
            ctx.fill()

            ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, wt)
            ctx.set_font_size(12.0)
            ctx.set_source_rgb(*hex_rgb(theme.text if is_hero else theme.text_muted))
            ctx.move_to(left + bw + 12, ty)
            ctx.show_text(f"{val:.3f}x  ({extra})" if extra else f"{val:.3f}x")
        else:
            ctx.select_font_face(bf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(13.5)
            ctx.set_source_rgb(*hex_rgb(ink_foot))
            ctx.move_to(hx + 4, ty)
            ctx.show_text(f" —  {label}")
            ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(12.0)
            ctx.move_to(left + 4, ty)
            ctx.show_text(extra if extra else "N/A — no shared workloads")

    fdiv_y = card_y + card_h - footer_h
    ctx.set_source_rgb(*hex_rgb(theme.panel_border))
    ctx.set_line_width(1.0)
    ctx.move_to(card_x, fdiv_y + 0.5)
    ctx.line_to(card_x + card_w, fdiv_y + 0.5)
    ctx.stroke()
    ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(11.0)
    ctx.set_source_rgb(*hex_rgb(ink_foot))
    if footnote:
        ctx.move_to(hx, fdiv_y + 27)
        ctx.show_text(footnote)
    rfoot = f"hbench  •  {theme.name}"
    rext = ctx.text_extents(rfoot)
    ctx.move_to(card_x + card_w - pad - 6 - rext.width, fdiv_y + 27)
    ctx.show_text(rfoot)

    surf.write_to_png(str(out_dir / "hbench_geomean.png"))
    surf.finish()

    # Heatmap PNG
    cw, ch = 88, 30
    header_h = 80
    col_hdr_h = 36
    left = card_x + pad + 186
    right = card_x + pad + 20
    hw = max(980, left + len(langs) * cw + right)
    hcard_w = hw - 48
    top = card_y + pad + header_h + col_hdr_h + 14
    hcard_h = pad + header_h + col_hdr_h + 14 + len(benches) * ch + 20 + footer_h
    hh = card_y * 2 + hcard_h
    cell_rx = min(4, theme.corner_radius)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, hw, hh)
    ctx = cairo.Context(surf)
    hx = draw_card_chrome(ctx, hw, hh, card_x, card_y, hcard_w, hcard_h, pad, header_h, title_hm, sub_hm, 21)

    for j, lg in enumerate(langs):
        cx = left + j * cw + cw / 2
        is_h = lg == "H"
        is_hv = lg == "HV"
        tcol = "#ff4d52" if is_h else ("#2ae8ba" if is_hv else theme.text_muted)
        if is_h or is_hv:
            hr, hg, hb = hex_rgb(color_for(lg))
            rr(ctx, left + j * cw + 2, top - 32, cw - 4, len(benches) * ch + 34, 5)
            ctx.set_source_rgba(hr, hg, hb, 0.08)
            ctx.fill_preserve()
            ctx.set_source_rgba(hr, hg, hb, 0.32)
            ctx.set_line_width(1.0)
            ctx.stroke()
        ctx.select_font_face(hf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(12)
        ext = ctx.text_extents(lg)
        ctx.set_source_rgb(*hex_rgb(tcol))
        ctx.move_to(cx - ext.width / 2, top - 16)
        ctx.show_text(lg)
        rr(ctx, cx - 18, top - 10, 36, 3, 1.5)
        ctx.set_source_rgb(*hex_rgb(color_for(lg)))
        ctx.fill()

    for i, bn in enumerate(benches):
        ry = top + i * ch
        ty = ry + ch * 0.66
        if i % 2 == 1:
            rr(ctx, card_x + pad, ry, hcard_w - pad * 2, ch, 3)
            ctx.set_source_rgba(sr, sg, sb, 0.45)
            ctx.fill()
        ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(12)
        ctx.set_source_rgb(*hex_rgb(theme.text_muted))
        ctx.move_to(hx, ty)
        ctx.show_text(bn)
        for j in range(len(langs)):
            rx = left + j * cw
            ratio = matrix[i][j]
            if ratio is None:
                rr(ctx, rx + 2, ry + 2, cw - 4, ch - 4, cell_rx)
                ctx.set_source_rgb(*hex_rgb(theme.surface))
                ctx.fill()
                ext = ctx.text_extents("—")
                ctx.set_source_rgb(*hex_rgb(ink_foot))
                ctx.move_to(rx + cw / 2 - ext.width / 2, ty)
                ctx.show_text("—")
                continue
            ccol = ratio_color(ratio, theme)
            rr(ctx, rx + 2, ry + 2, cw - 4, ch - 4, cell_rx)
            ctx.set_source_rgb(*hex_rgb(ccol))
            ctx.fill()
            txt = f"{ratio:.2f}x"
            ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if ratio <= 1.01 else cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(11.5)
            ctx.set_source_rgb(*hex_rgb(contrast_ink(ccol)))
            ext = ctx.text_extents(txt)
            ctx.move_to(rx + cw / 2 - ext.width / 2, ty)
            ctx.show_text(txt)

    fdiv_y = card_y + hcard_h - footer_h
    ctx.set_source_rgb(*hex_rgb(theme.panel_border))
    ctx.set_line_width(1.0)
    ctx.move_to(card_x, fdiv_y + 0.5)
    ctx.line_to(card_x + hcard_w, fdiv_y + 0.5)
    ctx.stroke()
    ctx.select_font_face(mf, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(11.0)
    ctx.set_source_rgb(*hex_rgb(ink_foot))
    if footnote:
        ctx.move_to(hx, fdiv_y + 27)
        ctx.show_text(footnote)
    rfoot = f"hbench  •  {theme.name}"
    rext = ctx.text_extents(rfoot)
    ctx.move_to(card_x + hcard_w - pad - 6 - rext.width, fdiv_y + 27)
    ctx.show_text(rfoot)

    surf.write_to_png(str(out_dir / "hbench_heatmap.png"))
    surf.finish()
    return True


def generate_charts(
    json_path: Path,
    out_dir: Path,
    title_prefix: str = "hbench",
    want_png: bool = False,
    theme_spec: str = "dark",
) -> list[Path]:
    geomeans, benches, langs, matrix, meta = load_hbench_data(json_path)
    if not geomeans or not benches:
        raise ValueError(f"no benchmark timings found in {json_path}")

    theme = resolve_theme(theme_spec)
    out_dir.mkdir(parents=True, exist_ok=True)
    runs_lbl = f"{meta['runs']} timed run" if meta["runs"] == 1 else f"{meta['runs']} timed runs"
    sub_gm = f"Lower is better (1.00x = fastest on every workload)  •  {meta['warmup']} warmup, {runs_lbl}  •  {meta['shared_workloads']} shared / {len(benches)} total workloads"
    sub_hm = f"1.00x = fastest in row  •  scaled via theme status ramp  •  {meta['warmup']} warmup, {runs_lbl}"
    foot_parts = [p for p in (meta["platform"], meta["cpu"], f"mode={meta['mode']}") if p]
    footnote = "  •  ".join(foot_parts)

    gm_svg = render_geomean_svg(f"{title_prefix} — Geometric Mean", sub_gm, geomeans, footnote, theme)
    hm_svg = render_heatmap_svg(f"{title_prefix} — Slowdown vs Fastest (1.00x)", sub_hm, langs, benches, matrix, footnote, theme)

    gm_path = out_dir / "hbench_geomean.svg"
    hm_path = out_dir / "hbench_heatmap.svg"
    idx_path = out_dir / "index.html"
    gm_path.write_text(gm_svg, encoding="utf-8")
    hm_path.write_text(hm_svg, encoding="utf-8")
    idx_path.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{esc(title_prefix)} Charts</title>"
        f"<style>body{{background:{theme.bg};color:{theme.text};font-family:{svg_font_stack(theme.body_font)};max-width:1360px;margin:2rem auto;padding:0 1.5rem}}"
        f"img{{max-width:100%;height:auto;border-radius:{theme.corner_radius}px;margin:1rem 0;border:1px solid {theme.panel_border}}}</style></head><body>"
        f"<h1>{esc(title_prefix)} Charts ({esc(theme.name)})</h1>"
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
            f"{title_prefix} — Geometric Mean",
            sub_gm,
            geomeans,
            f"{title_prefix} — Slowdown vs Fastest (1.00x)",
            sub_hm,
            langs,
            benches,
            matrix,
            footnote,
            theme,
        )
        if not ok:
            print("warning: pycairo not installed; wrote SVG charts only", file=sys.stderr)
        else:
            written.extend([out_dir / "hbench_geomean.png", out_dir / "hbench_heatmap.png"])
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate themed SVG (and optional PNG) charts from hbench JSON results.")
    parser.add_argument("json_path", type=Path, help="Path to hbench JSON output (from scripts/run.py or hlbench --json)")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (default: same directory as json_path)")
    parser.add_argument("--title", default="hbench", help="Chart title prefix (default: hbench)")
    parser.add_argument(
        "--theme",
        default="dark",
        help=f"Theme preset ({'|'.join(THEME_PRESETS.keys())}) or .toml/.json theme file (default: dark)",
    )
    parser.add_argument("--png", action="store_true", help="Also emit PNG files when pycairo is installed")
    args = parser.parse_args()

    out_dir = args.out_dir if args.out_dir is not None else args.json_path.resolve().parent
    written = generate_charts(args.json_path, out_dir, args.title, args.png, args.theme)
    for p in written:
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
