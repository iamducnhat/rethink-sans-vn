#!/usr/bin/env python3
"""Assemble an offline release using only the documented files."""

import hashlib
import json
import re
from base64 import b64decode
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "dist"
NAME = "Rethink-Sans-VN-2.0"
TESTER = "Try-Rethink-Sans-VN.html"
STYLES = ("Regular", "Medium", "SemiBold", "Bold", "ExtraBold")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pack():
    files = {
        "OFL.txt": ROOT / "OFL.txt",
        "LICENSE-MIT.txt": ROOT / "scripts/LICENSE-MIT.txt",
        "INSTALL.txt": ROOT / "docs/INSTALL.txt",
        TESTER: ROOT / "docs/try.html",
        "sha256.json": ROOT / "fonts/sha256.json",
    }
    expected = set()
    for slant in ("", "Italic"):
        for weight in STYLES:
            style = "Italic" if slant and weight == "Regular" else weight + slant
            expected.add(f"static/RethinkSansVN2-{style}.ttf")
        name = "RethinkSansVN2" + ("-Italic" if slant else "")
        expected.update(
            (f"variable/{name}[wght].ttf", f"web/{name}[wght].woff2", f"web/{name}-vi.woff2")
        )
    manifest = json.loads(files["sha256.json"].read_text())
    if set(manifest) != expected:
        raise ValueError("The 16 release fonts do not match the expected filenames")
    for key, sha in manifest.items():
        p = ROOT / "fonts" / key
        if digest(p.read_bytes()) != sha:
            raise ValueError(f"Changed font: {key}")
        files[key] = p
    for suffix in ("", "-vi"):
        key = f"web/rethink-sans-vn{suffix}.css"
        p = ROOT / "fonts" / key
        links = re.findall(r'url\("\./([^"]+)"\)', p.read_text())
        if len(set(links)) != 2 or any("web/" + link not in manifest for link in links):
            raise ValueError(f"Broken stylesheet: {key}")
        files[key] = p
    page = files[TESTER].read_text()
    embedded = re.findall(r"data:font/woff2;base64,([A-Za-z0-9+/=]+)", page)
    wanted = {sha for key, sha in manifest.items() if key.endswith("[wght].woff2")}
    if {digest(b64decode(blob, validate=True)) for blob in embedded} != wanted or len(
        embedded
    ) != 2:
        raise ValueError("Run python scripts/make_preview.py to update the offline tester")
    DEST.mkdir(exist_ok=True)
    archive = DEST / (NAME + ".zip")
    with ZipFile(archive, "w") as z:
        for key, p in sorted(files.items()):
            entry = ZipInfo(NAME + "/" + key, date_time=(2026, 12, 29, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, p.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as z:
        if z.testzip() or len(z.namelist()) != len(files):
            raise ValueError("ZIP verification failed")
        for key, p in files.items():
            if z.read(NAME + "/" + key) != p.read_bytes():
                raise ValueError(f"Corrupt member: {key}")
    html = DEST / TESTER
    html.write_bytes(files[TESTER].read_bytes())
    checks = "".join(f"{digest(p.read_bytes())}  {p.name}\n" for p in (archive, html))
    (DEST / "SHA256SUMS").write_text(checks)
    print(checks, end="")


if __name__ == "__main__":
    pack()
