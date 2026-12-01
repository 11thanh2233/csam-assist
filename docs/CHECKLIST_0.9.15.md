# Checklist 0.9.15 (đang làm, chưa phát hành)

Nguồn: phản hồi sau 0.9.14 (ảnh 113–123: thuộc tính traffic sign / traffic light, tag camera fisheye, người trong xe).
Test nằm cuối `tests/test_v0914.py` (mục 0.9.15).

Cột: **Làm** = đã code · **Test** = có test tự động · **Lỗi** = lỗi tìm ra khi test · **Sửa**.

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 1 | Tag camera đọc mã trong tên file: `FV` → fisheye_front, `RV` → fisheye_rear, `MVL` / `MVR` → fisheye_left / right (ảnh 117–119) | ✅ | ✅ `test_fisheye_camera_from_filename` | — | — |
| 2 | Màu đèn: chỉ đếm quầng màu quanh lõi sáng của bóng đèn; vỏ đèn sơn vàng không còn bị tính là đèn vàng (ảnh 115–116) | ✅ | ✅ `test_light_color_ignores_yellow_housing` | Quầng lấy cả vỏ quanh bóng đỏ nên hoà điểm | Quầng chỉ lấy điểm gần độ sáng của lõi |
| 3 | Không thấy bóng nào sáng (đèn nhìn nghiêng / từ sau) → `unknown` + cần xem, không ghi `off` (ảnh 114) | ✅ | ✅ `test_side_light_color_unknown_not_off` (+ sửa test 0.9.4) | — | — |
| 4 | Prompt Claude: `unknown` / `other` chỉ khi không nhìn thấy; không chép giá trị mặc định; quy ước đèn (facing front / side / back) | ✅ | ✅ `test_claude_prompt_limits_unknown_and_has_cabin_rules` | Đèn không vào nhánh quy ước đường (regex chỉ có sign) | Thêm `traffic light` |
| 5 | Prompt Claude: quy ước người trong xe (seatbelt, hand on_wheel, child_seat occupied, mắt / kính / gaze_zone), ảnh hồng ngoại (ảnh 120–123) | ✅ | ✅ cùng test trên | — | — |

## Chưa làm được / giới hạn

- **group của biển báo, facing của biển / đèn:** đo từ điểm ảnh không đáng tin. Chỉ Claude đoán được; không bật Claude thì
  CVAT vẫn điền giá trị đầu danh sách (vd `prohibitory`, `front`).
- Ảnh 120–123 không mở được khi làm; phần người trong xe dựa trên mô tả, chưa so với ảnh.

## Chưa kiểm chứng (cần máy thật)

- [ ] Màu đèn trên job đường NYC (vỏ vàng, nắng gắt): lõi bóng có thể không sáng hơn vỏ 25 mức → ra `None` (bạn chọn).
- [ ] Claude thật có bớt `unknown` ở job trong xe không.
