# Checklist 0.9.16 (phát hành 2026-12-01)

Nguồn: phản hồi sau 0.9.15 (kiểm bản mới, công cụ 3D, hoàn tác tag, ghế driver / passenger, luật guideline em bé trong nôi)
và mục "Ý tưởng / việc để sau" của `HANDOFF.md` (lấy từ `docs/design/qol-audit.md`).
Test: `tests/test_v0916.py`, `tests/tools3d_check.cjs`, phần 0.9.16 trong `tests/userscript_smoke_v3.cjs`.

Cột: **Làm** = đã code · **Test** = có test tự động · **Lỗi** = lỗi tìm ra khi test · **Sửa**.

| # | Việc | Làm | Test | Lỗi | Sửa |
|---|---|---|---|---|---|
| 1 | App kiểm bản mới **mỗi lần mở** (trước: tối đa một lần / 20 giờ, nên mở lại app trong ngày không thấy bản mới). Để mở lâu thì vẫn kiểm lại mỗi ngày; tắt được ở Cài đặt (chữ đổi thành "Tự kiểm bản mới mỗi lần mở app") | ✅ | ✅ `test_update_check_runs_on_every_app_start` | — | — |
| 2 | Hoàn tác lần ghi của **Tag & thuộc tính của nhãn đã có**: trước đây lần ghi này không vào danh sách hoàn tác nên Hoàn tác chỉ lùi lần ghi nhãn trước đó, tag / thuộc tính vẫn nguyên. Nay: xoá tag tool tạo, trả lại giá trị cũ của nhãn / tag tool sửa | ✅ | ✅ smoke v3 (bước 0.9.16 sau "hoàn tác lần 2") | — | — |
| 3 | Ghế tài xế: vô lăng nằm trong bề ngang hộp người = tài xế (hộp tài xế to lấn qua giữa ảnh thì so nửa ảnh ra passenger) | ✅ | ✅ `test_driver_box_crossing_the_middle_is_still_the_driver` | — | — |
| 4 | Một xe một tài xế: hai người cùng đo ra driver thì người gần vô lăng hơn giữ driver, người kia đổi passenger + cần xem + cờ | ✅ | ✅ `test_only_one_driver_per_car_and_hand_follows` | — | — |
| 5 | Tay của ai: bàn tay nằm trong hai hộp người chồng nhau → hộp chứa nhiều phần bàn tay nhất (trước: hộp nhỏ nhất) | ✅ | ✅ `test_hand_goes_to_the_box_holding_most_of_it` | — | — |
| 6 | Tay đi theo ghế: backend gửi `attr_link` (hộp người, thuộc tính ghế, bảng ghế → giá trị); panel đổi `whose` của bàn tay khi bạn sửa ghế của người (cả ở Gợi ý và ở Rà tag & thuộc tính), trừ khi bạn đã tự chọn cho bàn tay | ✅ | ⚠️ backend có test (`attr_link`); phần panel chưa có test tự động | — | — |
| 7 | Luật "không gán X khi nằm trong Y" theo profile của project (`exclude_when`): LLM đọc guideline điền luật (nếu bật AI); không bật AI thì tool tìm câu guideline dặn không gán label của task và hiện để bạn "Thêm thành luật" | ✅ | ✅ `test_guideline_rules_from_text_and_llm` | Git Bash heredoc làm mất `\b` trong regex | Ghi script ra file rồi chạy |
| 8 | Áp luật ở Gợi ý (cả khi không bật Claude): model tìm Y theo chữ tiếng Anh, đề xuất X có ≥ 60% hộp nằm trong Y bị bỏ tick + cờ "Guideline"; bạn vẫn tick lại được. Claude cũng nhận luật trong prompt | ✅ | ✅ `test_guideline_rule_unticks_baby_in_crib_only`, `test_judge_prompt_mentions_rule` | — | — |
| 9 | Sửa luật ở tab Guideline: khi xem trước profile mới, và với profile project đang dùng (`POST /profile/project/exclude`, ghi lại file YAML, giữ dòng chú thích đầu file) | ✅ | ✅ `test_edit_rules_of_project_profile` + xem trên trang xem trước | Hai nút "Huỷ" cạnh nhau (luật / profile) | Nút của luật đổi thành "Đóng" |
| 10 | Công cụ 3D: số mét trên vòng khoảng cách, bốn phía mỗi vòng, ở mọi khung nhìn (Perspective / Top / Side / Front), cùng màu với vòng | ✅ | ⚠️ chưa có test (cần three.js + CVAT 3D thật) | — | — |
| 11 | Công cụ 3D: chọn nhiều cuboid (Shift + bấm thêm / bỏ, "Chọn hết frame này", "Bỏ nhóm"), tô vàng trong Perspective; xoay 180° / ±90° (cả phím Alt+R / Alt+T), đặt xuống đất, chỉ giữ điểm quanh, copy sang frame làm cho cả nhóm | ✅ | ⚠️ chưa có test (cần CVAT 3D thật) | Một cuboid trong nhóm khác cuboid đang chọn thì nhánh một cuboid xoay nhầm cuboid đang chọn | Nhánh một cuboid dùng phần tử của nhóm |
| 12 | Công cụ 3D: chiếu cuboid lên ảnh camera **khi có hiệu chỉnh** (K, T 4×4 / 3×4 / R + t / cam_to_lidar, méo ống kính thường hoặc mắt cá, cỡ ảnh lúc hiệu chỉnh), cạnh vẽ cong theo méo, dấu X ở đầu cuboid. Không có hiệu chỉnh thì không vẽ (tool không đoán) | ✅ | ✅ `tools3d_check.cjs` (toán chiếu, đảo cam_to_lidar, mắt cá, lỗi hiệu chỉnh, góc cuboid) | So mảng khác realm (jsdom) trong test | So bằng mảng Node |
| 13 | Phần mới của Công cụ 3D chạy riêng trong vòng lặp: lỗi ở một phần (CVAT đổi cấu trúc trang) không làm dừng các công cụ cũ | ✅ | — | — | — |
| 14 | QoL (qol-audit): ô thuộc tính vàng chỉ khi tool đánh dấu cần xem; giá trị tool chưa điền (mặc định của task) viền nét đứt | ✅ | ✅ xem trên trang xem trước (job cabin) | — | — |
| 15 | QoL (qol-audit): Công cụ 3D dùng icon của bộ chung (thu nhỏ / mở rộng / ẩn / xoay 180°) thay ký tự `–` `+` `×` `↻`; `scripts/icons_build.py` ghi thêm khối icon (chỉ icon script dùng) vào `tools-3d.user.js` | ✅ | ✅ `test_icon_blocks_match_source` | `ico(cond ? 'a' : 'b')` không được nhận ra | Gọi `ico('tên')` trực tiếp |
| 16 | DESIGN.md: bảng Công cụ 3D theo bộ Night (thêm Night Hairline, Night Field); mục mới "Màu dữ liệu trên ảnh" (màu label, skeleton, canvas, BEV, vòng 3D, tương phản cao); bo góc nhỏ. Màu giao diện lệch hệ đổi về token (tiến độ / dấu câu hỏi xong → Pass Green, chấm lỗi → Fault Red, ghi chú → Caution Amber, dự phòng `--accent` / `--line`) | ✅ | — | — | — |

## Chưa kiểm chứng (cần máy thật)

- [ ] Công cụ 3D trên CVAT 3D thật: số mét trên vòng, Shift + bấm chọn nhóm, tô vàng, các nút cho cả nhóm, Ctrl+Z.
- [ ] Chiếu lên ảnh camera với hiệu chỉnh thật của bộ dữ liệu: cần biết cấu trúc khung ảnh camera của CVAT (canvas / img
  trong `.cvat-context-image-wrapper`) và tên camera ở tiêu đề khớp khoá trong JSON.
- [ ] Luật em bé trong nôi trên job thật: prompt "baby crib" / "bassinet" của SAM3 có tìm được nôi trên ảnh hồng ngoại không.
- [ ] Ghế driver / passenger trên job thật (vô lăng ở hai phía, camera giữa xe).

## Để sau

- Ảnh hướng dẫn `docs/images/guide/` vẫn là giao diện cũ: chụp lại bằng trang xem trước lúc phát hành (một số ảnh là app
  desktop / CVAT thật, trang xem trước chưa dựng được hết các trạng thái đó).
