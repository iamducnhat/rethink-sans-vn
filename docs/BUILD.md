# Building Rethink Sans VN 2.0

## Source

[The upstream commit](https://github.com/hans-thiessen/Rethink-Sans/tree/4cc429620de29698ac28865d80324e0de354ea8f) supplies five static weights with matching italics and two variable fonts. The local copies and their license are in [upstream](../upstream). The builder checks [13 input hashes](../upstream/sha256.json) before opening the fonts.

[letters.py](../scripts/letters.py) draws the new marks, joins the horns to the contours of o, O, u and U and places the tones at each weight. [layout.py](../scripts/layout.py) extends the original kerning and adds composition rules. [spacing.py](../scripts/spacing.py) measures adjacent outlines after shaping and adds spacing where letters would touch. Version 2.0 takes no outlines or font files from the 1.302 build.

## Build and verify

Run from the repository root. These commands were tested with CPython 3.14 on macOS. After installing the dependencies, the font build and checks run offline.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/build.py
python scripts/verify.py --full --margin 20
python scripts/check_pairs.py
git diff --exit-code -- fonts/sha256.json
```

The build writes a [SHA-256 manifest](../fonts/sha256.json) for all 16 font files. To run a shorter development check, omit `--full`. On macOS, `swift scripts/check-macos.swift` shapes each sample in Core Text without installing a font.

Optional comparison with an existing installation of all ten 1.302 styles is available through `python scripts/verify.py --local /path/to/your/fonts`. The comparison reads the reference only during testing. It checks all 52 unaccented Latin outlines, advances for the 146 Vietnamese forms and inherited kerning on sample strings. Rebuilding without that folder is the normal workflow.

## Specimen and release

```sh
python scripts/make_preview.py
python scripts/package.py
```

The tester embeds the two full web fonts, the license and vector artwork. Open `docs/try.html` locally to edit the postcard, switch samples or test the italic. The package script verifies the hashes before assembling the ZIP in `dist/`. To redraw [the README postcard](long-bien.png), install `rsvg-convert` from librsvg and run `python scripts/postcard.py`.

## What was tested for 2.000

| Check | Coverage |
| --- | --- |
| [Font validation and shaping](../proofs/verification.json) | OpenType Sanitizer on 16 binaries. HarfBuzz compared 951,904 sequences, including decomposed and partially composed input. The full run steps through every integer weight from 400 through 800. |
| [Pair spacing](../proofs/pairs.json) | 1,770,944 shaped pairs at 64 font and weight combinations. No ink overlap above the test tolerance. This is a defined set of Vietnamese letters and neighboring punctuation with default spacing. |
| [Core Text](../proofs/core-text.txt) | 2,990 comparisons of NFC and NFD text at 13 sizes, with checks for unexpected fallback. |
| [Reference comparison](../proofs/verification.json) | Ten matching styles for the reference tests described above. The new accents and optical spacing are intentional differences. |

The offline FontBakery 1.1.0 Universal profile produced no failures or errors. For the ten static TTFs it reported 765 passes, 20 warnings and 347 skips. For the two variable TTFs it reported 195 passes, two warnings and 39 skips. The contour-count warnings include joined horns built with overlapping components and inherited glyphs such as the ogoneks. The remaining warnings concern incomplete caret positions for inherited substitutions such as arrows and the Rethink wordmark. Network checks were disabled. This run did not include vendor-specific profiles.

```sh
fontbakery check-universal --skip-network --succinct -l WARN fonts/static/*.ttf
fontbakery check-universal --skip-network --succinct -l WARN fonts/variable/*.ttf
```

The fonts and the outline definitions in `scripts/letters.py` are under the [SIL OFL 1.1](../OFL.txt). The other scripts, original artwork and tester interface are under the [MIT license](../scripts/LICENSE-MIT.txt).
