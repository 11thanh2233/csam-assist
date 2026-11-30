# Checklist 0.9.14 (đang làm, chưa phát hành)

Nguồn: phản hồi sau 0.9.13 (ảnh 111: ô "Tự vẽ một nhãn" của job 8 `test_road_elem`; ảnh 112: bước 3 job 11 3D Cuboid,
46 track đều ở rổ Nghi rác, chip "không có ảnh camera" dù trang có cam01 / cam03 / cam05).

Cột: **Làm** = đã code · **Test** = có test tự động · **Lỗi** = lỗi tìm ra khi test · **Sửa**.

## Job 3D cả job

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 1 | Tên camera `cam01…cam09` có hướng (bảng của extension 3D đã gộp); tên lạ thì bỏ qua đối chiếu, không đẩy vào Nghi rác | ✅ | ✅ `test_camnn_names_get_directions`, `test_unknown_cameras_do_not_mark_noise` | — | — |
| 2 | Vật không camera nào chiếu tới (hoặc thiếu ảnh) = "unseen", không phải "none" (trước đây bị coi là rác) | ✅ | ✅ `test_object_outside_every_camera_is_unseen_not_noise` | — | — |
| 3 | Phiên cả job tự dò góc lệch camera (4 góc × chiều trái/phải) như gợi ý từng frame; dò không ra thì 0° và không đoán bừa | ✅ | ✅ `test_whole_job_session_estimates_camera_offset`, `test_estimate_falls_back_when_no_clear_winner` | Bản lật của cùng góc hoà điểm nên không bao giờ chọn được | Chỉ so với góc khác |
| 4 | Chip bước 1 hiện camera + góc đã dò sau bước đối chiếu (trước luôn ghi "không có ảnh camera") | ✅ | — (smoke cả bộ) | — | — |

## Ảnh 2D

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 5 | Ô "Tự vẽ một nhãn" không còn label tag (tag gắn cả frame, không vẽ hộp được) | ✅ | — (một dòng lọc) | — | — |
| 6 | Tab Cả job có mục "Tag & thuộc tính" (Rà cả job), không phải quay lại tab Gợi ý; ẩn ở job 3D | ✅ | ✅ smoke (cả bộ) | — | — |
| 7 | Drivable: profile tự tạo thiếu cách dựng hình thì đoán theo tên (drivable → mặt đường, curb → mép); Claude trả "instance" không đè luật này; luôn tìm thêm "road" | ✅ | ✅ `test_auto_profile_without_strategy_builds_drivable_from_road`, `test_drivable_always_searches_road` | — | — |
| 8 | Tag camera: task có giá trị `fisheye_*` mà ảnh không viền tối thì không tự ghi `front` (fisheye phủ kín khung); để bạn chọn hoặc Claude | ✅ | ✅ `test_camera_tag_not_front_when_task_has_fisheye_values` (+ sửa test 0.9.4 / 0.9.5 theo luật mới) | — | — |
| 9 | Thông báo ghi lại đúng tên biến môi trường `SAM3_API_KEY`, `SAM3_ENGINE`… (đợt đổi tên 0.9.13 làm hỏng thành `model_…`) | ✅ | ✅ `test_env_var_names_kept` | — | — |

## Công cụ 3D

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 10 | Ẩn / hiện bảng Công cụ 3D bằng phím tắt (mặc định Alt+M, đổi ở Cài đặt panel → phím tắt); nút × giờ là ẩn; chức năng vẫn chạy khi ẩn; nhớ trạng thái | ✅ | ✅ `tools3d_check` (nạp), `test_user_guide_images_and_links_exist` (phím có trong hướng dẫn) | Alt+H trùng menu Help của Firefox (như 0.8.0) | Đổi sang Alt+M |

Để riêng không gộp vào panel: Công cụ 3D chạy trong trang (cần đọc three.js của trang), panel chạy trong sandbox Tampermonkey.

## Chưa kiểm chứng (cần máy thật)

- [ ] Job 11 (cam01 / cam03 / cam05): rổ sau bước 3, góc dò được, chiều trái / phải của bảng camNN.
- [ ] Drivable trên job 8 sau khi mở lại job (profile cũ được đoán cách dựng hình lúc chạy).
- [ ] Phím Alt+M trong Tampermonkey (sự kiện từ sandbox sang trang).
