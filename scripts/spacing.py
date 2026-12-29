"""Kerning repairs for close Vietnamese pairs.

Measure the actual text shapes from the new font, including existing kerning.
Append a small delta in a separate lookup. The letter advances are unchanged.
"""

from io import BytesIO
from itertools import product
from string import ascii_letters

import pathops
import uharfbuzz as hb
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphsSubtable, buildValue
from fontTools.varLib.builder import buildVarData, buildVarDevTable, buildVarRegion
from letters import FORMS


def candidates():
    # Title case, all caps and normal running text, plus adjacent punctuation.
    alphabet = sorted(set(ascii_letters + "".join(FORMS)))
    punct = ".,:;!?“”‘’()/-"
    for a, b in product(alphabet + list(punct), repeat=2):
        if (a.isascii() or a in punct) and (b.isascii() or b in punct):
            continue
        if a.islower() and b.isupper():
            continue
        yield a, b


def optical_adjustments(font, buffer=21):
    data = BytesIO()
    font.save(data)
    f = hb.Font(hb.Face(data.getvalue()))
    cm = font.getBestCmap()
    paths = {}

    def path(c, gap):
        if (c, gap) not in paths:
            p = pathops.Path()
            f.draw_glyph_with_pen(f.get_nominal_glyph(ord(c)), p.getPen())
            edge = pathops.Path()
            edge.addPath(p)
            edge.stroke(gap * 2, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
            edge.convertConicsToQuads(0.2)
            paths[c, gap] = (p, edge, p.bounds)
        return paths[c, gap]

    def kern(a, b):
        buf = hb.Buffer()
        buf.add_str(a + b)
        buf.guess_segment_properties()
        buf.language = "vi"
        hb.shape(f, buf)
        pos = buf.glyph_positions
        if len(pos) != 2:
            return None
        return pos[0].x_advance + pos[1].x_offset - pos[0].x_offset

    result = {}
    for a, b in candidates():
        if ord(a) not in cm or ord(b) not in cm:
            continue
        # A compact heading needs extra room next to a horn, a capital
        # crossbar or a descending dot. Plain text stays very close to source.
        prominent = a in "ưừứửữựƯỪỨỬỮỰơờớởỡợƠỜỚỞỠỢỵTVYKk" or b in "ĩĨ"
        gap = 38 if prominent else buffer
        one, edge, box = path(a, gap)
        two, _, bbox = path(b, buffer)
        if box[3] + gap < bbox[1] or bbox[3] + gap < box[1]:
            continue
        adv = kern(a, b)
        if adv is None or adv + bbox[0] > box[2] + gap:
            continue

        def tight(dx, two=two, adv=adv, edge=edge, one=one):
            moved = two.transform(translateX=adv + dx)
            return any(
                pathops.op(p, moved, pathops.PathOp.INTERSECTION).area > 0.02 for p in (edge, one)
            )

        if not tight(0):
            continue
        lo, hi = 0, int(box[2] + gap - bbox[0] - adv) + 3
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if tight(mid):
                lo = mid
            else:
                hi = mid
        result[(cm[ord(a)], cm[ord(b)])] = hi + 1
    return result


def add_pairs(font, masters):
    values = {}
    keys = sorted(set().union(*[set(m) for m in masters]))
    if not keys:
        return
    variable = len(masters) > 1
    if variable:
        store = font["GDEF"].table.VarStore
        regions = store.VarRegionList
        indices = []
        for tent in [(0, 0.375, 0.5), (0.375, 0.5, 0.75), (0.5, 0.75, 1), (0.75, 1, 1)]:
            region = buildVarRegion({"wght": tent}, ["wght"])
            if region not in regions.Region:
                regions.Region.append(region)
            indices.append(regions.Region.index(region))
        regions.RegionCount = len(regions.Region)
        outer = len(store.VarData)
        vectors = {}
    for pair in keys:
        v = [m.get(pair, 0) for m in masters]
        record = {"XAdvance": v[0]}
        if variable:
            ds = tuple(x - v[0] for x in v[1:])
            inner = vectors.setdefault(ds, len(vectors))
            record["XAdvDevice"] = buildVarDevTable((outer << 16) | inner)
        values[pair] = buildValue(record), None
    if variable:
        store.VarData.append(buildVarData(indices, list(vectors.keys()), optimize=False))
        store.VarDataCount = len(store.VarData)
    gpos = font["GPOS"].table
    kern = next(rec.Feature for rec in gpos.FeatureList.FeatureRecord if rec.FeatureTag == "kern")
    sub = buildPairPosGlyphsSubtable(values, font.getReverseGlyphMap())
    kern.LookupListIndex.append(len(gpos.LookupList.Lookup))
    kern.LookupCount = len(kern.LookupListIndex)
    gpos.LookupList.Lookup.append(buildLookup([sub]))
    gpos.LookupList.LookupCount = len(gpos.LookupList.Lookup)
