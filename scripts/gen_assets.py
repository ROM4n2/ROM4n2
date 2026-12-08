#!/usr/bin/env python3
"""Render Harbor x Swiss animated profile SVGs and optional self-contained preview."""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "profile.json"
CONTRIBUTIONS = ROOT / "data" / "contributions.json"
PLATES_DIR = ROOT / "assets" / "plates"
ASSETS_DIR = ROOT / "assets"
DEFAULT_PREVIEW_PATH = ROOT / ".dfs" / "preview.html"

DISPLAY = "Bahnschrift, 'Segoe UI', 'Noto Sans SC', sans-serif"
MONO = "'JetBrains Mono', Consolas, ui-monospace, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0E0E10",
        "tint": "#141417",
        "hair": "#2A2A2F",
        "rule": "#3F3F46",
        "ink": "#FAF9F6",
        "sub": "#B4B1A8",
        "mute": "#7A7872",
        "cobalt": "#3B66FF",
        "cobalt_fill": "#1E3FAE",
        "thin_flow": "#8EA6DD",
        "dock_bg": "#0B1E4D",
        "dock_fg": "#FAF9F6",
        "dock_mute": "#8EA6DD",
        "dock_bd": "#243B73",
        "plaque_bg": "#FFFFFF",
        "plaque_fg": "#0A0A0C",
        "oxide": "#E11D48",
    },
    "light": {
        "bg": "#FAF9F6",
        "tint": "#F2F1EC",
        "hair": "#D8D5CE",
        "rule": "#0A0A0C",
        "ink": "#0A0A0C",
        "sub": "#4F545C",
        "mute": "#8A877F",
        "cobalt": "#1E3FAE",
        "cobalt_fill": "#1E3FAE",
        "thin_flow": "#1E3FAE",
        "dock_bg": "#FAF9F6",
        "dock_fg": "#0A0A0C",
        "dock_mute": "#4F545C",
        "dock_bd": "#D8D5CE",
        "plaque_bg": "#0A0A0C",
        "plaque_fg": "#FAF9F6",
        "oxide": "#C8234E",
    },
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_totals(data: dict) -> int:
    """Verify the rendered test total matches the itemized breakdown sum."""
    computed = sum(int(row["count"]) for row in data["tests"])
    declared = int(str(data["tests_total_label"]).replace(",", ""))
    if computed != declared:
        raise ValueError(
            f"tests_total_label ({declared}) != sum of tests ({computed})"
        )
    return computed


def _pypi_versions(contrib: dict) -> dict[str, str]:
    pkgs = contrib.get("own_projects", {}).get("pypi_packages", [])
    return {str(pkg["package"]): str(pkg["version"]) for pkg in pkgs}


def _hydrate_dock_slots(data: dict, contrib: dict) -> list[list[str]]:
    versions = _pypi_versions(contrib)
    mock_ver = versions.get("mock-drift", "0.2.0")
    out: list[list[str]] = []
    for row in data["dock_slots"]:
        out.append([str(cell).replace("{ver}", mock_ver) for cell in row])
    return out


def _crosshairs(stroke: str, points: tuple[tuple[int, int], ...]) -> str:
    return "".join(
        f'<path d="M{x - 8} {y} H{x + 8} M{x} {y - 8} V{y + 8}" '
        f'stroke="{stroke}" stroke-width="1.3"/>'
        for x, y in points
    )


def _hero_css(p: str) -> str:
    return (
        f"<style>\n"
        f".{p}_sweep {{ animation: {p}_sw 11s linear infinite; }}\n"
        f"@keyframes {p}_sw {{ 0% {{ transform: translateX(-260px); }} "
        f"100% {{ transform: translateX(1460px); }} }}\n"
        f".{p}_draft {{ stroke-dasharray: 185; stroke-dashoffset: 0; "
        f"animation: {p}_dr 12s cubic-bezier(0.22,1,0.36,1) infinite; }}\n"
        f"@keyframes {p}_dr {{ 0%,86% {{ stroke-dashoffset: 0; }} "
        f"91% {{ stroke-dashoffset: 185; }} 97%,100% {{ stroke-dashoffset: 0; }} }}\n"
        f".{p}_plaque {{ animation: {p}_pl 12s ease-out infinite; }}\n"
        f"@keyframes {p}_pl {{ 0%,86% {{ opacity: 1; }} 91% {{ opacity: 0.18; }} "
        f"97%,100% {{ opacity: 1; }} }}\n"
        f".{p}_pulse {{ animation: {p}_pu 2.4s ease-in-out infinite; }}\n"
        f"@keyframes {p}_pu {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.28; }} }}\n"
        f"@media (prefers-reduced-motion: reduce) {{\n"
        f"  .{p}_sweep, .{p}_draft, .{p}_plaque, .{p}_pulse {{ animation: none; opacity: 1; stroke-dashoffset: 0; }}\n"
        f"  .{p}_sweep {{ display: none; }}\n"
        f"}}\n</style>"
    )


def _hero_defs(p: str, is_dark: bool) -> str:
    scrim_col = "#0A0C12" if is_dark else "#FAF9F6"
    scrim_ops = ("0.84", "0.48", "0.06") if is_dark else ("0.82", "0.44", "0.04")
    sweep_col = "#8EA6DD" if is_dark else "#FFFFFF"
    sweep_op = "0.055" if is_dark else "0.14"
    return (
        f"{_hero_css(p)}"
        f'<linearGradient id="{p}_scrim" x1="0" x2="1" y1="0" y2="0">'
        f'<stop offset="0" stop-color="{scrim_col}" stop-opacity="{scrim_ops[0]}"/>'
        f'<stop offset="0.48" stop-color="{scrim_col}" stop-opacity="{scrim_ops[1]}"/>'
        f'<stop offset="1" stop-color="{scrim_col}" stop-opacity="{scrim_ops[2]}"/></linearGradient>'
        f'<linearGradient id="{p}_sweep_g" x1="0" x2="1" y1="0" y2="0">'
        f'<stop offset="0" stop-color="{sweep_col}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{sweep_col}" stop-opacity="{sweep_op}"/>'
        f'<stop offset="1" stop-color="{sweep_col}" stop-opacity="0"/></linearGradient>'
    )


def _hero_topbar(data: dict, c: dict[str, str], is_dark: bool) -> str:
    top_rule = c["hair"] if is_dark else c["rule"]
    btn2_bg = c["tint"] if is_dark else c["bg"]
    btn2_bd = c["hair"] if is_dark else c["rule"]
    return (
        f'<rect x="0" y="0" width="1200" height="52" fill="{c["bg"]}"/>'
        f'<line x1="0" y1="52" x2="1200" y2="52" stroke="{top_rule}" stroke-width="1"/>'
        f'<text x="28" y="35" font-family="{DISPLAY}" font-size="28" font-weight="700" '
        f'letter-spacing="-0.8" fill="{c["ink"]}">{escape(data["name"])}</text>'
        f'<text x="148" y="31" font-family="{MONO}" font-size="10.5" letter-spacing="1.05" '
        f'fill="{c["sub"]}">{escape(data["header_meta"])}</text>'
        f'<line x1="520" y1="27" x2="944" y2="27" stroke="{top_rule}" stroke-width="1"/>'
        f'<rect x="964" y="12" width="100" height="28" fill="{c["cobalt_fill"]}"/>'
        f'<text x="1014" y="30" text-anchor="middle" font-family="{MONO}" font-size="11" '
        f'font-weight="600" letter-spacing="0.9" fill="#FAF9F6">01 SYSTEMS</text>'
        f'<rect x="1072" y="12" width="100" height="28" fill="{btn2_bg}" stroke="{btn2_bd}" stroke-width="1"/>'
        f'<text x="1122" y="30" text-anchor="middle" font-family="{MONO}" font-size="11" '
        f'font-weight="600" letter-spacing="0.9" fill="{c["ink"]}">02 UPSTREAM</text>'
    )


def _hero_ruler(data: dict, c: dict[str, str], ruler_col: str) -> str:
    ticks = []
    for y in range(28, 405, 8):
        is_major = (y - 28) % 40 == 0
        w, op = (10, "0.7") if is_major else (5, "0.3")
        ticks.append(
            f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" '
            f'stroke="{ruler_col}" stroke-width="1" opacity="{op}"/>'
        )
    total_plain = str(data["tests_total_label"]).replace(",", "")
    race_plain = str(data["go_race_total_label"]).replace(",", "")
    return (
        f'<g transform="translate(16 0)">{"".join(ticks)}'
        f'<rect x="-2" y="0" width="14" height="2" fill="{c["cobalt"]}">'
        f'<animateTransform attributeName="transform" type="translate" dur="10s" '
        f'repeatCount="indefinite" values="0 398;0 216;0 30;0 216;0 398" '
        f'keyTimes="0;0.25;0.5;0.75;1"/></rect>'
        f'<text x="14" y="31" font-family="{MONO}" font-size="8.5" letter-spacing="0.7" fill="{ruler_col}" opacity="0.78">{total_plain}</text>'
        f'<text x="14" y="219" font-family="{MONO}" font-size="8.5" letter-spacing="0.7" fill="{ruler_col}" opacity="0.78">{race_plain}</text>'
        f'<text x="14" y="403" font-family="{MONO}" font-size="8.5" letter-spacing="0.7" fill="{ruler_col}" opacity="0.78">0000</text></g>'
    )


def _hero_stage(data: dict, contrib: dict, c: dict[str, str], theme: str) -> str:
    is_dark = theme == "dark"
    p = f"h_{theme}"
    b64 = base64.b64encode((PLATES_DIR / f"hero-{theme}.jpg").read_bytes()).decode("ascii")
    ruler_col = "#FAF9F6" if is_dark else "#0A0A0C"
    hero_sub = "#D8D5CE" if is_dark else "#2B3038"
    stroke = "#FAF9F6" if is_dark else "#0A0A0C"
    merged = contrib["summary"]["merged_upstream_prs_mrs"]
    cross = (
        f'<path d="M54 18 H66 M60 12 V24 M1170 18 H1182 M1176 12 V24 '
        f'M54 414 H66 M60 408 V420 M1170 414 H1182 M1176 408 V420" '
        f'stroke="{stroke}" stroke-width="1" opacity="0.5"/>'
    )
    copy_block = (
        f'<text x="78" y="124" font-family="{MONO}" font-size="10.5" font-weight="700" '
        f'letter-spacing="1.25" fill="{c["thin_flow"]}">{escape(data["hero_kicker"])}</text>'
        f'<text x="78" y="186" font-family="{DISPLAY}" font-size="58" font-weight="700" '
        f'letter-spacing="-1.7" fill="{c["ink"]}">{escape(data["hero_lines"][0])}</text>'
        f'<text x="78" y="242" font-family="{DISPLAY}" font-size="58" font-weight="700" '
        f'letter-spacing="-1.7" fill="{c["ink"]}">{escape(data["hero_lines"][1])}</text>'
        f'<text x="78" y="278" font-family="{MONO}" font-size="12" letter-spacing="0.2" '
        f'fill="{hero_sub}">{escape(data["hero_sub"])}</text>'
    )
    plaque = (
        f'<polyline points="712,248 756,126 794,126" fill="none" stroke="{stroke}" stroke-width="1.2" opacity="0.28"/>'
        f'<polyline class="{p}_draft" points="712,248 756,126 794,126" fill="none" stroke="{stroke}" stroke-width="1.2"/>'
        f'<rect x="709" y="245" width="6" height="6" fill="{c["cobalt"]}" stroke="{stroke}" stroke-width="1"/>'
        f'<g class="{p}_plaque">'
        f'<rect x="794" y="102" width="358" height="48" fill="{c["plaque_bg"]}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="808" y="122" font-family="{MONO}" font-size="10.5" font-weight="700" letter-spacing="0.6" '
        f'fill="{c["plaque_fg"]}">{escape(data["tests_total_label"])} TESTS PASS · {escape(data["go_race_total_label"])} GO -RACE CLEAN</text>'
        f'<text x="808" y="139" font-family="{MONO}" font-size="9.5" letter-spacing="0.5" fill="{c["plaque_fg"]}" '
        f'opacity="0.78">0 DATA RACES · {data["active_repos_count"]} ACTIVE REPOS · {merged} UPSTREAM MERGED</text></g>'
    )
    stage_fallback = "#121318" if is_dark else "#E6E3DC"
    return (
        f'<svg x="0" y="52" width="1200" height="432" viewBox="0 0 1200 432" overflow="hidden">'
        f'<rect width="1200" height="432" fill="{stage_fallback}"/>'
        f'<image href="data:image/jpeg;base64,{b64}" x="0" y="0" width="1200" height="432" preserveAspectRatio="xMidYMid slice"/>'
        f'<rect width="1200" height="432" fill="url(#{p}_scrim)"/>'
        f'<rect class="{p}_sweep" x="0" y="0" width="240" height="432" fill="url(#{p}_sweep_g)"/>'
        f'{_hero_ruler(data, c, ruler_col)}{cross}{copy_block}{plaque}</svg>'
    )


def _slot_anim(slot_i: int) -> tuple[str, str, str]:
    if slot_i == 0:
        return "1", "1;1;0;0;1", "0;0.310;0.330;0.980;1"
    if slot_i == 1:
        return "0", "0;0;1;1;0;0", "0;0.320;0.340;0.640;0.660;1"
    return "0", "0;0;1;1;0;0", "0;0.650;0.670;0.970;0.990;1"


def _hero_dock(data: dict, contrib: dict, c: dict[str, str], theme: str) -> str:
    p = f"h_{theme}"
    dock_top_rule = "#243B73" if theme == "dark" else "#0A0A0C"
    slots = _hydrate_dock_slots(data, contrib)
    specs = [("01 / SYSTEMS", 22, 0.00, 0), ("02 / PACKAGES", 366, 0.15, 1), ("03 / LIVE RECEIPT", 696, 0.30, 2)]
    cols: list[str] = []
    for header, tx, delay_s, col_idx in specs:
        cols.append(f'<text x="{tx}" y="505" font-family="{MONO}" font-size="9.5" letter-spacing="1.0" fill="{c["dock_mute"]}">{header}</text>')
        for slot_i, slot_row in enumerate(slots):
            op0, vals, kt = _slot_anim(slot_i)
            cols.append(
                f'<text x="{tx}" y="524" font-family="{MONO}" font-size="10.5" font-weight="600" fill="{c["dock_fg"]}" opacity="{op0}">'
                f'{escape(slot_row[col_idx])}'
                f'<animate attributeName="opacity" dur="12s" begin="{delay_s:.2f}s" repeatCount="indefinite" values="{vals}" keyTimes="{kt}"/></text>'
            )
    pips: list[str] = []
    for pip_i in range(3):
        op0, vals, kt = _slot_anim(pip_i)
        vals = vals.replace("0", "0.24")
        op0 = "1" if pip_i == 0 else "0.24"
        pips.append(
            f'<rect x="{1142 + pip_i * 10}" y="497" width="5" height="5" fill="{c["cobalt"]}" opacity="{op0}">'
            f'<animate attributeName="opacity" dur="12s" repeatCount="indefinite" values="{vals}" keyTimes="{kt}"/></rect>'
        )
    clock = f'<rect x="0" y="484" width="0" height="2" fill="{c["cobalt"]}"><animate attributeName="width" dur="4s" repeatCount="indefinite" values="0;1200"/></rect>'
    return (
        f'<rect x="0" y="484" width="1200" height="56" fill="{c["dock_bg"]}" fill-opacity="0.96"/>'
        f'<line x1="0" y1="484" x2="1200" y2="484" stroke="{dock_top_rule}" stroke-width="1"/>{clock}'
        f'<line x1="348" y1="484" x2="348" y2="540" stroke="{c["dock_bd"]}" stroke-width="1"/>'
        f'<line x1="678" y1="484" x2="678" y2="540" stroke="{c["dock_bd"]}" stroke-width="1"/>'
        f'<line x1="1008" y1="484" x2="1008" y2="540" stroke="{c["dock_bd"]}" stroke-width="1"/>'
        + "".join(cols)
        + f'<text x="1026" y="505" font-family="{MONO}" font-size="9.5" letter-spacing="1.0" fill="{c["dock_mute"]}">STATUS</text>'
        + "".join(pips)
        + f'<rect class="{p}_pulse" x="1026" y="516" width="7" height="7" fill="{c["cobalt"]}"/>'
        f'<text x="1041" y="524" font-family="{MONO}" font-size="10.5" font-weight="600" fill="{c["dock_fg"]}">{escape(data["status_label"])}</text>'
    )


def render_hero(data: dict, contrib: dict, theme: str) -> str:
    validate_totals(data)
    c = THEMES[theme]
    p = f"h_{theme}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="540" viewBox="0 0 1200 540" '
        f'role="img" aria-label="ROM4n2 architectural plate hero">\n'
        f'<title>ROM4n2: Go Systems and Agent Infrastructure</title>\n'
        f'<defs>{_hero_defs(p, theme == "dark")}</defs>\n'
        f'{_hero_topbar(data, c, theme == "dark")}\n'
        f'{_hero_stage(data, contrib, c, theme)}\n'
        f'{_hero_dock(data, contrib, c, theme)}\n</svg>\n'
    )


def _mono_systems(data: dict, c: dict[str, str]) -> list[str]:
    parts = [
        f'<text x="44" y="132" font-family="{DISPLAY}" font-size="62" font-weight="700" letter-spacing="-2" fill="{c["cobalt"]}">01</text>',
        f'<text x="44" y="158" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.3" fill="{c["ink"]}">SYSTEMS &amp;</text>',
        f'<text x="44" y="174" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.3" fill="{c["ink"]}">PACKAGES</text>',
        f'<text x="44" y="284" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">{data["active_repos_count"]} ACTIVE GREEN REPOS</text>',
        f'<text x="44" y="300" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">{escape(data["tests_total_label"])} TESTS · 0 RACES</text>',
    ]
    for i, row in enumerate(data["systems"]):
        y_top, cy = 64 + i * 44, 86 + i * 44
        bw = int(row["bar_w"])
        if i > 0:
            parts.append(f'<line x1="254" y1="{y_top}" x2="1148" y2="{y_top}" stroke="{c["hair"]}"/>')
        anim = (
            f'<animate attributeName="width" dur="14s" begin="{i * 0.14:.2f}s" repeatCount="indefinite" '
            f'values="{bw};{bw};0;{bw};{bw}" keyTimes="0;0.84;0.89;0.96;1"/>'
        )
        parts.extend([
            f'<text x="254" y="{cy + 4}" font-family="{DISPLAY}" font-size="15" font-weight="700" fill="{c["ink"]}">{escape(row["name"])}</text>',
            f'<text x="434" y="{cy + 4}" font-family="{MONO}" font-size="10.5" fill="{c["mute"]}">{escape(row["stack"])}</text>',
            f'<text x="534" y="{cy + 4}" font-family="{MONO}" font-size="10.5" fill="{c["sub"]}">{escape(row["desc"])}</text>',
            f'<line x1="864" y1="{cy}" x2="984" y2="{cy}" stroke="{c["hair"]}" stroke-width="1"/>',
            f'<rect x="864" y="{cy - 2}" width="{bw}" height="4" fill="{c["cobalt"]}">{anim}</rect>',
            f'<text x="1148" y="{cy + 4}" text-anchor="end" font-family="{MONO}" font-size="10.5" font-weight="600" fill="{c["ink"]}">{escape(row["receipt"])}</text>',
        ])
    return parts


def _mono_libs(data: dict, contrib: dict, c: dict[str, str]) -> list[str]:
    versions = _pypi_versions(contrib)
    parts = [
        f'<line x1="254" y1="240" x2="1148" y2="240" stroke="{c["rule"]}"/>',
        f'<rect x="254" y="239" width="223" height="2" fill="{c["cobalt"]}">'
        f'<animate attributeName="x" dur="14s" repeatCount="indefinite" values="254;477;701;924;254" calcMode="discrete"/></rect>',
    ]
    for k, lib in enumerate(data["libraries"]):
        if k > 0:
            vx = int(254 + k * 223.5)
            parts.append(f'<line x1="{vx}" y1="252" x2="{vx}" y2="312" stroke="{c["hair"]}"/>')
        lx = [254, 492, 715, 939][k]
        pkg = lib.get("pypi_package")
        badge = f"PYPI {versions[pkg]}" if pkg and pkg in versions else str(lib["badge"])
        parts.extend([
            f'<text x="{lx}" y="268" font-family="{DISPLAY}" font-size="14" font-weight="700" fill="{c["ink"]}">{escape(lib["name"])}</text>',
            f'<text x="{lx}" y="286" font-family="{MONO}" font-size="9.5" font-weight="700" letter-spacing="0.8" fill="{c["cobalt"]}">{escape(badge)}</text>',
            f'<text x="{lx}" y="304" font-family="{MONO}" font-size="9.5" fill="{c["mute"]}">{escape(lib["desc"])}</text>',
        ])
    return parts


def _mono_upstream(data: dict, contrib: dict, c: dict[str, str]) -> list[str]:
    s = contrib["summary"]
    rows = data["upstream"]
    parts = [
        f'<text x="44" y="392" font-family="{DISPLAY}" font-size="62" font-weight="700" letter-spacing="-2" fill="{c["cobalt"]}">02</text>',
        f'<text x="44" y="418" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.3" fill="{c["ink"]}">UPSTREAM</text>',
        f'<text x="44" y="434" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="1.3" fill="{c["ink"]}">RECEIPTS</text>',
        f'<text x="44" y="560" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">{s["merged_upstream_prs_mrs"]} MERGED PR/MR</text>',
        f'<text x="44" y="576" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">{s["accepted_issues"]} ACCEPTED ISSUES</text>',
        f'<text x="44" y="592" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">{s["code_reviews"]} ADK-GO REVIEWS</text>',
        f'<text x="44" y="608" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">{s["open_upstream_prs_mrs"]} IN REVIEW</text>',
        f'<rect x="229" y="336" width="2" height="24" fill="{c["cobalt"]}">'
        f'<animate attributeName="y" dur="14s" repeatCount="indefinite" values="{";".join(str(336 + r * 36) for r in range(len(rows)))};336" calcMode="discrete"/></rect>',
    ]
    for r, item in enumerate(rows):
        y_top, cy = 330 + r * 36, 348 + r * 36
        if r > 0:
            parts.append(f'<line x1="254" y1="{y_top}" x2="1148" y2="{y_top}" stroke="{c["hair"]}"/>')
        t0, t1 = r / len(rows), (r + 1) / len(rows)
        vals, kt = ("1;1;0.5;0.5", f"0;{t1 - 0.02:.3f};{t1:.3f};1") if r == 0 else (
            "0.5;0.5;1;1;0.5;0.5", f"0;{max(0.0, t0 - 0.01):.3f};{t0:.3f};{min(0.99, t1 - 0.02):.3f};{min(1.0, t1):.3f};1"
        )
        col = c[item["tone"]]
        anim = f'<animate attributeName="opacity" dur="14s" repeatCount="indefinite" values="{vals}" keyTimes="{kt}"/>'
        mark = (
            f'<rect x="254" y="{cy - 3}" width="6" height="6" fill="{col}">{anim}</rect>'
            if item["kind"] == "solid"
            else f'<rect x="254" y="{cy - 3}" width="6" height="6" fill="none" stroke="{col}" stroke-width="1.4">{anim}</rect>'
        )
        parts.extend([
            mark,
            f'<text x="268" y="{cy + 4}" font-family="{MONO}" font-size="9.5" font-weight="700" letter-spacing="0.6" fill="{col}">{escape(item["badge"])}</text>',
            f'<text x="344" y="{cy + 4}" font-family="{DISPLAY}" font-size="13.5" font-weight="700" fill="{c["ink"]}">{escape(item["target"])}</text>',
            f'<text x="548" y="{cy + 4}" font-family="{MONO}" font-size="10" fill="{c["mute"]}">{escape(item["eco"])}</text>',
            f'<text x="668" y="{cy + 4}" font-family="{MONO}" font-size="10" fill="{c["sub"]}">{escape(item["desc"])}</text>',
            f'<text x="1148" y="{cy + 4}" text-anchor="end" font-family="{MONO}" font-size="10.5" font-weight="600" fill="{c["ink"]}">{escape(item["metric"])}</text>',
        ])
    return parts


def render_monograph(data: dict, contrib: dict, theme: str) -> str:
    validate_totals(data)
    c, p = THEMES[theme], f"m_{theme}"
    open_n = contrib["summary"]["open_upstream_prs_mrs"]
    css = (
        f"<style>.{p}_pulse{{animation:{p}_pu 3.2s ease-in-out infinite}}"
        f"@keyframes {p}_pu{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}"
        f"@media (prefers-reduced-motion:reduce){{.{p}_pulse{{animation:none}}}}</style>"
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700" role="img" aria-label="ROM4n2 engineering dossier">',
        "<title>ROM4n2 Engineering Dossier: Systems, Libraries, and Upstream Receipts</title>",
        f"<defs>{css}</defs>",
        f'<rect width="1200" height="700" fill="{c["bg"]}"/>',
        f'<rect x="28" y="28" width="1144" height="644" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        _crosshairs(c["cobalt"], ((28, 28), (1172, 28), (28, 672), (1172, 672))),
        f'<line x1="28" y1="64" x2="1172" y2="64" stroke="{c["hair"]}"/>',
        f'<line x1="28" y1="324" x2="1172" y2="324" stroke="{c["rule"]}"/>',
        f'<line x1="28" y1="632" x2="1172" y2="632" stroke="{c["hair"]}"/>',
        f'<line x1="230" y1="64" x2="230" y2="632" stroke="{c["hair"]}"/>',
        f'<text x="44" y="50" font-family="{MONO}" font-size="10.5" letter-spacing="1.4" fill="{c["mute"]}">FIG. 01 // ENGINEERING DOSSIER</text>',
        f'<text x="1156" y="50" text-anchor="end" font-family="{MONO}" font-size="10.5" letter-spacing="1.2" fill="{c["mute"]}">VERIFIED {escape(data["verified_date"])} · {escape(data["handles"])}</text>',
    ]
    parts.extend(_mono_systems(data, c))
    parts.extend(_mono_libs(data, contrib, c))
    parts.extend(_mono_upstream(data, contrib, c))
    parts.extend([
        f'<line x1="254" y1="584" x2="1148" y2="584" stroke="{c["hair"]}"/>',
        f'<text x="254" y="612" font-family="{MONO}" font-size="10" fill="{c["mute"]}">IN REVIEW ({open_n} OPEN):  {escape(data["in_review_line"])}</text>',
        f'<text x="44" y="656" font-family="{MONO}" font-size="10" letter-spacing="1.1" fill="{c["mute"]}">GO 1.26+ · PYTHON 3.11+ · SQLITE WAL · CGO-FREE · AST GATES</text>',
        f'<rect class="{p}_pulse" x="920" y="650" width="5" height="5" fill="{c["cobalt"]}"/>',
        f'<text x="1156" y="656" text-anchor="end" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="1.1" fill="{c["cobalt"]}">EXIT 0 · ALL RECEIPTS VERIFIED</text>',
        "</svg>",
    ])
    return "\n".join(parts) + "\n"


def _trace_blueprint_field(data: dict, c: dict[str, str]) -> list[str]:
    parts = [
        f'<line x1="28" y1="64" x2="1172" y2="64" stroke="{c["hair"]}"/>',
        f'<line x1="28" y1="332" x2="1172" y2="332" stroke="{c["rule"]}"/>',
        f'<line x1="670" y1="332" x2="670" y2="464" stroke="{c["hair"]}"/>',
        f'<line x1="28" y1="464" x2="1172" y2="464" stroke="{c["hair"]}"/>',
        f'<text x="44" y="50" font-family="{MONO}" font-size="10.5" letter-spacing="1.4" fill="{c["mute"]}">FIG. 02 // KINETIC RUNTIME TOPOLOGY &amp; LATENCY TELEMETRY</text>',
        f'<text x="1156" y="50" text-anchor="end" font-family="{MONO}" font-size="10.5" letter-spacing="1.2" fill="{c["mute"]}">GO 1.26+ · CGO_ENABLED=0 · 0 DATA RACES</text>',
    ]
    for gx in range(220, 1150, 90):
        for gy in (96, 176, 256):
            parts.append(f'<path d="M{gx - 3} {gy} H{gx + 3} M{gx} {gy - 3} V{gy + 3}" stroke="{c["hair"]}" stroke-width="0.9" opacity="0.55"/>')
    parts.extend([
        f'<line x1="186" y1="316" x2="1116" y2="74" stroke="{c["hair"]}" stroke-width="1" stroke-dasharray="3 5" opacity="0.7"/>',
        f'<text x="44" y="132" font-family="{DISPLAY}" font-size="62" font-weight="700" letter-spacing="-2" fill="{c["cobalt"]}">03</text>',
        f'<text x="44" y="156" font-family="{MONO}" font-size="10.5" font-weight="700" letter-spacing="1.3" fill="{c["ink"]}">KINETIC / RUNTIME</text>',
        f'<text x="44" y="172" font-family="{MONO}" font-size="10.5" font-weight="700" letter-spacing="1.3" fill="{c["ink"]}">TOPOLOGY</text>',
        f'<text x="44" y="274" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">4 GO SUITES -RACE</text>',
        f'<text x="44" y="290" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">{escape(data["go_race_total_label"])} TESTS PASS</text>',
        f'<text x="44" y="306" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{c["mute"]}">0 LEAKED GOROUTINES</text>',
    ])
    return parts


def _trace_paths_and_packets(p: str, c: dict[str, str]) -> list[str]:
    parts: list[str] = []
    buses = [
        (f"{p}_bus0", "M206 132 H244 L280 200 H388 L430 118 H636 L706 154 H816 L934 132"),
        (f"{p}_bus1", "M206 200 H388 L456 166 H662 L706 154 H816 L934 132"),
        (f"{p}_bus2", "M206 268 H244 L280 200 H388 L486 214 H676 L706 154 H816 L934 132"),
    ]
    for pid, d_path in buses:
        parts.append(f'<path id="{pid}" d="{d_path}" class="{p}_lane"/>')
    for pid, d_path in ((f"{p}_ray1", "M206 166 H244 L280 200"), (f"{p}_ray3", "M206 234 H244 L280 200")):
        parts.append(f'<path id="{pid}" d="{d_path}" class="{p}_in"/>')
    for pid, off in ((f"{p}_bus0", 0.0), (f"{p}_bus0", 1.8), (f"{p}_bus1", 0.6), (f"{p}_bus1", 2.4), (f"{p}_bus2", 1.2), (f"{p}_bus2", 3.0)):
        parts.append(
            f'<rect x="-3" y="-3" width="6" height="6" fill="{c["cobalt"]}">'
            f'<animateMotion dur="3.6s" begin="{-off:.2f}s" repeatCount="indefinite"><mpath href="#{pid}"/></animateMotion></rect>'
        )
    for pid, off in ((f"{p}_ray1", 0.4), (f"{p}_ray3", 1.1)):
        parts.append(
            f'<rect x="-2.5" y="-2.5" width="5" height="5" fill="{c["thin_flow"]}">'
            f'<animateMotion dur="1.8s" begin="{-off:.2f}s" repeatCount="indefinite"><mpath href="#{pid}"/></animateMotion>'
            f'<animate attributeName="opacity" dur="1.8s" begin="{-off:.2f}s" repeatCount="indefinite" values="0.9;0.9;0" keyTimes="0;0.82;1"/></rect>'
        )
    return parts


def _trace_topology_nodes(c: dict[str, str]) -> list[str]:
    parts = [
        f'<text x="206" y="114" font-family="{MONO}" font-size="9" letter-spacing="0.9" fill="{c["mute"]}">INBOUND FAN (5 -&gt; 1)</text>',
        f'<g transform="translate(334 200)">'
        f'<polygon points="0,-54 54,0 0,54 -54,0" fill="none" stroke="{c["cobalt"]}" stroke-width="1">'
        f'<animateTransform attributeName="transform" type="scale" dur="2.2s" repeatCount="indefinite" values="1;1.22;1.22" keyTimes="0;0.65;1"/>'
        f'<animate attributeName="opacity" dur="2.2s" repeatCount="indefinite" values="0.72;0;0" keyTimes="0;0.65;1"/></polygon>'
        f'<polygon points="0,-54 54,0 0,54 -54,0" fill="{c["bg"]}" stroke="{c["cobalt"]}" stroke-width="1.5"/>'
        f'<text x="0" y="-4" text-anchor="middle" font-family="{MONO}" font-size="9.5" font-weight="700" fill="{c["ink"]}">SINGLEFLIGHT</text>'
        f'<text x="0" y="11" text-anchor="middle" font-family="{MONO}" font-size="8" fill="{c["cobalt"]}">N -&gt; 1 COALESCE</text></g>',
        f'<text x="478" y="92" font-family="{MONO}" font-size="9" letter-spacing="0.9" fill="{c["mute"]}">AIMD ECHELON POOL</text>',
    ]
    for wx, wy, wlbl, woff in ((478, 104, "WORKER #1", 0.0), (508, 152, "WORKER #2", 0.6), (538, 200, "WORKER #3", 1.2)):
        parts.extend([
            f'<rect x="{wx}" y="{wy}" width="112" height="28" fill="{c["bg"]}" stroke="{c["rule"]}" stroke-width="1.15"/>',
            f'<rect x="{wx + 4}" y="{wy + 5}" width="3" height="18" fill="{c["cobalt"]}">'
            f'<animate attributeName="opacity" dur="1.8s" begin="{-woff:.1f}s" repeatCount="indefinite" values="1;0.2;1" keyTimes="0;0.5;1"/></rect>',
            f'<text x="{wx + 60}" y="{wy + 17.5}" text-anchor="middle" font-family="{MONO}" font-size="9.5" font-weight="600" fill="{c["sub"]}">{wlbl}</text>',
        ])
    parts.extend([
        f'<rect x="706" y="118" width="110" height="72" fill="{c["bg"]}" stroke="{c["cobalt"]}" stroke-width="1.4"/>',
        f'<line x1="714" y1="149" x2="808" y2="149" stroke="{c["hair"]}" stroke-width="1"/>',
        f'<text x="761" y="138" text-anchor="middle" font-family="{MONO}" font-size="10.5" font-weight="700" fill="{c["ink"]}">CAS QUEUE</text>',
        f'<text x="761" y="167" text-anchor="middle" font-family="{MONO}" font-size="9" fill="{c["cobalt"]}">SQLITE WAL</text>',
        f'<text x="761" y="181" text-anchor="middle" font-family="{MONO}" font-size="8.5" fill="{c["mute"]}">COMMIT SERIAL</text>',
    ])
    return parts


def _trace_stamp_and_cancel(data: dict, p: str, c: dict[str, str]) -> list[str]:
    race_lbl = escape(data["go_race_total_label"])
    cancel_msg = escape(data["benchmarks"]["cancel_cause"])
    return [
        '<g transform="translate(1022 154) rotate(-11)">',
        f'<rect x="-112" y="-54" width="224" height="108" fill="none" stroke="{c["cobalt"]}" stroke-width="1">'
        f'<animateTransform attributeName="transform" type="scale" dur="1.8s" repeatCount="indefinite" values="1;1.055;1" keyTimes="0;0.38;1"/>'
        f'<animate attributeName="opacity" dur="1.8s" repeatCount="indefinite" values="0.18;0.78;0.18" keyTimes="0;0.38;1"/></rect>',
        f'<rect x="-106" y="-48" width="212" height="96" fill="{c["tint"]}" stroke="{c["cobalt"]}" stroke-width="1.8"/>',
        f'<rect x="-100" y="-42" width="200" height="84" fill="none" stroke="{c["hair"]}" stroke-width="1"/>',
        f'<rect x="-106" y="-48" width="5" height="5" fill="{c["cobalt"]}"/><rect x="101" y="-48" width="5" height="5" fill="{c["cobalt"]}"/>',
        f'<rect x="-106" y="43" width="5" height="5" fill="{c["cobalt"]}"/><rect x="101" y="43" width="5" height="5" fill="{c["cobalt"]}"/>',
        f'<rect x="-100" y="39" width="0" height="3" fill="{c["cobalt"]}">'
        f'<animate attributeName="width" dur="1.8s" repeatCount="indefinite" values="0;200;0" keyTimes="0;0.65;1"/></rect>',
        f'<text x="0" y="-23" text-anchor="middle" font-family="{MONO}" font-size="9.5" font-weight="700" letter-spacing="1.2" fill="{c["cobalt"]}">GO TEST -RACE · VERIFIED</text>',
        f'<text x="0" y="13" text-anchor="middle" font-family="{DISPLAY}" font-size="34" font-weight="700" letter-spacing="0.5" fill="{c["ink"]}">0 RACES</text>',
        f'<text x="0" y="31" text-anchor="middle" font-family="{MONO}" font-size="8.8" letter-spacing="0.6" fill="{c["sub"]}">{race_lbl} PASS · 4 SUITES · EXIT 0</text></g>',
        f'<polyline points="926,226 944,244 966,244" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<text x="972" y="247.5" font-family="{MONO}" font-size="9.2" letter-spacing="0.8" fill="{c["mute"]}">VERIFY GATE // -11° SEAL</text>',
        f'<path id="{p}_cancel" d="M334 254 L386 298 H616" fill="none" stroke="{c["oxide"]}" stroke-width="1.4"/>',
        f'<path d="M612 286 L620 310 M620 286 L628 310" fill="none" stroke="{c["oxide"]}" stroke-width="2"/>',
        f'<rect x="-3" y="-3" width="6" height="6" fill="{c["oxide"]}">'
        f'<animateMotion dur="3.6s" repeatCount="indefinite" calcMode="linear" keyPoints="0;1;1" keyTimes="0;0.44;1"><mpath href="#{p}_cancel"/></animateMotion>'
        f'<animate attributeName="opacity" dur="3.6s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;0.42;0.46;1"/></rect>',
        f'<rect x="-3.5" y="-3.5" width="7" height="7" fill="none" stroke="{c["oxide"]}" stroke-width="1.6">'
        f'<animateMotion dur="3.6s" repeatCount="indefinite" calcMode="linear" keyPoints="1;1;0;0" keyTimes="0;0.48;0.90;1"><mpath href="#{p}_cancel"/></animateMotion>'
        f'<animate attributeName="opacity" dur="3.6s" repeatCount="indefinite" values="0;0;1;1;0" keyTimes="0;0.46;0.48;0.88;1"/></rect>',
        f'<text x="642" y="301.5" font-family="{MONO}" font-size="10.2" fill="{c["sub"]}">'
        f'<tspan fill="{c["oxide"]}" font-weight="700">CancelCause</tspan> // {cancel_msg}</text>',
    ]


def _trace_benchmarks(data: dict, c: dict[str, str]) -> list[str]:
    ttfd = data["benchmarks"]["ttfd"]
    parts = [
        f'<text x="44" y="356" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="1.0" fill="{c["mute"]}">BENCH.01 // DELECTOR FIRST-SCREEN TTFD</text>',
        f'<text x="44" y="375" font-family="{MONO}" font-size="10" fill="{c["sub"]}">{escape(ttfd["caption"])}</text>',
        f'<text x="44" y="405" font-family="{MONO}" font-size="9.5" font-weight="700" fill="{c["ink"]}">GO NATIVE</text>',
        f'<line x1="138" y1="408" x2="494" y2="408" stroke="{c["hair"]}" stroke-width="1"/>',
        f'<line x1="246" y1="394" x2="246" y2="411" stroke="{c["cobalt"]}" stroke-width="1.4"/>',
        f'<rect x="138" y="397" width="108" height="10" fill="{c["cobalt"]}">'
        f'<animate attributeName="width" dur="6s" repeatCount="indefinite" values="0;108;108;0" keyTimes="0;0.22;0.90;1"/></rect>',
        f'<text x="254" y="404" font-family="{MONO}" font-size="9.5" font-weight="700" fill="{c["cobalt"]}">{ttfd["after"]:,} {escape(ttfd["unit"])}</text>',
        f'<text x="44" y="434" font-family="{MONO}" font-size="9.5" fill="{c["mute"]}">PY LEGACY</text>',
        f'<line x1="138" y1="437" x2="494" y2="437" stroke="{c["hair"]}" stroke-width="1"/>',
        f'<rect x="138" y="426" width="356" height="10" fill="{c["rule"]}" opacity="0.55">'
        f'<animate attributeName="width" dur="6s" repeatCount="indefinite" values="0;356;356;0" keyTimes="0;0.74;0.90;1"/></rect>',
        f'<text x="648" y="428" text-anchor="end" font-family="{DISPLAY}" font-size="48" font-weight="700" letter-spacing="-2" fill="{c["cobalt"]}">{escape(ttfd["pct"])}</text>',
        f'<text x="648" y="446" text-anchor="end" font-family="{MONO}" font-size="9" letter-spacing="0.8" fill="{c["mute"]}">FIRST SCREEN READY</text>',
        f'<text x="694" y="356" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="1.0" fill="{c["mute"]}">BENCH.02 // SQLITE-HYBRID-RAG (CGO=0)</text>',
        f'<line x1="694" y1="432" x2="1152" y2="432" stroke="{c["rule"]}" stroke-width="1"/>',
    ]
    for idx, tower in enumerate(data["benchmarks"]["rag_towers"]):
        tx, th = 716 + idx * 152, int(tower["height"])
        top_y, cx, toff = 432 - th, tx + 42, idx * 0.25
        parts.extend([
            f'<rect x="{tx}" y="{top_y}" width="84" height="{th}" fill="{c["cobalt"]}">'
            f'<animate attributeName="y" dur="9s" begin="{toff:.2f}s" repeatCount="indefinite" values="{top_y};{top_y};432;{top_y};{top_y}" keyTimes="0;0.80;0.88;0.96;1"/>'
            f'<animate attributeName="height" dur="9s" begin="{toff:.2f}s" repeatCount="indefinite" values="{th};{th};0;{th};{th}" keyTimes="0;0.80;0.88;0.96;1"/></rect>',
            f'<text x="{cx}" y="{top_y - 8}" text-anchor="middle" font-family="{MONO}" font-size="10.5" font-weight="700" fill="{c["ink"]}">{escape(tower["value"])}</text>',
            f'<text x="{cx}" y="449" text-anchor="middle" font-family="{MONO}" font-size="9" letter-spacing="0.7" fill="{c["mute"]}">{escape(tower["label"])}</text>',
        ])
    return parts


def render_trace(data: dict, theme: str) -> str:
    c, p = THEMES[theme], f"t_{theme}"
    css = (
        f"<style>"
        f".{p}_lane{{fill:none;stroke:{c['cobalt']};stroke-opacity:0.44;stroke-width:1.25;stroke-dasharray:6 5;animation:{p}_fl 1.2s linear infinite}}"
        f"@keyframes {p}_fl{{to{{stroke-dashoffset:-11}}}}"
        f".{p}_in{{fill:none;stroke:{c['thin_flow']};stroke-opacity:0.42;stroke-width:1.05;stroke-dasharray:4 5;animation:{p}_fl 1.2s linear infinite}}"
        f"@media (prefers-reduced-motion:reduce){{.{p}_lane,.{p}_in{{animation:none}}}}"
        f"</style>"
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="520" viewBox="0 0 1200 520" role="img" aria-label="ROM4n2 kinetic runtime topology and latency benchmarks">',
        "<title>ROM4n2 Kinetic Runtime Topology and Latency Telemetry</title>",
        f"<defs>{css}</defs>",
        f'<rect width="1200" height="520" fill="{c["bg"]}"/>',
        f'<rect x="28" y="28" width="1144" height="464" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        _crosshairs(c["cobalt"], ((28, 28), (1172, 28), (28, 492), (1172, 492))),
    ]
    parts.extend(_trace_blueprint_field(data, c))
    parts.extend(_trace_paths_and_packets(p, c))
    parts.extend(_trace_topology_nodes(c))
    parts.extend(_trace_stamp_and_cancel(data, p, c))
    parts.extend(_trace_benchmarks(data, c))
    parts.extend([
        f'<text x="44" y="482" font-family="{MONO}" font-size="10" letter-spacing="1.1" fill="{c["mute"]}">KINETIC SWISS ARCHITECTURE · 0PX GEOMETRY · PURE SVG MOTION</text>',
        f'<text x="1156" y="482" text-anchor="end" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="1.1" fill="{c["cobalt"]}">PREFERS-REDUCED-MOTION SAFE · EXIT 0</text>',
        "</svg>",
    ])
    return "\n".join(parts) + "\n"


def render_all(data: dict | None = None, contrib: dict | None = None) -> dict[str, str]:
    prof = data if data is not None else load_json(DATA)
    ctrl = contrib if contrib is not None else load_json(CONTRIBUTIONS)
    out: dict[str, str] = {}
    for theme in THEMES:
        out[f"hero-{theme}.svg"] = render_hero(prof, ctrl, theme)
        out[f"monograph-{theme}.svg"] = render_monograph(prof, ctrl, theme)
        out[f"trace-{theme}.svg"] = render_trace(prof, theme)
    return out


def _inline_svg(svg: str) -> str:
    cleaned = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", svg.strip(), count=1)
    return cleaned.replace("<svg ", '<svg class="plate-svg" ', 1)


def _preview_theme_block(theme: str, svgs: dict[str, str]) -> str:
    cls = "flex flex-col gap-4" if theme == "dark" else "hidden flex flex-col gap-4"
    mute = "text-[#8b949e]" if theme == "dark" else "text-[#656d76]"
    ink = "text-[#f0f6fc]" if theme == "dark" else "text-[#1f2328]"
    rule = "border-[#30363d]" if theme == "dark" else "border-[#d0d7de]"
    rows = [
        ("01 / SYSTEMS", "agent-runtime · harbor · DeLector · defensive-skills / cli"),
        ("02 / PACKAGES", "sqlite-hybrid-rag (CGo=0) · mock-drift · py-tier-guard · de-topo-syntax (PyPI)"),
        ("03 / UPSTREAM", "cznic/libc !46 · modernc/sqlite #20 · golang/mobile @1141fba1 · pywebview #1934 · adk-go #1903 · gemini-web-bridge #7/#6"),
        ("04 / IN REVIEW", "14 open PRs · Historical Rust fork ROM4n2/qingjian (26 commits; upstream 404)"),
        ("05 / ARCHIVED", "blind-llm-eyes v1.3.0 (576 -race pass · folded into <details>) · docs/contributions.md"),
    ]
    colophon = "\n".join(
        f'        <div class="{mute} uppercase tracking-wider">{k}</div>\n'
        f'        <div class="{ink}">{escape(v)}</div>'
        for k, v in rows
    )
    return (
        f'    <div id="set-{theme}" class="{cls}">\n'
        f'      {_inline_svg(svgs[f"hero-{theme}.svg"])}\n'
        f'      {_inline_svg(svgs[f"monograph-{theme}.svg"])}\n'
        f'      {_inline_svg(svgs[f"trace-{theme}.svg"])}\n'
        f'      <div class="pt-4 mt-1 border-t {rule} font-mono text-xs leading-relaxed grid grid-cols-1 sm:grid-cols-[128px_1fr] gap-y-2 gap-x-4">\n'
        f'{colophon}\n      </div>\n    </div>'
    )


def build_preview_html(rendered: dict[str, str]) -> str:
    """Assemble a self-contained single-file HTML live preview for all 6 SVGs."""
    dark_block = _preview_theme_block("dark", rendered)
    light_block = _preview_theme_block("light", rendered)
    return (
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>ROM4n2 · Live Animated SVG Preview</title>\n'
        '<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>\n'
        '<style>\n  .plate-svg { display: block; width: 100%; height: auto; }\n'
        '  [data-gh-theme="dark"] { background: #0d1117; color: #f0f6fc; border-color: #30363d; }\n'
        '  [data-gh-theme="light"] { background: #ffffff; color: #1f2328; border-color: #d0d7de; }\n'
        '</style>\n</head>\n'
        '<body class="bg-[var(--background)] text-[var(--foreground)] antialiased m-0 p-4 sm:p-6">\n'
        '  <div class="max-w-[896px] mx-auto mb-4 pb-3 border-b border-[var(--border)] flex flex-wrap items-center justify-between gap-3 text-xs">\n'
        '    <span class="font-mono text-[var(--muted-foreground)]">ROM4N2 · LIVE SVG ANIMATION PREVIEW · 0PX HARBOR x SWISS</span>\n'
        '    <div class="flex flex-wrap items-center gap-2 font-mono">\n'
        '      <button id="btn-dark" type="button" class="px-3 py-1.5 border border-[#1E3FAE] bg-[#1E3FAE] text-[#FAF9F6] font-semibold cursor-pointer">DARK (#0D1117)</button>\n'
        '      <button id="btn-light" type="button" class="px-3 py-1.5 border border-[var(--border)] bg-[var(--card)] text-[var(--foreground)] font-semibold cursor-pointer">LIGHT (#FFFFFF)</button>\n'
        '      <button id="btn-width" type="button" class="px-3 py-1.5 border border-[var(--border)] bg-[var(--card)] text-[var(--foreground)] font-semibold cursor-pointer">FIT</button>\n'
        '    </div>\n  </div>\n'
        '  <div class="w-full overflow-x-auto">\n'
        '    <div id="gh-canvas" data-gh-theme="dark" class="max-w-[896px] w-full mx-auto border p-4 sm:p-6 transition-colors duration-150">\n'
        f'{dark_block}\n{light_block}\n    </div>\n  </div>\n'
        '  <script>\n    (function () {\n'
        "      var c=document.getElementById('gh-canvas'),sd=document.getElementById('set-dark'),sl=document.getElementById('set-light');\n"
        "      var bd=document.getElementById('btn-dark'),bl=document.getElementById('btn-light'),bw=document.getElementById('btn-width');\n"
        "      var on='px-3 py-1.5 border border-[#1E3FAE] bg-[#1E3FAE] text-[#FAF9F6] font-semibold cursor-pointer';\n"
        "      var off='px-3 py-1.5 border border-[var(--border)] bg-[var(--card)] text-[var(--foreground)] font-semibold cursor-pointer',w896=false;\n"
        "      function st(t){var d=t==='dark';c.setAttribute('data-gh-theme',t);sd.classList.toggle('hidden',!d);sl.classList.toggle('hidden',d);bd.className=d?on:off;bl.className=d?off:on;}\n"
        "      bd.addEventListener('click',function(){st('dark');});bl.addEventListener('click',function(){st('light');});\n"
        "      bw.addEventListener('click',function(){w896=!w896;c.classList.toggle('w-[896px]',w896);c.classList.toggle('max-w-[896px]',!w896);c.classList.toggle('w-full',!w896);bw.textContent=w896?'896PX':'FIT';bw.className=w896?on:off;});\n"
        '    })();\n  </script>\n</body>\n</html>\n'
    )


def _check_or_write(rendered: dict[str, str], check_only: bool) -> int:
    stale: list[str] = []
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for name, svg in rendered.items():
        target = ASSETS_DIR / name
        if check_only:
            if not target.is_file() or target.read_text(encoding="utf-8") != svg:
                stale.append(name)
        else:
            target.write_text(svg, encoding="utf-8", newline="\n")
    if check_only and stale:
        print(f"STALE ASSETS: {', '.join(stale)}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="Verify assets/*.svg match data inputs")
    ap.add_argument("--preview", nargs="?", const=str(DEFAULT_PREVIEW_PATH), help="Write self-contained HTML preview")
    args = ap.parse_args(argv)
    rendered = render_all()
    if args.preview:
        out_path = Path(args.preview)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(build_preview_html(rendered), encoding="utf-8", newline="\n")
        print(f"WROTE PREVIEW {out_path}")
        return 0
    rc = _check_or_write(rendered, args.check)
    if rc == 0:
        action = "VERIFIED" if args.check else "WROTE"
        print(f"{action} {len(rendered)} SVGs")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
