#!/usr/bin/env python3
"""Sanitize and actually shape every Vietnamese form. Optional local comparison
uses only reference metrics and plain Latin letters. It never copies a font."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from io import BytesIO
from itertools import pairwise, permutations
from pathlib import Path
from unicodedata import normalize

import ots
import pathops
import uharfbuzz as hb
from build import OUTPUT, check_sources
from fontTools.ttLib import TTFont
from letters import FORMS, HORN, WEIGHTS, style_name

SAMPLE = [
    "Nguyễn Đức Nhật · Phần mềm và truyện chữ",
    "Chỉnh sửa công việc · Tiến độ dự án · 12/18 việc đã xong",
    "Một chiếc thuyền giấy trôi giữa những vệt đèn trên sông.",
    "Tưởng tượng, hưởng ứng, chữ nghĩa, hươu, nước, sữa, kỹ sư.",
    "ĐĂNG NHẬP · NHỮNG ĐIỀU KHÔNG THỂ BỎ LỠ · TUỔI MƯỜI BẢY",
    "Ở Đắk Lắk, chị ngồi xuống, cởi chiếc áo khoác ướt sũng.",
    "Bảo, Huyền, Ánh, Vũ, Thuỵ, Quỳnh, Tuấn và Phương",
    "VỀ NHÀ • Tỷ lệ 78% • 99.000 ₫ • Thành viên",
    "An unusually quiet afternoon. 2026 – 2027 · Wa Yo AV Ta Tư Vũ",
]
PAIRS = """ươ ưỡ ướng ửi ưu sữa tưởng ngược đường những phưởng quyền thuyết lập thẳng
ẤY khởi nguồn QUYỀN NGUYỄN TƯỞNG CỨU NGƯỜI SỬA SỮA người người Ảnh ưa ứt ựu ưới ưa
được ưn ƯƠ ƯỚ ƯỜ ƯỞ ƯỠ ƯỢ ức ưỡn cười lưỡi sưởi lướt bưu hử ly kỳ sự tự nhịp nghỉ ngơi
thử xức nước chứng cứ hương đường hướng bên kia bữa trưa quận ướt ứt thở trời tình yêu
Giữ nguyên. Chỗ trống, viết tiếp. Từ Tết Ất Tỵ, Ở ĐÂY CÓ NGƯỜI ĐỢI. ĐIỀU ƯỚC THỨ BẢY."""


def forms(ch):
    nfd = normalize("NFD", ch)
    all_forms = {ch, nfd}
    for order in permutations(nfd[1:]):
        s = nfd[0] + "".join(order)
        if normalize("NFC", s) == ch:
            all_forms.add(s)
            for j in range(2, len(s)):
                all_forms.add(normalize("NFC", s[:j]) + s[j:])
    return sorted(all_forms)


SEQUENCES = {c: forms(c) for c in FORMS}


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = "vi"
    hb.shape(font, buf)
    return tuple(
        (g.codepoint, p.x_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    )


def read_hb(path):
    if path.suffix == ".woff2":
        f = TTFont(path, recalcTimestamp=False)
        f.flavor = None
        out = BytesIO()
        f.save(out)
        raw = out.getvalue()
    else:
        raw = path.read_bytes()
    return hb.Font(hb.Face(raw))


def drawn(font, ch):
    path = pathops.Path()
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord(ch)), path.getPen())
    return path


def intersect(a, b):
    x, y, x1, y1 = a.bounds
    u, v, u1, v1 = b.bounds
    if x1 <= u or u1 <= x or y1 <= v or v1 <= y:
        return 0
    return pathops.op(a, b, pathops.PathOp.INTERSECTION).area


def expanded(a, r):
    edge = pathops.Path()
    edge.addPath(a)
    edge.stroke(r * 2, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    edge.convertConicsToQuads(0.2)
    return edge


def geometry(f, ch, margin):
    raw = normalize("NFD", ch)
    if len(raw) == 1:
        return []
    parts = list(drawn(f, ch).contours)
    count = len(raw) - 1
    base = pathops.Path()
    for part in parts[:-count]:
        base.addPath(part)
    marks = parts[-count:]
    issues = []
    for i, m in enumerate(marks):
        if not m.clockwise or m.area < 1000:
            issues.append("orientation")
        contact = intersect(base, m)
        if i == 0 and HORN in raw:
            if contact < 300:
                issues.append("detached horn")
        elif contact > 0.01:
            issues.append("body collision")
        elif margin and intersect(expanded(m, margin), base) > 0.01:
            issues.append("body clearance")
        if i:
            if intersect(marks[0], m) > 0.01:
                issues.append("mark collision")
            elif margin and intersect(expanded(m, margin), marks[0]) > 0.01:
                issues.append("mark clearance")
        if m.bounds[3] > 1160 or m.bounds[1] < -310:
            issues.append("clipping")
    return issues


def words(f):
    paths = {}
    bad = set()
    for word in PAIRS.split():
        runs = shape(f, word)
        for a, b in pairwise(runs):
            for glyph in [a[0], b[0]]:
                if glyph not in paths:
                    p = pathops.Path()
                    f.draw_glyph_with_pen(glyph, p.getPen())
                    paths[glyph] = p
            other = paths[b[0]].transform(translateX=a[1] + b[2] - a[2], translateY=b[3] - a[3])
            if intersect(paths[a[0]], other) > 0.5:
                bad.add(word)
    return sorted(bad)


def compare_local(path, ref):
    f = TTFont(path)
    original = TTFont(ref)
    assert original["name"].getDebugName(5).startswith("Version 1.302")
    a, b = read_hb(path), read_hb(ref)
    for ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
        assert f["glyf"][ch].getCoordinates(f["glyf"]) == original["glyf"][ch].getCoordinates(
            original["glyf"]
        ), ch
    errors = [ch for ch in FORMS if shape(a, ch)[0][1] != shape(b, ch)[0][1]]
    assert not errors, (path.name, errors)
    # Our additional kerning lookup can add a few units to avoid collisions.
    # The underlying advances and all inherited kerning must remain unchanged.
    old = TTFont(path)
    gpos = old["GPOS"].table
    feature = next(r.Feature for r in gpos.FeatureList.FeatureRecord if r.FeatureTag == "kern")
    assert feature.LookupListIndex[-1] == len(gpos.LookupList.Lookup) - 1
    feature.LookupListIndex.pop()
    feature.LookupCount -= 1
    data = BytesIO()
    old.save(data)
    original_spacing = hb.Font(hb.Face(data.getvalue()))
    for s in SAMPLE:
        if "₫" in s:
            continue
        assert [x[1:] for x in shape(original_spacing, s)] == [x[1:] for x in shape(b, s)]
        assert all(new[1] >= src[1] for new, src in zip(shape(a, s), shape(b, s), strict=True))


def verify(local=None, full=False, margin=0, exploratory=False):
    check_sources()
    manifest = json.loads((OUTPUT / "sha256.json").read_text())
    assert len(manifest) == 16
    counts = Counter()
    pitfalls = Counter()
    psnames = set()
    for leaf, hashval in manifest.items():
        file = OUTPUT / leaf
        assert hashlib.sha256(file.read_bytes()).hexdigest() == hashval
        result = ots.sanitize(str(file), capture_output=True)
        assert result.returncode == 0 and not result.stderr, (file, result.stderr)
        counts["sanitized_binaries"] += 1
        t = TTFont(file)
        if file.suffix == ".ttf":
            ps = t["name"].getDebugName(6)
            assert ps not in psnames
            psnames.add(ps)
        assert t["name"].getDebugName(5) == "Version 2.000"
        assert all("Poppins" not in n.toUnicode() for n in t["name"].names)
        assert all(
            ord(c) in t.getBestCmap()
            for c in (*FORMS, *"\u0300\u0301\u0302\u0303\u0306\u0309\u031b\u0323")
        )
        hbfont = read_hb(file)
        assert all(hbfont.get_nominal_glyph(ord(c)) for c in ("π", "₫"))
        variable = "fvar" in t
        it = "Italic" in file.name
        if not variable and local:
            compare_local(file, local / file.name.replace("VN2-", "VN-"))
            counts["matched_reference_styles"] += 1
        weights = [t["OS/2"].usWeightClass]
        if variable:
            assert (t["fvar"].axes[0].minValue, t["fvar"].axes[0].maxValue) == (400, 800)
            weights = range(400, 801) if full else sorted({*range(400, 801, 25), 535, 640, 745})
        for w in weights:
            if variable:
                hbfont.set_variations({"wght": w})
            assert shape(hbfont, " ")[0][1] == shape(hbfont, "\u00a0")[0][1]
            for spacing in "\u0060¨¯´¸ˆˇ˘˙˚˛˜˝":
                if ord(spacing) in t.getBestCmap():
                    assert shape(hbfont, spacing)[0][1] == 500, (spacing, leaf, w)
            counts["font_weight_combinations"] += 1
            if variable and w in WEIGHTS:
                source = read_hb(
                    OUTPUT / "static" / ("RethinkSansVN2-" + style_name(w, it) + ".ttf")
                )
                widths = [ch for ch in FORMS if shape(hbfont, ch)[0][1] != shape(source, ch)[0][1]]
                assert not widths, (leaf, w, widths)
                counts["matched_variable_instances"] += 1
            for ch, variants in SEQUENCES.items():
                nominal = hbfont.get_nominal_glyph(ord(ch))
                assert nominal, (file, ch)
                a = shape(hbfont, ch)
                assert len(a) == 1 and a[0][0] == nominal, (file, ch, a)
                for form in variants:
                    assert shape(hbfont, form) == a, (file, ch, form)
                    counts["normalized_sequences"] += 1
                for issue in geometry(hbfont, ch, margin):
                    pitfalls[(issue, "it" if it else "up", ch)] += 1
                counts["checked_letters"] += 1
            for s in SAMPLE:
                seq = shape(hbfont, s)
                assert seq == shape(hbfont, normalize("NFD", s))
                assert all(g[0] for g in seq), (s, file)
            for word in words(hbfont):
                pitfalls[("pair", "it" if it else "up", word)] += 1
        print(leaf, len(weights), flush=True)
    print(dict(counts))
    if pitfalls:
        print("Problems", len(pitfalls), pitfalls.most_common(90))
        if not exploratory:
            raise AssertionError("Geometry review required")
    return dict(counts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", type=Path)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--margin", type=int, default=0)
    ap.add_argument("--explore", action="store_true")
    ap.add_argument("--report", type=Path)
    p = ap.parse_args()
    counts = verify(p.local, p.full, p.margin, p.explore)
    if p.report and not p.explore:
        p.report.write_text(json.dumps(counts, indent=2) + "\n")
