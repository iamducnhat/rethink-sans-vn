# Rethink Sans VN 2.0

[English](README.md) · [Tải bộ chữ](https://github.com/iamducnhat/rethink-sans-vn/releases/download/v2.000/Rethink-Sans-VN-2.0.zip) · [Tải trang gõ thử](https://github.com/iamducnhat/rethink-sans-vn/releases/download/v2.000/Try-Rethink-Sans-VN.html)

![Bưu thiếp cầu Long Biên. Gửi từ Hà Nội. Cậu còn nhớ chỗ này chứ? Đứng từ đây vẫn nghe rõ tiếng tàu.](docs/long-bien.png)

Mình thích nét chữ của Rethink Sans nên muốn giữ nguyên nhịp chữ khi viết tiếng Việt. Khó nhất là xếp hai dấu trên cùng một chữ, nhất là khi vừa in đậm vừa in nghiêng. Bạn thử gõ **tưởng tượng**, **những chiếc thuyền** hoặc **Ở LẠI MỘT ĐÊM** lên [tấm bưu thiếp](https://github.com/iamducnhat/rethink-sans-vn/releases/download/v2.000/Try-Rethink-Sans-VN.html) rồi kéo thanh độ đậm xem sao. Tải tệp HTML về là dùng được, kể cả khi mất mạng.

Ở bản 2.0, mình vẽ lại dấu tiếng Việt, giữ nét và độ rộng của chữ cái gốc. Dấu hiển thị như nhau dù bộ gõ nhập cả chữ một lần hay ghép từng dấu. Bộ chữ cũng có ký hiệu đồng (₫).

## Cài trên máy

Tải [bộ chữ](https://github.com/iamducnhat/rethink-sans-vn/releases/latest), giải nén rồi chọn một trong hai thư mục.

| Thư mục | Tên hiện trong ứng dụng | Độ đậm |
| --- | --- | --- |
| [variable](fonts/variable) | Rethink Sans VN 2 VF | Chỉnh từ 400 đến 800, có hai tệp chữ đứng và chữ nghiêng |
| [static](fonts/static) | Rethink Sans VN 2 | Regular, Medium, SemiBold, Bold và ExtraBold, mỗi mức có cả chữ đứng lẫn chữ nghiêng |

Mở các tệp TTF và chọn **Cài đặt**. Nếu ứng dụng chưa cho chỉnh độ đậm bằng thanh trượt, bạn có thể dùng bản trong thư mục `static`. Bản 2.0 có tên riêng nên tài liệu cũ vẫn dùng được bản 1.302 đã cài.

## Dùng trên web

Chép thư mục [web](fonts/web) và [OFL.txt](OFL.txt) lên trang của bạn. Chọn một tệp CSS. Bản gọn bên dưới đủ cho tiếng Việt, tiếng Anh, các chữ cái Latin-1 và dấu câu thường gặp. Đổi sang `rethink-sans-vn.css` nếu cần đủ bộ ký tự.

```html
<link rel="stylesheet" href="/web/rethink-sans-vn-vi.css">
<style>
  body { font: 400 1rem/1.5 "Rethink Sans VN 2", system-ui, sans-serif; }
  h1 { font-size: 2rem; font-weight: 730; line-height: 1.3; }
</style>
```

Mỗi tệp CSS dùng một tệp WOFF2 cho chữ đứng và một tệp cho chữ nghiêng. Khi chỉnh khoảng cách dòng, nhớ chừa chỗ cho dấu trên chữ hoa, nhất là trong nút bấm và tiêu đề.

## Nguồn và giấy phép

[Hướng dẫn dựng và kiểm tra](docs/BUILD.md) ghi rõ phiên bản gốc và kết quả thử nghiệm. Kho này đã có đủ tệp nguồn để dựng bản 2.0.

- Bộ chữ dựa trên [Rethink Sans](https://github.com/hans-thiessen/Rethink-Sans/tree/4cc429620de29698ac28865d80324e0de354ea8f) của Rethink Sans Project Authors. Nguyen Duc Nhat thực hiện phần tiếng Việt. Các tệp font và phần định nghĩa nét chữ trong [letters.py](scripts/letters.py) dùng [SIL Open Font License 1.1](OFL.txt). Khi phân phối bộ chữ, hãy gửi kèm giấy phép và thông tin bản quyền.
- Các công cụ dựng và kiểm tra còn lại, giao diện gõ thử và hình minh họa bưu thiếp dùng [giấy phép MIT](scripts/LICENSE-MIT.txt).
- Bạn vẫn có thể xem [mã nguồn 1.302](https://github.com/iamducnhat/rethink-sans-vn/tree/v1.302) và [bưu thiếp cũ](docs/hanoi.jpg). Bản 1.302 từng cần thêm một bộ chữ khác để lấy dấu. Mình đã vẽ lại các dấu cho bản 2.0.
