# Rethink Sans VN 1.302

Kho này phát hành mã dựng và kiểm tra cho Rethink Sans VN 1.302 theo giấy phép MIT. Để tạo 10 tệp TTF, bạn cung cấp font TTF nguồn của Rethink Sans cùng bộ SVN-Poppins mà bạn có quyền sử dụng phù hợp. Script dựng 5 độ đậm, mỗi độ đậm có kiểu đứng và kiểu nghiêng. Kết quả được lưu ở thư mục bạn chọn qua đối số --output-dir.

## Dùng mã nguồn

### 1. Lấy đúng nguồn Rethink Sans

Mã dựng dùng Rethink Sans tại commit 4cc429620de29698ac28865d80324e0de354ea8f.

    git clone https://github.com/hans-thiessen/Rethink-Sans.git ../Rethink-Sans
    git -C ../Rethink-Sans checkout 4cc429620de29698ac28865d80324e0de354ea8f

Các font TTF nguồn nằm trong Rethink-Sans/fonts/ttf/.

### 2. Chuẩn bị SVN-Poppins

Lấy hợp pháp 10 tệp TTF SVN-Poppins có đúng tên sau, rồi đặt chúng vào một thư mục riêng:

- SVN-Poppins-Regular.ttf
- SVN-Poppins-Medium.ttf
- SVN-Poppins-SemiBold.ttf
- SVN-Poppins-Bold.ttf
- SVN-Poppins-ExtraBold.ttf
- SVN-Poppins-Italic.ttf
- SVN-Poppins-MediumItalic.ttf
- SVN-Poppins-SemiBoldItalic.ttf
- SVN-Poppins-BoldItalic.ttf
- SVN-Poppins-ExtraBoldItalic.ttf

Các mã SHA-256 của 10 tệp donor dùng để dựng bản mẫu 1.302 nằm trong SHA256SUMS.SVN-Poppins. Danh sách này nhận diện các tệp nguồn; quyền sử dụng đi kèm điều khoản của bộ font donor.

### 3. Cài thư viện và dựng

Python 3.11 trở lên được yêu cầu theo metadata của các thư viện đã ghim. Bản dựng này đã chạy với Python 3.14.3. Từ thư mục gốc của kho:

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements.txt
    python build.py --base-dir ../Rethink-Sans/fonts/ttf --donor-dir ../licensed-fonts/SVN-Poppins --output-dir dist/1.302

Thay đường dẫn licensed-fonts/SVN-Poppins bằng thư mục bạn đã chuẩn bị.

### 4. Kiểm tra kết quả

    python verify.py --source-dir ../Rethink-Sans/fonts/ttf --package-dir dist/1.302

Bộ kiểm tra so các glyph và độ rộng chữ gốc, độ phủ nguyên âm tiếng Việt, cùng khả năng dựng Unicode NFC và NFD bằng HarfBuzz.

## Nội dung và giấy phép

- Ba script build.py, donor.py, verify.py và tài liệu do dự án này viết được cấp phép theo MIT tại LICENSE. MIT áp dụng cho mã nguồn trong kho.
- Rethink Sans là font OFL 1.1. Bản OFL của nguồn gốc được lưu tại OFL-Rethink-Sans.txt. Mã nguồn gốc và phiên bản được ghim ở liên kết trong phần trên.
- SVN-Poppins là bộ Việt hóa của STYLEno.1 Fonts từ Poppins của Indian Type Foundry. Trang STYLEno.1 ghi SVN-Poppins là font trả phí. Điều khoản hiện được đăng trên trang của họ giới hạn font Việt hóa vào mục đích cá nhân, học tập, trải nghiệm, nghiên cứu và phi thương mại. Kho này phát hành script và tài liệu. Bạn cung cấp các tệp SVN-Poppins riêng khi dựng.
- Quyền sử dụng các tệp font dựng ra phụ thuộc vào font gốc Rethink Sans và bộ SVN-Poppins bạn cung cấp. MIT của script không cấp quyền phân phối hay sử dụng thương mại các glyph thuộc font nguồn. Hãy xin xác nhận của chủ thể quyền liên quan trước khi công khai hoặc dùng thương mại các tệp kết quả.

## Nguồn tham khảo

- [Rethink Sans và giấy phép tại GitHub](https://github.com/hans-thiessen/Rethink-Sans/tree/4cc429620de29698ac28865d80324e0de354ea8f)
- [Trang SVN-Poppins của STYLEno.1 Fonts](https://www.svnfont.com/viet-hoa-svn-poppins-18-fonts/)
- [Điều khoản và giấy phép STYLEno.1 Fonts](https://www.svnfont.com/dieu-khoan-va-giay-phep-su-dung-license/)
- [Poppins của Indian Type Foundry](https://github.com/itfoundry/Poppins)
