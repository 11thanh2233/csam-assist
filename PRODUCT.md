# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

(Panel là userscript phủ lên trang gán nhãn CVAT trong trình duyệt; bảng điều khiển của app desktop Windows là trang
HTML chạy trong Edge WebView2. Cả hai dùng ngôn ngữ thiết kế web.)

## Users

- **Annotator được giao việc:** nhiều người gán nhãn không rành kỹ thuật, mới dùng tool, làm theo guideline bên giao
  việc đưa (đường phố 2D, người trong xe, skeleton, tracking, LiDAR 3D). Không cần biết lập trình.
- **Cộng đồng dùng CVAT:** tool phát hành công khai cho bất kỳ ai gán nhãn trên CVAT (và nền tảng gán nhãn khác sau
  này), với guideline và bộ label của riêng họ.

Việc của họ: gán nhãn hết job đúng guideline, nhanh, rồi qua được QA của bên giao việc.

## Product Purpose

Label Assist gợi ý nhãn ngay trong trang gán nhãn: hộp, polygon, polyline, mask, skeleton, track, cuboid 3D, tag frame
và thuộc tính của nhãn. Người dùng duyệt từng đề xuất rồi mới ghi vào job.

Thành công nghĩa là cả bốn điều:
- gán nhanh hơn (nhiều frame / job hơn mỗi giờ);
- ít phải sửa (đề xuất đúng guideline ngay, ít ô "cần xem");
- chạy tốt không cần Claude / LLM (trên máy local, không tốn tiền LLM, dữ liệu không rời máy);
- nhãn ghi ra qua được QA của bên giao việc.

## Positioning

- Chạy ngay trên trang gán nhãn đang mở: không import / export file, không cần quyền admin trên máy chủ CVAT.
- Tool chỉ gợi ý; không gì được ghi khi người dùng chưa duyệt.
- Luật theo guideline (profile), và tự học theo cách chính người dùng chốt nhãn trong từng project.
- Backend chạy trên máy người dùng (hoặc máy có GPU của nhóm / Colab); LLM là tuỳ chọn.

## Operating Context

- Người dùng làm trong trang job của CVAT (vd `cvat.edufun.ai`), panel nằm cạnh canvas; lặp lại các bước Gợi ý → duyệt
  → Ghi → sang frame tiếp hàng trăm lần mỗi job.
- Backend Python (FastAPI) chạy local, trên máy GPU dùng chung trong nhóm, hoặc trên Colab; app desktop Windows cài
  sẵn backend, model và chèn panel vào trang gán nhãn. Ngoài app, panel chạy qua Tampermonkey.
- Guideline là tài liệu của bên giao việc (PDF / DOCX / Markdown) được nhập vào thành profile.
- Dữ liệu gán nhãn là ảnh camera đường phố (cả fisheye), ảnh hồng ngoại trong xe, video, point cloud LiDAR kèm ảnh camera.

## Capabilities and Constraints

- Luật sản phẩm (bắt buộc): tool chỉ gợi ý, người dùng duyệt trước khi ghi; mặc định không gửi trường `source`; chỉ
  thêm label, không bao giờ xoá hay đổi tên label có sẵn; khi đổi một tính năng phải xem các tính năng cũ liên quan có
  cần sửa theo không.
- Khi tool không chắc thì đánh dấu "cần xem"; không được để giá trị mặc định của task trông như giá trị tool đã đo.
- Thuật ngữ trên giao diện: profile, guideline, đề xuất, Ghi, Rà (frame / cả job), "cần xem", ba rổ của job 3D (Tin cậy
  cao / Cần xem / Nghi rác), Tự học, Thành phần.
- Model: SAM 3 (giấy phép riêng của Meta), pose / mặt (ViTPose, MediaPipe, RTMW), bộ dò 3D CenterPoint ONNX, OCR
  RapidOCR; Claude (Anthropic) tuỳ chọn.
- Chưa quyết: thứ tự hỗ trợ các nền tảng gán nhãn ngoài CVAT (Label Studio mới có phần backend).

## Brand Commitments

- Tên: **Label Assist** (trước bản 0.9.1 là "SAM3 CVAT Assist"). Từ 0.9.13 chữ trên giao diện không nhắc SAM3 / CVAT.
- Tài sản có sẵn: `desktop/ui/logo.svg`, `desktop/ui/logo-small.svg`, `desktop/ui/icon.png`, `installer/icon.ico`.
- Giọng: tiếng Việt thường ngày, câu ngắn, không thuật ngữ kỹ thuật với người gán nhãn; nói thật về giới hạn, không
  phóng đại khả năng của tool.

## Evidence on Hand

- Ảnh minh hoạ giao diện cho hướng dẫn: `docs/images/guide/*.png` (14 ảnh).
- Hướng dẫn sử dụng `docs/HUONG_DAN.md`, quyền riêng tư `docs/PRIVACY.md`, nhật ký thay đổi `docs/CHANGELOG.md`
  (+ `.en.md`), checklist kiểm thử từng bản `docs/CHECKLIST_*.md`.
- Trạng thái kiểm chứng ghi trong README và checklist: nhiều phần mới chạy với model giả / CVAT giả. Chưa có số liệu đo
  tốc độ, tỉ lệ sửa, kết quả QA, lời nhận xét của người dùng hay danh sách khách hàng; không được bịa ra.
- Không đưa ảnh người thật (dữ liệu gán nhãn của người dùng) vào repo.

## Product Principles

1. **Người dùng quyết, tool gợi ý.** Mọi thứ ghi vào job đều qua tay người dùng.
2. **Trung thực về độ chắc chắn.** Không biết thì nói không biết và đánh dấu cần xem; hiện rõ giá trị đến từ đâu (đo
   ảnh, học từ ví dụ, chép từ frame trước, Claude).
3. **Không cần LLM vẫn dùng tốt.** Claude chỉ làm thêm, không là điều kiện để tool có ích.
4. **Linh hoạt theo task, học theo người dùng.** Nhận label / thuộc tính theo tên và giá trị của task, không gắn với một
   job; học từ chính những gì người dùng đã chốt trong project đó.
5. **Nhanh cho việc lặp lại.** Mỗi thao tác hay dùng đều làm được bằng phím.

## Accessibility & Inclusion

- Giao diện song ngữ tiếng Việt (chính) và tiếng Anh; chữ mới phải qua luồng dịch của repo (`scripts/i18n_*`).
- Thao tác hay dùng phải có phím tắt (Alt + phím, đổi được ở Cài đặt panel); không bắt người dùng phải dùng chuột cho
  vòng lặp Gợi ý → duyệt → Ghi.
- Người dùng là người mới, không rành kỹ thuật: lời nhắn lỗi nói việc cần làm tiếp, không đổ mã lỗi thô.
