# Checklist 0.9.17 (phát hành 2026-12-03)

Nguồn: plan sau 0.9.16 (kiểm bản mới, Công cụ 3D trong panel, gỡ nhãn, và các addon / model đọc ảnh, 3D, làn đường,
thuộc tính, occluded). Không gồm model nhìn ảnh chạy trên máy (local VLM / LLM): để sau theo ý bạn.
Tool chỉ dùng học tập / nghiên cứu: model giấy phép nghiên cứu được ghi "chỉ nghiên cứu" ở thẻ thành phần.
Test: `tests/test_v0917.py` (24 test), `tests/tools3d_check.cjs` (KITTI / nuScenes), `tests/desktop_control_smoke.cjs`.

Cột: **Làm** = đã code · **Test** = có test tự động · **Lỗi** = lỗi tìm ra khi test · **Sửa**.

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 1 | Kiểm bản mới mỗi lần mở app: chỉ báo khi có bản mới hơn bản đang cài và bạn chưa bấm bỏ qua bản đó; không có thì im lặng | ✅ | ✅ `test_update_notice_only_when_newer_and_not_skipped` | — | — |
| 2 | Công cụ 3D trong panel (phương án A): tab "Công cụ" (job 3D), các nút gửi lệnh qua `la3d-cmd`, trạng thái về qua `la3d-state`; bảng nổi tự ẩn khi có panel, Alt+M mở / đóng tab | ✅ | ⚠️ `tools3d_check.cjs` (toán, parse); phần panel chưa có test (cần CVAT 3D thật) | — | — |
| 3 | Gỡ nhãn / tag / track theo frame, đoạn frame hoặc cả job; lọc label, loại, nguồn (tool tạo / tất cả); xem trước rồi mới xoá, Hoàn tác tạo lại; track lấn ra ngoài đoạn bỏ qua | ✅ | ⚠️ chưa có test tự động | — | — |
| 4 | Học thuộc tính theo vật trông giống (véc-tơ DINOv2, chiếu cố định xuống ≤ 128 chiều, k = 7, ngưỡng giống 0,8); chỉ ở mức có DINOv2 | ✅ | ✅ `test_appearance_embedding_learns_attribute`, `test_project_emb_is_stable_and_keeps_similarity` | Test cũ gọi `learned` 3 tham số | Chỉ truyền tham số thứ 4 khi có véc-tơ |
| 5 | Tag theo SigLIP 2: học từ frame bạn đã chốt (≥ 3 ví dụ, độ thuần 0,8), chưa đủ thì zero-shot; luôn cần bạn xem | ✅ | ✅ `test_tag_zero_shot_always_needs_review_and_learned_fills` | — | — |
| 6 | Occluded 2D: điểm bị che từ mask vật đứng trước (+ độ sâu nếu có), chỉ đặt khi đã học ngưỡng từ nhãn bạn chốt (≥ 4 ví dụ, đúng ≥ 85%) | ✅ | ✅ `test_occlusion_score_from_front_masks`, `test_occluded_threshold_is_learned_from_your_labels` | Thiếu `import math` trong `pipeline.py` | Thêm import |
| 7 | Occluded 3D: chiếu tia từ cảm biến, cuboid bị điểm phía trước che ≥ 50% thì occluded + cờ | ✅ | ✅ `test_ray_occlusion_sees_a_blocker_in_front`, `test_tracking_turns_on_occluded_from_rays` | — | — |
| 8 | Lan polygon / mask sang frame kế: luồng quang học DIS (OpenCV) + SAM3 tách lại; không khớp thì giữ hình đã dời + cờ Biên? | ✅ | ✅ `test_propagate_moves_polygon_with_motion_and_keeps_label` | — | — |
| 9 | Model riêng của project: thêm đầu mask (Mask R-CNN) khi đa số hộp có polygon | ✅ | ⚠️ `test_mask_rcnn_only_when_most_boxes_have_polygons` (chỉ phần chọn, chưa train thật) | Test cũ so đúng dict `dataset_info` | Chỉ thêm khoá `polygons` / `lines` khi > 0 |
| 10 | Viền mịn SAM-HQ (tuỳ chọn): thay mask SAM3 khi IoU ≥ 0,6 | ✅ | ❌ cần torch + model | — | — |
| 11 | Gộp nhiều frame point cloud: ICP tìm chuyển động xe mình, track dựng trong toạ độ chung rồi trả về toạ độ từng frame | ✅ | ✅ `test_icp_finds_ego_motion`, `test_session_tracks_in_world_and_back_to_local` | — | — |
| 12 | Ghép camera bằng K, T: `calib_text` (JSON, KITTI, nuScenes) gửi kèm, dùng khi chiếu / kiểm cuboid lên ảnh | ✅ | ✅ `test_calib_parse_json_kitti_and_project_box`, `tools3d_check.cjs` | — | — |
| 13 | Hiệu chỉnh tay: kéo hộp trên ảnh camera cho cuboid đang chọn (≥ 3 cặp, nên nhiều hơn) rồi tính K, T; sai số > 5% bề ngang ảnh thì báo chưa đạt | ✅ | ✅ `test_calib_fit_from_box_pairs_recovers_camera` | — | — |
| 14 | Hướng 180°: hướng theo chuyển động ngược hướng CenterPoint → cờ kiểm đầu xe | ✅ | ⚠️ gián tiếp qua `test_session_tracks_in_world_and_back_to_local` | — | — |
| 15 | Tự hiệu chỉnh: ghép cuboid với hộp của detector 2D trên ảnh camera, tính K, T (`POST /lidar/calib/fit`), bảng sai số để bạn duyệt | ✅ | ✅ `test_calib_auto_fit_pairs_cuboids_with_detections` | Tiêu cự trôi khi ít cặp | Thêm phạt dịch chuyển (0,1) |
| 16 | Bảng tỉ lệ bạn sửa giá trị tool điền, theo label.thuộc tính.camera (tab Bộ nhớ, ≥ 3 lần) | ✅ | ✅ `test_attr_stats_count_tool_values_you_fixed` | — | — |
| 17 | Model làn riêng của project (LRASPP) từ polyline bạn vẽ (≥ 20 đường) | ✅ | ⚠️ `test_lane_raster_and_tolerant_f1` (raster + F1), chưa train thật | — | — |
| 18 | Làn: khử méo mắt cá, nắn cong đa thức, làm mượt theo frame trước | ✅ | ✅ `test_fit_curve_smooths_and_keeps_direction` | — | — |
| 19 | Mask2Former Mapillary (chỉ nghiên cứu): vạch kẻ, vạch qua đường, lề cho label lane; chỉ ở mức quality / max | ✅ | ✅ `test_semseg_masks_go_to_matching_lane_labels` (model giả) | — | — |
| 20 | UFLDv2 ONNX (file bạn chọn; thay CLRerNet vì không có ONNX dùng sẵn) | ✅ | ✅ `test_ufld_decode_rows_to_points` | — | — |
| 21 | Loại biển báo: SigLIP zero-shot khi đo chưa chắc, luôn cần xem (thay bộ phân loại MTSD) | ✅ | ✅ `test_sign_type_from_siglip_needs_review` | — | — |
| 22 | Hướng nhìn L2CS-Net (file .pkl bạn chọn, chỉ nghiên cứu) | ✅ | ✅ `test_gaze_from_l2cs_angles` (model giả) | — | — |
| 23 | Depth Anything V2 Large (chỉ nghiên cứu): cài thì thay bản Small | ✅ | ✅ `test_new_optional_components_and_env` | — | — |
| 24 | CenterPoint nhiều sweep (gộp frame trước theo ICP, độ trễ ≤ 0,45 s) | ✅ | ✅ `test_session_tracks_in_world_and_back_to_local` | Test 0.9.8 gọi `model.run` có `lag` | Không truyền `lag` khi không có sweep |
| 25 | Thành phần mới ở app desktop (SigLIP 2, SAM-HQ, Mask2Former, Depth Large, UFLDv2, L2CS); nút chọn file theo đuôi | ✅ | ✅ `test_new_optional_components_and_env`, `desktop_control_smoke.cjs` | Smoke đếm 11 thẻ / 2 nút .onnx | Đổi 17 thẻ / 3 nút .onnx + 1 nút .pkl |
| 26 | i18n: ~170 chuỗi mới vào `backend/i18n/en.json`, dựng lại catalog | ✅ | ✅ `i18n_build.py --check`, `userscript_i18n_smoke.cjs` | Bộ dựng ghi CRLF | Đổi lại LF |

## Chưa làm / thay thế

- Model nhìn ảnh chạy trên máy (local VLM / LLM): để sau theo ý bạn.
- VoxelNeXt: không làm (cần spconv, không có bản Windows dùng được). CenterPoint ONNX vẫn là model 3D.
- CLRerNet → UFLDv2 ONNX; bộ phân loại MTSD → SigLIP zero-shot.
- Hiệu chỉnh tay / tự động chỉ tính camera pinhole (mắt cá: nhập file hiệu chỉnh có méo).
- Làn: nắn cong trên ảnh đã khử méo, chưa có nhìn từ trên (BEV) hay điểm tụ.
- Mapillary chỉ dùng cho vạch kẻ / qua đường / lề, chưa cho mặt đường / vỉa hè.
- Cờ đầu xe 180° chỉ với cuboid nguồn CenterPoint. Chuỗi ICP dừng khi hai frame cách xa quá.

## Chưa kiểm chứng (cần máy thật)

- [ ] Các phần chạy torch: SigLIP 2, SAM-HQ, Mask2Former, L2CS, đầu mask Mask R-CNN, model làn LRASPP (máy dev không có torch: test dùng model giả).
- [ ] Tab Công cụ trên CVAT 3D thật: lệnh từ panel, trạng thái cuboid, cặp hộp hiệu chỉnh tay.
- [ ] Gỡ nhãn theo đoạn / cả job trên job thật, rồi Hoàn tác.
- [ ] Lan nhãn sang frame kế trên video thật (vật di chuyển nhanh, bị che).
- [ ] ICP + CenterPoint nhiều sweep trên bộ dữ liệu thật (tốc độ, độ lệch).
- [ ] UFLDv2 ONNX thật: cỡ đầu vào, số hàng / cột neo khớp với file xuất.
