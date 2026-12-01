# Rà soát QoL giao diện (0.9.15)

Rà panel trong trang gán nhãn và bảng điều khiển của app desktop, trên trang xem trước
(`python scripts/design_preview.py`, ảnh và dữ liệu giả lập, màn 1440 × 900). Ba điểm người dùng báo khó chịu nhất:
**panel che canvas**, **nhiều chữ, khó tìm**, **duyệt đề xuất chậm**.

Mức: **Cao** = làm chậm mọi frame · **Vừa** = gặp thường xuyên · **Thấp** = chi tiết.

## Đã sửa

| # | Vấn đề | Mức | Bằng chứng | Sửa |
|---|---|---|---|---|
| 1 | Sau khi Gợi ý, danh sách đề xuất nằm khuất dưới 8 khối (hướng dẫn, cảnh báo giả lập, nút Gợi ý, Claude, Tự vẽ, Tag & thuộc tính, Ngưỡng, chip label): frame nào cũng phải cuộn mới duyệt được | Cao | `captures/before-road-review.png`: không thấy dòng đề xuất nào | Tab Gợi ý ưu tiên duyệt: khi frame đã có đề xuất, nút chính thu thành **Gợi ý lại** nhỏ + nút Claude dạng icon, danh sách lên ngay dưới bộ lọc; **Tự vẽ thêm một nhãn** và **Tag & thuộc tính của nhãn đã có** thành mục gập ở cuối (nhớ mở / đóng). `captures/after-road-review.png` |
| 2 | Mỗi đề xuất cao ~165 px (hàng label, lưới thuộc tính 2 cột, hàng chip "visible" + cờ + nút "Issue") | Cao | `captures/before-cabin-review.png`: 4 đề xuất kín panel | Visible / occluded và Issue thành nút icon trên hàng đầu; hàng cờ chỉ hiện khi có cờ; lưới thuộc tính 3 cột. `captures/after-cabin-review.png` |
| 3 | Panel cao gần hết màn, che phần phải của ảnh; thu gọn thì mất luôn thanh Ghi | Cao | panel ~800 px cao ở màn 900 px | **Chế độ mini**: bấm thu gọn khi frame có đề xuất thì panel chỉ còn header + thanh Ghi + trạng thái (~180 px); đề xuất vẫn vẽ trên ảnh, duyệt bằng phím, ghi bằng `Alt+Enter`. `captures/after-mini.png` |
| 4 | Hai nút đặc màu xanh cùng lúc (Gợi ý + Ghi) sau khi đã có đề xuất: trái luật "One Pen" của DESIGN.md | Vừa | before-road | Gợi ý lại là nút thường; chỉ còn Ghi đặc màu |
| 5 | Câu nhắc trùng: dòng trạng thái lặp "Duyệt rồi bấm Ghi (Alt+Enter…)" dù nút Ghi đã hiện phím tắt; đoạn hướng dẫn phím ở cuối danh sách | Vừa | before-road | Bỏ câu lặp; hướng dẫn phím vào tooltip của icon bàn phím cạnh **Chọn hết** (thêm J / K) |
| 6 | Cảnh báo GIẢ LẬP chiếm một khối cố định trên mọi frame | Thấp | before-road | Chỉ còn chip "Giả lập" ở header và một dòng trong ô trống khi chưa có đề xuất |
| 7 | Dấu nguồn giá trị (↻ ≈ ✦), ⓘ của mục Giải thích, ✓ của tag, "!" của chip cờ là ký tự chữ, không phải icon | Vừa | mã nguồn | Bộ icon vẽ: `copyframe`, `learned`, `ai`, `info`, `check`, `flag` |
| 8 | Ghi chú, thẻ hướng dẫn, mục đang chọn, chi tiết cờ dùng vạch màu một bên hộp bo góc | Thấp | mã nguồn | Viền đủ 4 cạnh + nền nhạt cùng tông; mục đang chọn có viền xanh 2 px |
| 9 | Tooltip nút thu gọn ghi `Alt+P`, nhưng `Alt+P` ẩn hẳn panel (không phải thu gọn) | Thấp | `DEFAULT_KEYS.panel` | Tooltip bỏ phím; hướng dẫn ghi rõ hai thao tác |
| 10 | Bôi đen chữ, thanh cuộn, checkbox / thanh trượt dùng màu mặc định của trình duyệt | Thấp | panel, bảng điều khiển | Theo màu Review Blue của hệ |
| 11 | Hai bộ icon riêng (panel, bảng điều khiển), trùng tên khác hình (`check`) | Vừa | mã nguồn | Một nguồn `docs/design/icons.json` (64 icon) → `scripts/icons_build.py` ghi vào cả hai; `check` của tab Kiểm tra đổi tên `shieldcheck` |
| 12 | Duyệt cuối (agent impeccable-finish-reviewer, lượt 1: fix): dải trạng thái rỗng dưới ô trống; icon Hoàn tác dính chữ; số "cần xem" khác đơn vị (đếm cờ vs đếm đề xuất); cột icon cuối dòng lệch; ô thuộc tính vàng + chip "Thuộc tính?" lặp tín hiệu; ô profile cắt giữa chữ; bảng điều khiển chưa được chụp | Vừa | `captures/after-*.png` lượt 1 | Ẩn trạng thái rỗng; nút có icon dùng `inline-flex` + khoảng cách; "Đề xuất có cờ:" đếm đề xuất; giữ chỗ cố định cho nút Issue; bỏ chip "Thuộc tính?" trên dòng có ô thuộc tính (lý do vào tooltip của ô); dấu … cho ô profile; chụp `after-control*.png` |

## Chưa sửa (đề xuất cho lượt sau)

| Vấn đề | Mức | Lý do để sau |
|---|---|---|
| Ô thuộc tính "cần xem" vẫn vàng nhiều khi tool chưa đo được (đã bỏ chip lặp, còn ô vàng) | Vừa | Cần xem trên job thật sau khi phần đo / học 0.9.15 chạy; có thể chỉ tô vàng ô bị đánh dấu cần xem, không tô ô tool chưa điền |
| Tab "Guideline", "Label" trộn tiếng Anh trong bản tiếng Việt | Thấp | Là thuật ngữ người dùng đã quen trên CVAT; đổi cần hỏi người dùng |
| Bảng Công cụ 3D (`userscript/tools-3d.user.js`) vẫn dùng ký tự (↻, –, ×) và kiểu riêng | Vừa | Ngoài phạm vi lượt này (panel + bảng điều khiển) |
| Bộ lọc Ngưỡng + chip label luôn mở phía trên danh sách | Thấp | Hay dùng khi nhiều đề xuất; có thể gập khi ít hơn 6 đề xuất |
| Ảnh hướng dẫn `docs/images/guide/*.png` chụp giao diện cũ (còn tên "SAM3 Label Assist") | Thấp | Chụp lại bằng trang xem trước khi phát hành |

## Không kiểm được ở đây

- Trang gán nhãn CVAT thật (bố cục, cỡ canvas, thanh công cụ thật), màn nhỏ hơn 1366 px.
- Model thật: số đề xuất / thuộc tính thật có thể dài hơn dữ liệu giả.
