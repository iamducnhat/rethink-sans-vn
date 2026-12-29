#!/usr/bin/env python3
"""Build static TTFs and variable TrueType / WOFF2 from pinned sources, offline."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fontTools import subset
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.varLib.models import normalizeValue, piecewiseLinearMap
from layout import extend_kerning, mark_add, normalize_gsub
from letters import FORMS, WEIGHTS, Design, style_name, subtable
from spacing import add_pairs, optical_adjustments

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "upstream"
OUTPUT = ROOT / "fonts"
DATE = 3881347200  # stable OpenType LONGDATETIME in the release year
CREDIT = "Copyright 2026 Nguyen Duc Nhat (Vietnamese additions to Rethink Sans VN 2)"
FAMILY = "Rethink Sans VN 2"
PS = "RethinkSansVN2"
VERSION = "2.000"


def check_sources():
    manifest = json.loads((SOURCE / "sha256.json").read_text())
    assert len(manifest) == 13
    for path, digest in manifest.items():
        if hashlib.sha256((SOURCE / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected upstream file: {path}")


def rename(f, italic):
    variable = "fvar" in f
    name = f["name"]
    family = FAMILY + (" VF" if variable else "")
    prefix = PS + ("VF" if variable else "")
    style = style_name(f["OS/2"].usWeightClass, italic)
    fullstyle = style.replace("Italic", " Italic").strip()
    weight = style.removesuffix("Italic") or "Regular"
    link_weight = "Bold" if weight == "Bold" else "Regular"
    link_family = family if weight in ("Regular", "Bold") else family + " " + weight
    link_style = (
        ("Bold Italic" if italic else "Bold")
        if link_weight == "Bold"
        else ("Italic" if italic else "Regular")
    )
    postscript = prefix + "-" + style
    records = {
        0: name.getDebugName(0).strip() + "\n" + CREDIT,
        1: link_family,
        2: link_style,
        3: VERSION + ";RNVN;" + postscript,
        4: family + " " + fullstyle,
        5: "Version " + VERSION,
        6: postscript,
        8: "Rethink Sans VN contributors",
        9: name.getDebugName(9).rstrip(".") + ", Vietnamese extension by Nguyen Duc Nhat",
        10: "Rethink Sans with Vietnamese marks and precomposed letters. Built from the OFL Rethink Sans family.",
        16: family,
        17: fullstyle,
    }
    if variable:
        records[25] = prefix
        for i in f["fvar"].instances:
            ps = style_name(int(i.coordinates["wght"]), italic)
            records[i.postscriptNameID] = prefix + "-" + ps
    for idx, value in records.items():
        name.removeNames(nameID=idx)
        name.setName(value, idx, 3, 1, 0x409)
    # Explicit RIBBI bits fix inconsistent legacy links in some of the
    # upstream non-regular italics. Typographic family links are in 16 / 17.
    f["head"].macStyle = int(link_weight == "Bold") + 2 * int(italic)
    f["head"].fontRevision = float(VERSION)
    f["head"].modified = DATE
    o = f["OS/2"]
    o.fsSelection = (
        (o.fsSelection & ~(1 | 32 | 64))
        | int(italic)
        | (32 if link_weight == "Bold" else 0)
        | (64 if link_weight == "Regular" and not italic else 0)
    )
    o.ulCodePageRange1 |= 1 << 8
    o.recalcUnicodeRanges(f)
    o.recalcAvgCharWidth(f)
    # Keep the line metrics. Windows clipping bounds must include stacked
    # capitals in every instance, even when the weight changes after layout.
    o.usWinAscent = max(o.usWinAscent, 1160)
    o.usWinDescent = max(o.usWinDescent, 310)
    o.sTypoAscender = f["hhea"].ascent = 992
    o.sTypoDescender = f["hhea"].descent = -310
    # The source has a one-unit line-height drift at ExtraBold. Keep the
    # strikeout variation, but let line metrics stay fixed while animating.
    if "MVAR" in f:
        m = f["MVAR"].table
        m.ValueRecord = [
            v for v in m.ValueRecord if v.ValueTag not in ("hasc", "hdsc", "hcla", "hcld")
        ]
        m.ValueRecordCount = len(m.ValueRecord)
    sp, nbsp = f.getBestCmap()[32], f.getBestCmap()[160]
    f["hmtx"][nbsp] = f["hmtx"][sp]
    if variable:
        f["gvar"].variations[nbsp] = f["gvar"].variations[sp]
        adv = f["HVAR"].table.AdvWidthMap.mapping
        adv[nbsp] = adv[sp]
    else:
        axes = [
            {
                "tag": "wght",
                "name": "Weight",
                "values": [
                    {
                        "value": o.usWeightClass,
                        "name": weight,
                        "flags": 2 if o.usWeightClass == 400 else 0,
                    }
                ],
            },
            {
                "tag": "ital",
                "name": "Italic",
                "values": [
                    dict(
                        value=int(italic),
                        name="Italic" if italic else "Roman",
                        flags=0 if italic else 2,
                        **({} if italic else {"linkedValue": 1}),
                    )
                ],
            },
        ]
        buildStatTable(f, axes, elidedFallbackName="Regular", macNames=False)
    alt = otTables.FeatureParamsStylisticSet()
    alt.Version = 0
    alt.UINameID = name.addName("Alternate registered sign", platforms=((3, 1, 0x409),))
    for rec in f["GSUB"].table.FeatureList.FeatureRecord:
        if rec.FeatureTag == "ss01":
            rec.Feature.FeatureParams = alt


def prepare(f):
    # Resolve all glyph-ID based data before extending the order.
    for key in ("glyf", "post", "cmap", "hmtx", "GSUB", "GPOS", "GDEF", "HVAR", "gvar"):
        if key in f:
            f[key]


def install(f, d):
    glyf = f["glyf"]
    metrics = f["hmtx"].metrics
    widths = {n: d.fixed_width.get(n, metrics[ref][0]) for n, ref in d.metric_from.items()}
    glyphs = {**d.marks, **d.letters}
    original = f.getGlyphOrder()[:]
    for n, g in glyphs.items():
        glyf[n] = g
        g.recalcBounds(glyf)
        metrics[n] = widths[n], g.xMin
    f.setGlyphOrder(original + [n for n in glyphs if n not in original])
    f.getReverseGlyphMap(rebuild=True)
    for sub in f["cmap"].tables:
        if sub.isUnicode() and sub.format in (4, 12):
            sub.cmap.update(d.unicode)
    gdef = f["GDEF"].table.GlyphClassDef.classDefs
    for cp, n in d.unicode.items():
        gdef[n] = 3 if 0x300 <= cp <= 0x36F else 1
    mark_add(f, subtable(f, True), "uni0323", 0, 0)
    mark_add(f, subtable(f), "uni0309", 0, 0)
    normalize_gsub(f, f.getBestCmap(), FORMS)
    extend_kerning(f, d.pairs_from)


def points(d, name):
    g = d.marks.get(name) or d.letters[name]
    if g.isComposite():
        xy = [(c.x, c.y) for c in g.components]
    else:
        xy = list(g.coordinates)
    width = d.fixed_width.get(name, d.font["hmtx"][d.metric_from[name]][0])
    # All new glyphs have left sidebearing == xMin. Four phantom points
    # carry horizontal advances for renderers which do not consume HVAR.
    return xy + [(0, 0), (width, 0), (0, 0), (0, 0)]


def add_variations(f, designs):
    d = designs[0]
    axis = f["fvar"].axes[0]
    lim = (axis.minValue, axis.defaultValue, axis.maxValue)
    avar = f["avar"].segments[axis.axisTag]
    knots = [piecewiseLinearMap(normalizeValue(w, lim), avar) for w in WEIGHTS]
    assert knots == [0, 0.375, 0.5, 0.75, 1]
    var = f["gvar"].variations
    advances = f["HVAR"].table.AdvWidthMap.mapping
    for n, ref in d.metric_from.items():
        advances[n] = advances[ref]
        original = points(d, n)
        values = []
        for i, m in enumerate(designs[1:], start=1):
            inst = points(m, n)
            if n in d.marks:
                assert list(d.marks[n].flags) == list(m.marks[n].flags), n
            else:
                assert [c.glyphName for c in d.letters[n].components] == [
                    c.glyphName for c in m.letters[n].components
                ], n
            deltas = [(x - bx, y - by) for (x, y), (bx, by) in zip(inst, original, strict=True)]
            if any(dx or dy for dx, dy in deltas):
                tent = (knots[i - 1], knots[i], knots[min(i + 1, len(knots) - 1)])
                values.append(TupleVariation({"wght": tent}, deltas))
        var[n] = values


def write_ttf(f, target, web=False):
    f.recalcTimestamp = False
    target.parent.mkdir(exist_ok=True, parents=True)
    f.save(target)
    if web:
        w = TTFont(target, recalcTimestamp=False)
        (OUTPUT / "web").mkdir(exist_ok=True)
        w.flavor = "woff2"
        w.save(OUTPUT / "web" / (target.stem + ".woff2"))
        # Small sites can serve the Latin-1 + Vietnamese file by itself.
        # Keep the full layout features and the license metadata in both.
        extra = "".join(FORMS) + (
            "€₫ŒœŸŠšŽžπ™…–—†‡•“”‘’‰←↑→↓−≈∞≤≥≠‹›‚„⁄\u0300\u0301\u0302\u0303\u0306\u0309\u031b\u0323"
        )
        opt = subset.Options()
        opt.layout_features = ["*"]
        opt.name_IDs = ["*"]
        opt.name_languages = ["*"]
        opt.notdef_outline = True
        opt.recalc_timestamp = False
        compact = subset.Subsetter(options=opt)
        compact.populate(unicodes=set(range(256)) | set(map(ord, extra)))
        compact.subset(w)
        w["OS/2"].recalcAvgCharWidth(w)
        w.save(OUTPUT / "web" / (target.stem.replace("[wght]", "-vi") + ".woff2"))
    return target


def build_static(weight, italic):
    st = style_name(weight, italic)
    f = TTFont(SOURCE / "static" / ("RethinkSans-" + st + ".ttf"), recalcTimestamp=False)
    prepare(f)
    d = Design(f, weight)
    install(f, d)
    rename(f, italic)
    pairs = optical_adjustments(f)
    add_pairs(f, [pairs])
    out = write_ttf(f, OUTPUT / "static" / (PS + "-" + st + ".ttf"))
    return out, pairs


def build_variable(italic, pairs):
    kind = "-Italic" if italic else ""
    f = TTFont(SOURCE / ("RethinkSans" + kind + "[wght].ttf"), recalcTimestamp=False)
    prepare(f)
    ds = [Design(instantiateVariableFont(f, {"wght": w}, inplace=False), w) for w in WEIGHTS]
    install(f, ds[0])
    add_variations(f, ds)
    add_pairs(f, pairs)
    rename(f, italic)
    return write_ttf(f, OUTPUT / "variable" / (PS + kind + "[wght].ttf"), web=True)


def main():
    check_sources()
    for italic in (False, True):
        profiles = []
        for w in WEIGHTS:
            path, pairs = build_static(w, italic)
            profiles.append(pairs)
            print(str(path.relative_to(ROOT)), len(pairs), "pairs", flush=True)
        print(str(build_variable(italic, profiles).relative_to(ROOT)), flush=True)
    manifest = {
        str(p.relative_to(OUTPUT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(OUTPUT.glob("*/*"))
        if p.suffix in (".ttf", ".woff2")
    }
    assert len(manifest) == 16
    (OUTPUT / "sha256.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
