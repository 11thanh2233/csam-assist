---
version: 1
slug: "userscript-sam3-cvat-assist-user-js"
primary_target: "userscript/sam3-cvat-assist.user.js"
related_targets: ["desktop/ui/control.html"]
---

# Panel gợi ý nhãn (trong trang gán nhãn CVAT)

Mode: Operate. Người gán nhãn duyệt đề xuất của tool rồi ghi vào job, lặp lại hàng trăm lần mỗi job, panel nằm cạnh
canvas. Ràng buộc: song ngữ (tiếng Việt chính), mọi thao tác hay dùng có phím tắt, tool chỉ gợi ý.

## Direction contract

THESIS: The Reviewer's Desk. Khi frame có đề xuất, dòng đề xuất đầu tiên thấy được mà không cần cuộn; công cụ phụ (vẽ
tay, rà nhãn cũ) gập ở cuối. Từ chối kiểu mặc định "nút lớn + các khối giải thích xếp chồng trên danh sách".

OWN-WORLD: thế giới có sẵn của DESIGN.md: giấy trắng, mực xanh than, một bút Review Blue cho hành động chính và lựa chọn,
cặp màu trạng thái chữ đậm trên nền nhạt, vàng chỉ cho "cần xem", viền 1 px đủ 4 cạnh, icon nét 1.8 px từ bộ chung.

STORY: người dùng thấy ngay đề xuất nào cần xem, sửa thuộc tính tại chỗ, biết giá trị từ đâu (icon nguồn), ghi bằng một
nút / Alt+Enter rồi sang frame tiếp.

FIRST VIEWPORT: header 46 px (tên, chip backend, cài đặt, thu gọn) → dải job + profile → 6 tab icon → hàng Gợi ý lại +
nút Claude → bộ lọc → danh sách đề xuất; thanh Ghi cố định ở đáy với nút Ghi đặc màu duy nhất. Mini: header + thanh Ghi
+ trạng thái.

FORM: seed: none (pinned) — người dùng chọn "Tinh chỉnh trong hệ hiện tại (giữ màu, chữ, bố cục tab theo DESIGN.md)".

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
