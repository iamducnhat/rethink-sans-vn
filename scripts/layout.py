"""OpenType layout helpers retained from Rethink Sans VN 1.302.
Copyright (c) 2026 Rethink Sans VN contributors. See LICENSE-MIT.txt.
These helpers handle character composition and kerning only.
"""

import unicodedata as ud
from collections import defaultdict
from copy import copy
from itertools import permutations

from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import (
    buildAnchor,
    buildLigatureSubstSubtable,
    buildLookup,
    buildMarkRecord,
)
from fontTools.ttLib.tables import otTables


def extend_kerning(font, inherits):
    # Add both left/right class membership and exceptional glyph-to-glyph pairs.
    others = defaultdict(list)
    for new, old in inherits.items():
        others[old].append(new)
    gid = font.getGlyphID
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        for s in lookup.SubTable:
            if s.Format == 1:
                indexed = dict(zip(s.Coverage.glyphs, s.PairSet))
                for pair_set in indexed.values():
                    original = list(pair_set.PairValueRecord)
                    for rec in original:
                        for new in others.get(rec.SecondGlyph, ()):
                            dup = copy(rec)
                            dup.SecondGlyph = new
                            pair_set.PairValueRecord.append(dup)
                    pair_set.PairValueRecord.sort(key=lambda r: gid(r.SecondGlyph))
                    pair_set.PairValueCount = len(pair_set.PairValueRecord)
                for new, old in inherits.items():
                    if old in indexed:
                        indexed[new] = indexed[old]
                s.Coverage.glyphs = sorted(indexed, key=gid)
                s.PairSet = [indexed[n] for n in s.Coverage.glyphs]
                s.PairSetCount = len(s.PairSet)
            else:
                covered = set(s.Coverage.glyphs)
                for new, old in inherits.items():
                    if old in covered:
                        covered.add(new)
                    for cd in (s.ClassDef1, s.ClassDef2):
                        if old in cd.classDefs:
                            cd.classDefs[new] = cd.classDefs[old]
                s.Coverage.glyphs = sorted(covered, key=gid)


def mark_add(font, sub, name, x, y):
    records = dict(zip(sub.MarkCoverage.glyphs, sub.MarkArray.MarkRecord))
    records[name] = buildMarkRecord(0, buildAnchor(otRound(x), otRound(y)))
    font.getReverseGlyphMap(rebuild=True)
    sub.MarkCoverage.glyphs = sorted(records, key=font.getGlyphID)
    sub.MarkArray.MarkRecord = [records[g] for g in sub.MarkCoverage.glyphs]
    sub.MarkArray.MarkCount = len(records)


def normalize_gsub(font, cmap, characters):
    # Support shapers that present decomposed or partly composed characters to GSUB.
    rules = {}
    for c in characters:
        d = ud.normalize("NFD", c)
        if len(d) < 2:
            continue
        sequences = set()
        for marks in permutations(d[1:]):
            form = d[0] + "".join(marks)
            if ud.normalize("NFC", form) != c:
                continue
            sequences.add(tuple(form))
            for j in range(2, len(form)):
                prefix = ud.normalize("NFC", form[:j])
                if len(prefix) == 1:
                    sequences.add((prefix, *form[j:]))
        for seq in sorted(sequences):
            if all(ord(ch) in cmap for ch in seq):
                rules[tuple(cmap[ord(ch)] for ch in seq)] = cmap[ord(c)]
    sub = buildLigatureSubstSubtable(rules)
    gt = font["GSUB"].table
    # Run composition ahead of the original contextual mark reordering.
    for lookup in gt.LookupList.Lookup:
        for table in lookup.SubTable:
            stack = [table]
            while stack:
                obj = stack.pop()
                if isinstance(obj, otTables.SubstLookupRecord):
                    obj.LookupListIndex += 1
                if hasattr(obj, "iterSubTables"):
                    stack.extend(item.value for item in obj.iterSubTables())
    gt.LookupList.Lookup.insert(0, buildLookup([sub]))
    gt.LookupList.LookupCount = len(gt.LookupList.Lookup)
    for rec in gt.FeatureList.FeatureRecord:
        indexes = [idx + 1 for idx in rec.Feature.LookupListIndex]
        if rec.FeatureTag == "ccmp":
            indexes.insert(0, 0)
        rec.Feature.LookupListIndex = indexes
        rec.Feature.LookupCount = len(indexes)
