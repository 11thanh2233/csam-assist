# Nhật ký thay đổi

Mỗi bản một mục `## <bản>`. App hiện các mục này trong khung "Có gì mới" sau khi cập nhật, và bước build lấy đúng
mục của bản đang phát hành làm ghi chú trên GitHub Releases.

## 0.9.17 (2026-12-03)

Công cụ 3D nằm trong panel, gỡ nhãn hàng loạt, thêm model tuỳ chọn cho thuộc tính, occluded, làn đường và 3D. Chi tiết ở
`docs/CHECKLIST_0.9.17.md`. Các phần chạy model mới (SigLIP 2, SAM-HQ, Mask2Former, L2CS) chưa thử trên máy có GPU.

- **App chỉ báo bản mới** khi có bản mới hơn bản đang cài mà bạn chưa bỏ qua; không có thì im lặng.
- **Công cụ 3D trong panel** (tab Công cụ, Alt+M); hiệu chỉnh camera bằng tay (kéo hộp cho cuboid) hoặc tự động (ghép với
  detector 2D); đọc file hiệu chỉnh KITTI / nuScenes.
- **Gỡ nhãn / tag / track** theo frame, đoạn frame hoặc cả job; xem trước rồi mới xoá, Hoàn tác được.
- **Tự học tốt hơn:** thuộc tính theo vật trông giống (DINOv2), tag theo frame trông giống (SigLIP 2), occluded theo ngưỡng
  học từ nhãn bạn chốt; bảng tỉ lệ bạn sửa giá trị tool điền ở tab Bộ nhớ.
- **Lan polygon / mask** của frame trước sang frame kế (luồng quang học + SAM3 tách lại), viền mịn SAM-HQ (tuỳ chọn).
- **3D:** gộp nhiều frame theo ICP, CenterPoint nhiều sweep, occluded theo tia, cờ đầu xe ngược 180°.
- **Làn đường:** UFLDv2 (file ONNX của bạn), Mask2Former Mapillary, model làn riêng của project, nắn cong + làm mượt.
- Thành phần tuỳ chọn mới ở app: SigLIP 2, SAM-HQ, Mask2Former, Depth Anything V2 Large, UFLDv2, L2CS-Net (một số chỉ
  dùng nghiên cứu).

## 0.9.16 (2026-12-01)

Sửa theo phản hồi sau 0.9.15: hoàn tác cả tag, ghế tài xế, luật "không gán" đọc từ guideline, thêm công cụ 3D. Chi tiết ở
`docs/CHECKLIST_0.9.16.md`.

- **Kiểm bản mới mỗi lần mở app** (trước đây tối đa một lần mỗi ngày); tắt được ở Cài đặt.
- **Hoàn tác** lần ghi "Tag & thuộc tính của nhãn đã có": xoá tag tool tạo, trả lại giá trị cũ của nhãn / tag tool sửa.
- **Ghế tài xế:** vô lăng nằm trong bề ngang hộp người = tài xế; mỗi xe một tài xế (người xa vô lăng hơn thành passenger,
  cần xem). **Tay của ai** chọn hộp người chứa nhiều phần bàn tay nhất, và đổi theo khi bạn sửa ghế của người đó.
- **Luật "không gán X khi nằm trong Y" theo project** (vd không gán person / hand cho em bé trong nôi): AI đọc từ
  guideline, hoặc tool tìm câu dặn trong guideline để bạn thêm; sửa ở tab Guideline. Lúc Gợi ý, đề xuất khớp luật bị bỏ
  tick và có cờ Guideline (bạn vẫn tick lại được).
- **Công cụ 3D:** số mét trên vòng khoảng cách; chọn nhiều cuboid (Shift + bấm) rồi xoay / đặt xuống đất / chỉ giữ điểm /
  copy cả nhóm; chiếu cuboid lên ảnh camera khi bạn dán hiệu chỉnh camera (K, T); icon và màu theo hệ thiết kế.
- Panel: ô thuộc tính vàng chỉ khi tool đánh dấu cần xem; giá trị tool chưa điền viền nét đứt.

## 0.9.15 (2026-12-01)

Thuộc tính đo từ ảnh khi không bật Claude, tool học theo nhãn bạn chốt, OCR biển báo, giao diện panel mới. Chi tiết ở
`docs/CHECKLIST_0.9.15.md`, thiết kế ở `docs/design/`.

- **Thuộc tính không cần Claude:** đèn (front + màu / off khi thấy ô đèn tắt / side + unknown khi nhìn nghiêng; bóng đỏ
  ra cam vẫn là red), biển báo (nhóm theo màu, hình và **chữ đọc được** — STOP, ONE WAY, SCHOOL…), trong xe (ghế theo
  phía vô lăng, ghế trẻ em không bao giờ là driver; tay của ai; hướng nhìn theo góc đầu; dây an toàn; occupied; mắt;
  kính). Tag camera đọc mã FV / RV / MVL / MVR trong tên file.
- **Tool học theo bạn:** giá trị bạn chốt kèm đặc trưng của vật, tách theo project và camera; đủ 3 ví dụ giống nhau mới
  tự điền. Thuộc tính ít đổi được **chép từ frame trước** (Gợi ý và Rà). Giá trị bạn chưa xem không được chép, không được
  học. Tab Tự học có nút xoá ví dụ đã học.
- **Panel mới:** có đề xuất thì danh sách lên đầu; dòng đề xuất gọn (nút mắt visible / occluded, Issue là icon); bấm thu
  gọn còn thanh Ghi (đề xuất vẫn trên ảnh); icon cạnh thuộc tính cho biết giá trị từ đâu; bộ icon chung 64 icon.
- Sửa: tooltip nút thu gọn ghi nhầm `Alt+P` (Alt+P ẩn hẳn panel); bản tối của app: chữ trên nút chính đủ tương phản.
- Bộ cài thêm thư viện OCR `rapidocr` (Apache-2.0, ~35 MB).
- **Chưa kiểm trên máy thật:** đo trong xe với SAM3 / MediaPipe thật, OCR trên ảnh gốc, giao diện mới trên CVAT thật.

## 0.9.14 (2026-12-01)

Bản vá sau phản hồi 0.9.13. Chi tiết ở `docs/CHECKLIST_0.9.14.md`.

- **Job 3D, chạy cả job:** track không còn bị đẩy hết vào rổ **Nghi rác**. Camera tên `cam01…cam09` giờ có hướng;
  vật ngoài tầm mọi camera (hoặc tên camera lạ) không bị coi là rác; phiên cả job tự dò góc lệch camera như gợi ý
  từng frame. Chip bước 1 hiện camera và góc đã dò.
- **Ô "Tự vẽ một nhãn"** không còn label tag (tag gắn cả frame, không vẽ hộp).
- **Tab Cả job** có mục **Tag & thuộc tính** (Rà cả job).
- **Drivable:** profile tự tạo thiếu cách dựng hình thì đoán theo tên label (drivable → mặt đường, curb → mép); luôn
  tìm thêm "road".
- **Tag camera:** task có giá trị `fisheye_*` mà ảnh không có viền tối thì tool không tự ghi `front` nữa, để bạn chọn
  (hoặc Claude). Bạn sẽ phải chọn tay nhiều hơn ở các task này.
- Thông báo ghi đúng tên biến môi trường `SAM3_API_KEY`, `SAM3_ENGINE`… (0.9.13 ghi nhầm `model_…`).
- **Công cụ 3D:** **Alt+M** ẩn / hiện bảng (đổi ở Cài đặt panel); nút × giờ là ẩn.
- **Chưa kiểm trên máy thật:** bảng hướng `cam01…` (chiều trái / phải), drivable trên job thật, Alt+M trong
  Tampermonkey.

## 0.9.13 (2026-11-30)

Tên mới, rà tag / thuộc tính nhãn đã có, thuộc tính lane đo từ ảnh, tự học từ chỉnh tay, công cụ 3D. Chi tiết ở
`docs/CHECKLIST_0.9.13.md`.

- **Tên mới: Label Assist.** Chữ trên giao diện không còn nhắc SAM3 / CVAT. Cài đặt, token và tự cập nhật giữ nguyên.
- **Bước 3 job 3D:** nút **Chọn hết (n)** / **Bỏ chọn hết (n)** áp lên danh sách đang hiện (rổ nào cũng được); lọc
  **Track / Shape**; lý do của Claude ngắn (câu đầu, đầy đủ khi rê chuột).
- **Tag & thuộc tính** (tab Gợi ý): **Rà frame này** / **Rà cả job** cho Claude xem ảnh và đề xuất sửa tag frame và
  thuộc tính của nhãn đã có. Chỉ hiện giá trị khác hiện tại; bạn tick rồi mới ghi. Tag đã có giờ được cập nhật (trước
  đây chỉ tạo mới nên bị bỏ tick). Nhận ảnh fisheye tốt hơn và đọc tên camera trong tên file (FV / RV / MVL / MVR).
- **Lane / drivable:** direct / alternative chọn theo tên giá trị (trước theo thứ tự trong task nên có task bị đảo).
  Mỗi vạch lane được đo màu, liền / đứt, đơn / đôi, vị trí (ego_left / ego_right / left / right); luôn đánh dấu cần
  kiểm lại. Prompt Claude có quy ước cảnh đường và đọc mặt biển báo.
- **Tự học:** thuộc tính bạn sửa tay sau khi tool ghi, tag bạn tự đánh, và cỡ cuboid 3D bạn hay đánh theo class.
  Track lệch cỡ quen hơn 25% có ghi chú và chuyển sang rổ Cần xem; tool không tự đổi cỡ.
- **Công cụ 3D** (gộp từ 3 extension, tác giả đã đồng ý): cỡ / độ sáng / màu điểm, vòng khoảng cách, khoá chọn, kéo
  cạnh cuboid, đặt xuống đất, xoay giữ khung (Alt+R / Alt+T), đổi Shape ↔ Track, copy cuboid, chỉ giữ điểm quanh
  cuboid, tô camera, chế độ bay (Z). App desktop tự chạy kèm; Tampermonkey cài thêm `/tools-3d.user.js` từ backend.
- **Chưa kiểm trên máy thật:** công cụ 3D mới chỉ test trong trình duyệt giả; rà tag / thuộc tính và lý do ngắn chưa
  chạy với Claude thật. Ghi bằng mục Tag & thuộc tính chưa hoàn tác được bằng nút Hoàn tác của tool.

## 0.9.12 (2026-11-26)

Bản vá: Claude ở job 3D không còn báo "Claude trả lời không đúng định dạng JSON". Chi tiết ở `docs/CHECKLIST_0.9.12.md`.

- **Nguyên nhân:** tool gọi Claude với giới hạn 4.000 token cho câu trả lời. Các model mới luôn suy nghĩ trước khi trả
  lời, và phần suy nghĩ cũng tính vào giới hạn đó: với Claude Fable 5.2 (mức suy nghĩ mặc định cao) Claude dùng hết chỗ
  trước khi viết xong JSON, câu trả lời bị cắt cụt nên mọi lô đều lỗi và kết quả chỉ còn phần hình học.
- **Không còn giới hạn token ở tool:** mỗi lần gọi cho Claude dùng mức tối đa của model; chỉ phần Claude thật sự viết
  mới tính tiền. Gọi kiểu streaming để câu trả lời dài không bị hết giờ.
- **Mặc định Claude Opus 5.5, effort medium.** Ở **Cài đặt → AI soạn guideline** có ô **Model** (gợi ý sẵn Opus 5.5,
  Sonnet 5.5, Haiku 5.5, Fable 5.2) và ô **Effort** (Thấp / Vừa / Cao / Tối đa / Mặc định của model). Đổi model hoặc
  effort thì **áp dụng ngay**, không cần bật lại backend. Ai đã điền model riêng (ví dụ `claude-fable-5-2`) vẫn giữ
  model đó, chỉ cần chọn lại nếu muốn đổi.
- **Panel ghi rõ Claude nào đang chạy:** chip "Claude AI: bật · claude-opus-5-5 · effort medium" ở job 3D, và cùng dòng
  đó ở ô "Claude xem ảnh" tab Gợi ý.
- **Nhật ký khi Claude trả lời hỏng:** backend ghi model, effort, lý do dừng (`stop_reason`), số token (cả phần suy
  nghĩ) và 300 ký tự đầu câu trả lời; không ghi API key. Câu trả lời đọc không được thì thử lại một lần; lần hai vẫn
  hỏng thì panel báo kèm lý do dừng.

## 0.9.11 (2026-11-26)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.11.md`.

- **Ghi "Shape từng frame" ở job 3D:** Bước 3 của tab Cả job có lựa chọn **Ghi dạng: Track / Shape từng frame**. Shape
  dùng chung phiên (camera, Claude, 3 rổ): mỗi track đã tick thành một cuboid ở mỗi frame tool thấy vật, kích thước khoá
  theo frame rõ nhất. Frame bị che (nội suy) chỉ ghi khi tick "Ghi cả frame nội suy". Cuboid đã có trong job (cùng
  label, cách dưới 1 m) không ghi trùng. Vật chỉ thấy ở 1 frame hiện ở rổ Nghi rác, không tick sẵn. Mặc định: job ảnh
  rời ghi shape, job video ghi track; hoàn tác được cả lần ghi.
- **Claude đọc guideline của project:** guideline bạn nạp ở tab Guideline (profile của project, hoặc "Nạp guideline")
  được gửi cho Claude ở job 3D: định nghĩa từng label và các đoạn liên quan (khoảng 6.000 ký tự). Dòng "Claude đọc
  guideline" dưới ô Claude cho chọn **Đoạn liên quan / Cả guideline / Không gửi**. Job chưa có guideline vẫn chạy như
  trước, panel nhắc nạp ở tab Guideline. Với Anthropic, phần guideline được cache giữa các lô (rẻ hơn ở lô sau).
- **Model CenterPoint xuất từ Colab nạp được:** file xuất từ mmdet3d báo lỗi `MatMulBnFusion_Gemm` khi nạp; backend
  thử lại với tối ưu đồ thị tắt. Nếu model 3D vẫn lỗi, panel ghi "model 3D lỗi — đang dùng hình học" kèm lý do.
- **Hướng dẫn xuất CenterPoint mới:** Colab dùng Python 3.13 nên cách cũ (`mim install`) không chạy. Script và notebook
  mới `scripts/export_centerpoint_onnx.ipynb` tạo Python 3.10 riêng bằng uv, chạy CPU.

## 0.9.10 (2026-11-26)

Bản vá: phiên dựng cuboid 3D tiếp tục được từ chỗ dừng. Chi tiết ở `docs/CHECKLIST_0.9.10.md`.

- **Claude không còn làm hết giờ:** trước đây bước "Pha 3/3: Claude nhận diện & kiểm duyệt" là MỘT request cho mọi
  track, job nhiều track dễ quá 5 phút và báo hết giờ. Giờ panel gửi từng lô 8 track, mỗi lô một request ngắn, và hiện
  tiến độ "Pha 3/3: Claude … (16/40 track)".
- **"Tạm dừng / Hủy" dừng thật:** dừng sau lô đang chạy (kể cả giữa các lô Claude), phần đã chạy giữ trên backend.
- **Nút "Tiếp tục từ chỗ dừng":** hiện khi bạn bấm dừng, khi hết giờ hoặc lỗi mạng giữa chừng. Chỉ chạy phần còn
  thiếu: frame chưa gửi / chưa dựng, track chưa đối chiếu camera, track chưa qua Claude (và chấm lại các track lần
  trước Claude lỗi). Kèm "Xem kết quả đã có" để duyệt ngay phần đã xong, và "Bỏ phiên này".
- **Tải lại trang (F5) vẫn tiếp tục được:** mã phiên nhớ theo job trong 2 ngày. Backend đã khởi động lại (phiên mất)
  thì panel báo rõ và chạy lại từ đầu.

## 0.9.9 (2026-11-26)

Bản vá nhỏ: SAM3 ở job 3D không còn đòi cứng 6 GB VRAM trống. Chỉ ảnh hưởng khi chưa cài RT-DETR (có RT-DETR thì tool
luôn lọc rác bằng RT-DETR như 0.9.8).

- **Ngưỡng VRAM theo card:** đối chiếu ảnh camera bằng SAM3 ("Gợi ý cuboid frame này") nạp SAM3 khi VRAM trống khoảng
  3.5 GB (card nhỏ: 55% tổng VRAM), thay cho 6 GB cố định trước đây (card 6–8 GB gần như không bao giờ đủ).
- **Lựa chọn mới trong Cài đặt của app → Backend và GPU → "SAM3 ở job 3D":** Tự động (mặc định) / Luôn nạp khi tôi
  tick / Không dùng SAM3 ở job 3D. Áp dụng khi bật lại backend.
- **Thiếu VRAM không làm hỏng gợi ý:** nạp hoặc chạy SAM3 mà hết bộ nhớ GPU thì tool nhả SAM3, dọn VRAM, báo một dòng
  lý do, cuboid vẫn trả về (chỉ chưa được đối chiếu ảnh).
- **Panel nói rõ đang lọc bằng gì:** dòng "Lọc rác bằng ảnh" ở tab Gợi ý ghi RT-DETR / SAM3 / SAM3 nếu đủ VRAM / đang
  bỏ qua kèm lý do.

## 0.9.8 (2026-11-25)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.8.md`. Bản này sửa các lỗi làm job 3D "đánh loạn" ở 0.9.7 và cho các
bước kiểm tra (ảnh camera, Claude) chạy thật.

- **Ảnh camera không còn bị mất:** 0.9.7 báo "frame … ảnh camera lỗi: name 'lidar_assist' is not defined" cho mọi
  frame (thiếu import trong phiên 3D), nên panel ghi "không có ảnh camera" và bước đối chiếu đứng ở 0/40. Đã sửa.
- **Bật Claude không còn lỗi 500 `KeyError: 'center'`:** track gửi cho Claude và cho bước đối chiếu camera giờ có đủ
  tâm, hướng, số điểm, ảnh của keyframe rõ nhất. Claude lỗi (key sai, hết quota, 429, quá tải) thì báo một dòng lý do
  rõ ràng, các track đó vào rổ "Cần xem", phiên không dừng.
- **Rổ trung thực:** track chưa được camera hay Claude kiểm thì vào "Cần xem", không còn tự vào "Tin cậy cao" (0.9.7:
  109/109 track "Tin cậy cao" dù không ai kiểm). Trailer nhỏ và construction vehicle chỉ "Tin cậy cao" khi camera xác
  nhận (trailer: hoặc xe kéo ngay trước đã được xác nhận). Track chỉ thấy ở 1–2 frame của job dài, hoặc luôn rất ít
  điểm, vào "Nghi rác".
- **Lọc rác bằng ảnh camera (RT-DETR):** bộ dò vật 2D RT-DETR r18vd (COCO, Apache-2.0, ~83 MB) tải ở trang Thành phần.
  Box 3D chiếu lên ảnh mà không có xe / người thì vào "Nghi rác" (thùng rác, nhà vệ sinh di động, cột, tường). Dùng cho
  cả "Gợi ý cuboid frame này" lẫn cả job. Sửa luôn bộ đọc kết quả: điểm sigmoid (trước dùng softmax nên gần như không
  box nào qua ngưỡng) và toạ độ chuẩn hoá (trước bị co về góc trái trên).
- **Đối chiếu bằng SAM3 ở job 3D:** SAM3 chưa nạp thì nạp khi VRAM trống đủ (mặc định 6 GB, đổi bằng
  `SAM3_3D_SAM3_MIN_FREE_MB`), không đủ thì báo lý do thay vì lặng lẽ bỏ qua.
- **Model 3D thật (CenterPoint, nuScenes):** chọn file `.onnx` ở trang Thành phần thì tool dựng cuboid bằng model nhận
  ra xe / người trong point cloud thay cho gom cụm + đoán theo kích thước. Backend tự chia pillar, giải mã, lọc trùng
  (circle NMS), dời độ cao mặt đất về như nuScenes; một frame lỗi thì frame đó quay về hình học. File xuất bằng
  `scripts/export_centerpoint_onnx.py` (chạy trên Colab). Trọng số học trên nuScenes: chỉ dùng cho nghiên cứu.
- **Claude cho từng frame ở job 3D:** ô "Dùng Claude AI cho frame này" ở tab Gợi ý: Claude xem ảnh camera có khung
  chiếu, bỏ tick vật không phải xe / người, sửa class. Chip "Claude AI: bật/tắt" giờ theo ô tick của bạn.
- **Panel nói rõ đang dùng gì:** một dòng "Dựng cuboid: model 3D / hình học · Lọc rác bằng ảnh: RT-DETR / chưa có";
  lỗi lặp lại (40 frame cùng một lỗi) gộp thành một dòng có đếm; bước đối chiếu camera chạy hết mọi track (trước chỉ
  50 track đầu).
- **App desktop:** trang Thành phần có ONNX 2D / 3D, setup không còn kẹt khi đã đủ thành phần, banner "cần cập nhật"
  không còn hiện sai cho ONNX.
- **Cho người phát triển:** `AGENTS.md` + `docs/agents/` (issue tracker GitHub, domain docs).

## 0.9.7 (2026-11-25)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.7.md`. Bản này triệt tiêu nguồn lỗi `cudaErrorIllegalAddress`, nâng
cấp dựng cuboid 3D theo spec 3D v2, và làm lại giao diện job 3D theo luồng 3 bước.

- **Job 3D không còn làm sập CUDA:** bắt đầu phiên 3D thì backend chủ động nhả model 2D đang giữ VRAM (SAM3, pose,
  mặt, SAM3 Video, re-ID, độ sâu) — hết tranh chấp CUDA context, nguồn chính của `cudaErrorIllegalAddress`. Đối chiếu
  ảnh camera chỉ chạy khi SAM3 đã nạp sẵn, không bao giờ nạp mới giữa request 3D.
- **Hạ tầng ONNX GPU chuẩn bị sẵn:** chọn Execution Provider theo máy (TensorRT tuỳ chọn → CUDA giới hạn VRAM theo
  tỉ lệ trống → CPU dự phòng), tự nạp DLL CUDA/cuDNN từ torch/lib trên Windows, cảnh báo khi cài cả onnxruntime CPU
  và GPU. Model 2D/3D ONNX (RT-DETR / D-FINE, PointPillars / CenterPoint) khai báo kèm giấy phép trong bảng cấu hình
  rời để chốt với mentor, chưa cài thì luồng hình học thuần vẫn chạy như cũ.
- **Hình học 3D mạnh hơn:** L-shape fitting khít cạnh vật (không phình/co box như minAreaRect), gom cụm qua cKDTree,
  mặt đất cục bộ bản numba (tuỳ chọn, có fallback numpy), đọc luật track từ guideline (keyframe che tối đa, ±% kích
  thước, class khoá yaw theo bề ngang).
- **Tracking 3D chuẩn QC:** Kalman hằng vận tốc + Hungarian thay ghép tham lam; khoá kích thước theo frame dày điểm
  nhất (±5%); occluded ≤ N keyframe / outside độc lập, ràng buộc cứng không bao giờ bật đồng thời cả hai; kết thúc
  track là outside, không occluded.
- **Hiệu chỉnh camera 3 tầng:** dữ liệu CVAT → preset bộ cảm biến chuẩn (nuScenes / KITTI / Waymo) → căn từ 2-3 box
  mẫu bạn vẽ tay; thiếu góc nào bù từ tầng dưới.
- **Đối chiếu camera bằng ONNX 2D:** frustum splitting tách cụm xe dính nhau theo hộp 2D; khu chiếu trống thì bỏ tick
  sẵn (nghi rác), thấy vật khác class thì gắn cờ — không đụng SAM3.
- **Claude Vision 3D toàn trình:** Pha 1 nhận diện / lọc rác / gán nhãn theo cấp track (6-10 track/lô, ảnh BEV + camera
  đánh số), Pha 2 kiểm duyệt toàn bộ trackset; trả về 3 rổ Tin cậy cao / Cần xem / Nghi rác; lỗi mạng tự thử lại.
- **Phiên 3D chạy theo lô:** endpoint `/lidar/v2/session/*` (init → frames → geometry → vision → llm_batch → result)
  với checkpoint từng lô, hủy an toàn GIỮ kết quả đã chạy, lỗi giữa chừng chỉ thử lại lô lỗi. Không timeout kiểu chạy
  nguyên khối nữa.
- **Giao diện job 3D làm lại theo 3 bước:** Bước 1 thiết lập nhanh (1 dòng trạng thái + công tắc Claude + mục Nâng cao
  gập kín), Bước 2 một nút chính với tiến độ phân pha (không ước lượng giây còn lại), Bước 3 filter pills (Cần xem /
  Tin cậy cao / Nghi rác / Tất cả), ghi chú tiếng Việt thay nhãn cờ kỹ thuật, nút "Tới frame rõ nhất", thanh ghi ghim
  đáy. Mục 2D của job 2D ẩn hoàn toàn trong job 3D. Thu gọn panel thành thanh nhỏ vẫn thấy tiến độ.
- **i18n:** 99 chuỗi mới có bản tiếng Anh (2450/2450).

## 0.9.6 (2026-11-24)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.6.md`. Bản này làm cho job cuboid 3D dùng được thật, backend chạy lâu
không chậm dần, theo dõi không còn đứt vì hết giờ, occluded / outside theo % thân bị che.

- **Mức cấu hình** (Cài đặt panel, như chỉnh đồ hoạ trong game): Tự động / Nhẹ / Cân bằng / Chất lượng / Tối đa.
  Tự động chọn theo VRAM của GPU. Mức quyết định số prompt mỗi label, độ dày khi theo dõi, model phụ nào được dùng.
- **Backend không chậm dần:** thiếu VRAM thì nhả model phụ lâu không dùng trước khi nạp model mới; sau lượt nặng thì
  trả bộ nhớ thừa; rảnh thì dọn theo mức cấu hình. Cài đặt panel hiện VRAM đang dùng và model đang nạp.
- **Theo dõi không đứt vì hết giờ:** kết quả từng frame được lưu; dừng hay lỗi thì lần sau chạy tiếp từ chỗ dở.
  Một lượt quá 5 phút thì backend được báo dừng lượt đó, panel thử lại từng frame.
- **occluded / outside theo % diện tích toàn thân bị che**, đổi theo từng frame:
  - ngưỡng lấy từ guideline (vd "che hơn 35% thì occluded, trên 60% thì outside"), không có thì mặc định 35% / 60%;
  - sửa ngay ở mục "Ngưỡng che khuất" của tab Cả job (nhớ theo task);
  - có trễ giữa các trạng thái, một frame lẻ không làm đổi trạng thái;
  - người hiện lại sau outside vẫn giữ ID cũ (trước đây outside kéo tới hết video);
  - frame model bỏ sót người: SAM3 tìm lại đúng chỗ dự đoán; thấy thì tính % bị che, không thấy mới outside.
- **Model phụ mới** (tuỳ chọn, cài ở mục Thành phần của app):
  - nhận lại người DINOv2-small: nối ID theo ngoại hình, ít nhầm giữa hai người mặc giống nhau;
  - độ sâu Depth Anything V2 Small: biết ai đứng trước, chỉ người đứng sau mới bị tính là bị che;
  - pose toàn thân RTMW (133 điểm, chạy CPU): skeleton có điểm tay / bàn chân; điền thuộc tính tay trái / phải cho
    hộp bàn tay.
- **Job cuboid 3D làm lại:**
  - chiều cao phải khớp bảng cỡ; dài / rộng được nhỏ hơn (vật bị che) nhưng không lớn hơn; cụm không khớp class nào
    thì bỏ, không gán bừa;
  - chỉ thấy đuôi / một phần vật: xoay đúng hướng, kéo cỡ theo bảng, dời tâm ra phía khuất;
  - phạm vi theo class (xe ≤ 50 m, người / xe hai bánh ≤ 40 m, rào chắn ≤ 30 m, hoặc theo guideline);
  - số điểm tối thiểu theo khoảng cách; mặt đất theo từng ô 8 m; bỏ cụm lơ lửng (biển, tán cây); tách dãy rào chắn;
  - đối chiếu ảnh camera đi kèm (CAM_FRONT, CAM_BACK…): tự dò hướng camera, SAM3 xác nhận vật, thấy thùng rác / nhà
    vệ sinh di động thì bỏ tick;
  - nhớ vật bạn bỏ khi ghi, lần sau bỏ tick sẵn vật cùng kiểu;
  - bản đồ nhỏ nhìn từ trên, đề xuất nhóm theo class, xếp theo độ tin, đề xuất yếu ẩn sẵn;
  - "Kiểm tra dữ liệu job 3D" và "Tự chỉnh theo cuboid bạn đã đánh";
  - tab Label của job 3D: sửa bảng cỡ, phạm vi, số điểm, prompt camera cho từng label.

## 0.9.5 (2026-11-24)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.5.md`. Hướng chung của bản này: tool thích nghi theo guideline và
cách BẠN chốt nhãn của từng project, không viết luật riêng cho từng label.

- **Claude xem ảnh** (cần Anthropic API key trong Cài đặt của app; tắt được bằng ô "Claude xem ảnh" ở tab Gợi ý):
  - mỗi lần gợi ý, tool gửi frame đã đánh số từng đề xuất, cộng ảnh phóng to cho vật nhỏ, kèm guideline, label,
    thuộc tính và các lần bạn đã sửa;
  - Claude điền thuộc tính và tag theo đúng giá trị của task;
  - xét `occluded` / `outside` theo chính vật, và từng bộ phận của skeleton (kính râm, mũ, ria che miệng…);
  - đề nghị bỏ đề xuất guideline không gán (người trong ảnh chụp, thấy quá ít);
  - chỉ ra vật SAM3 bỏ sót để SAM3 vẽ lại;
  - có giới hạn số lần mỗi ngày (mặc định 500, đổi trong Cài đặt của app).
- **Trí nhớ của project** (tab Tự học):
  - tool nhớ giá trị bạn chốt mỗi lần bấm Ghi, so với giá trị nó gợi ý;
  - học quy ước tên file (vd `_MVL` là camera gương trái) và giữ tag theo chuỗi ảnh;
  - Claude tóm các lần sửa thành "bài học" cho project; bạn cũng tự viết được luật, xoá được luật sai.
- **Chọn thuộc tính ngay trên panel:** mỗi đề xuất có ô chọn cho từng thuộc tính (giá trị tool / Claude đã chọn
  sẵn, ô vàng là chỗ cần bạn chọn); bấm `occluded` / `visible` để đổi. Không phải sửa trong CVAT sau khi ghi.
- **occluded theo chính vật:** tool không còn tự đặt `occluded` chỉ vì hai khung chồng nhau, mà gắn cờ để xem
  (hoặc Claude quyết định).
- **Skeleton mặt:** kính râm che mắt không còn làm mất cả mũi và môi. Luật "thấy dưới ngưỡng thì Outside cả
  skeleton" chỉ áp khi guideline ghi ngưỡng cho chính skeleton đó. Tool tìm thêm mũ và ria làm vật che.
- **Skeleton người:** bỏ tick sẵn người thấy quá ít điểm và người nằm trong khung ảnh, poster, màn hình, gương.
- **Polygon / polyline theo guideline:** khi tạo Profile cho project, tool đọc định nghĩa để chọn cách dựng hình:
  - gộp các mảnh thành một vùng (crosswalk là một polygon bao các vạch);
  - vùng mặt đường liền với xe (drivable tự ra, có thuộc tính làn đang đi / làn bên cạnh);
  - mép vùng mặt đường làm road_curb;
  - vạch nằm trong vùng crosswalk không thành lane.
- **Tag:** nhận ra ảnh fisheye khi chỉ hai góc tối; không biết hướng thì để bạn chọn thay vì ghi `front`.
- **Theo dõi nhanh hơn, giữ độ chính xác:**
  - SAM3 chạy bf16 / fp16 trên GPU, VRAM giảm khoảng một nửa;
  - chế độ "Thông minh" chạy SAM3 trên keyframe, kiểm tra giữa mỗi khoảng, chỗ nội suy lệch thì chạy từng frame;
  - chọn "Mọi frame" để chạy như cũ.

## 0.9.4 (2026-11-23)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.4.md`.

- **Profile cho project** (tab Guideline, mục đầu tiên): tool dựng cách gợi ý riêng cho project từ chính label của task,
  không cần file taxonomy, không cần có label trước:
  - một job gộp được nhiều loại: box, polygon, polyline, mask, **skeleton** (thân 17 điểm, mặt 13 điểm…), **tag ảnh**;
  - skeleton ghép từng điểm theo tên điểm (vd `left_eye_outer`, `mouth_left`), theo quy ước trái/phải của guideline;
  - thuộc tính tự điền khi đo được từ ảnh (chạm mép, bị che, vùng rìa fisheye, màu đèn), còn lại để bạn chọn;
  - kích thước tối thiểu đọc từ guideline (vd người dưới 60 px không gợi ý);
  - **Thử trên frame này** trước khi **Lưu cho project**; mọi job của project tự dùng.
- **Tag ảnh** (camera, timeofday, weather, modality…): tool đoán giá trị đo được (ảnh hồng ngoại, độ sáng, fisheye,
  camera bị che), đánh dấu giá trị bạn phải chọn.
- **Cuboid 3D trên job CVAT 3D (LiDAR):** dựng cuboid từ point cloud (tách mặt đường, gom cụm, đoán class theo bảng
  kích thước của guideline), dựng track cả job với kích thước khoá, yaw theo hướng đi, nội suy khi bị che tối đa 6 frame.
  Không cần cài thêm gì.
- **Theo dõi (tracking) tốt hơn:**
  - **chọn người cần theo dõi** (P1, P2…) ở frame họ rõ nhất: tool chỉ theo dõi những người đó, cả trước và sau;
  - **vùng bỏ qua**: khoanh gương, kính, biển quảng cáo, màn hình;
  - người đứng yên suốt job (poster, phản chiếu) bị đánh cờ và bỏ chọn sẵn;
  - nối khoảng model bỏ sót, đặt `occluded` / `outside` theo khoảng khuất và mép ảnh;
  - SAM3 Video: hết `E_BACKEND_TIMEOUT` với job dài, có nút dừng, dọn mask nhiễu;
  - "Dữ liệu thông minh" trên job video có nút **Theo dõi cả job (ra track)**.
- **Soạn guideline nháp:**
  - không cần label trước, tool tự tính số ảnh mẫu;
  - câu hỏi có tiến độ, bỏ qua được, sửa lại được, xem trước câu trả lời sẽ đổi gì trong bản nháp;
  - vật có trong mục đích bạn ghi thì mặc định **Thêm class**; hai tên cùng một vật (`person` / `pedestrian`) hỏi một lần.
- **Nạp guideline** đọc được: skeleton theo mục kèm bảng tên điểm, dòng "Tag ảnh" thành từng tag, cột thuộc tính, cột
  "Dạng CVAT", checklist dạng ô tick.
- **Tự học:** học cả track, điểm skeleton hay bị kéo lệch, thuộc tính tự điền bạn hay đổi.
  **Model riêng** không còn ra 0%: thêm thành phần **Trọng số khởi đầu cho model riêng**, huấn luyện đủ số bước dù ít
  ảnh, giải thích lý do khi class chưa dùng được; học được cả polygon và mask.
- **Panel:**
  - kéo mép trái / mép dưới để đổi cỡ, hoặc chọn Gọn / Vừa / Rộng;
  - cờ thành chip ngắn, cờ cùng loại gom một chip có số đếm; đoạn giải thích dài gập lại;
  - danh sách "Nên làm trước" gom frame cùng lý do; track không chọn ẩn bớt;
  - profile chọn tay nhớ theo task; thanh trạng thái không còn bị cắt chữ.
- **App và bộ cài:**
  - trang **Hỗ trợ** và bước 1 của trình cài kiểm tra máy: Windows, ổ đĩa, RAM, Visual C++, WebView2, WSL2, Docker;
  - bộ cài tự cài WebView2 khi máy thiếu, có tuỳ chọn cài WSL2 (cho CVAT local);
  - GPU lỗi CUDA (`illegal memory access`): backend tự bật lại khi bật "Tự khởi động lại backend".
- **Sửa:**
  - nút chép nhật ký vẫn báo "Không chép được": chép thẳng trong trình duyệt của app, dự phòng bằng `clip.exe`;
  - chuyển job trong CVAT có thể giữ khoảng frame của job trước (nút "Quét 13 ảnh" dù đặt 50);
  - bỏ dòng thông báo `kernels library is not installed` lặp lại trong nhật ký.

## 0.9.3 (2026-11-22)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.3.md`.

- **AI soạn guideline bật được ngay trong app** (trước chỉ bật được bằng biến môi trường, nên panel luôn báo "Backend
  chưa cấu hình LLM"):
  - **Cài đặt → AI soạn guideline**: chọn Claude (Anthropic) hoặc máy chủ tương thích OpenAI (Ollama, LM Studio…);
  - API key lưu trong Windows Credential Manager, không ghi ra file và không có trong gói báo lỗi;
  - nút **Kiểm tra** gửi một câu ngắn (không có ảnh) để chắc key và địa chỉ đúng;
  - panel chỉ đường tới mục này khi AI chưa bật. Ảnh mẫu vẫn chỉ gửi đi khi bạn tick đồng ý.
- **CVAT trên máy này (localhost):** bấm **Mở** mà CVAT chưa chạy thì app không còn mở trang lỗi kết nối, mà:
  - kiểm tra từng bước: WSL2, Docker Desktop đã cài, Docker đang chạy, container của CVAT, CVAT trả lời;
  - nút **Khởi động CVAT**: mở Docker Desktop, bật các container CVAT (hoặc `docker compose up -d` trong thư mục CVAT
    bạn chọn), đợi CVAT sẵn sàng rồi mở trang;
  - thiếu WSL2, Docker hay CVAT thì có nút mở hướng dẫn cài chính thức;
  - áp dụng cả khi app mở thẳng CVAT lúc khởi động, nút **Mở tiếp** job và mục **Mở CVAT** ở khay hệ thống.
- **Sửa:** chép chữ (nút chép nhật ký, chép từ panel) báo lỗi `ctypes.ArgumentError: OverflowError: int too long to
  convert` trên Windows 64-bit.

## 0.9.2 (2026-11-20)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.2.md`.

- **Panel trong CVAT làm lại cho thoáng, dễ nhìn** (theo bản mẫu đã duyệt):
  - 6 tab có icon; Cài đặt chuyển thành nút bánh răng ở góc panel;
  - dòng Job / Frame và ô profile gọn trên một hàng;
  - **thanh Ghi luôn nằm dưới cùng**: nút lớn "Ghi N, sang frame tiếp", hàng dưới có Chỉ ghi, Hoàn tác, Bỏ đề xuất;
  - các tab dài (Cả job, Kiểm tra, Guideline, Tự học) chia thành mục bấm để mở hoặc gập, panel nhớ mục bạn mở;
  - Cài đặt chia nhóm (Kết nối, Khi duyệt, Khi ghi vào CVAT, Hiển thị) với công tắc; tuỳ chọn ít dùng ở mục Nâng cao.
- **Chép và bôi đen chữ được trong app:**
  - nút chép nhật ký hoạt động (trước báo "Không chép được");
  - bôi đen được nhật ký, key, giấy phép, và cả chữ trong cửa sổ CVAT.
- **Nhật ký mặc định chỉ hiện lần chạy này**, lỗi của các lần trước không lẫn vào. Bấm "Lần chạy này" để xem mọi lần.
- Release chỉ còn một file exe (`SAM3-Label-Assist-Setup-<bản>.exe`). App 0.9.0 trở về trước tải bản mới bằng nút
  "Mở trang Releases" một lần.

## 0.9.1 (2026-11-20)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.1.md`.

- **Bộ cài tự cài Microsoft Visual C++** khi máy thiếu (Windows hỏi quyền admin một lần), thay vì chỉ báo lỗi.
- **Kiểm tra nhanh sau khi cài:** bước "Sẵn sàng" tự chạy SAM 3 trên một ảnh mẫu và báo "Mọi thứ hoạt động" hoặc lỗi
  kèm cách sửa. Chạy lại được ở trang Hỗ trợ.
- **Cập nhật an toàn:**
  - trước khi cài bản mới, app tự sao lưu profile, guideline, dữ liệu tự học và cài đặt (giữ 3 bản);
  - bản mới không mở được thì tự quay về bản cũ và báo cho bạn;
  - cài đặt của mọi bản cũ đều đọc được; file cài đặt hỏng được giữ lại, không bị ghi đè.
- **Trang Giới thiệu:** phiên bản, giấy phép của SAM 3 (tóm tắt và toàn văn) và mọi phần mềm, model đi kèm. Mở bằng
  cách bấm số phiên bản ở thanh bên.
- **Thống kê công việc ở Tổng quan:** số nhãn đã ghi hôm nay, số frame, thời gian tiết kiệm ước tính, biểu đồ 7 ngày,
  nút xuất CSV để báo cáo với nhóm.
- **Báo rõ khi panel và backend lệch bản:** nói bên nào cũ hơn và cách cập nhật (Tampermonkey, app, hay máy chia sẻ).
- **Hướng dẫn sử dụng cho người gán nhãn** có ảnh minh hoạ: `docs/HUONG_DAN.md` (mở từ app: Giới thiệu → Hướng dẫn
  sử dụng). Thêm trang quyền riêng tư `docs/PRIVACY.md`.
- Sửa: chữ "null" hiện dưới dòng Job/Frame trong panel.
- Sửa: thống kê trong panel tính ngày theo giờ UTC (ở Việt Nam, việc làm lúc 0h-7h sáng bị tính sang hôm trước).
- **Đổi tên thành SAM3 Label Assist** (trước là SAM3 CVAT Assist), vì tool sẽ hỗ trợ cả các nền tảng gán nhãn khác.
  - Cập nhật từ bản cũ giữ nguyên dữ liệu, token Hugging Face đã lưu, đăng nhập CVAT và chế độ tự chạy cùng Windows.
  - Lối tắt ở Desktop và Start Menu đổi sang tên mới, không để lại lối tắt tên cũ.
  - Bộ cài tên mới là `SAM3-Label-Assist-Setup-<bản>.exe`. Release vẫn kèm bản tên cũ để app 0.9.0 trở về trước tự cập
    nhật được.
  - Người dùng Tampermonkey: script vẫn giữ tên cũ trong Tampermonkey để không bị chạy hai panel cùng lúc.
- Sửa: chữ "vừa xong" ở job gần đây chưa dịch khi dùng tiếng Anh.

## 0.9.0 (2026-11-20)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.9.0.md`.

- **Sửa lỗi bấm Bật backend / Mở CVAT không có phản ứng** (có từ 0.8.0). Lỗi nằm trong app, không phải do máy thiếu gì.
  Bản cài không cần `Set-ExecutionPolicy` hay `run.ps1`.
- **Bảng điều khiển làm lại theo bản mẫu:** sáu trang ở thanh bên (Tổng quan, Trang gán nhãn, Thành phần,
  Dùng chung nhóm, Hỗ trợ, Cài đặt) và bộ icon riêng.
  - Tổng quan: trạng thái backend, card, VRAM, nhiệt độ GPU; mở nhanh trang gán nhãn và job gần đây.
  - Backend lỗi thì nói rõ nguyên nhân (ví dụ thiếu Microsoft Visual C++) và các bước sửa, mỗi bước một nút bấm.
  - Hỗ trợ: tạo gói báo lỗi kèm mô tả, xem nhật ký ngay trong app (lọc chữ, chỉ xem dòng lỗi, chép).
  - Cài đặt: công tắc và nút chọn; thêm giao diện sáng/tối/theo Windows.
- **Backend tự bật lại khi tắt bất ngờ** (tối đa 3 lần trong 10 phút), báo qua khay hệ thống. Tắt được trong Cài đặt.
- **Thao tác nhanh:** Ctrl+K tìm và chạy mọi thao tác, Alt+1…6 chuyển trang. App nhớ trang đang mở.
- **Hộp thoại dễ đóng hơn ở mọi nơi:**
  - bảng điều khiển: Esc, bấm ra ngoài hoặc ✕;
  - panel trong CVAT: hộp thoại riêng thay hộp thoại của trình duyệt (Esc, bấm ra ngoài, Enter để đồng ý).
- **Nút nào bấm cũng có phản hồi:** vòng xoay khi đang chạy, thông báo khi xong. Xoá trang gán nhãn có nút Hoàn tác.
- Trang gán nhãn có ghi nền tảng (hiện là CVAT), chuẩn bị cho các nền tảng gán nhãn khác.

## 0.8.3 (2026-11-20)

Chi tiết và kết quả test ở `docs/CHECKLIST_0.8.3.md`.

- **Logo mới:** chữ S vẽ bằng nét polyline có đỉnh.
  - Dùng ở file exe, bộ cài, lối tắt, khay hệ thống, cửa sổ app, panel trong CVAT, tab trình duyệt của backend.
  - Cỡ nhỏ (16–24 px) dùng nét dày riêng cho dễ nhìn.
- **Taskbar hiện đúng icon và tên SAM3 CVAT Assist**, không còn biểu tượng của Python.
- **Màn hình chờ có logo** hiện ngay khi mở app, tự đóng khi cửa sổ app hiện.
- **Cửa sổ cài đặt làm lại theo bản mẫu:**
  - cột trái xanh đậm có logo và 6 bước; bước xong có dấu ✓, bước đang làm tô đậm;
  - thanh nút Huỷ / Quay lại / Tiếp cố định ở dưới;
  - trang tải có thanh tiến độ tổng, tốc độ, thời gian còn lại, trạng thái từng thành phần, nhật ký thu gọn;
  - trang "Sẵn sàng" ở cuối.
- **Bảng điều khiển** cùng kiểu: cột trái có mục lục nhảy tới từng phần; sáng/tối theo Windows.
- **Bộ cài** có dải màu thương hiệu và logo; lối tắt gom chung một biểu tượng trên taskbar.

## 0.8.2 (2026-11-20)

- **Sửa ô chọn ngôn ngữ của bộ cài:** bản 0.8.1 hiện "English" hai lần, giờ hiện "Tiếng Việt" và "English".
  Windows tiếng Việt tự chọn sẵn Tiếng Việt.

## 0.8.1 (2026-11-20)

Chi tiết từng mục, cách test và lỗi đã sửa ở `docs/CHECKLIST_0.8.1.md`.

- **Giao diện tiếng Anh đầy đủ.** Chọn English ở tab Cài đặt của panel, ở góc trên bảng điều khiển của app, hoặc ngay
  khi mở bộ cài. Một lựa chọn dùng chung cho cả panel, bảng điều khiển, khay hệ thống, thông báo và "Có gì mới".
  - Dịch toàn bộ: panel, bảng điều khiển, bộ cài, thông báo của backend, tên profile, trang duyệt guideline.
  - Bản nháp guideline và câu hỏi gửi LLM viết theo ngôn ngữ đã chọn.
- **Mã lỗi cố định.** Mỗi lỗi kèm một mã kỹ thuật (ví dụ `E_BACKEND_UNREACHABLE`, `E_HF_NOT_APPROVED`, `E_GPU_OOM`),
  giống nhau ở mọi ngôn ngữ, để tra cứu và báo lỗi dễ hơn.
- **Nhật ký luôn bằng tiếng Anh kỹ thuật**, kể cả khi giao diện là tiếng Việt; gói báo lỗi cũng vậy.
- **Bấm điểm dùng SAM 3 Tracker.** Model điểm riêng của SAM 3, nằm sẵn trong trọng số đã tải, không cần tải thêm.
  - Chỉ nạp khi bạn bấm điểm, tự nhả sau 5 phút không dùng.
  - Thiếu VRAM hoặc lỗi thì tự quay về cách cũ.
- **Chuẩn bị ký số bộ cài:** quy trình build hỗ trợ SignPath và chứng chỉ PFX, hướng dẫn ở `docs/SIGNING.md`.
- **Cho người phát triển:** chuỗi tiếng Việt mới trong mã mà chưa có bản dịch thì test báo lỗi
  (`scripts/i18n_extract.py`, `scripts/i18n_build.py`).

## 0.8.0 (2026-11-20)

37 cải tiến; chi tiết từng mục, cách test và lỗi đã sửa ở `docs/CHECKLIST_0.8.0.md`.

- **Gán nhãn nhanh hơn từng frame.**
  - Tool chạy sẵn gợi ý cho frame tiếp theo trong lúc bạn duyệt, sang frame là có ngay.
  - **Alt+Enter**: ghi rồi sang frame tiếp.
  - Duyệt bằng phím (Alt+J/K chọn, Alt+X tick, Alt+Delete bỏ), hoặc giữ Alt rồi bấm lên ảnh.
  - Thanh ngưỡng và nút ẩn class lọc tức thì.
  - Hoàn tác tới 20 lần ghi gần nhất (Alt+Z).
- **Nhãn đúng hơn ngay lần đầu.**
  - Tool kiểm luật QA trước khi ghi.
  - Tự điền truncated/occluded khi label có hai thuộc tính đó.
  - **Bấm điểm** để tách vật.
  - Giới hạn số đỉnh và làm mượt polygon theo profile.
  - Nhắc khi frame này ít vật hơn frame bên cạnh.
- **Việc dài.**
  - Gợi ý cả job tạm dừng / tiếp tục được, kể cả sau khi tắt trình duyệt, kèm thời gian còn lại.
  - Duyệt kết quả cả job dạng lưới ảnh nhỏ.
  - Thông báo khi việc dài xong.
- **App desktop.**
  - Nạp sẵn model và khởi động nóng; tự nhả VRAM khi rảnh (mặc định 15 phút).
  - Mở thẳng CVAT; có danh sách job gần đây.
  - Thông báo Windows.
  - Đồng hồ GPU (VRAM, nhiệt độ) trên panel.
- **Hỗ trợ và nhóm.**
  - Gửi báo lỗi một chạm (không kèm token, key, cookie hay ảnh).
  - Sao lưu / khôi phục; đồng bộ profile, guideline và bài học qua thư mục chung.
  - Một máy GPU phục vụ cả nhóm trong LAN (có key); máy không có GPU dùng backend của máy kia.
  - Chế độ reviewer tô nhãn do tool ghi mà chưa ai sửa.
  - Tự học tách theo từng người.
  - Báo cáo năng suất CSV.
- **Dữ liệu thông minh.**
  - Gợi ý frame nên làm trước (khác lạ, khó, chưa có nhãn).
  - Keyframe theo chuyển động, và gợi ý cả job chỉ trên keyframe.
  - Tìm frame bằng chữ (SAM3).
  - Đo độ đồng thuận giữa hai job.
- **Model riêng của dự án.** Một detector nhỏ học từ nhãn hộp bạn đã duyệt. Chỉ class nào đạt chuẩn mới được dùng, nhanh hơn SAM3 nhiều lần.
- **Nền tảng.**
  - Đầu nối Label Studio (ML backend).
  - Bước ký số bộ cài tự bật khi repo có chứng chỉ.
  - Giao diện tiếng Anh (một phần).
  - Chạy từ mã nguồn trên macOS/Linux.
  - Phím tắt tự đặt, cỡ chữ, tương phản cao.
  - Hướng dẫn lần đầu và thống kê phiên.

## 0.7.0 (2026-11-19)

- **Không tải lại thứ đã có.**
  - Trước khi tải, app quét máy, gồm bộ nhớ đệm Hugging Face của bản cài tay cũ (0.3.x – 0.5.x), thư mục tool cũ
    trong Downloads, Desktop, Documents, và thư mục bạn tự thêm.
  - Trọng số SAM 3, ViTPose và model khuôn mặt đã có thì được dùng lại sau khi kiểm đúng mã băm.
  - Dùng lại bằng liên kết cứng nên không tốn thêm ổ đĩa.
- **Chỉ cập nhật phần cần.**
  - Bước đầu của trình cài liệt kê từng thành phần: đã có và đúng bản, cần cập nhật, hay dùng lại được, kèm dung lượng phải tải.
  - PyTorch được ghim bản: app mới chỉ bắt tải lại khi thật sự cần bản PyTorch khác.
  - Trọng số có bản mới trên Hugging Face thì chỉ tải các file đã đổi.
  - Token Hugging Face chỉ cần khi thật sự phải tải trọng số SAM 3.
- **Tự kiểm và tự cập nhật app.**
  - Mỗi ngày một lần, app hỏi GitHub Releases xem có bản mới không.
  - Có bản mới thì hiện ghi chú và nút Cập nhật: app tải bộ cài, kiểm mã SHA-256, tự cài ở chế độ cập nhật rồi mở lại.
  - PyTorch, trọng số, profile và dữ liệu tự học giữ nguyên.
  - Tắt được trong bảng điều khiển.
- **Khung "Có gì mới"** hiện một lần sau mỗi lần cập nhật, gộp các bản bạn đã bỏ qua.

## 0.6.0 (2026-11-19)

- **Bộ cài Windows một file** (khoảng 136 MB). Không cần Python, PowerShell hay Tampermonkey.
- **Trình tải thành phần ở bước cuối của bộ cài:**
  - kiểm tra máy;
  - giấy phép SAM;
  - kiểm token Hugging Face (đã được Meta duyệt chưa);
  - chỉ tải phần nặng (PyTorch, trọng số SAM 3, model skeleton nếu chọn), có thanh tiến trình và tải tiếp khi rớt mạng.
- **Cửa sổ CVAT riêng** có sẵn bảng của tool. Có danh sách địa chỉ CVAT để thêm hoặc xoá.
- **Bảng điều khiển:**
  - bật/tắt backend, xem nhật ký;
  - quản lý thành phần;
  - chạy nền ở khay hệ thống, tự chạy cùng Windows.
- **An toàn:**
  - mọi file tải về đều kiểm mã băm;
  - token chỉ gửi tới huggingface.co;
  - backend chỉ nghe trong máy, có API key ngẫu nhiên, chạy offline.

## 0.5.0

- **Tự học từ thao tác của người dùng:** giữ, sửa, đổi nhãn, xoá, bỏ tick, loại trừ, vật tự vẽ thêm. Tool tự chỉnh
  ngưỡng và cách vẽ hộp cho từng label.
- **Rà cả job** ở tab Kiểm tra.
- **Theo dõi video bằng SAM 3 Video** (thử nghiệm).
- **Loại trừ trong Tìm tương tự.**

## 0.4.4

- **Rà soát bảo mật backend:** chặn DNS rebinding, bỏ CORS mở.
- **Đọc frame thật của job.**
- **Chống đề xuất trùng.**

## 0.4.0

- **Chạy được trên CVAT local** và các trang CVAT khác.
- **Nạp guideline và `taxonomy.json`** cho task mới.
- **Gợi ý cả job** theo label chọn.
- **Quản lý profile.**
