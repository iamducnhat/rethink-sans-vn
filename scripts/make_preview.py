#!/usr/bin/env python3
"""Build a self-contained HTML type specimen, with no external requests."""

import re
from base64 import b64encode
from html import escape
from pathlib import Path

from postcard import out, postmark, stamp

ROOT = Path(__file__).resolve().parent.parent


def data(path):
    return b64encode(path.read_bytes()).decode("ascii")


def page(dest, compare=None):
    if compare is None:
        compare = ("", "", "")
    out.clear()
    stamp()
    postmark()
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="1114 35 512 515">'
        + "".join(out)
        + "</svg>"
    )
    html = (ROOT / "preview/index.html").read_text()
    values = {
        "CSS": (ROOT / "preview/page.css").read_text(),
        "JS": (ROOT / "preview/page.js").read_text(),
        "STAMP": svg,
        "UPRIGHT": data(ROOT / "fonts/web/RethinkSansVN2[wght].woff2"),
        "ITALIC": data(ROOT / "fonts/web/RethinkSansVN2-Italic[wght].woff2"),
        "LICENSE": escape((ROOT / "OFL.txt").read_text()),
        "TESTER_LICENSE": escape((ROOT / "scripts/LICENSE-MIT.txt").read_text()),
        "COMPARE_LINK": compare[0],
        "COMPARE_PANE": compare[1],
        "COMPARE_JS": compare[2],
    }
    for name, value in values.items():
        html = html.replace("@@" + name + "@@", value)
    assert not re.search(r"@@[A-Z_]+@@", html)
    dest.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    page(ROOT / "docs/try.html")
