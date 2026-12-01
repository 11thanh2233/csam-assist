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

| 11 | `seat`: SAM3 tìm vô lăng; hàng trước cùng phía vô lăng = driver, khác phía = passenger; hàng sau theo trái / phải (giả định xe lái bên trái); không thấy vô lăng = camera nhìn ra hàng ghế sau (trái ảnh = phải xe), luôn cần xem | ✅ | ✅ `test_seat_from_steering_wheel_side`, `test_seat_rear_camera_without_wheel` | Không có model mà vẫn đoán ghế sau | Không có model thì không đoán |
| 12 | Ghế trẻ em / em bé không bao giờ là `driver` (cả giá trị đo, học hay gợi ý) — ảnh 123 | ✅ | ✅ cùng test trên + `test_few_examples_only_suggest_and_physics_wins` | — | — |
| 13 | `whose` của tay: hộp người chứa bàn tay (nhỏ nhất nếu chồng nhau) → ghế của người đó | ✅ | ✅ `test_whose_hand_follows_the_person_holding_it` | — | — |
| 14 | `gaze_zone`: góc đầu (yaw / pitch) + con ngươi từ 478 điểm mốc MediaPipe → road / gương trái / phải / chiếu hậu / bảng đồng hồ / màn hình giữa / điện thoại; luôn cần xem (trừ nhìn thẳng rõ) đến khi học đủ ví dụ | ✅ | ✅ `test_gaze_zone_from_head_pose` | — | — |
| 15 | `seatbelt` `not_worn` chỉ khi pose thấy rõ hai vai + hông, model dò ở ngưỡng thấp (0.2) vẫn không thấy dây trong vùng ngực, và ngực không bị vật khác che; vẫn đánh dấu cần xem | ✅ | ✅ `test_seatbelt_not_worn_only_when_chest_is_clearly_visible` | — | — |
| 16 | Học theo ngữ cảnh: khi bạn Ghi, panel gửi đặc trưng của vật (vị trí hộp, màu, góc đầu, màu / hình biển...) + camera; tool lưu theo project + label + thuộc tính + camera (cỡ ảnh + mã FV / RV / MVL / MVR / camNN). Vật mới: ≥ 3 trong 5 ví dụ gần nhất (khoảng cách ≤ 0.3) đồng ý và ≥ 80% → tự điền "học từ N ví dụ"; ít hơn → chỉ gợi ý, cần xem. Áp cho mọi thuộc tính có ≥ 2 giá trị (kể cả loại tool không đo được), trừ truncated / occluded | ✅ | ✅ `test_learns_from_confirmed_examples_per_camera`, `test_few_examples_only_suggest_and_physics_wins` | — | — |
| 17 | Chép từ frame trước (panel, lúc hiện đề xuất, đọc annotation mới nhất nên cả kết quả chạy sẵn cũng được chép): ghép cùng label, IoU ≥ 0.5, trong 5 frame trước; chỉ chép thuộc tính ít đổi (ghế, tay của ai, nhóm / hướng biển, hướng đèn, occupied, kính, dây an toàn, thuộc tính khác), không chép màu đèn / mắt / hướng nhìn / tay trên vô lăng | ✅ | ✅ `userscript_3d_logic_check.cjs` (8 kiểm tra `copy:`) | — | — |
| 18 | Chặn chép / học theo lỗi: giá trị bạn chưa xem (mặc định của task; mục "cần xem" bạn để nguyên khi Ghi) được ghi nhớ theo id nhãn và không được chép, không được học. Nhãn bạn tự làm: bỏ giá trị bằng mặc định của task | ✅ | ✅ `copy: mục cần xem...`, `copy: không chép giá trị mặc định...`, `test_learns_from_confirmed_examples_per_camera` | — | — |
| 19 | Hiện nguồn từng giá trị trên panel: ↻ chép từ frame N, ≈ học từ N ví dụ, ✦ Claude; rê chuột xem chi tiết. Mã nguồn tách khỏi chữ (bản tiếng Anh vẫn hiện đúng dấu) | ✅ | ✅ smoke + kiểm tra `attr_how` | Dấu ↻ / ≈ dựa vào chữ tiếng Việt, mất khi backend dịch sang tiếng Anh | Thêm mã `attr_how` |
| 20 | Nút xoá ví dụ đã học (tab Tự học → Trí nhớ của project): danh sách nhóm label.thuộc tính · camera · số ví dụ (giá trị hay gặp), Xoá từng nhóm hoặc Xoá tất cả, có hỏi lại; chỉ xoá ví dụ theo ngữ cảnh, giữ lần sửa / bài học / quy ước tên file | ✅ | ✅ `test_delete_learned_examples` | — | — |
| 21 | Rà frame / cả job cũng chép giá trị bạn đã chốt ở frame trước (thuộc tính ít đổi): khác thì đề xuất chép (↻), đo / học muốn đổi giá trị đã chốt thì bỏ đề xuất đó. Chỉ chép giá trị đã nằm trong CVAT, không chép tiếp đề xuất chưa ghi của chính lượt rà | ✅ | ✅ `userscript_3d_logic_check.cjs` (2 kiểm tra `rà:`) | — | — |
| 22 | OCR biển báo bằng RapidOCR 3.x (Apache-2.0, model PP-OCR đi kèm gói ~32 MB, CPU qua onnxruntime, dùng opencv-python-headless như repo): đọc nhanh cả ảnh cắt, biển to chưa ra chữ mới dò từng dòng; từ khoá (STOP, YIELD, DO NOT ENTER, NO PARKING, ONE WAY, SPEED LIMIT, SCHOOL, CROSSING, ST / AVE...) quyết nhóm biển và thắng màu / hình; chỉ có số = biển tốc độ; đặc trưng học có thêm nhóm theo chữ. Chưa cài được thì bỏ qua bước đọc chữ | ✅ | ✅ `test_sign_text_keywords`, `test_sign_group_read_from_text` | `rapidocr_onnxruntime` (bản cũ) đòi Python < 3.13 và `opencv-python` (đụng bản headless) | Dùng gói `rapidocr` 3.x |
| 23 | Giao diện: tab Gợi ý ưu tiên duyệt (có đề xuất thì danh sách lên đầu, Gợi ý lại + nút Claude thu nhỏ, Tự vẽ và Tag & thuộc tính vào mục gập ở cuối) | ✅ | ✅ smoke (cả bộ), ảnh `docs/design/captures/after-*.png` | Smoke test treo vì server xem trước chiếm cổng 8799 / 8796 | Server xem trước dùng 8780–8782 |
| 24 | Dòng đề xuất gọn: visible / occluded và Issue thành nút icon trên hàng đầu; hàng cờ chỉ khi có cờ; lưới thuộc tính 3 cột | ✅ | ✅ smoke | — | — |
| 25 | Chế độ mini: thu gọn khi frame có đề xuất thì còn header + thanh Ghi + trạng thái | ✅ | ✅ ảnh `after-mini.png` | Tooltip nút thu gọn ghi Alt+P (Alt+P ẩn hẳn panel) | Bỏ phím khỏi tooltip, hướng dẫn ghi rõ |
| 26 | Bộ icon chung 64 icon: `docs/design/icons.json` → `scripts/icons_build.py` ghi vào panel + bảng điều khiển + `docs/design/icons.html`; bỏ ký tự thay icon (↻ ≈ ✦ ⓘ ✓ !) | ✅ | ✅ `tests/test_design.py` | Hai bộ trùng tên khác hình (`check`); icon `learned` giống `filter` ở cỡ nhỏ | Đổi tên `shieldcheck`; vẽ lại `learned` |
| 27 | Bỏ vạch màu một bên (ghi chú, hướng dẫn, mục đang chọn, chi tiết cờ, toast, banner); bôi đen / thanh cuộn / checkbox theo màu hệ; bản tối desktop: nút chính đạt 4.8:1 | ✅ | ✅ detector của impeccable (hết side-tab, low-contrast) | Xanh bản tối #2f6bff chỉ đạt 4.49:1 | #2b66f7 |
| 28 | Tài liệu thiết kế: `docs/design/README.md`, `qol-audit.md`, ảnh trước / sau, trang xem trước `docs/design/preview/` + `scripts/design_preview.py`; DESIGN.md + sidecar cập nhật (luật Review First, icon, mini, bỏ vạch một bên) | ✅ | — | — | — |

## Giới hạn

- OCR: đọc tốt chữ in rõ (thử trên ảnh tự vẽ: ONE WAY, STOP, biển 52×24 px). Ảnh cắt từ ảnh chụp màn hình 113–116
  (biển ~38×14 px sau khi thu nhỏ) không đọc được; chưa thử trên ảnh gốc. Chữ tiếng Việt có dấu đọc kém (model chủ yếu
  cho tiếng Anh / Trung); từ khoá so theo chữ đã bỏ dấu. Bộ cài nặng thêm khoảng 35 MB.
- Hướng nhìn: luật mặc định giả định camera đặt trước mặt tài xế, xe lái bên trái. Xe / camera khác cần vài frame bạn
  chốt để tool học. Kính phản sáng dưới hồng ngoại có thể làm sai vị trí con ngươi.
- Mỗi nhóm giữ 400 ví dụ mới nhất.
- `whose` cần nhãn người có hộp chứa bàn tay; không có thì để bạn chọn.
- Mục 4–5 (prompt Claude) chỉ có tác dụng khi bật Claude.

## Chưa kiểm chứng (cần máy thật)

- [ ] Gợi ý và Rà frame trên job đường (113–116) và job trong xe (120–123), không bật Claude.
- [ ] SAM3 thật có tìm được "seat belt", "steering wheel", "baby" trên ảnh hồng ngoại không.
- [ ] MediaPipe có ra điểm mốc mặt (kèm con ngươi) trên ảnh hồng ngoại trong xe không.
- [ ] Quy trình: Gợi ý + sửa 3–5 frame đầu → frame sau có ↻ / ≈ và ít ô "cần xem" hơn.
- [ ] OCR trên ảnh gốc của job đường; bộ cài Windows có kèm `rapidocr` (CI build).
- [ ] Giao diện mới trên trang CVAT thật (canvas thật, màn < 1366 px); ảnh hướng dẫn `docs/images/guide/` cần chụp lại.
