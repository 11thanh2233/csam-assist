# Checklist 0.9.13 (đang làm, chưa phát hành) — Bước 3 job 3D: chọn hết theo rổ, lọc Track / Shape, lý do ngắn

Nguồn: phản hồi sau 0.9.12 (2 ảnh chụp job 2495, bước 3). Rổ Nghi rác chỉ bỏ chọn được, không chọn hết được; rổ Cần xem
phải tick tay; không lọc được track nhiều frame với vật chỉ thấy 1 frame (chỉ ghi được dạng shape); lý do Claude dài.

Cột: **Làm** = đã code · **Test** = có test tự động · **Lỗi** = lỗi tìm ra khi test · **Sửa**.

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 1 | "Chọn hết (n)" / "Bỏ chọn hết (n)" áp lên đúng danh sách đang hiện (rổ nào cũng được), thay 2 nút cố định cũ | ✅ | ✅ smoke (cả bộ) | — | — |
| 2 | Lọc dạng: Mọi dạng · Track (nhiều frame) · Shape (1 frame), kết hợp với lọc rổ (`tracksShown`) | ✅ | ✅ `userscript_3d_logic_check` (tracksShown lọc rổ × dạng) | — | — |
| 3 | Lý do Claude: panel chỉ hiện câu đầu (≤100 ký tự), đầy đủ ở tooltip; prompt đòi "verdict first, at most 12 words" | ✅ | ✅ `userscript_3d_logic_check` (trackNote chỉ lấy câu đầu) | — | — |
| 4 | i18n: 4 chuỗi mới trong `backend/i18n/en.json`, build lại khối i18n | ✅ | ✅ `i18n_extract.py --check` (0 chưa dịch) | — | — |

Chưa kiểm trên máy thật: Claude thật có trả lời ngắn theo prompt mới không.
