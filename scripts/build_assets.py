#!/usr/bin/env python3
"""Build the Vincinian SVG assets for the profile README.

A Leonardo notebook in blue pencil: pale cyanotype paper by day, navy
by night, and a barn owl drawn as a measurement study. The README swaps the two
with <picture>. Type is Cormorant Garamond and IBM Plex Mono (both SIL OFL),
subset to the glyphs each file uses and embedded, because an SVG served as an image cannot
fetch a webfont and would otherwise fall back to whatever the viewer has.

    python3 scripts/build_assets.py --fonts <dir with the .woff2 files>

The woff2 files come from the @fontsource npm packages:
cormorant-garamond-latin-{600-normal,500-normal,400-italic},
ibm-plex-mono-latin-500-normal. The build stops if a text pair falls below
WCAG AA (4.5:1) or a meaningful line below 3:1.
"""

import argparse
import base64
import io
import re
from math import pi, radians, sin
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ASSETS = Path(__file__).resolve().parent.parent / "assets"

FONT_FILES = {
    "display": ("Cormorant Garamond", 600, "normal", "cormorant-garamond-latin-600-normal.woff2"),
    "body": ("Cormorant Garamond", 400, "italic", "cormorant-garamond-latin-400-italic.woff2"),
    "label": ("Cormorant Garamond", 500, "normal", "cormorant-garamond-latin-500-normal.woff2"),
    "mono": ("IBM Plex Mono", 500, "normal", "ibm-plex-mono-latin-500-normal.woff2"),
}


# ---------------------------------------------------------------- colour

# The same drafting sheet in pale blue and night blue.
SHEETS = {
    "dark": dict(paper="#101e32", paper3="#14263d", ink="#e2effc", ink2="#d5e7fa",
                 muted="#abc4de", chalk="#8bb9e3", rule_a=0.72, rule2_a=0.32, page="#0d1117"),
    "light": dict(paper="#dbeaf7", paper3="#edf5fc", ink="#142b48", ink2="#1c3757",
                  muted="#365573", chalk="#2a567e", rule_a=0.72, rule2_a=0.32, page="#ffffff"),
}

def _lum(hex_):
    ch = [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check_palette():
    fails = []
    for name, t in SHEETS.items():
        pairs = [("ink on paper", t["ink"], t["paper"], 4.5),
                 ("ink2 on paper", t["ink2"], t["paper"], 4.5),
                 ("muted on paper", t["muted"], t["paper"], 4.5),
                 ("paper on ink (primary button)", t["paper"], t["ink"], 4.5),
                 ("ink line on page (footer)", t["ink"], t["page"], 3.0),
                 ("blue pencil on paper (owl)", t["chalk"], t["paper"], 3.0)]
        for label, fg, bg, need in pairs:
            r = contrast(fg, bg)
            print(f"  {name:5} {label:30} {r:5.2f}:1 (need {need}) {'ok' if r >= need else 'FAIL'}")
            if r < need:
                fails.append(f"{name}: {label}")
    if fails:
        raise SystemExit("contrast check failed: " + "; ".join(fails))


# ---------------------------------------------------------------- fonts

class Fonts:
    def __init__(self, directory):
        self.dir = Path(directory)

    def face(self, role, text):
        """An @font-face rule for one role, subset to the characters in text."""
        family, weight, style, fname = FONT_FILES[role]
        font = TTFont(self.dir / fname, recalcTimestamp=False)   # keep builds byte-identical
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "lnum"]
        opts.name_IDs = []
        opts.notdef_outline = True
        sub = subset.Subsetter(opts)
        sub.populate(text=text + " ")
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode()
        alias = f"bp-{role}"
        return (f'@font-face{{font-family:"{alias}";font-weight:{weight};font-style:{style};'
                f'src:url(data:font/woff2;base64,{data}) format("woff2")}}',
                f'"{alias}", "{family}", Georgia, serif' if role != "mono"
                else f'"{alias}", "{family}", ui-monospace, monospace')


# ---------------------------------------------------------------- the owl
# Drawn in a 120 × 120 drafting box. Motion is limited to a quiet blink.
OWL_LINES = (
    "M31 32 C28 13 44 5 60 6 C82 4 98 20 94 38 C93 48 86 59 80 66 C77 82 70 94 57 104 L43 109 C37 110 34 107 37 102 C27 105 23 101 27 94 C20 98 17 92 23 83 C24 65 28 54 35 47",
    "M60 21 C47 9 35 18 35 32 C34 46 43 56 55 62 C59 66 62 67 66 63 C77 58 87 46 87 33 C87 18 73 11 60 21Z",
    "M38 31 C40 20 50 20 57 28 M64 28 C73 17 82 21 85 32",
    "M53 43 Q60 36 67 43 Q64 50 60 54 Q55 50 53 43Z",
    "M36 51 C31 64 26 76 25 88 C29 87 34 83 38 77 C35 88 34 95 38 99 C45 95 49 91 52 86 C48 94 49 100 54 103",
    "M43 55 C44 70 43 82 39 92 M49 62 Q53 75 48 89 M56 68 Q60 81 54 94 M64 68 Q68 81 62 94 M72 63 Q75 73 69 85",
    "M78 75 Q83 81 82 90 M71 93 Q73 103 69 109 M67 104 Q60 105 60 110 M73 104 Q79 105 79 110",
    "M32 112 Q54 110 83 112 L97 109 M43 115 Q63 115 76 114",
)
OWL_CSS = """
.owl-eyes{transform-box:fill-box;transform-origin:center;animation:owl-blink 7s ease-in-out 2}
@keyframes owl-blink{0%,84%,91%,100%{transform:scaleY(1)}87%{transform:scaleY(.08)}}
.draw{transform-box:fill-box;transform-origin:left;animation:draw 1.15s ease-out both}
@keyframes draw{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media(prefers-reduced-motion:reduce){.owl-eyes,.draw,.drift{animation:none!important}}
"""


def owl(t, sw=1.5, detailed=False):
    ink = t["chalk"]
    lines = "".join(f'<path d="{d}"/>' for d in OWL_LINES)
    shade = ""
    if detailed:
        shade = "".join(
            f'<path d="M{x} {y}l-3 5" opacity=".5" stroke-width=".65"/>'
            for x, y in ((40, 56), (43, 61), (37, 64), (40, 69), (35, 72), (33, 78),
                         (44, 78), (49, 77), (53, 75), (59, 76), (63, 80), (69, 73),
                         (74, 67), (81, 53), (83, 49), (36, 42), (40, 48), (76, 53))
        )
    eyes = (f'<g class="owl-eyes" fill="{ink}" stroke="none">'
            '<ellipse cx="48" cy="34" rx="4.1" ry="4.7"/>'
            '<ellipse cx="73" cy="34" rx="4.1" ry="4.7"/>'
            f'<circle cx="49.2" cy="32.8" r="1.1" fill="{t["paper3"]}"/>'
            f'<circle cx="74.2" cy="32.8" r="1.1" fill="{t["paper3"]}"/></g>')
    return (f'<g fill="none" stroke="{ink}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round">{lines}{shade}{eyes}</g>')


# ---------------------------------------------------------------- pieces

def svg(w, h, body, title, style):
    # Explicit SVG opacity works in browsers and offline vector renderers.
    def stroke(m):
        rgb = "#" + "".join(f"{int(v):02x}" for v in m.group(1, 2, 3))
        return f'stroke="{rgb}" stroke-opacity="{m.group(4)}"'

    body = re.sub(r'stroke="rgba\((\d+),(\d+),(\d+),([.\d]+)\)"', stroke, body)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{title}">\n<title>{title}</title>\n'
            f'<style>{style}</style>\n{body}\n</svg>\n')


def rgba(hex_, a):
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{a})"


def sheet(w, h, t):
    """The notebook page: ground plus a square keyline and a second one 5px in."""
    return (f'<rect width="{w}" height="{h}" fill="{t["paper"]}"/>'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="none" '
            f'stroke="{rgba(t["ink"], t["rule_a"])}"/>'
            f'<rect x="5.5" y="5.5" width="{w - 11}" height="{h - 11}" fill="none" '
            f'stroke="{rgba(t["ink"], t["rule2_a"])}"/>')


def dimension(t, x0, x1, y, tick=14):
    """A dimension string: hairline, 45-degree ticks and extension lines at both ends."""
    c = rgba(t["ink"], t["rule_a"])
    d = tick / 2 / 1.414
    return (f'<g stroke="{c}" stroke-width="1">'
            f'<line class="draw" x1="{x0}" y1="{y}" x2="{x1}" y2="{y}"/>'
            f'<line x1="{x0}" y1="{y - 18}" x2="{x0}" y2="{y + 18}"/>'
            f'<line x1="{x1}" y1="{y - 18}" x2="{x1}" y2="{y + 18}"/>'
            f'<line x1="{x0 - d}" y1="{y + d}" x2="{x0 + d}" y2="{y - d}"/>'
            f'<line x1="{x1 - d}" y1="{y + d}" x2="{x1 + d}" y2="{y - d}"/></g>')


STUDY_CSS = """
.study-owl{transform-box:fill-box;transform-origin:50% 94%;animation:study-look 4.6s ease-in-out .25s 1 both}
@keyframes study-look{0%,100%{transform:rotate(0)}42%,57%{transform:rotate(-3deg) translateX(1px)}}
.study-scan{opacity:0;animation:study-scan 4.6s cubic-bezier(.25,.45,.6,.9) .25s 1 both}
@keyframes study-scan{
  0%{transform:translateY(0);opacity:0}
  18%{opacity:.72}
  78%{opacity:.58}
  100%{transform:translateY(186px);opacity:0}
}
@media(prefers-reduced-motion:reduce){.study-owl,.study-scan{animation:none!important}.study-scan{opacity:0}}
"""


def study(t, cx, cy, r=108, side=170):
    """Render the ink study from its source asset; preserve the static image."""
    art = base64.b64encode((ASSETS / "owl-study.png").read_bytes()).decode()
    c = rgba(t["ink"], .43)
    c2 = rgba(t["ink"], .24)
    sq_x, sq_y = cx - side / 2, cy - side / 2
    tone = "filter:url(#night-ink);mix-blend-mode:screen" if t["paper"] == SHEETS["dark"]["paper"] else "mix-blend-mode:multiply"
    scan_ink = "#91d2f6" if t["paper"] == SHEETS["dark"]["paper"] else "#356eaa"
    return f'''<defs>
  <clipPath id="study-circle"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
  <filter id="night-ink" color-interpolation-filters="sRGB">
    <feColorMatrix type="matrix" values="-.82 0 0 0 .82  -.85 0 0 0 .88  -.87 0 0 0 .97  0 0 0 1 0"/>
  </filter>
  <linearGradient id="scan-wash" x2="0" y2="1">
    <stop offset="0" stop-color="{scan_ink}" stop-opacity="0"/>
    <stop offset="1" stop-color="{scan_ink}" stop-opacity=".25"/>
  </linearGradient>
</defs>
<g fill="none" stroke-width="1">
  <circle cx="{cx}" cy="{cy}" r="{r}" stroke="{c}"/>
  <rect x="{sq_x}" y="{sq_y}" width="{side}" height="{side}" stroke="{c}"/>
  <path d="M{cx} {cy-r-8}v{2*r+16} M{cx-r-8} {cy}h{2*r+16}" stroke="{c2}"/>
  <path d="M{sq_x-9} {sq_y}h7 m-3 -3v6 M{sq_x+side+2} {sq_y}h7 m-3 -3v6 M{sq_x-9} {sq_y+side}h7 m-3 -3v6 M{sq_x+side+2} {sq_y+side}h7 m-3 -3v6" stroke="{c}"/>
</g>
<image class="study-owl" xmlns:xlink="http://www.w3.org/1999/xlink" x="{cx-93}" y="{cy-100}" width="186" height="200" preserveAspectRatio="xMidYMid meet" style="{tone}" xlink:href="data:image/png;base64,{art}"/>
<g clip-path="url(#study-circle)">
  <g class="study-scan" opacity="0">
    <rect x="{cx-r}" y="{cy-r+1}" width="{2*r}" height="20" fill="url(#scan-wash)"/>
    <path d="M{cx-r} {cy-r+21}h{2*r}" stroke="{scan_ink}" stroke-width="1.1"/>
    <circle cx="{cx}" cy="{cy-r+21}" r="2.5" fill="{scan_ink}"/>
  </g>
</g>'''


# ---------------------------------------------------------------- assets
# Banner, heads and footer use a narrow viewBox with large type on purpose: a
# README image scales with the column, to about 0.45x on a phone, and the type
# has to stay readable there.

def banner(t, F):
    w, h = 800, 335
    name, tag = "Adam Muhammad", "Built wide. Runs deep."
    role, note = "Vincinian Engineering", "Drives, controls, and software"
    f_disp, fam_disp = F.face("display", name + tag)
    f_mono, fam_mono = F.face("mono", role.upper() + note + "STUDY 01")
    body = f'''{sheet(w, h, t)}
<rect x="12" y="12" width="776" height="311" fill="none" stroke="{rgba(t["ink"], .14)}"/>
<text x="44" y="70" font-family='{fam_mono}' font-weight="500" font-size="19" letter-spacing="1.3" fill="{t["muted"]}">{role.upper()}</text>
<text x="42" y="138" font-family='{fam_disp}' font-weight="600" font-size="49" fill="{t["ink"]}">{name}</text>
<text x="44" y="195" font-family='{fam_disp}' font-weight="600" font-size="42" fill="{t["ink2"]}">{tag}</text>
{dimension(t, 47, 480, 238)}
<text x="44" y="280" font-family='{fam_mono}' font-weight="500" font-size="19" fill="{t["muted"]}">{note}</text>
{study(t, 642, 159)}
<text x="635" y="296" text-anchor="middle" font-family='{fam_mono}' font-weight="500" font-size="15" letter-spacing="1.5" fill="{t["muted"]}">STUDY 01</text>'''
    return svg(w, h, body, "Adam Muhammad, Vincinian Engineering. Built wide. Runs deep. Realistic barn owl in a blue drafting study.", f_disp + f_mono + OWL_CSS + STUDY_CSS)


SECTIONS = [
    ("projects", "01", "Selected Work"),
    ("toolbox",  "02", "Systems and Tools"),
    ("years",    "03", "Field Notes"),
    ("bench",    "04", "Activity"),
    ("contact",  "05", "Contact"),
]


def header(t, F, index, title, step, steps):
    """Numbered notes with an owl study marking progress along the drafting line."""
    w, h = 720, 92
    f_disp, fam_disp = F.face("display", title.upper())
    f_mono, fam_mono = F.face("mono", index)
    tx0, tx1, ty = 484, 712, 76
    scale = 0.41
    cw = 120 * scale
    x = tx0 + (tx1 - tx0 - cw) * step / (steps - 1)
    rule, rule2 = rgba(t["ink"], t["rule_a"]), rgba(t["ink"], t["rule2_a"])
    stations = "".join(
        f'<line x1="{tx0 + cw / 2 + (tx1 - tx0 - cw) * i / (steps - 1):.1f}" y1="{ty - 4}" '
        f'x2="{tx0 + cw / 2 + (tx1 - tx0 - cw) * i / (steps - 1):.1f}" y2="{ty + 4}" stroke="{rule}"/>'
        for i in range(steps))
    body = f'''<line x1="0" y1="{h - 1}" x2="{w}" y2="{h - 1}" stroke="{rule}" stroke-width="1"/>
<text x="0" y="64" font-family='{fam_mono}' font-weight="500" font-size="26" fill="{t["ink"]}">{index}</text>
<text x="54" y="66" font-family='{fam_disp}' font-weight="600" font-size="35" letter-spacing="0.5" fill="{t["ink"]}">{title.upper()}</text>
<line x1="{tx0}" y1="{ty}" x2="{tx1}" y2="{ty}" stroke="{rule2}" stroke-width="1"/>
<line x1="{tx0}" y1="{ty}" x2="{x + cw / 2:.1f}" y2="{ty}" stroke="{rule}" stroke-width="2"/>
{stations}
<g transform="translate({x:.1f},{ty - 115 * scale:.1f}) scale({scale})">{owl(t, sw=2.3)}</g>'''
    return svg(w, h, body, f"{index} {title}", f_disp + f_mono + OWL_CSS)


def footer(t, F):
    """Three-phase supply in drafting line types (solid, dashed, dotted), and a
    small owl sketch marks the end of the notebook."""
    w, h, lam, amp, base = 720, 150, 180, 20, 50
    labels = ("L1", "L2", "L3")
    f_mono, fam_mono = F.face("mono", "".join(labels))
    dashes = ("", ' stroke-dasharray="10 6"', ' stroke-dasharray="1.5 5"')
    waves = []
    for shift, dash in zip((0, 120, 240), dashes):
        pts = " ".join(f"{x},{base - amp * sin(2 * pi * x / lam - radians(shift)):.1f}"
                       for x in range(0, w + lam + 1, 3))
        waves.append(f'<path d="M{pts}" fill="none" stroke="{t["ink"]}" stroke-width="1.8"'
                     f' stroke-linecap="round"{dash}/>')
    legend, lx = [], 226
    for label, dash in zip(labels, dashes):
        legend.append(f'<line x1="{lx}" y1="128" x2="{lx + 26}" y2="128" stroke="{t["ink"]}" '
                      f'stroke-width="2" stroke-linecap="round"{dash}/>'
                      f'<text x="{lx + 34}" y="135" font-family=\'{fam_mono}\' font-weight="500" '
                      f'font-size="20" fill="{t["ink"]}">{label}</text>')
        lx += 96
    post_x = 700
    style = (f_mono + OWL_CSS +
             f".drift{{animation:drift 12s linear 1}}"
             f"@keyframes drift{{from{{transform:translateX(0)}}to{{transform:translateX(-{lam}px)}}}}")
    body = f'''<defs>
  <linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#000"/><stop offset="0.1" stop-color="#fff"/><stop offset="0.6" stop-color="#fff"/><stop offset="0.74" stop-color="#000"/></linearGradient>
  <mask id="edges" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="96"><rect width="{w}" height="96" fill="url(#fade)"/></mask>
</defs>
<g mask="url(#edges)"><g class="drift">{"".join(waves)}</g></g>
<line x1="{post_x}" y1="36" x2="{post_x}" y2="100" stroke="{t["ink"]}" stroke-width="1.5"/>
<line x1="{post_x - 5}" y1="105" x2="{post_x + 5}" y2="95" stroke="{t["ink"]}" stroke-width="1.5"/>
<g transform="translate({post_x - 88},20) scale(.7)">{owl(t)}</g>
{"".join(legend)}'''
    return svg(w, h, body, "Three-phase supply, L1 L2 L3, and an owl at the end of the notebook", style)


def button(t, F, label, w, primary):
    h = 48
    f_lab, fam = F.face("label", label)
    if primary:
        face = f'<rect width="{w}" height="{h}" fill="{t["ink"]}"/>'
        ink = t["paper"]
    else:
        face = (f'<rect width="{w}" height="{h}" fill="{t["paper"]}"/>'
                f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{t["ink"]}"/>')
        ink = t["ink"]
    body = (f'{face}<text x="{w / 2}" y="31" text-anchor="middle" fill="{ink}" '
            f'font-family=\'{fam}\' font-weight="500" font-size="21">{label}</text>')
    return svg(w, h, body, label, f_lab)


BUTTONS = [("button-email", "Send a project brief", 232, True),
           ("button-site", "dummjo.dev", 132, False)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", required=True, help="directory holding the four .woff2 files")
    F = Fonts(ap.parse_args().fonts)
    print("palette contrast:")
    check_palette()
    for old in ASSETS.glob("header-*.svg"):   # heads are regenerated from SECTIONS; drop renamed ones
        old.unlink()
    written = []
    for name, t in SHEETS.items():
        files = {f"banner-{name}.svg": banner(t, F), f"footer-{name}.svg": footer(t, F)}
        for i, (slug, index, title) in enumerate(SECTIONS):
            files[f"header-{slug}-{name}.svg"] = header(t, F, index, title, i, len(SECTIONS))
        for slug, label, w, primary in BUTTONS:
            files[f"{slug}-{name}.svg"] = button(t, F, label, w, primary)
        for fname, content in files.items():
            (ASSETS / fname).write_text(content, encoding="utf-8")
            written.append((fname, len(content.encode())))
    print("\nwrote:")
    for fname, size in sorted(written):
        print(f"  {fname:34} {size / 1024:5.1f} KB")


if __name__ == "__main__":
    main()
