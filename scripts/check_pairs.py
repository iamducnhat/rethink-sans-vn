#!/usr/bin/env python3
"""Check the shaped ink of title-case, uppercase and lowercase letter pairs.
A candidate contains at least one accented Vietnamese letter or crossed D.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from build import OUTPUT
from spacing import candidates
from verify import drawn, intersect, read_hb, shape


def run_pairs(font):
    paths = {}
    count = 0
    hits = []
    for a, b in candidates():
        if not font.get_nominal_glyph(ord(a)) or not font.get_nominal_glyph(ord(b)):
            continue
        result = shape(font, a + b)
        if len(result) != 2:
            continue
        for ch in (a, b):
            if ch not in paths:
                paths[ch] = drawn(font, ch)
        p, q = paths[a], paths[b]
        x = result[0][1] + result[1][2] - result[0][2]
        y = result[1][3] - result[0][3]
        count += 1
        if q.bounds[0] + x >= p.bounds[2]:
            continue
        area = intersect(p, q.transform(translateX=x, translateY=y))
        if area > 0.05:
            hits.append((a + b, round(area, 2)))
    return count, hits


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    totals = Counter()
    problems = []
    for folder in ["static", "variable", "web"]:
        for f in sorted((OUTPUT / folder).glob("*")):
            if f.suffix not in (".woff2", ".ttf"):
                continue
            font = read_hb(f)
            weights = (
                [None] if folder == "static" else [400, 500, 535, 600, 640, 700, 745, 780, 800]
            )
            for weight in weights:
                if weight:
                    font.set_variations({"wght": weight})
                n, bad = run_pairs(font)
                totals["pair_checks"] += n
                totals["font_weight_combinations"] += 1
                totals["overlapping_pairs"] += len(bad)
                if bad:
                    problems.append([f.name, weight, bad[:10]])
            print(f.name, "done", flush=True)
    print(dict(totals))
    if problems:
        raise AssertionError(problems[:5])
    if args.report:
        args.report.write_text(json.dumps(dict(totals), indent=2) + "\n")


if __name__ == "__main__":
    main()
