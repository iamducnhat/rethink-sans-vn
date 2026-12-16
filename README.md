# Rethink Sans VN 1.302

![Bưu thiếp với ba kiểu chữ Rethink Sans VN. Gửi từ Hà Nội. Cơn mưa vừa dứt. Ngoài ngõ vẫn thơm mùi đất ướt.](docs/hanoi.jpg)

Build and test Vietnamese accents for five weights of Rethink Sans, each with a matching italic. Bring your own Rethink Sans and licensed SVN-Poppins files. This repository includes the build tools and a type specimen.

## Hướng dẫn dựng font

Rethink Sans VN giữ nét chữ và độ rộng của chữ cái gốc, rồi ghép dấu tiếng Việt từ SVN-Poppins. Bưu thiếp dùng ba kiểu chữ theo thứ tự ExtraBold, SemiBold Italic và Regular.

### 1. Chuẩn bị hai bộ chữ

Từ thư mục gốc của kho, lấy đúng [phiên bản Rethink Sans](https://github.com/hans-thiessen/Rethink-Sans/tree/4cc429620de29698ac28865d80324e0de354ea8f) dùng cho bản 1.302.

```bash
git clone https://github.com/hans-thiessen/Rethink-Sans.git ../Rethink-Sans
git -C ../Rethink-Sans checkout 4cc429620de29698ac28865d80324e0de354ea8f
```

Đặt 10 tệp TTF của [SVN-Poppins](https://www.svnfont.com/viet-hoa-svn-poppins-18-fonts/) mà bạn có quyền sử dụng vào `../licensed-fonts/SVN-Poppins`. Nếu dùng thư mục khác, thay đường dẫn sau `--donor-dir` ở bước 2.

<details>
<summary>Xem tên 10 tệp đầu vào</summary>

| Độ đậm | Đứng | Nghiêng |
| --- | --- | --- |
| 400 | `SVN-Poppins-Regular.ttf` | `SVN-Poppins-Italic.ttf` |
| 500 | `SVN-Poppins-Medium.ttf` | `SVN-Poppins-MediumItalic.ttf` |
| 600 | `SVN-Poppins-SemiBold.ttf` | `SVN-Poppins-SemiBoldItalic.ttf` |
| 700 | `SVN-Poppins-Bold.ttf` | `SVN-Poppins-BoldItalic.ttf` |
| 800 | `SVN-Poppins-ExtraBold.ttf` | `SVN-Poppins-ExtraBoldItalic.ttf` |

Đối chiếu [mã SHA-256](SHA256SUMS.SVN-Poppins) nếu bạn muốn dùng đúng 10 tệp đã dựng bản mẫu 1.302.

</details>

### 2. Dựng 10 kiểu chữ

Dùng Python 3.11 trở lên. Các lệnh dưới đây chạy trong Bash hoặc Zsh.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python build.py \
  --base-dir ../Rethink-Sans/fonts/ttf \
  --donor-dir ../licensed-fonts/SVN-Poppins \
  --output-dir dist/1.302
```

### 3. Kiểm tra dấu và khoảng cách

```bash
python verify.py \
  --source-dir ../Rethink-Sans/fonts/ttf \
  --package-dir dist/1.302
```

Với mỗi kiểu chữ, [bộ kiểm tra](verify.py) đối chiếu đường nét và độ rộng của chữ gốc, kiểm tra 146 ký tự tiếng Việt, rồi dùng HarfBuzz để thử cả chữ dựng sẵn (NFC) và chữ ghép từ nhiều mã Unicode (NFD).

Khi tất cả đều đạt, dòng cuối sẽ là `10/10 styles passed`. Mười tệp TTF nằm trong `dist/1.302/`.

## Nguồn và quyền sử dụng

- [MIT](LICENSE) áp dụng cho mã và tài liệu do dự án viết. Kho này không kèm tệp font.
- Rethink Sans dùng [SIL Open Font License 1.1](OFL-Rethink-Sans.txt).
- SVN-Poppins là bản Việt hóa có thu phí của STYLEno.1 Fonts, dựa trên [Poppins của Indian Type Foundry](https://github.com/itfoundry/Poppins). Xem [điều khoản của STYLEno.1 Fonts](https://www.svnfont.com/dieu-khoan-va-giay-phep-su-dung-license/) về phạm vi sử dụng cá nhân, học tập và nghiên cứu phi thương mại.
- Quyền sử dụng font dựng ra phụ thuộc vào điều khoản của cả hai bộ chữ nguồn. Giấy phép MIT của mã không cấp quyền phân phối các tệp font hoặc khai thác thương mại phần chữ nguồn. Hãy xác nhận quyền sử dụng với bên giữ quyền trước khi phát hành hoặc dùng cho mục đích thương mại.
