# Checklist 0.9.15 (đang làm, chưa phát hành)

Nguồn: phản hồi sau 0.9.14 (ảnh 113–123: thuộc tính traffic sign / traffic light, tag camera fisheye, người trong xe; kiểm tra
không bật Claude).
Test: mục 1–5 ở cuối `tests/test_v0914.py`, mục 6–10 ở `tests/test_v0915.py`.

Cột: **Làm** = đã code · **Test** = có test tự động · **Lỗi** = lỗi tìm ra khi test · **Sửa**.

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 1 | Tag camera đọc mã trong tên file: `FV` → fisheye_front, `RV` → fisheye_rear, `MVL` / `MVR` → fisheye_left / right (ảnh 117–119) | ✅ | ✅ `test_fisheye_camera_from_filename` | — | — |
| 2 | Màu đèn: chỉ đếm quầng màu quanh lõi sáng của bóng đèn; vỏ đèn sơn vàng không còn bị tính là đèn vàng (ảnh 115–116) | ✅ | ✅ `test_light_color_ignores_yellow_housing` | Quầng lấy cả vỏ quanh bóng đỏ nên hoà điểm | Quầng chỉ lấy điểm gần độ sáng của lõi |
| 3 | Không thấy bóng nào sáng (đèn nhìn nghiêng / từ sau) → `unknown` + cần xem, không ghi `off` (ảnh 114) | ✅ | ✅ `test_side_light_color_unknown_not_off` (+ sửa test 0.9.4) | — | — |
| 4 | Prompt Claude: `unknown` / `other` chỉ khi không nhìn thấy; không chép giá trị mặc định; quy ước đèn (facing front / side / back) | ✅ | ✅ `test_claude_prompt_limits_unknown_and_has_cabin_rules` | Đèn không vào nhánh quy ước đường (regex chỉ có sign) | Thêm `traffic light` |
| 5 | Prompt Claude: quy ước người trong xe (seatbelt, hand on_wheel, child_seat occupied, mắt / kính / gaze_zone), ảnh hồng ngoại (ảnh 120–123) | ✅ | ✅ cùng test trên | — | — |
| 6 | Nguyên nhân gốc: ngoài truncated / occluded / màu đèn / viền fisheye, tool không đo thuộc tính nào nên panel ghi `default_value` của task (`unknown`, `front`, `prohibitory`, `driver`). Thêm `backend/attr_measure.py`: nhận loại thuộc tính theo tên thuộc tính + tên giá trị (job nào cũng dùng được), chạy ở Gợi ý và ở Rà (cả khi không bật Claude) | ✅ | ✅ `tests/test_v0915.py` (10 test) | Rà: dấu "cần xem" của phần đo ảnh còn lại sau khi Claude đã chắc chắn | Claude chắc (≥ 0.6) thì bỏ dấu |
| 7 | Đèn: có bóng sáng → front + màu; thấy rõ các ô đèn mà không ô nào sáng → front + **off**; không thấy mặt đèn → side (không có side thì back) + **unknown** | ✅ | ✅ `test_light_lit_front_and_color`, `test_light_front_but_off`, `test_light_side_is_unknown` | Bóng đỏ qua camera ra cam (~20°) nên bị tính là vàng (đo trên ảnh 115–116) | Ranh giới đỏ / vàng 28° |
| 8 | Biển báo: group theo màu + hình (tròn viền đỏ → cấm, tam giác / thoi vàng-cam → cảnh báo, tròn xanh → hiệu lệnh, chữ nhật xanh → chỉ dẫn, đỏ đặc → STOP / ưu tiên, trắng có chữ → regulatory); mặt sau xám → facing back, group unknown | ✅ | ✅ `test_sign_groups_by_colour_and_shape`, `test_sign_back_side` | Biển cam (công trường) bị coi là STOP | Gộp cam vào nhóm cảnh báo |
| 9 | Trong xe: seatbelt (model tìm "seat belt" trong hộp người), on_wheel (hộp tay chạm vô lăng), occupied (có nhãn người / em bé trong ghế, hoặc model thấy em bé), mắt mở / nhắm (điểm mốc mặt), kính | ✅ | ✅ `test_cabin_attributes_without_claude`, `test_eyes_open_closed_from_landmarks`, `test_no_model_leaves_value_for_review` | — | — |
| 10 | Khớp giá trị không nhầm phủ định (`not_worn` ≠ `worn`, `no_on_wheel` ≠ `on_wheel`) | ✅ | ✅ `test_value_matching_keeps_negatives_apart` | — | — |

## Giới hạn

- Chưa đo: `gaze_zone`, vị trí ghế (`seat: driver / passenger / rear…`), `whose` của tay. Các thuộc tính này vẫn là giá trị
  mặc định của task và được đánh dấu cần xem.
- Biển báo: group là phỏng đoán theo màu / hình, luôn đánh dấu cần xem. Không đọc chữ / ký hiệu trên biển.
- Không tìm thấy dây an toàn thì tool không tự ghi `not_worn` (model có thể bỏ sót), để bạn chọn.
- Mục 4–5 (prompt Claude) chỉ có tác dụng khi bật Claude.
- Đã thử trên ảnh chụp màn hình 113–116 (cắt trong khung): đèn 176 green, 212 red, đèn nhìn nghiêng side + unknown,
  biển 165 information. Chưa chạy trên ảnh gốc độ phân giải đầy đủ, chưa thử phần trong xe với SAM3 thật.

## Chưa kiểm chứng (cần máy thật)

- [ ] Gợi ý và Rà frame trên job đường (113–116) và job trong xe (120–123), không bật Claude.
- [ ] SAM3 thật có tìm được "seat belt", "steering wheel", "baby" trên ảnh hồng ngoại không.
