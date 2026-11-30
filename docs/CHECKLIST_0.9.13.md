# Checklist 0.9.13 (đang làm, chưa phát hành)

Nguồn: phản hồi sau 0.9.12 (ảnh job 2495 bước 3; job 8 `test_road_elem` tag camera; job có thuộc tính face / hand) và 3 extension 3D
người dùng đưa vào (tác giả đã đồng ý cho gộp).

Cột: **Làm** = đã code · **Test** = có test tự động · **Lỗi** = lỗi tìm ra khi test · **Sửa**.

## Bước 3 job 3D

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 1 | "Chọn hết (n)" / "Bỏ chọn hết (n)" áp lên đúng danh sách đang hiện (rổ nào cũng được) | ✅ | ✅ smoke (cả bộ) | — | — |
| 2 | Lọc dạng: Mọi dạng · Track (nhiều frame) · Shape (1 frame), kết hợp lọc rổ (`tracksShown`) | ✅ | ✅ `userscript_3d_logic_check` | — | — |
| 3 | Lý do Claude: panel hiện câu đầu (≤100 ký tự), đầy đủ ở tooltip; prompt đòi "verdict first, at most 12 words" | ✅ | ✅ `userscript_3d_logic_check` | — | — |

## Đổi tên

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 4 | Tên hiển thị "Label Assist"; chữ trên giao diện bỏ SAM3 / CVAT ("vào job", "trang gán nhãn", "model") | ✅ | ✅ pytest + smoke | Lần chạy đầu heredoc làm mất dấu `\` trong regex → không đổi được chuỗi | Viết script bằng file, chạy lại từ bản sạch |
| 5 | Giữ định danh nội bộ: `@name` Tampermonkey, AppId, mục Credential Manager, tên file bộ cài / exe; dọn lối tắt + mục tự chạy tên cũ | ✅ | ✅ `test_rename_keeps_internal_identifiers` (cập nhật) | — | — |
| 6 | Giữ chữ CVAT ở phần cài CVAT trên máy (Docker/WSL) và SAM 3 ở phần giấy phép model | ✅ | ✅ `desktop_control_smoke` | Đổi nhầm "CVAT đã sẵn sàng" → smoke lỗi | Trả lại chuỗi CVAT local |

## Tag & thuộc tính

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 7 | `/attributes/review` + mục "Tag & thuộc tính": rà nhãn đã có (frame / cả job), chỉ trả giá trị khác hiện tại, không xoá / không vẽ thêm | ✅ | ✅ `test_attributes_review_suggests_changes_only` | — | — |
| 8 | Ghi: cập nhật thuộc tính của shape đã có, cập nhật tag đã có (trước đây chỉ tạo mới → bị bỏ tick) | ✅ | ✅ `attrNamed` / `specValues` (3d logic check) | — | — |
| 9 | Prompt: tự nhận fisheye từ ảnh, tên file camera (FV / RV / MVL / MVR); fisheye có 3 góc tối (thân xe che 1 góc) | ✅ | ✅ `test_fisheye_with_one_bright_corner` | — | — |

## Lane / drivable / biển báo

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 10 | Drivable direct / alternative chọn theo TÊN giá trị (trước theo thứ tự: task khai báo alternative trước thì bị đảo) | ✅ | ✅ `test_ground_attribute_by_name_not_order` | — | — |
| 11 | Lane: color / style (liền-đứt) / kind (đơn-đôi) / position (ego_left, ego_right, left, right) đo riêng từng vạch | ✅ | ✅ `test_lane_attributes_measured_from_image` | Mask chung của label làm vạch đứt đo thành liền | Chỉ đo phần mask sát đường đó |
| 12 | Prompt Claude: quy ước cảnh đường (direct / alternative, thuộc tính lane, curb, đọc mặt biển báo ở ảnh phóng to) | ✅ | — (prompt) | — | — |

## Tự học

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 13 | Thuộc tính bạn sửa tay sau khi tool ghi → "lần sửa" trong trí nhớ project (Claude đọc ở PAST CORRECTIONS) | ✅ | ⚠️ chưa có test riêng (đi qua `/learn/review`) | — | — |
| 14 | Tag bạn tự đánh (kèm tên file) → học quy ước tên file; khoá riêng nên mở lại job không đếm trùng | ✅ | ✅ `test_memory_record_key_dedupes` | — | — |
| 15 | 3D: cỡ cuboid bạn đánh (cả vẽ tay) → trung vị theo class; Claude nhận "size habits"; track lệch >25% có ghi chú + `size_hint`, rổ Tin cậy cao → Cần xem | ✅ | ✅ `test_lidar_size_habits` | — | — |

## Công cụ 3D (gộp 3 extension)

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 16 | `userscript/tools-3d.user.js` (@grant none, chạy trong trang): cỡ / độ sáng / màu điểm, vòng, khoá chọn, kéo cạnh, đặt xuống đất, xoay, Shape ↔ Track, copy, camera, bay | ✅ | ✅ `tools3d_check` (nạp không lỗi, hàm xoay) | — | — |
| 17 | App desktop chạy kèm panel; backend phục vụ `/tools-3d.user.js`; bảng dịch nhúng (i18n_build) | ✅ | ✅ `test_tools_3d_script_served` | — | — |

## Chưa kiểm chứng (cần máy thật)

- [ ] Công cụ 3D trên CVAT thật (2.76 / 2.84): kéo cạnh, xoay track, đổi Shape ↔ Track, màu theo độ cao, khoá chọn. Test hiện chỉ nạp script trong trình duyệt giả.
- [ ] Claude thật: lý do ngắn, rà tag / thuộc tính đúng hơn, lane / drivable / biển báo.
- [ ] Thuộc tính lane đo từ ảnh trên ảnh fisheye và ảnh đêm.
