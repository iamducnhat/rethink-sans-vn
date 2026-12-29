"""Vietnamese letter construction. All new contours live here.
Design units are thousandths of an em. The only source of outlines is the
OFL Rethink Sans family in upstream/. No installed font is opened.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import radians, tan
from unicodedata import normalize

from fontTools.misc.roundTools import otRound as rnd
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

GRAVE, ACUTE, HOOK, TILDE, DOT = "\u0300\u0301\u0309\u0303\u0323"
HAT, BOWL, HORN = "\u0302\u0306\u031b"
BASES = "aăâeêioôơuưyAĂÂEÊIOÔƠUƯY"
TONES = ["", GRAVE, ACUTE, HOOK, TILDE, DOT]
FORMS = tuple(normalize("NFC", c + t) for c in BASES for t in TONES) + ("đ", "Đ")
WEIGHTS = (400, 500, 600, 700, 800)
STYLES = ("Regular", "Medium", "SemiBold", "Bold", "ExtraBold")
assert len(set(FORMS)) == 146


def style_name(weight, italic):
    upright = STYLES[WEIGHTS.index(weight)]
    return ("" if upright == "Regular" else upright) + "Italic" if italic else upright


def subtable(font, below=False):
    # The project pins its sources. Fail explicitly if their anchor structure changes.
    s = font["GPOS"].table.LookupList.Lookup[4 if below else 6].SubTable[0]
    assert s.ClassCount == 1 and "a" in s.BaseCoverage.glyphs
    return s


def anchor(font, name, below=False):
    s = subtable(font, below)
    a = s.BaseArray.BaseRecord[s.BaseCoverage.glyphs.index(name)].BaseAnchor[0]
    return a.XCoordinate, a.YCoordinate


def composite(parts, overlap=False):
    out = Glyph()
    out.numberOfContours = -1
    out.components = []
    for i, (name, x, y) in enumerate(parts):
        comp = GlyphComponent()
        comp.glyphName, comp.x, comp.y = name, rnd(x), rnd(y)
        # Keep the original advance even if the underlying dotless i is narrower.
        comp.flags = 0x400 if i == 0 and overlap else 0
        out.components.append(comp)
    return out


def draw(instructions, skew=0):
    """A closed contour with lines (x,y) and quadratic segments (cx,cy,x,y)."""
    pen = TTGlyphPen(None)

    def xy(x, y):
        return rnd(x + y * skew), rnd(y)

    pen.moveTo(xy(*instructions[0]))
    for s in instructions[1:]:
        if len(s) == 2:
            pen.lineTo(xy(*s))
        else:
            pen.qCurveTo(xy(*s[:2]), xy(*s[2:]))
    pen.closePath()
    return pen.glyph()


@dataclass
class Design:
    font: object
    weight: int

    def __post_init__(self):
        self.idx = WEIGHTS.index(self.weight)
        self.skew = tan(radians(-self.font["post"].italicAngle))
        self.ink = self.n(0, 0.29, 0.51, 0.77, 1)
        self.cm = self.font.getBestCmap().copy()
        self.marks = {}
        self.letters = {}
        self.metric_from = {}
        self.fixed_width = {}
        self.pairs_from = {}
        self.unicode = {}
        self.plain_marks()
        self.horns()
        self.assemble()
        self.spacing_symbols()

    def n(self, *v):
        return v[self.idx]

    def mark(self, name, points):
        self.marks[name] = draw(points, self.skew)
        self.metric_from[name] = "gravecomb"

    def plain_marks(self):
        k = self.ink
        # A cut diagonal rather than a wedge. The short version has a steeper
        # angle to keep the spaces around a circumflex open at text sizes.
        for compact in (False, True):
            suffix = ".top" if compact else ""
            w = self.n(206, 216, 227, 238, 249) if compact else self.n(237, 247, 261, 270, 276)
            h = self.n(177, 185, 199, 210, 219) if compact else self.n(169, 182, 196, 207, 214)
            cut = (45 if compact else 37) + k * 24
            dy = (61 if compact else 69) + k * 22
            self.mark("vn.acute" + suffix, [(0, dy), (w - cut, h), (w, h - dy), (cut, 0)])
            self.mark("vn.grave" + suffix, [(0, h - dy), (cut, h), (w, dy), (w - cut, 0)])

        # A low chevron with square cut ends. The central counter keeps enough
        # air even when the two diagonals thicken at ExtraBold.
        r = self.n(167, 168, 172, 179, 182)
        h = self.n(165, 176, 187, 196, 199)
        self.hat_height = h
        inset, knee = 40 + 21 * k, 61 + 33 * k
        self.mark(
            "vn.hat",
            [(-r, knee), (0, h), (r, knee), (r - inset, 0), (0, 81 - 10 * k), (-r + inset, 0)],
        )

        # Breve with short upright shoulders and a broad, level floor.
        r = self.n(165, 167, 171, 178, 182)
        h = self.n(141, 144, 149, 155, 159)
        self.bowl_height = h
        inner, floor = 90 - 22 * k, 68 + 29 * k
        self.mark(
            "vn.breve",
            [
                (-r, h),
                (-inner, h),
                (-inner, floor, 0, floor),
                (inner, floor, inner, h),
                (r, h),
                (r, 0, 0, 0),
                (-r, 0, -r, h),
            ],
        )

        # The middle stroke of the tilde flows through its optical centre.
        # Short horizontal ends align with the terminals of the underlying a.
        r = self.n(167, 167, 172, 179, 182)
        h = self.n(125, 134, 142, 149, 154)
        stroke = 65 + 31 * k
        tail = 65 + 30 * k
        self.mark(
            "vn.tilde",
            [
                (-r, 0),
                (-r, h, -78, h),
                (-39, h, -2, (h + stroke) / 2),
                (42, stroke, 69, stroke),
                (r - tail, stroke, r - tail, h),
                (r, h),
                (r, 0, 78, 0),
                (37, 0, 1, (h - stroke) / 2),
                (-42, h - stroke, -69, h - stroke),
                (-r + tail, h - stroke, -r + tail, 0),
            ],
        )

        # Hỏi has a clear aperture and an angled lower terminal. It is not
        # a scaled question mark. Its lower end points back to the base.
        h = self.n(206, 217, 225, 230, 233)
        right, left = 88 + 14 * k, -83 - 14 * k
        self.mark(
            "vn.hook",
            [
                (left, h - 15),
                (left + 34, h, -16, h),
                (right, h, right, h - 84 - 15 * k),
                (right, 40 + 10 * k, -6, 0),
                (-47 - 9 * k, 48 + 17 * k),
                (14 - k * 12, 78 + 20 * k, 14 - k * 12, h - 93 - 11 * k),
                (14 - k * 12, h - 62 - 17 * k, -28, h - 62 - 17 * k),
                (-55 - k * 14, h - 62 - 17 * k, left, h - 77 - 16 * k),
            ],
        )

        # The dot is centred at the origin to make its italic placement explicit.
        rx = self.n(55, 65, 73, 84, 91)
        ry = self.n(56, 65, 73, 77, 81)
        a, b = 0.415, 0.710
        self.mark(
            "vn.dot",
            [
                (0, ry),
                (a * rx, ry, b * rx, b * ry),
                (rx, a * ry, rx, 0),
                (rx, -a * ry, b * rx, -b * ry),
                (a * rx, -ry, 0, -ry),
                (-a * rx, -ry, -b * rx, -b * ry),
                (-rx, -a * ry, -rx, 0),
                (-rx, a * ry, -b * rx, b * ry),
                (-a * rx, ry, 0, ry),
            ],
        )

    def shoulder(self, c, x, y):
        # Find a point and slope on the first quadratic on the upper right
        # quadrant of Rethink's o/O. Work in unsheared coordinates so a horn
        # flows off the actual italic shoulder as well as the roman one.
        pen = RecordingPen()
        self.font.getGlyphSet()[c].draw(pen)

        def local(point):
            px, py = point
            return px - x - self.skew * (py - y), py - y

        for (op, prev), (nxt, points) in zip(pen.value, pen.value[1:]):
            if op not in ("qCurveTo", "moveTo") or not prev or prev[-1][1] != y:
                continue
            if nxt != "qCurveTo" or points[0][0] <= prev[-1][0]:
                continue
            ax, ay = local(prev[-1])
            bx, by = local(points[0])
            cx, cy = local(points[1])
            if len(points) > 2:
                cx, cy = (bx + cx) / 2, (by + cy) / 2
            target = ax + (99 if c == "O" else 74)
            lo, hi = 0.0, 1.0
            for _ in range(13):
                t = (lo + hi) / 2
                qx = (1 - t) ** 2 * ax + 2 * t * (1 - t) * bx + t * t * cx
                if qx < target:
                    lo = t
                else:
                    hi = t
            qy = (1 - t) ** 2 * ay + 2 * t * (1 - t) * by + t * t * cy
            slope = ((1 - t) * (by - ay) + t * (cy - by)) / ((1 - t) * (bx - ax) + t * (cx - bx))
            # Start a single unit inside the shoulder, avoiding a hairline seam.
            return qx, qy - 1, slope
        raise ValueError("Unexpected shoulder in " + c)

    def horns(self):
        k = self.ink
        # A real, joined shoulder. Round and vertical shoulders need different
        # landings. Both end on a level cut with space left for a tone above.
        self.horn_at = {}
        for c in "oOuU":
            g = self.font["glyf"][c]
            upper = c.isupper()
            rounded = c in "oO"
            if rounded:
                # Anchor within the top quadrant of the oval. The x anchor uses
                # the face's own GPOS position so upright/italic share the join.
                ax, _ = anchor(self.font, c)
                x = ax + (154 if upper else 118) + 13 * k
                y = g.yMax
                r = (116 if upper else 114) + 35 * k
                t = 82 + 5 * k
                inner = r - (78 + 48 * k)
                sx, sy, slope = self.shoulder(c, x, y)
                control = sy + slope * (inner - sx)
                self.mark(
                    "vn.horn." + c,
                    [
                        (sx - 4, -47 - 29 * k),
                        (sx, sy),
                        (inner, control, inner, t),
                        (r, t),
                        (r, -49 - 32 * k, 0, -64 - 35 * k),
                    ],
                )
            else:
                x, y = g.xMax, g.yMax
                r = 79 - 4 * k
                t = 90 + 9 * k
                # Match the actual vertical stem in each of the four U shapes.
                top = sorted(xx for xx, yy in g.getCoordinates(self.font["glyf"])[0] if yy == y)
                stem = top[-1] - top[-2]
                inner = r - 0.93 * stem
                start = -stem + 9
                self.mark(
                    "vn.horn." + c,
                    [
                        (start, -23),
                        (start, 0),
                        (inner, 0, inner, t),
                        (r, t),
                        (r, -40 - 17 * k, -29, -62 - 16 * k),
                        (start, -62 - 16 * k),
                    ],
                )
            self.horn_at[c] = (rnd(x), y)

    def position(self, c, shape, tone):
        base = "dotlessi" if c == "i" else c
        tx, ty = anchor(self.font, base)
        k = self.ink
        start = self.n(44, 44, 40, 36, 32) if c.isupper() else self.n(60, 57, 55, 48, 42)
        items = []

        def above(mark, dx, dy):
            items.append(("vn." + mark, rnd(tx + dx + self.skew * dy), rnd(ty + dy)))

        if shape == HAT:
            above("hat", 0, start)
        elif shape == BOWL:
            start = self.n(44, 44, 40, 37, 33) if c.isupper() else self.n(60, 57, 54, 50, 47)
            above("breve", 0, start)
        elif shape == HORN:
            items.append(("vn.horn." + c, *self.horn_at[c]))
        if not tone:
            return items
        if tone == DOT:
            x, y = anchor(self.font, c, True)
            if c == "y":
                x += self.n(149, 157, 169, 189, 211) - (27 if self.skew else 0)
            y -= self.n(151, 161, 166, 166, 164)
            items.append(("vn.dot", rnd(x + y * self.skew), y))
            return items
        if shape == HAT:
            dy = start + 126 + 5 * k
            if tone == ACUTE:
                above("acute.top", 94 + 15 * k, dy)
            elif tone == GRAVE:
                above("grave.top", 4 + 27 * k, dy)
            elif tone == HOOK:
                above("hook", 150 + 42 * k, dy + 3)
            else:
                above("tilde", 0, start + self.hat_height + 29)
        elif shape == BOWL:
            dy = start + self.bowl_height
            if tone == ACUTE:
                above("acute.top", -60 - 18 * k, dy + 22)
            elif tone == GRAVE:
                above("grave.top", -139 - 24 * k, dy + 22)
            elif tone == HOOK:
                above("hook", 18, dy + 14)
            else:
                above("tilde", 0, dy + 35)
        else:
            dy = start + 10
            if tone == ACUTE:
                shift = {
                    "a": 34,
                    "e": 36,
                    "i": -1,
                    "o": 17,
                    "u": 35,
                    "y": 40,
                    "A": 29,
                    "E": 24,
                    "I": 5,
                    "O": 30,
                    "U": 45,
                    "Y": 38,
                }[c]
                above("acute", shift - self.n(118, 123, 130, 135, 138), dy)
            elif tone == GRAVE:
                shift = {
                    "a": -15,
                    "e": -14,
                    "i": -5,
                    "o": -18,
                    "u": -29,
                    "y": -26,
                    "A": -30,
                    "E": -23,
                    "I": -5,
                    "O": -33,
                    "U": -36,
                    "Y": -40,
                }[c]
                above("grave", shift - self.n(118, 123, 130, 135, 138), dy)
            elif tone == HOOK:
                above("hook", 9 if c in "iI" else 29, dy)
            else:
                if shape == HORN and c == "o":
                    above("tilde", -13 - 12 * k, dy + 13 + 10 * k)
                elif shape == HORN and c == "u":
                    above("tilde", -14 * k, dy + 6 * k)
                else:
                    above("tilde", 0, dy)
        return items

    def assemble(self):
        for ch in FORMS:
            decomp = normalize("NFD", ch)
            if len(decomp) < 2:
                continue
            c = decomp[0]
            shape = next((m for m in decomp if m in (BOWL, HAT, HORN)), "")
            tone = next((m for m in decomp if m in TONES), "")
            body = "dotlessi" if c == "i" and tone != DOT else c
            parts = [(body, 0, 0), *self.position(c, shape, tone)]
            name = self.cm.get(ord(ch), f"uni{ord(ch):04X}")
            self.unicode[ord(ch)] = name
            self.letters[name] = composite(parts, shape == HORN)
            self.metric_from[name] = self.cm.get(ord(ch), body)
            if ord(ch) not in self.cm:
                acute = self.cm.get(ord(normalize("NFC", c + ACUTE)), body)
                self.pairs_from[name] = body if tone == DOT else acute
        # Vietnamese dong. A ruled d-croat preserves the same tabular width
        # as the existing letter and stays clear of the base at heavy weights.
        stroke = self.n(64, 76, 84, 97, 106)
        left = self.n(49, 40, 36, 29, 25)
        if self.skew:
            left -= 26
        right = self.font["hmtx"]["dcroat"][0] - self.n(66, 57, 52, 40, 26)
        self.mark("vn.currencyBar", [(left, 0), (right, 0), (right, -stroke), (left, -stroke)])
        self.letters["uni20AB"] = composite([("dcroat", 0, 0), ("vn.currencyBar", 0, -76)])
        self.unicode[0x20AB] = "uni20AB"
        self.metric_from["uni20AB"] = "dcroat"
        # Decomposed sequences are composed with ccmp. Supply real zero-advance
        # glyphs for the combining characters also missing from upstream.
        for c, part, x, y in (
            (DOT, "dot", 0, -157),
            (HOOK, "hook", 21, 65),
            (HORN, "horn.u", -59, 0),
        ):
            name = f"uni{ord(c):04X}"
            self.unicode[ord(c)] = name
            self.letters[name] = composite([("vn." + part, x, y)])
            self.metric_from[name] = "gravecomb"

    def spacing_symbols(self):
        # Spacing accents and combining accents have distinct keyboard
        # semantics. Keep the 13 spacing glyphs at half an em in all masters.
        for ch in "\u0060¨¯´¸ˆˇ˘˙˚˛˜˝":
            name = self.cm[ord(ch)]
            old = self.font["glyf"][name]
            assert old.isComposite() and len(old.components) == 1
            part = old.components[0]
            delta = 250 - (old.xMin + old.xMax) / 2 + self.skew * 17
            self.letters[name] = composite([(part.glyphName, part.x + delta, part.y)])
            self.fixed_width[name] = 500
            self.metric_from[name] = "gravecomb"

        # A companion to the capital pi in the source. The left leg follows
        # the curve of n. The small outward kick balances the flat top.
        stem = self.n(79, 100, 123, 148, 171)
        rail = self.n(70, 85, 97, 110, 124)
        gap = 143 - 41 * self.ink
        l = 310 - gap / 2 - stem
        r = 310 + gap / 2
        y = 496 - rail
        self.mark(
            "pi",
            [
                (28, 496),
                (592, 496),
                (592, y),
                (r + stem, y),
                (r + stem, 124),
                (r + stem, rail, 556, rail),
                (584, rail),
                (584, 0),
                (539, 0),
                (r, 0, r, 132),
                (r, y),
                (l + stem, y),
                (l + stem, 216, l + stem - 26, 0),
                (l - 30, 0),
                (l, 202, l, y),
                (28, y),
            ],
        )
        self.fixed_width["pi"] = 620
        self.unicode[0x03C0] = "pi"
