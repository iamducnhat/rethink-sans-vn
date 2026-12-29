# Rethink Sans VN 2.0

[Tiếng Việt](README.vi.md) · [Download the fonts](https://github.com/iamducnhat/rethink-sans-vn/releases/download/v2.000/Rethink-Sans-VN-2.0.zip) · [Download the type tester](https://github.com/iamducnhat/rethink-sans-vn/releases/download/v2.000/Try-Rethink-Sans-VN.html)

![Hà Nội postcard set in Rethink Sans VN 2. Gửi từ Hà Nội. Cậu còn nhớ chỗ này chứ? Đứng từ đây vẫn nghe rõ tiếng tàu.](docs/long-bien.png)

I wanted Vietnamese text to keep the rhythm of Rethink Sans. The hard part was finding room for two marks above a small letter, especially in bold italics. Try typing **tưởng tượng**, **những chiếc thuyền** and **Ở LẠI MỘT ĐÊM** in the [offline tester](https://github.com/iamducnhat/rethink-sans-vn/releases/download/v2.000/Try-Rethink-Sans-VN.html). The sentence on the postcard is editable.

I drew the Vietnamese marks for this version and kept the original Latin letterforms and widths. Both precomposed characters and combinations of a letter and its marks work. Version 2 also has a đồng sign (₫).

## On your computer

Download and unzip the [font package](https://github.com/iamducnhat/rethink-sans-vn/releases/latest). Pick the format your app supports.

| Folder | Family in your font menu | Weights |
| --- | --- | --- |
| [variable](fonts/variable) | Rethink Sans VN 2 VF | Any value between 400 and 800, upright and italic |
| [static](fonts/static) | Rethink Sans VN 2 | Regular, Medium, SemiBold, Bold and ExtraBold, each with an italic |

Open the TTF files and choose **Install**. If you already have version 1.302, you can keep it. The new names let existing documents use their original fonts.

## On the web

Copy [web](fonts/web) and [OFL.txt](OFL.txt) to your site. Load one stylesheet. The compact version covers Vietnamese, English, Latin-1 letters and common punctuation. Use `rethink-sans-vn.css` for the full character set.

```html
<link rel="stylesheet" href="/web/rethink-sans-vn-vi.css">
<style>
  body { font: 400 1rem/1.5 "Rethink Sans VN 2", system-ui, sans-serif; }
  h1 { font-size: 2rem; font-weight: 730; line-height: 1.3; }
</style>
```

Each stylesheet uses one variable WOFF2 file for upright text and one for italics. Leave space above uppercase accents when you set line height or clip text.

## Sources and license

The [build notes](docs/BUILD.md) cover the source revision, checks and test results. All inputs ship in this repository. You can build 2.0 without any fonts installed on your machine.

- [Rethink Sans](https://github.com/hans-thiessen/Rethink-Sans/tree/4cc429620de29698ac28865d80324e0de354ea8f) by the Rethink Sans Project Authors, with Vietnamese additions by Nguyen Duc Nhat. The fonts and new outline definitions in [letters.py](scripts/letters.py) use the [SIL Open Font License 1.1](OFL.txt). Include the license and copyright notices when redistributing the fonts.
- The other build and testing tools, the tester interface and original postcard artwork use the [MIT license](scripts/LICENSE-MIT.txt).
- The [1.302 source](https://github.com/iamducnhat/rethink-sans-vn/tree/v1.302) and [earlier postcard](docs/hanoi.jpg) are still available. The old build required a separate font for marks. Those files and outlines are absent from the 2.0 build.
