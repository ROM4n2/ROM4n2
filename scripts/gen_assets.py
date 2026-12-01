#!/usr/bin/env python3
"""Generate the profile README SVG assets from data/profile.json (stdlib only).

One continuous story asset per theme (dark and light). A vertical trace spine joins four chapters,
each with its own visual form:
    hero   - live concurrency trace (animated)
    tests  - `go test` terminal output, bar length = sqrt(test count)
    speed  - before/after benchmark bars that shrink
    flame  - pprof-style flame graph of interests

Usage:
    python scripts/gen_assets.py          # write assets/*.svg
    python scripts/gen_assets.py --check  # exit 1 if committed assets are stale
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import NamedTuple
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "profile.json"
OUT = ROOT / "assets"
W = 1000
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

# Signal colours carry meaning: amber = request, cyan = worker, red = cancel, green = verified.
THEMES = {
    "dark": {"bg": "#0e1116", "ink": "#f0f3f6", "sub": "#a9b6c3", "mute": "#5d6b78", "line": "#2b3440",
             "amber": "#ffb454", "cyan": "#39d0d8", "red": "#ff5c57", "green": "#7ee787", "halo": "#1b3a46",
             "name_a": "#ffd58a", "name_b": "#39d0d8", "glow": "3"},
    "light": {"bg": "#fbfaf7", "ink": "#1c2128", "sub": "#4a5561", "mute": "#8a949e", "line": "#dcd7cd",
              "amber": "#c76a00", "cyan": "#00808a", "red": "#cf2f2a", "green": "#1a7f37", "halo": "#dcefef",
              "name_a": "#c76a00", "name_b": "#00808a", "glow": "1.2"},
}


def fill(template: str, c: dict) -> str:
    """Replace @key@ tokens with theme colours (keeps CSS braces readable)."""
    for key, value in c.items():
        template = template.replace(f"@{key}@", value)
    return template


def esc(text) -> str:
    return escape(str(text))


def fmt(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


class Part(NamedTuple):
    """One chapter: own defs, body drawn from y=0, and its height."""
    height: int
    defs: str
    body: str


def doc(height: int, defs: str, body: str, c: dict, title: str) -> str:
    """Frameless canvas: no background rect, no border, content sits on the page itself."""
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
        f'viewBox="0 0 {W} {height}" role="img" aria-label="{esc(title)}">\n<title>{esc(title)}</title>\n'
    )
    glow = (
        f'<filter id="glow" x="-200%" y="-200%" width="500%" height="500%">'
        f'<feGaussianBlur stdDeviation="{c["glow"]}" result="b"/>'
        f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )
    return f'{head}<defs>{glow}{defs}</defs>\n{body}</svg>\n'


# ---------------------------------------------------------------- hero
HERO_PATHS = {
    "p1": "M40 190 H250 L320 250 H500 L580 190 H690 L760 250 H800",
    "p2": "M40 250 H800",
    "p3": "M40 310 H250 L320 250 H500 L580 310 H690 L760 250 H800",
    "p4": "M40 345 H400",
}
HERO_PACKETS = [("p1", 0), ("p3", 1.2), ("p1", 2.4), ("p3", 3.6), ("p2", 0.6), ("p2", 3.0), ("p1", 4.1)]
LOG_COLOR = {"ok": "sub", "cancel": "red", "pass": "green", "info": "cyan"}


def _packet(pid: str, off: float, c: dict, dur: int = 5) -> str:
    out = []
    for k, (r, op) in enumerate([(5, 1), (4, .55), (3, .3), (2, .15)]):
        out.append(
            f'<circle r="{r}" fill="{c["amber"]}" opacity="{op}" filter="url(#glow)">'
            f'<animateMotion dur="{dur}s" repeatCount="indefinite" begin="{-(off + 0.13 * k):.2f}s">'
            f'<mpath href="#{pid}"/></animateMotion></circle>'
        )
    return "".join(out)


def _log_line(i: int, n: int, kind: str, text: str, c: dict) -> str:
    t0 = i / n
    kt = f"0;{t0:.3f};{t0 + .02:.3f};{t0 + .14:.3f};{t0 + .16:.3f};1"
    color = c[LOG_COLOR[kind]]
    return (
        f'<text font-family="{MONO}" x="40" y="428" font-size="12" fill="{color}" opacity="0">'
        f'[{esc(kind)}]  {esc(text)}'
        f'<animate attributeName="opacity" dur="12s" repeatCount="indefinite" '
        f'values="0;0;1;1;0;0" keyTimes="{kt}"/></text>'
    )


def _pulse(cx: int, cy: int, color: str, begin: float) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="9" fill="none" stroke="{color}" stroke-width="2">'
        f'<animate attributeName="r" values="9;26" dur="2.5s" begin="{begin}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values=".8;0" dur="2.5s" begin="{begin}s" repeatCount="indefinite"/></circle>'
    )


HERO_CSS = """<style>
  .lane{fill:none;stroke:@cyan@;stroke-opacity:.4;stroke-width:2;stroke-dasharray:6 8;animation:flow 1.2s linear infinite}
  .cancel{stroke:@red@}
  @keyframes flow{to{stroke-dashoffset:-14}}
  .blink{animation:b 1s steps(2) infinite}@keyframes b{50%{opacity:0}}
  .stamp{animation:st 5s ease-in-out infinite}@keyframes st{0%,55%{opacity:.15}62%,100%{opacity:1}}
  .dot{animation:pd 1.6s ease-in-out infinite}@keyframes pd{50%{opacity:.25}}
  @media (prefers-reduced-motion: reduce){.lane,.blink,.stamp,.dot{animation:none}.stamp{opacity:1}}
</style>"""


def _hero_defs(c: dict) -> str:
    paths = "".join(f'<path id="{k}" d="{v}"/>' for k, v in HERO_PATHS.items())
    return fill(
        HERO_CSS
        + '<radialGradient id="halo" cx="55%" cy="55%" r="46%"><stop offset="0" stop-color="@halo@" stop-opacity=".9"/>'
        '<stop offset="1" stop-color="@halo@" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="name" x1="0" x2="1"><stop offset="0" stop-color="@name_a@"/>'
        '<stop offset=".55" stop-color="@amber@"/><stop offset="1" stop-color="@name_b@"/></linearGradient>'
        '<linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="@cyan@" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="@cyan@" stop-opacity=".12"/><stop offset="1" stop-color="@cyan@" stop-opacity="0"/></linearGradient>',
        c,
    ) + paths


def _hero_title(d: dict, c: dict) -> str:
    dots = "".join(
        f'<circle cx="{x}" cy="{y}" r="1" fill="{c["line"]}"/>' for x in range(20, 1000, 24) for y in range(150, 400, 24)
    )
    s0, s1, s2 = d["status"]
    return (
        f'<rect width="{W}" height="460" fill="url(#halo)"/>{dots}'
        f'<rect x="-300" width="300" height="460" fill="url(#scan)"><animateTransform attributeName="transform" '
        f'type="translate" from="0 0" to="1400 0" dur="7s" repeatCount="indefinite"/></rect>'
        f'<text font-family="{MONO}" x="40" y="76" font-size="60" font-weight="700" fill="url(#name)" filter="url(#glow)">'
        f'{esc(d["name"])}<tspan class="blink" fill="{c["amber"]}">_</tspan></text>'
        f'<text font-family="{MONO}" x="42" y="108" font-size="17" fill="{c["sub"]}">{esc(d["tagline"])}</text>'
        f'<text font-family="{MONO}" x="42" y="130" font-size="13" fill="{c["mute"]}">{esc(d["subline"])}</text>'
        f'<g font-family="{MONO}" font-size="12" transform="translate(790 40)">'
        f'<circle class="dot" cx="6" cy="6" r="5" fill="{c["green"]}" filter="url(#glow)"/>'
        f'<text x="20" y="10" fill="{c["green"]}">{esc(s0)}</text>'
        f'<text y="34" fill="{c["mute"]}">{esc(s1)}</text><text y="52" fill="{c["mute"]}">{esc(s2)}</text></g>'
    )


def _hero_pipeline(c: dict) -> str:
    lanes = "".join(f'<use href="#{k}" class="lane{" cancel" if k == "p4" else ""}"/>' for k in HERO_PATHS)
    nodes = (
        f'<g font-family="{MONO}" font-size="12" text-anchor="middle">'
        f'<circle cx="320" cy="250" r="9" fill="{c["bg"]}" stroke="{c["amber"]}" stroke-width="2.5" filter="url(#glow)"/>'
        f'<text x="320" y="156" fill="{c["amber"]}" font-weight="700">singleflight</text><text x="320" y="174" fill="{c["mute"]}">N -&gt; 1</text>'
        f'<g fill="{c["bg"]}" stroke="{c["cyan"]}" stroke-width="2.5" filter="url(#glow)">'
        f'<rect x="574" y="182" width="12" height="16"/><rect x="574" y="242" width="12" height="16"/><rect x="574" y="302" width="12" height="16"/></g>'
        f'<text x="580" y="156" fill="{c["cyan"]}" font-weight="700">worker pool</text><text x="580" y="174" fill="{c["mute"]}">AIMD</text>'
        f'<rect x="754" y="240" width="12" height="20" fill="{c["bg"]}" stroke="{c["amber"]}" stroke-width="2.5" filter="url(#glow)"/>'
        f'<text x="760" y="156" fill="{c["amber"]}" font-weight="700">CAS queue</text><text x="760" y="174" fill="{c["mute"]}">SQLite WAL</text>'
        f'<text x="400" y="372" fill="{c["red"]}">CancelCause: upstream timeout -&gt; lane dropped, no leak</text></g>'
    )
    packets = "".join(_packet(p, o, c) for p, o in HERO_PACKETS)
    dying = (
        f'<circle r="5" fill="{c["red"]}" filter="url(#glow)"><animateMotion dur="4s" repeatCount="indefinite"><mpath href="#p4"/></animateMotion>'
        f'<animate attributeName="opacity" values="1;1;0" keyTimes="0;.9;1" dur="4s" repeatCount="indefinite"/></circle>'
    )
    stamp = (
        f'<g class="stamp" font-family="{MONO}" transform="translate(880 250) rotate(-7)">'
        f'<rect x="-62" y="-34" width="124" height="68" rx="3" fill="{c["green"]}" fill-opacity=".08" stroke="{c["green"]}" stroke-width="2.5" filter="url(#glow)"/>'
        f'<text y="-6" font-size="12" fill="{c["green"]}" text-anchor="middle">go test -race</text>'
        f'<text y="16" font-size="18" font-weight="700" fill="{c["green"]}" text-anchor="middle">0 RACES</text></g>'
    )
    return lanes + nodes + _pulse(320, 250, c["amber"], 0) + _pulse(760, 250, c["amber"], 1.2) + packets + dying + stamp


def hero(d: dict, c: dict) -> str:
    log = d["log"]
    lines = "".join(_log_line(i, len(log), k, t, c) for i, (k, t) in enumerate(log))
    footer = (
        f'<line x1="40" y1="402" x2="960" y2="402" stroke="{c["line"]}"/>{lines}'
        f'<text font-family="{MONO}" x="960" y="448" font-size="10" fill="{c["mute"]}" fill-opacity=".7" text-anchor="end">'
        f'illustrative trace; test counts from repo receipts</text>'
    )
    body = _hero_title(d, c) + _hero_pipeline(c) + footer
    return Part(460, _hero_defs(c), body)


# ---------------------------------------------------------------- tests
def _test_row(i: int, row: dict, top: int, c: dict) -> str:
    y = top + i * 42
    peak = 360 * math.sqrt(row["count"] / 3490)
    delay = i * 0.3
    bar_anim = (
        f'<animate attributeName="width" dur="10s" begin="{delay}s" repeatCount="indefinite" '
        f'values="0;{peak:.0f};{peak:.0f};{peak:.0f}" keyTimes="0;.12;.95;1"/>'
    )
    ok_anim = (
        f'<animate attributeName="opacity" dur="10s" begin="{delay}s" repeatCount="indefinite" '
        f'values="0;0;1;1" keyTimes="0;.12;.14;1"/>'
    )
    run_anim = (
        f'<animate attributeName="opacity" dur="10s" begin="{delay}s" repeatCount="indefinite" '
        f'values="1;1;0;0" keyTimes="0;.12;.14;1"/>'
    )
    return (
        f'<text x="40" y="{y}" font-family="{MONO}" font-size="15" font-weight="700" fill="{c["green"]}" opacity="0">ok{ok_anim}</text>'
        f'<text x="40" y="{y}" font-family="{MONO}" font-size="15" fill="{c["amber"]}">..{run_anim}</text>'
        f'<text x="84" y="{y}" font-family="{MONO}" font-size="15" fill="{c["ink"]}">{esc(row["name"])}</text>'
        f'<rect x="250" y="{y - 13}" width="0" height="16" rx="2" fill="url(#bar)" filter="url(#glow)">{bar_anim}</rect>'
        f'<text x="630" y="{y}" font-family="{MONO}" font-size="14" fill="{c["sub"]}">{row["count"]:,} tests</text>'
        f'<text x="770" y="{y}" font-family="{MONO}" font-size="12" fill="{c["mute"]}">{esc(row["tag"])}</text>'
    )


def tests(d: dict, c: dict) -> str:
    rows = "".join(_test_row(i, r, 100, c) for i, r in enumerate(d["tests"]))
    total = sum(r["count"] for r in d["tests"])
    if f"{total:,}" != d["tests_total_label"]:
        raise ValueError(f"tests_total_label {d['tests_total_label']} != sum {total:,}")
    head = (
        f'<text x="40" y="52" font-family="{MONO}" font-size="16" fill="{c["sub"]}">'
        f'<tspan fill="{c["amber"]}">$</tspan> go test -race -count=1 ./...</text>'
    )
    foot = (
        f'<line x1="40" y1="250" x2="960" y2="250" stroke="{c["line"]}"/>'
        f'<text x="40" y="282" font-family="{MONO}" font-size="15" font-weight="700" fill="{c["green"]}">PASS</text>'
        f'<text x="100" y="282" font-family="{MONO}" font-size="14" fill="{c["sub"]}">{len(d["tests"])} repos   '
        f'{esc(d["tests_total_label"])} tests   race detector clean on both Go runtimes</text>'
        f'<text x="960" y="312" font-family="{MONO}" font-size="10" fill="{c["mute"]}" text-anchor="end">bar length = sqrt(test count)</text>'
    )
    defs = fill(
        '<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="@cyan@"/><stop offset="1" stop-color="@green@"/></linearGradient>',
        c,
    )
    return Part(332, defs, head + rows + foot)


# ---------------------------------------------------------------- speed
def _speed_block(i: int, row: dict, c: dict) -> str:
    top = 10 + i * 122
    full = 440
    after_w = full * row["after"] / row["before"]
    delta = round((1 - row["after"] / row["before"]) * 100)
    unit = row["unit"]
    anim = (
        f'<animate attributeName="width" dur="8s" repeatCount="indefinite" '
        f'values="{full};{full};{after_w:.0f};{after_w:.0f};{full}" keyTimes="0;.12;.4;.92;1"/>'
    )
    return (
        f'<text x="40" y="{top + 18}" font-family="{SANS}" font-size="18" font-weight="600" fill="{c["ink"]}">{esc(row["title"])}</text>'
        f'<text x="40" y="{top + 40}" font-family="{MONO}" font-size="12" fill="{c["mute"]}">{esc(row["sub"])}</text>'
        f'<rect x="330" y="{top + 4}" width="{full}" height="16" rx="2" fill="{c["line"]}"/>'
        f'<text x="780" y="{top + 17}" font-family="{MONO}" font-size="13" fill="{c["mute"]}">before {fmt(row["before"])} {unit}</text>'
        f'<rect x="330" y="{top + 30}" width="{full}" height="16" rx="2" fill="url(#after)" filter="url(#glow)">{anim}</rect>'
        f'<text x="780" y="{top + 43}" font-family="{MONO}" font-size="13" font-weight="700" fill="{c["green"]}">after {fmt(row["after"])} {unit}</text>'
        f'<text x="330" y="{top + 78}" font-family="{MONO}" font-size="30" font-weight="700" fill="{c["green"]}">-{delta}%</text>'
    )


def speed(d: dict, c: dict) -> str:
    blocks = "".join(_speed_block(i, r, c) for i, r in enumerate(d["speed"]))
    defs = fill(
        '<linearGradient id="after" x1="0" x2="1"><stop offset="0" stop-color="@amber@"/><stop offset="1" stop-color="@green@"/></linearGradient>',
        c,
    )
    return Part(10 + 122 * (len(d["speed"]) - 1) + 100, defs, blocks)


# ---------------------------------------------------------------- flame
FLAME_COLORS = ["amber", "cyan", "green", "amber"]


def _frame(x: float, y: float, w: float, h: int, label: str, color: str, c: dict, opacity: float, anim: str = "", size: int = 12) -> str:
    if len(label) * size * 0.62 + 12 > w:
        raise ValueError(f"flame label {label!r} does not fit in {w:.0f}px")
    return (
        f'<g><rect x="{x + 1:.1f}" y="{y}" width="{w - 2:.1f}" height="{h}" rx="2" fill="{color}" opacity="{opacity}">{anim}</rect>'
        f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 4}" text-anchor="middle" font-family="{MONO}" font-size="{size}" '
        f'font-weight="700" fill="{c["bg"]}">{esc(label)}</text></g>'
    )


def _flicker(i: int) -> str:
    dur = 2.6 + (i % 4) * 0.7
    return f'<animate attributeName="opacity" values=".55;.85;.55" dur="{dur:.1f}s" begin="{-i * 0.37:.2f}s" repeatCount="indefinite"/>'


def flame(d: dict, c: dict) -> str:
    total = sum(f["weight"] for f in d["flame"])
    x, span, parts, n = 40.0, 920.0, [], 0
    parts.append(_frame(40, 160, span, 32, "ROM4n2  ::  main()", c["mute"], c, 1.0))
    for i, col in enumerate(d["flame"]):
        w = span * col["weight"] / total
        color = c[FLAME_COLORS[i % len(FLAME_COLORS)]]
        parts.append(_frame(x, 120, w, 36, col["name"], color, c, 1.0))
        cx, kids = x, sum(k[1] for k in col["children"])
        for label, weight in col["children"]:
            kw = w * weight / kids
            parts.append(_frame(cx, 80, kw, 36, label, color, c, 0.7, _flicker(n), 10))
            cx, n = cx + kw, n + 1
        x += w
    head = (
        f'<text x="40" y="40" font-family="{MONO}" font-size="16" fill="{c["sub"]}"><tspan fill="{c["amber"]}">$</tspan> pprof -http :0  attention.prof</text>'
        f'<text x="40" y="62" font-family="{MONO}" font-size="11" fill="{c["mute"]}">frame width = interest weight, not hours spent</text>'
    )
    return Part(214, "", head + "".join(parts))


BUILDERS = {"hero": hero, "tests": tests, "speed": speed, "flame": flame}
CHAPTERS = [
    ("hero", None),
    ("tests", ("02", "VERIFY", "every claim ships with a receipt")),
    ("speed", ("03", "MEASURE", "before and after, not adjectives")),
    ("flame", ("04", "FOCUS", "what I keep coming back to")),
]
SPINE_X, SPINE_TOP, GAP = 20, 440, 78


def _chapter_marker(y: int, num: str, word: str, sub: str, c: dict) -> str:
    return (
        f'<circle cx="{SPINE_X}" cy="{y}" r="7" fill="none" stroke="{c["amber"]}" stroke-width="2" filter="url(#glow)"/>'
        f'<circle cx="{SPINE_X}" cy="{y}" r="2.5" fill="{c["amber"]}"/>'
        f'<line x1="{SPINE_X + 10}" y1="{y}" x2="34" y2="{y}" stroke="{c["amber"]}" stroke-opacity=".6"/>'
        f'<text x="44" y="{y + 4}" font-family="{MONO}" font-size="13" letter-spacing="1.5">'
        f'<tspan fill="{c["amber"]}" font-weight="700">{num}</tspan>'
        f'<tspan fill="{c["mute"]}"> / </tspan><tspan fill="{c["ink"]}" font-weight="700">{word}</tspan>'
        f'<tspan fill="{c["mute"]}" letter-spacing="0">   {esc(sub)}</tspan></text>'
    )


def _spine(bottom: int, c: dict) -> str:
    packets = "".join(_packet("spine", off, c, 11) for off in (0, 3.6, 7.2))
    return (
        f'<path id="spine" d="M{SPINE_X} {SPINE_TOP} V{bottom}" fill="none"/>'
        f'<use href="#spine" class="lane"/>{packets}'
    )


def story(d: dict, c: dict) -> str:
    y, defs, bodies, markers = 0, "", [], []
    for key, label in CHAPTERS:
        if label:
            y += GAP
            markers.append(_chapter_marker(y - 34, *label, c))
        part = BUILDERS[key](d, c)
        defs += part.defs
        bodies.append(f'<g transform="translate(0 {y})">{part.body}</g>')
        y += part.height
    end_y = y + 36
    ending = (
        f'<circle cx="{SPINE_X}" cy="{end_y}" r="7" fill="none" stroke="{c["green"]}" stroke-width="2" filter="url(#glow)"/>'
        f'<circle cx="{SPINE_X}" cy="{end_y}" r="2.5" fill="{c["green"]}"/>'
        f'<text x="44" y="{end_y + 4}" font-family="{MONO}" font-size="13" fill="{c["green"]}">exit 0   all receipts verified</text>'
    )
    body = "".join(bodies) + _spine(end_y - 8, c) + "".join(markers) + ending
    return doc(end_y + 40, defs, body, c, f'{d["name"]}: {d["tagline"].rstrip(".")}. Trace of verified engineering work.')


def render_all() -> dict[str, str]:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    return {f"story-{theme}.svg": story(data, colors) for theme, colors in THEMES.items()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if assets are stale")
    args = parser.parse_args()
    rendered = render_all()
    if args.check:
        stale = [n for n, s in rendered.items() if not (OUT / n).exists() or (OUT / n).read_text(encoding="utf-8") != s]
        extra = [p.name for p in OUT.glob("*.svg") if p.name not in rendered] if OUT.exists() else []
        for n in stale + extra:
            print(f"STALE: assets/{n}")
        return 1 if stale or extra else 0
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    for name, svg in rendered.items():
        (OUT / name).write_text(svg, encoding="utf-8", newline="\n")
    print(f"wrote {len(rendered)} assets to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
