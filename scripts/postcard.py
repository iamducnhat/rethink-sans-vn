#!/usr/bin/env python3
"""Render the Long Bien postcard from the new font and original vector artwork.
The only extra build dependency for this optional proof is rsvg-convert.
"""

from __future__ import annotations

import random
import subprocess
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
BLUE, RED, INK, CREAM = "#153da6", "#bf4328", "#192a48", "#fff9e9"
rng = random.Random(2031)
out = []
emit = out.append


@lru_cache(None)
def load(style):
    p = ROOT / "fonts/static" / f"RethinkSansVN2-{style}.ttf"
    return hb.Font(hb.Face(p.read_bytes())), TTFont(p).getGlyphSet()


def label(txt, style, size, x, y, color, tracking=0, align="left"):
    f, g = load(style)
    b = hb.Buffer()
    b.add_str(txt)
    b.guess_segment_properties()
    b.language = "vi"
    hb.shape(f, b)
    scale = size / 1000
    width = sum(p.x_advance * scale + tracking for p in b.glyph_positions) - tracking
    if align == "center":
        x -= width / 2
    if align == "right":
        x -= width
    emit(f'<g fill="{color}" transform="translate({x:.2f} {y:.2f}) scale({scale} {-scale})">')
    advance = 0
    for pos, info in zip(b.glyph_positions, b.glyph_infos, strict=True):
        assert info.codepoint != 0, txt
        pen = SVGPathPen(g)
        g[f.get_glyph_name(info.codepoint)].draw(pen)
        path = pen.getCommands()
        if path:
            emit(
                f'<path transform="translate({advance + pos.x_offset:.2f} {pos.y_offset})" d="{path}"/>'
            )
        advance += pos.x_advance + tracking / scale
    emit("</g>")


def rule(d, color, width=1, alpha=1):
    emit(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" opacity="{alpha}"/>')


def stamp():
    emit("""<defs>
    <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#102c7b"/>
      <stop offset="0.55" stop-color="#4263b6"/><stop offset="1" stop-color="#f28b52"/></linearGradient>
    <linearGradient id="water" x2="0" y2="1"><stop stop-color="#5d70a5"/><stop offset="1" stop-color="#112855"/></linearGradient>
    <clipPath id="print"><rect width="250" height="306"/></clipPath>
    <mask id="edge"><rect x="-15" y="-15" width="280" height="336" fill="white"/>""")
    for x in range(-1, 252, 14):
        for y in (-15, 321):
            emit(f'<circle cx="{x}" cy="{y}" r="4.1"/>')
    for x in (-15, 265):
        for y in range(-1, 309, 14):
            emit(f'<circle cx="{x}" cy="{y}" r="4.1"/>')
    emit("""</mask></defs>
    <g transform="translate(1307 83) rotate(5 125 153)">
    <rect x="-12" y="-8" width="280" height="336" rx="4" fill="#a77751" opacity=".08"/>
    <rect x="-15" y="-15" width="280" height="336" fill="#fffefa" mask="url(#edge)"/>
    <g clip-path="url(#print)"><rect width="250" height="215" fill="url(#sky)"/>
    <rect y="214" width="250" height="95" fill="url(#water)"/>""")
    for i in range(92):
        x, y = rng.randrange(248), rng.randrange(10, 166)
        emit(
            f'<circle cx="{x}" cy="{y}" r="{rng.choice([0.4, 0.6, 0.9])}" fill="#fffbdb" opacity=".9"/>'
        )
    for x, y in ((60, 88), (117, 49), (232, 117), (29, 57), (86, 110)):
        rule(f"M{x - 3} {y}h6M{x} {y - 3}v6", "#fffbdc", 1.4)
    # Moon and fine engraved rings.
    emit('<circle cx="172" cy="115" r="56" fill="#ffdb82"/>')
    for r in range(4, 56, 3):
        emit(
            f'<circle cx="172" cy="115" r="{r}" fill="none" stroke="#df6927" opacity=".48" stroke-width=".8"/>'
        )
    for x, y in [(-10, 111), (160, 137), (11, 133)]:
        for t in range(4):
            rule(f"M{x} {y + t * 3}q14 -6 30 0t30 0t29 0t29 0", "#fff1bd", 1.25, 0.84)
    for i in range(58):
        x = rng.randint(-2, 246)
        y = rng.randint(191, 212)
        emit(f'<rect x="{x}" y="{y}" width="9" height="26" fill="#273b65"/>')
        if i % 3 == 0:
            emit(f'<rect x="{x + 2}" y="{y + 4}" width="3" height="2" fill="#ffdb82"/>')
    # Trusses, rivets and a small night train over the Red River.
    dark = "#071e48"
    for x in [-30, 88, 206]:
        emit(f'<path d="M{x - 5} 203 l-2 26 16 -1 -2 -25 Z" fill="{dark}"/>')
        summit = x + 59
        rule(f"M{x} 199L{summit - 5} 151h10L{x + 118} 199", dark, 4)
        for j in range(10):
            left = x + (j * 11.8)
            right = left + 11.8
            h1 = 199 - min(j, 10 - j) * 9.5
            h2 = 199 - min(j + 1, 9 - j) * 9.5
            rule(f"M{left} 199 V{h1} L{right} 199 V{h2} L{left} 199", dark, 1.55)
    emit('<path d="M-5 199H258V208H-5Z" fill="#0c244c"/>')
    rule("M-3 202H255", "#ffce75", 1.1)
    for x in [15, 46, 77, 108, 139]:
        emit(
            f'<rect x="{x}" y="188" width="30" height="10" rx="2" fill="#0e264d" stroke="#fff4cb" stroke-width=".8"/>'
        )
        for j in range(4):
            emit(f'<rect x="{x + 3 + 6 * j}" y="191" width="4" height="3" fill="#ffcd6b"/>')
    for i in range(120):
        x, y = rng.randint(0, 249), rng.randint(215, 272)
        color = "#fda667" if abs(x - 170) < rng.randrange(12, 55) else "#fbddb4"
        rule(
            f"M{x} {y}h{rng.randint(3, 21)}",
            color,
            rng.choice([0.75, 1.25, 1.75]),
            rng.choice([0.42, 0.65, 0.9]),
        )
    emit(f'<path d="M-5 274Q31 247 100 266T256 255V310H-5Z" fill="{dark}"/>')
    label("VIỆT NAM", "ExtraBold", 21, 13, 30, CREAM, 0.5)
    label("LONG BIÊN", "Bold", 18, 12, 292, CREAM, 0.7)
    label("20 ₫", "ExtraBold", 22, 236, 292, "#ffe199", -0.1, "right")
    emit("</g></g>")


def postmark():
    color = "#aa3c27"
    emit('<g opacity=".86" transform="translate(1242 416) rotate(-11)">')
    for radius, weight in [(111, 4), (103, 1.7), (74, 1.4)]:
        emit(f'<circle r="{radius}" fill="none" stroke="{color}" stroke-width="{weight}"/>')
    for txt, on_top in (("HÀ NỘI", True), ("VIỆT NAM", False)):
        step = 16 if on_top else 14
        for i, c in enumerate(txt):
            a = (i - (len(txt) - 1) / 2) * step * (1 if on_top else -1)
            emit(f'<g transform="rotate({a})">')
            if c != " ":
                label(c, "Bold", 22, 0, -81 if on_top else 96, color, 0, "center")
            emit("</g>")
    for x in (-87, 87):
        emit(f'<circle cx="{x}" r="4" fill="{color}"/>')
    rule("M-68 -26H68M-68 26H68", color, 2.3)
    label("2.000", "Bold", 38, 0, 13, color, 1, "center")
    emit("</g>")
    for y in range(5):
        rule(f"M1353 {400 + y * 14}c30 -27 69 20 111 -5s82 16 120 -10", color, 2.7, 0.76)


def main():
    emit(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1680 684" width="1680" height="684">'
    )
    emit("""<defs>
    <pattern id="paper" width="167" height="151" patternUnits="userSpaceOnUse">""")
    for _ in range(1600):
        x, y = rng.random() * 167, rng.random() * 151
        emit(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="1.2" height="1.1" opacity=".065" fill="#99571d"/>'
        )
    emit('</pattern></defs><rect width="1680" height="684" fill="#fff9e9"/>')
    for i in range(-1, 33):
        color = BLUE if i % 2 else RED
        x = i * 53
        emit(f'<path d="M{x} 0 h28l-12 21h-28Z M{x} 663h28l-12 21h-28Z" fill="{color}"/>')
    for i in range(13):
        color = RED if i % 2 else BLUE
        y = 14 + i * 52
        emit(f'<path d="M0 {y}v27l21 12v-27Z M1680 {y}v27l-21 -12v-27Z" fill="{color}"/>')
    emit('<path d="M89 102l66-29 -17 52 -18-13 -12 9 -1-14z" fill="#c64225"/>')
    rule("M106 107L154 74 119 112 115 124", CREAM, 2)
    label("RETHINK SANS VN", "SemiBold", 29, 179, 112, BLUE, 4.5)
    label("Gửi từ Hà Nội", "ExtraBold", 171, 79, 301, BLUE, -2.8)
    label("Cậu còn nhớ chỗ này chứ?", "SemiBoldItalic", 75, 83, 424, INK, -1.1)
    label("Đứng từ đây vẫn nghe rõ tiếng tàu.", "Regular", 57, 88, 523, INK, -0.7)
    rule("M88 565H1592", "#d4c4aa", 1.7)
    for x, num, style, txt in (
        (91, 800, "ExtraBold", "ExtraBold"),
        (556, 600, "SemiBoldItalic", "SemiBold Italic"),
        (1144, 400, "Regular", "Regular"),
    ):
        label(str(num), "Medium", 30, x, 622, RED, 1.2)
        label(txt, style, 34, x + 82, 622, BLUE, -0.35)
    for x in (453, 1047):
        emit(f'<circle cx="{x}" cy="612" r="4.5" fill="{RED}"/>')
    stamp()
    postmark()
    emit('<rect width="1680" height="684" fill="url(#paper)"/></svg>')
    data = "".join(out).encode()
    path = ROOT / "docs/long-bien.png"
    path.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run(["rsvg-convert", "-o", str(path)], input=data, check=True)


if __name__ == "__main__":
    main()
