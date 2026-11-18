"""Extract Vietnamese accent outlines from a donor TrueType font.

The returned point coordinates stay in the donor font's own units. Ordinary
marks are taken directly from the final precomposed glyph. SVN-Poppins joins
the horn in ``ơ`` and ``ư`` to the letter outline, so those horns are isolated
with a TrueType-aware vector difference against the plain vowel.
"""

from __future__ import annotations

import unicodedata
from collections import Counter
from typing import TypeAlias

from fontTools.ttLib import TTFont


Point: TypeAlias = tuple[int, int, bool]
Contour: TypeAlias = list[Point]

_CORE_MARKS = {"\u0302", "\u0306", "\u031b"}
_TONE_MARKS = {"\u0300", "\u0301", "\u0303", "\u0309", "\u0323"}


def extract_accent_groups(font: TTFont, character: str) -> dict[str, list[Contour]]:
    """Return ``base`` and ``tone`` outlines for one Vietnamese vowel.

    ``base`` contains a breve, circumflex, or horn. ``tone`` contains an
    acute, grave, hook, tilde, or dot-below. Each point is an ``(x, y,
    on_curve)`` tuple in the donor font's absolute glyph coordinates.

    The plain vowel body is omitted. A joined horn is returned as an outline
    patch that follows the donor's true protruding shape and attachment edge.
    """
    if len(character) != 1:
        raise ValueError("character must be one Unicode code point")

    decomposition = unicodedata.normalize("NFD", character)
    plain_character = decomposition[0]
    marks = decomposition[1:]
    core_marks = [mark for mark in marks if mark in _CORE_MARKS]
    tone_marks = [mark for mark in marks if mark in _TONE_MARKS]

    plain_contours = _glyph_contours(font, plain_character)
    plain_bounds = _glyph_bounds(font, plain_character)
    accented_contours = _glyph_contours(font, character)
    accent_contours = _standalone_accents(accented_contours, plain_contours, plain_bounds)

    if "\u031b" in core_marks:
        base_accents = _joined_horn_patch(font, plain_character, character, plain_bounds)
        tone_accents = accent_contours if tone_marks else []
        return {"base": base_accents, "tone": tone_accents}

    if core_marks and tone_marks:
        if "\u0323" in tone_marks and accent_contours:
            tone_contour = min(accent_contours, key=_bounds_center_y)
            base_accents = [contour for contour in accent_contours if contour is not tone_contour]
            tone_accents = [tone_contour]
        elif accent_contours:
            tone_contour = max(accent_contours, key=_bounds_center_y)
            base_accents = [contour for contour in accent_contours if contour is not tone_contour]
            tone_accents = [tone_contour]
        else:
            base_accents = []
            tone_accents = []
    elif core_marks:
        base_accents = accent_contours
        tone_accents = []
    else:
        base_accents = []
        tone_accents = accent_contours

    return {"base": base_accents, "tone": tone_accents}


def _glyph_name(font: TTFont, character: str) -> str:
    glyph_name = font.getBestCmap().get(ord(character))
    if glyph_name is None:
        raise KeyError(f"donor font has no glyph for {character!r}")
    return glyph_name


def _glyph_contours(font: TTFont, character: str) -> list[Contour]:
    glyph = font["glyf"][_glyph_name(font, character)]
    coordinates, end_points, flags = glyph.getCoordinates(font["glyf"])
    contours: list[Contour] = []
    start = 0
    for end in end_points:
        contours.append(
            [
                (int(coordinates[index][0]), int(coordinates[index][1]), bool(flags[index] & 1))
                for index in range(start, end + 1)
            ]
        )
        start = end + 1
    return contours


def _glyph_bounds(font: TTFont, character: str) -> tuple[int, int, int, int]:
    glyph = font["glyf"][_glyph_name(font, character)]
    return int(glyph.xMin), int(glyph.yMin), int(glyph.xMax), int(glyph.yMax)


def _bounds(contour: Contour) -> tuple[int, int, int, int]:
    xs = [point[0] for point in contour]
    ys = [point[1] for point in contour]
    return min(xs), min(ys), max(xs), max(ys)


def _bounds_center_y(contour: Contour) -> float:
    bounds = _bounds(contour)
    return (bounds[1] + bounds[3]) / 2


def _standalone_accents(
    accented_contours: list[Contour],
    plain_contours: list[Contour],
    plain_bounds: tuple[int, int, int, int],
) -> list[Contour]:
    """Select small, newly added contours from the final precomposed glyph."""
    remaining = Counter(tuple(contour) for contour in plain_contours)
    additions: list[Contour] = []
    for contour in accented_contours:
        key = tuple(contour)
        if remaining[key]:
            remaining[key] -= 1
        else:
            additions.append(contour)

    plain_height = plain_bounds[3] - plain_bounds[1]
    maximum_mark_height = max(220, plain_height * 0.55)
    accents: list[Contour] = []

    for contour in additions:
        _, y_min, _, y_max = _bounds(contour)
        if y_max - y_min <= maximum_mark_height:
            accents.append(contour)
    return accents


def _joined_horn_patch(
    font: TTFont,
    plain_character: str,
    accented_character: str,
    plain_bounds: tuple[int, int, int, int],
) -> list[Contour]:
    """Isolate a joined horn with a vector difference of the final glyph."""
    from pathops import Path, PathOp, op

    glyph_set = font.getGlyphSet()
    plain_path = Path()
    glyph_set[_glyph_name(font, plain_character)].draw(plain_path.getPen())
    accented_path = Path()
    glyph_set[_glyph_name(font, accented_character)].draw(accented_path.getPen())
    additions = op(accented_path, plain_path, PathOp.DIFFERENCE, clockwise=True)

    # The horn joins the body near its top edge. Clipping at a small distance
    # below that junction removes tiny path-operation slivers that can follow
    # the body contour deep into the glyph, especially in thin and italic cuts.
    clip_bottom = plain_bounds[3] - 90
    clip_path = Path()
    clip_pen = clip_path.getPen()
    clip_pen.moveTo((plain_bounds[0] - 1000, clip_bottom))
    clip_pen.lineTo((plain_bounds[2] + 1000, clip_bottom))
    clip_pen.lineTo((plain_bounds[2] + 1000, plain_bounds[3] + 1000))
    clip_pen.lineTo((plain_bounds[0] - 1000, plain_bounds[3] + 1000))
    clip_pen.closePath()
    additions = op(additions, clip_path, PathOp.INTERSECTION, clockwise=True)

    components = [
        contour
        for contour in additions.contours
        if abs(contour.area) >= max(1.0, abs(additions.area) * 0.002)
    ]
    above = [
        contour
        for contour in components
        if contour.bounds[3] > plain_bounds[3] + 2
    ]
    if not above:
        raise ValueError(f"could not isolate joined horn for {accented_character!r}")

    # In a stacked glyph, the horn sits lower than its separate tone mark.
    horn = min(above, key=lambda contour: (contour.bounds[1] + contour.bounds[3]) / 2)
    return [_path_contour(horn)]


def _path_contour(path: object) -> Contour:
    """Convert a pathops contour back into TrueType on/off-curve points."""
    points: Contour = []
    for verb, coordinates in path.segments:
        if verb == "moveTo":
            points.append(_point(coordinates[0], True))
        elif verb == "lineTo":
            points.append(_point(coordinates[0], True))
        elif verb == "qCurveTo":
            if not coordinates:
                continue
            points.extend(_point(coordinate, False) for coordinate in coordinates[:-1])
            points.append(_point(coordinates[-1], True))
        elif verb == "closePath":
            continue
        else:
            raise ValueError(f"unexpected path command in TrueType accent: {verb}")
    return points


def _point(coordinate: tuple[float, float], on_curve: bool) -> Point:
    return round(coordinate[0]), round(coordinate[1]), on_curve
