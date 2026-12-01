# Tài liệu thiết kế Label Assist

| File | Nội dung |
|---|---|
| [`/PRODUCT.md`](../../PRODUCT.md) | Người dùng, mục tiêu, ràng buộc, nguyên tắc sản phẩm |
| [`/DESIGN.md`](../../DESIGN.md) | Hệ thiết kế: màu, chữ, khoảng cách, hình khối, thành phần, luật (kèm `.impeccable/design.json`) |
| [`icons.json`](icons.json) | Nguồn duy nhất của bộ icon (64 icon, lưới 24 px, nét 1.8) |
| [`icons.html`](icons.html) | Trang tra cứu icon (sinh tự động): tên, nhóm, dùng ở đâu, cỡ 16 / 20 / 24 px, nền sáng / tối |
| [`qol-audit.md`](qol-audit.md) | Rà soát QoL 0.9.15: vấn đề, mức, bằng chứng, đã sửa / để sau |
| [`captures/`](captures/) | Ảnh trước / sau (dữ liệu giả lập, không có ảnh người thật) |
| [`preview/`](preview/) | Trang xem trước: panel trên trang CVAT giả, bảng điều khiển desktop |

## Xem trước giao diện

```powershell
python scripts/design_preview.py
```

Rồi mở <http://127.0.0.1:8780/docs/design/preview/>. Script chạy backend giả lập (`SAM3_ENGINE=mock`), ControlApi của
app desktop trên máy giả lập và trang tĩnh của repo (cổng 8780–8782, khác cổng của smoke test).

Tham số của trang panel (`/tasks/9/jobs/30?...`):

| Tham số | Giá trị |
|---|---|
| `job` | `road` (đường phố: đèn, biển, lane) hoặc `cabin` (trong xe: ghế, tay, mặt) |
| `lang` | `vi` (mặc định) hoặc `en` |
| `auto=propose` | tự bấm Gợi ý khi panel sẵn sàng |
| `mini=1` | bấm thu gọn sau khi có đề xuất (chế độ mini) |
| `scroll=end` | cuộn thân panel xuống cuối |
| `tab=1..6` | mở tab thứ N |
| `tour=1` | hiện hướng dẫn lần đầu |

Bảng điều khiển: `/docs/design/preview/control.html` (thêm `?theme=dark` cho bản tối).

## Sửa bộ icon

1. Sửa `docs/design/icons.json` (mỗi icon: `group`, `use`, `paths`; `dash` cho nét đứt).
2. Chạy `python scripts/icons_build.py`: ghi khối icon vào `userscript/sam3-cvat-assist.user.js`,
   `desktop/ui/control.html` và tạo lại `icons.html`. Không sửa tay các khối giữa dấu `icons:begin` / `icons:end`.
3. Test `tests/test_design.py` báo lỗi khi khối icon lệch nguồn hoặc code dùng tên icon không có.

Quy cách icon: lưới 24 px, nét 1.8 px, đầu và góc bo tròn, không tô, một nét cho mỗi ý; vẽ bằng `path` (không dùng
rect / circle để generator xử lý một kiểu). Không dùng ký tự Unicode hay emoji thay icon.
