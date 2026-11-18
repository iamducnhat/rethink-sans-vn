#!/usr/bin/env python3
"""Check a generated Rethink Sans Vietnamese font package against its sources."""

from __future__ import annotations

import argparse
from collections import Counter
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont


STYLES = (
    "Regular",
    "Medium",
    "SemiBold",
    "Bold",
    "ExtraBold",
    "Italic",
    "MediumItalic",
    "SemiBoldItalic",
    "BoldItalic",
    "ExtraBoldItalic",
)

SHAPE_MARKS = {
    "a": ("\u0306", "\u0302"),
    "e": ("\u0302",),
    "o": ("\u0302", "\u031b"),
    "u": ("\u031b",),
}
TONE_MARKS = ("", "\u0300", "\u0301", "\u0309", "\u0303", "\u0323")
BASES = ("a", "e", "i", "o", "u", "y")


def vietnamese_characters() -> tuple[str, ...]:
    """Return the Vietnamese precomposed vowel inventory and D-stroke letters."""
    chars = {"Đ", "đ"}
    for base in BASES:
        shapes = ("", *SHAPE_MARKS.get(base, ""))
        for shape in shapes:
            for tone in TONE_MARKS:
                for letter in (base, base.upper()):
                    chars.add(unicodedata.normalize("NFC", letter + shape + tone))
    return tuple(sorted(chars, key=ord))


def codepoint_cmap(font: TTFont) -> dict[int, str]:
    cmap: dict[int, str] = {}
    for table in font["cmap"].tables:
        if table.isUnicode():
            cmap.update(table.cmap)
    return cmap


def outline_signature(font: TTFont, glyph_name: str) -> tuple:
    glyph_set = font.getGlyphSet()
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[glyph_name].draw(pen)
    return tuple(pen.value)


def contour_signatures(font: TTFont, glyph_name: str) -> Counter:
    """Return flattened contours so a vowel body can be found among added marks."""
    pen = DecomposingRecordingPen(font.getGlyphSet())
    font.getGlyphSet()[glyph_name].draw(pen)
    contours: list[tuple] = []
    current: list[tuple] = []
    for operation, points in pen.value:
        current.append((operation, points))
        if operation in ("closePath", "endPath"):
            contours.append(tuple(current))
            current = []
    if current:
        contours.append(tuple(current))
    return Counter(contours)


@lru_cache(maxsize=None)
def raster_components(font_path: str, text: str) -> int:
    """Count visible ink groups at a small proof size to catch touching marks."""
    font = ImageFont.truetype(font_path, 256)
    bounds = font.getbbox(text)
    margin = 16
    image = Image.new("L", (max(1, bounds[2] - bounds[0] + margin * 2),
                             max(1, bounds[3] - bounds[1] + margin * 2)))
    ImageDraw.Draw(image).text((margin - bounds[0], margin - bounds[1]), text, font=font, fill=255)
    pixels = image.load()
    ink = {
        (x, y)
        for y in range(image.height)
        for x in range(image.width)
        if pixels[x, y] >= 128
    }
    components = 0
    while ink:
        components += 1
        pending = [ink.pop()]
        while pending:
            x, y = pending.pop()
            for neighbor in (
                (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1),
                (x + 1, y + 1), (x - 1, y - 1), (x - 1, y + 1), (x + 1, y - 1),
            ):
                if neighbor in ink:
                    ink.remove(neighbor)
                    pending.append(neighbor)
    return components


def check_style(style: str, source_dir: Path, package_dir: Path) -> list[str]:
    source_path = source_dir / f"RethinkSans-{style}.ttf"
    output_path = package_dir / f"RethinkSansVN-{style}.ttf"
    issues: list[str] = []
    if not source_path.is_file():
        return [f"missing source font: {source_path}"]
    if not output_path.is_file():
        return [f"missing output font: {output_path}"]

    try:
        source = TTFont(source_path, recalcBBoxes=False, recalcTimestamp=False)
        output = TTFont(output_path, recalcBBoxes=False, recalcTimestamp=False)
    except Exception as exc:
        return [f"cannot open font: {exc}"]

    source_cmap = codepoint_cmap(source)
    output_cmap = codepoint_cmap(output)
    vn_chars = vietnamese_characters()
    vn_accented_chars = {
        ord(ch) for ch in vn_chars if len(unicodedata.normalize("NFD", ch)) > 1
    }
    source_vn_glyphs = {
        source_cmap[ord(ch)] for ch in vn_chars
        if ord(ch) in vn_accented_chars and ord(ch) in source_cmap
    }

    # Every original mapped character must retain its advance and drawn outline.
    source_glyphs = set(source_cmap.values())
    for glyph_name in sorted(source_glyphs):
        if glyph_name not in output["glyf"]:
            issues.append(f"original glyph removed: {glyph_name}")
            continue
        source_metric = source["hmtx"].metrics.get(glyph_name)
        output_metric = output["hmtx"].metrics.get(glyph_name)
        if glyph_name in source_vn_glyphs:
            metrics_match = source_metric is not None and output_metric is not None and source_metric[0] == output_metric[0]
        else:
            metrics_match = source_metric == output_metric
        if not metrics_match:
            issues.append(f"original horizontal advance changed: {glyph_name}")
            continue
        if glyph_name in source_vn_glyphs:
            # Its accent contours may be replaced. The component body and advance
            # are checked against the corresponding unaccented glyph below.
            continue
        try:
            if outline_signature(source, glyph_name) != outline_signature(output, glyph_name):
                issues.append(f"original outline changed: {glyph_name}")
        except Exception as exc:
            issues.append(f"could not compare original outline {glyph_name}: {exc}")

    for cp, glyph_name in source_cmap.items():
        out_name = output_cmap.get(cp)
        if out_name is None:
            issues.append(f"original cmap entry U+{cp:04X} was removed")
        elif out_name != glyph_name:
            # Renaming is safe only if the glyph still has the original outline and metrics.
            try:
                if cp in vn_accented_chars:
                    metrics_match = output["hmtx"].metrics[out_name][0] == source["hmtx"].metrics[glyph_name][0]
                else:
                    metrics_match = output["hmtx"].metrics[out_name] == source["hmtx"].metrics[glyph_name]
                if not metrics_match:
                    issues.append(f"original character U+{cp:04X} changed advance width")
                if cp not in vn_accented_chars and outline_signature(source, glyph_name) != outline_signature(output, out_name):
                    issues.append(f"original character U+{cp:04X} changed outline")
            except Exception as exc:
                issues.append(f"could not compare original character U+{cp:04X}: {exc}")

    absent = [f"U+{ord(ch):04X} {ch}" for ch in vn_chars if ord(ch) not in output_cmap]
    if absent:
        issues.append("missing precomposed Vietnamese characters: " + ", ".join(absent))

    for ch in vn_chars:
        output_name = output_cmap.get(ord(ch))
        if output_name is None:
            continue
        decomposition = unicodedata.normalize("NFD", ch)
        starter = decomposition[0]
        if len(decomposition) > 1 and starter == "i" and "\u0323" not in decomposition[1:]:
            body_name = "dotlessi"
        else:
            body_name = source_cmap.get(ord(starter))
        if body_name is None or body_name not in source["glyf"]:
            issues.append(f"cannot locate original body glyph for {ch!r}")
            continue
        try:
            expected_advance = source["hmtx"].metrics[body_name][0]
            actual_advance = output["hmtx"].metrics[output_name][0]
            if actual_advance != expected_advance:
                issues.append(
                    f"{ch!r} advance is {actual_advance}, expected original body advance "
                    f"{expected_advance} from {body_name}"
                )
            body_contours = contour_signatures(source, body_name)
            target_contours = contour_signatures(output, output_name)
            if any(target_contours[contour] < count for contour, count in body_contours.items()):
                issues.append(f"{ch!r} no longer contains the original {body_name} body outline")

            body_char = (
                "ı" if len(decomposition) > 1 and starter == "i" and "\u0323" not in decomposition[1:]
                else starter
            )
            expected_components = raster_components(str(output_path), body_char)
            for mark in decomposition[1:]:
                expected_components += raster_components(str(output_path), mark)
            if "\u031b" in decomposition[1:]:
                expected_components -= 1
            actual_components = raster_components(str(output_path), ch)
            if actual_components != expected_components:
                issues.append(
                    f"{ch!r} has {actual_components} ink groups, expected {expected_components}; "
                    "a vowel body, tone, breve, horn, or dot-below may collide or separate"
                )
        except Exception as exc:
            issues.append(f"could not verify original body for {ch!r}: {exc}")

    # NFD strings are shaped through the actual OpenType layout tables.
    try:
        font_data = output_path.read_bytes()
        hb_font = hb.Font(hb.Face(hb.Blob(font_data)))
        hb.ot_font_set_funcs(hb_font)
        hb_font.scale = (hb_font.face.upem, hb_font.face.upem)

        def shaped(text: str) -> list[int]:
            buf = hb.Buffer()
            buf.add_str(text)
            buf.direction = "ltr"
            buf.language = "vi"
            buf.guess_segment_properties()
            hb.shape(hb_font, buf)
            return [info.codepoint for info in buf.glyph_infos]

        for ch in vn_chars:
            nfd = unicodedata.normalize("NFD", ch)
            gids = shaped(nfd)
            if not gids or 0 in gids:
                issues.append(f"NFD shaping has .notdef for {ch!r} ({' '.join(f'U+{ord(c):04X}' for c in nfd)})")

        corpus = "Tiếng Việt có đủ dấu: Ă Â Ê Ô Ơ Ư Đ, ă â ê ô ơ ư đ. " \
                 "Tôi yêu tiếng Việt, trời mưa, đường phố và những điều tử tế."
        for label, text in (("NFC corpus", corpus), ("NFD corpus", unicodedata.normalize("NFD", corpus))):
            gids = shaped(text)
            if not gids or 0 in gids:
                issues.append(f"{label} shapes to .notdef glyphs")
    except Exception as exc:
        issues.append(f"HarfBuzz shaping failed: {exc}")

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True, help="Directory containing upstream Rethink Sans TTFs.")
    parser.add_argument("--package-dir", type=Path, required=True, help="Directory containing generated Rethink Sans VN TTFs.")
    args = parser.parse_args()

    expected = {f"RethinkSansVN-{style}.ttf" for style in STYLES}
    actual = {path.name for path in args.package_dir.glob("*.ttf")}
    extras = sorted(actual - expected)
    missing = sorted(expected - actual)
    if extras:
        print("FAIL unexpected TTF files: " + ", ".join(extras))
    failures = 0
    passed = 0

    for style in STYLES:
        issues = check_style(style, args.source_dir, args.package_dir)
        if issues:
            failures += 1
            print(f"FAIL {style}")
            for issue in issues:
                print(f"  - {issue}")
        else:
            passed += 1
            print(f"PASS {style}: original glyphs and metrics preserved; Vietnamese NFC/NFD shaping works")

    print(f"\n{passed}/{len(STYLES)} styles passed")
    return 1 if failures or extras else 0


if __name__ == "__main__":
    sys.exit(main())
