---
name: Label Assist
description: Panel gợi ý nhãn đặt cạnh canvas gán nhãn, và bảng điều khiển của app desktop
colors:
  review-blue: "#2456d6"
  review-blue-night: "#2b66f7"
  ink: "#1d2433"
  ink-deep: "#17213a"
  slate-muted: "#5b6475"
  slate-muted-desktop: "#4a5672"
  paper: "#ffffff"
  paper-soft: "#f4f5f7"
  desk-canvas: "#f4f6fa"
  hairline: "#d9dce1"
  hairline-desktop: "#e1e5ee"
  pass-green: "#0f7b3f"
  pass-green-desktop: "#1c7c46"
  pass-green-wash: "#e3f4ea"
  caution-amber: "#a15c00"
  caution-amber-wash: "#fdf1de"
  fault-red: "#b42318"
  fault-red-wash: "#fde1dd"
  needs-gold: "#d9a400"
  needs-gold-wash: "#fff6dc"
  flag-gold-line: "#e3b341"
  flag-gold-ink: "#6b4b00"
  night-navy: "#0e1a36"
  night-navy-raised: "#1d2d55"
  night-navy-muted: "#a9b5cf"
  night-hairline: "#2a3c66"
  night-field: "#0b1530"
typography:
  body:
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "13px"
    lineHeight: 1.45
  title:
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "14px"
    fontWeight: 600
  label:
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "11.5px"
    fontWeight: 600
    letterSpacing: "0.04em"
  small:
    fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "12px"
  key:
    fontFamily: "Consolas, monospace"
    fontSize: "11px"
  desktop-body:
    fontFamily: "Segoe UI Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "14px"
    lineHeight: 1.5
  desktop-headline:
    fontFamily: "Segoe UI Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 600
  desktop-title:
    fontFamily: "Segoe UI Variable, Segoe UI, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 600
rounded:
  xs: "2px"
  sm: "4px"
  md: "8px"
  lg: "10px"
  xl: "12px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "6px"
  md: "8px"
  gap: "10px"
  lg: "12px"
  card-x: "20px"
  page-x: "32px"
components:
  button:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "6px 10px"
  button-primary:
    backgroundColor: "{colors.review-blue}"
    textColor: "{colors.paper}"
    rounded: "{rounded.md}"
    padding: "6px 10px"
  button-big:
    backgroundColor: "{colors.review-blue}"
    textColor: "{colors.paper}"
    rounded: "{rounded.md}"
    height: "42px"
    width: "100%"
  button-small:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "2px 6px"
  input:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "4px 6px"
  attr-select-needs:
    backgroundColor: "{colors.needs-gold-wash}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "2px 4px"
  status-chip-ok:
    backgroundColor: "{colors.pass-green-wash}"
    textColor: "{colors.pass-green}"
    rounded: "{rounded.lg}"
    height: "22px"
    padding: "0 9px"
  flag-chip:
    backgroundColor: "{colors.needs-gold-wash}"
    textColor: "{colors.flag-gold-ink}"
    rounded: "{rounded.lg}"
    padding: "1px 8px 1px 3px"
  desktop-card:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink-deep}"
    rounded: "{rounded.xl}"
    padding: "18px 20px"
  desktop-sidebar:
    backgroundColor: "{colors.night-navy}"
    textColor: "{colors.paper}"
    width: "236px"
    padding: "24px 18px"
---

# Design System: Label Assist

## Overview

**Creative North Star: "The Reviewer's Desk" (Bàn duyệt của người kiểm)**

Label Assist là chiếc bàn nhỏ đặt cạnh tờ giấy đang chấm: người dùng nhìn canvas gán nhãn, panel chỉ đưa ra đề xuất,
bằng chứng và một nút để chốt. Mọi thứ trên panel phục vụ một vòng lặp lặp lại hàng trăm lần mỗi job: Gợi ý → duyệt →
Ghi → sang frame. Bề mặt trắng, chữ xanh than, viền mảnh; màu chỉ xuất hiện khi nó mang nghĩa: một màu xanh cho hành
động chính và lựa chọn đang chọn, xanh lá / cam / đỏ cho trạng thái, vàng cho mục "cần xem".

Mật độ cao nhưng không chật: chữ 13 px, khoảng cách 8–12 px, panel rộng 380 px, kéo / đổi cỡ được. Bảng điều khiển của
app desktop dùng cùng màu nhấn và cùng cách vẽ nút / ô nhập, nhưng thoáng hơn (chữ 14 px, thẻ bo 12 px) với một cột trái
xanh đêm chứa logo và điều hướng, và theo chế độ sáng / tối của Windows.

**Key Characteristics:**
- Một màu nhấn xanh duy nhất (#2456d6) cho hành động chính, tab đang chọn, viền hover và vòng focus.
- Màu trạng thái luôn đi cặp chữ đậm + nền nhạt cùng tông (chip trạng thái, ghi chú).
- Vàng "cần xem" là tín hiệu riêng, không dùng cho trang trí.
- Phím tắt hiện ngay trên nút (`kbd`), không giấu trong menu.
- Phẳng, viền 1 px; chỉ lớp nổi trên trang khác (panel, hộp thoại) mới có bóng.
- Một bộ icon vẽ chung cho panel và bảng điều khiển (`docs/design/icons.json`); không dùng ký tự thay icon.
- Danh sách duyệt là phần chính: có đề xuất thì nó lên đầu, phần phụ thu vào mục gập.

## Colors

Bảng màu "giấy trắng + mực xanh than + một bút xanh", cộng bộ màu trạng thái như dấu chấm bài.

### Primary
- **Review Blue** (#2456d6): nút chính (Ghi, Gợi ý nhãn cho frame này), tab đang chọn, viền khi rê chuột, vòng focus
  2 px, viền mục đang chọn trong danh sách đề xuất. Bản tối của desktop dùng **Review Blue Night** (#2b66f7, chữ trắng trên nền này đạt 4.8:1).

### Neutral
- **Ink** (#1d2433): chữ chính của panel. Desktop dùng **Ink Deep** (#17213a).
- **Slate Muted** (#5b6475): chữ phụ, nhãn nhóm viết hoa, chú thích, icon nút phụ. Desktop: #4a5672.
- **Paper** (#ffffff): nền panel, nút thường, ô nhập, thẻ desktop.
- **Paper Soft** (#f4f5f7): dải thông tin job, thanh nút cố định ở đáy, nền chip trung tính, hover mục danh sách.
  Nền trang desktop là **Desk Canvas** (#f4f6fa).
- **Hairline** (#d9dce1): mọi viền 1 px và đường kẻ chia vùng. Desktop: #e1e5ee.

### Status
- **Pass Green** (#0f7b3f) trên **Pass Green Wash** (#e3f4ea): backend sẵn sàng, thao tác xong, kiểm tra đạt.
- **Caution Amber** (#a15c00) trên **Caution Amber Wash** (#fdf1de): chế độ giả lập, cảnh báo, viền trái của ghi chú.
- **Fault Red** (#b42318) trên **Fault Red Wash** (#fde1dd): lỗi, backend mất kết nối.
- **Needs Gold** (#d9a400) trên **Needs Gold Wash** (#fff6dc), viền **Flag Gold Line** (#e3b341), chữ **Flag Gold Ink**
  (#6b4b00): ô thuộc tính "cần xem", chip cờ của đề xuất, câu hỏi guideline chưa trả lời.

### Night (desktop và bảng Công cụ 3D)
- **Night Navy** (#0e1a36): cột trái của app desktop và trình cài. **Night Navy Raised** (#1d2d55): mục đang chọn,
  ô chọn trong cột trái. **Night Navy Muted** (#a9b5cf): chữ phụ trong cột trái.
- Bảng **Công cụ 3D** (`userscript/tools-3d.user.js`, 0.9.16) nằm trên canvas 3D tối nên dùng bộ Night: nền Night Navy,
  nút Night Navy Raised viền **Night Hairline** (#2a3c66), ô nhập nền **Night Field** (#0b1530), nhấn và vòng focus
  Review Blue Night, chữ phụ Night Navy Muted, bo 8 px (nút, ô nhập) / 12 px (khung bảng). Icon lấy từ bộ chung.

### Màu dữ liệu trên ảnh (không phải màu giao diện)
Vẽ đè lên ảnh / point cloud nên phải nổi trên mọi nền ảnh; không dùng cho chữ hay nút của panel.
- **Màu label** (`PALETTE`, 10 màu dễ phân biệt): #e6194b, #3cb44b, #4363d8, #f58231, #911eb4, #42d4f4, #f032e6,
  #bfef45, #469990, #9a6324; một số label đường cố định màu (pedestrian #e6194b, two wheels #3cb44b, barrier #f032e6).
- **Skeleton trái / phải / giữa** (`SIDE_COLORS`): #e8473c / #2e6fd6 / #f2c12e.
- **Trên canvas:** nhãn đã có #9aa3b2 (nét đứt, mờ); đề xuất đang rê #ffb000; Claude tìm thêm #b14cff; lỗi / cảnh báo
  kiểm tra #d92d20 / #f79009; điểm đạt / trượt #12b76a / #f04438.
- **Bản đồ nhìn từ trên (BEV):** nền #11151c, lưới #2a3140, xe tự lái #ffd166.
- **Vòng khoảng cách 3D** (vòng và số mét): #2fbf71 < #ff8a3d < #e5484d < #8b5cf6 (gần → xa). Nhóm cuboid đang chọn
  và khung chiếu của nhóm trên ảnh camera: #ffd400; khung chiếu của cuboid khác theo màu label của trang gán nhãn.
- **Tương phản cao** (`cfg.highContrast`): nền đen, chữ trắng, nhấn #ffd400.

### Named Rules
**The One Pen Rule.** Chỉ Review Blue được dùng làm màu hành động. Mỗi vùng có nhiều nhất một nút đặc màu xanh; các nút
còn lại là nút trắng viền mảnh.

**The Gold Means Look Rule.** Vàng chỉ có một nghĩa: "bạn cần xem chỗ này". Không dùng vàng để trang trí hay làm điểm
nhấn thương hiệu.

**The Paired Status Rule.** Màu trạng thái luôn là chữ đậm trên nền nhạt cùng tông, kèm chữ hoặc icon; không bao giờ chỉ
dựa vào màu.

## Typography

**Body Font:** system-ui (Segoe UI trên Windows, với -apple-system, Roboto, sans-serif)
**Desktop Font:** Segoe UI Variable (với Segoe UI, system-ui)
**Label/Mono Font:** Consolas, monospace (phím tắt, mã, nhật ký)

**Character:** Font hệ thống để panel trông như một phần của máy, đọc nhanh ở cỡ nhỏ, không kéo sự chú ý khỏi canvas.

### Hierarchy
- **Title** (600, 14px): tên panel ở header, chữ trên nút lớn.
- **Body** (400, 13px, 1.45): mọi nội dung panel; tiêu đề mục dùng cùng cỡ, đậm 600.
- **Small** (400, 12px): chú thích, tab, nút nhỏ, dải thông tin job (12.5px).
- **Label** (600, 11.5px, 0.04em, viết hoa, màu Slate Muted): nhãn nhóm như "TAG & THUỘC TÍNH".
- **Key** (Consolas 11px): phím tắt trong `kbd`.
- **Desktop Headline** (600, 22px) / **Desktop Title** (600, 15px) / **Desktop Body** (400, 14px, 1.5): bảng điều khiển.

### Named Rules
**The Two Weights Rule.** Chỉ dùng 400 và 600 (700 riêng cho số trong chấm tròn nhỏ). Phân cấp bằng đậm / nhạt và màu
chữ, không bằng nhiều cỡ chữ.

## Layout

Panel nổi cố định ở góc phải trên của trang gán nhãn (mặc định cách trên 72 px, phải 16 px, rộng 380 px, cao tối đa
`100vh − 96px`, cao theo nội dung), kéo được bằng header, đổi rộng / cao bằng mép trái và mép dưới. Cấu trúc dọc cố
định: header 46 px → dải thông tin job → thanh 6 tab có icon → thân cuộn được (padding 12 px, gap 12 px) → thanh Ghi cố
định ở đáy → dòng trạng thái. Danh sách thuộc tính dùng lưới tự xếp (cột tối thiểu 104 px, thường 3 cột).

Tab Gợi ý có hai trạng thái. Chưa có đề xuất: nút lớn **Gợi ý nhãn cho frame này**, ô Claude, công cụ Tự vẽ, ô trống.
Đã có đề xuất: thanh duyệt nhỏ (**Gợi ý lại** + nút Claude dạng icon) → bộ lọc → danh sách → mục gập *Tự vẽ thêm một
nhãn* và *Tag & thuộc tính của nhãn đã có*. **Chế độ mini** (nút thu gọn khi frame có đề xuất): chỉ còn header, thanh
Ghi và trạng thái (~180 px), đề xuất vẫn vẽ trên ảnh.

### Named Rules
**The Review First Rule.** Khi frame có đề xuất, dòng đề xuất đầu tiên phải thấy được mà không cần cuộn. Thứ gì không
phục vụ việc duyệt frame này (vẽ tay, rà nhãn cũ, giải thích) vào mục gập ở cuối.

Nhịp khoảng cách 4 / 6 / 8 / 10 / 12 px. Bảng điều khiển desktop: cột trái 236 px, nội dung tối đa 940 px, padding
trang 28 × 32 px, thẻ cách nhau 16 px.

## Elevation & Depth

Phẳng theo mặc định: thẻ, mục danh sách, ô nhập phân tách bằng viền Hairline 1 px và nền Paper Soft, không bóng. Bóng
chỉ dành cho lớp nổi trên trang khác.

### Shadow Vocabulary
- **Panel float** (`box-shadow: 0 6px 24px rgba(0,0,0,.18)`): panel nằm trên trang gán nhãn.
- **Dialog** (`box-shadow: 0 12px 40px rgba(0,0,0,.3)`): hộp thoại xác nhận của panel, trên nền phủ `rgba(9,14,28,.45)`.
- **Selected ring** (`box-shadow: 0 0 0 1px #2456d6` cộng viền 1 px cùng màu): đề xuất đang chọn (viền xanh 2 px,
  nền xanh 6%).

### Named Rules
**The Float Only Rule.** Chỉ thứ nằm đè lên trang của người khác (panel, hộp thoại) mới có bóng. Mọi thứ bên trong panel
phẳng.

## Shapes

Bo vừa phải, nhất quán: 8 px cho nút, ô nhập, mục danh sách; 10 px cho khối mục thu gọn, ô trống, hộp thoại, chip; 12 px
cho khung panel, bảng Công cụ 3D và thẻ desktop; 999 px cho pill (công tắc 9 px, chip trạng thái 11 px là nửa chiều cao);
2 px cho ô màu label, 4 px cho `kbd` và chấm tròn nhỏ; 6 px cho nhãn số mét trên canvas 3D. Viền
luôn đủ 4 cạnh, 1 px; không dùng vạch màu một bên hộp. Ô trống dùng viền đứt.

## Components

### Buttons
Gọn và chắc: viền mảnh, bo nhẹ, phản hồi bằng đổi màu viền.
- **Shape:** bo 8 px.
- **Default:** nền Paper, chữ Ink, viền Hairline, padding 6 × 10 px; hover đổi viền sang Review Blue; focus: viền ngoài
  2 px Review Blue cách 1 px; disabled mờ 50%.
- **Primary:** nền Review Blue, chữ trắng, đậm 600. Nút lớn (cao 42 px, rộng hết panel, chữ 14 px) cho hành động chính
  của tab, kèm `kbd` phím tắt.
- **Small:** padding 2 × 6 px, chữ 12 px. **Icon button:** 30 × 30 px (nhỏ: 24 × 24 px, bo 8 px, icon 15 px), không viền,
  màu Slate Muted, hover nền Paper Soft; đang bật (`aria-pressed`) chữ Review Blue trên nền xanh 10%. Nút chỉ có icon
  luôn có `title` và `aria-label`.
- **Retry:** nút thường có icon + chữ + `kbd` (Gợi ý lại, Rà frame này) khi hành động chính của vùng đã là nút khác.
- **Desktop:** cùng cách vẽ, cao tối thiểu 34 px (nhỏ 28 px), padding ngang 16 px; có thêm nút "quiet" (không viền) và
  nút link.

### Chips
- **Status chip (header):** cao 22 px, bo 11 px, chữ 11.5 px đậm, chấm tròn 7 px cùng màu phía trước; nền + chữ theo
  cặp màu trạng thái.
- **Flag chip:** nền Needs Gold Wash, viền Flag Gold Line, chữ Flag Gold Ink, icon tròn vàng 14 px chứa ký hiệu cờ.
- **Badge / chip nhỏ:** chữ 11 px, viền Hairline, bo 10 px; bỏ chọn thì mờ 45% và gạch ngang.

### Cards / Containers
- **Mục danh sách (đề xuất, track):** viền Hairline, bo 8 px, padding 5 × 6 px; hover viền Review Blue, nền Paper Soft;
  đang chọn viền xanh 2 px (Selected ring), nền xanh 6%.
- **Khối thu gọn (section):** viền Hairline, bo 10 px, tiêu đề 600 kèm chú thích phụ và mũi tên xoay 90° (0.15s).
- **Ghi chú:** nền Caution Amber Wash, viền 1 px Caution Amber pha 22%, bo 8 px. Thẻ hướng dẫn: nền xanh 7%, viền xanh 30%.
- **Chi tiết cờ:** nền Needs Gold Wash, bo 8 px, chữ Flag Gold Ink.
- **Thẻ desktop:** nền Paper, viền Hairline, bo 12 px, padding 18 × 20 px.

### Inputs / Fields
- **Style:** nền Paper, viền Hairline 1 px, bo 8 px, padding 4 × 6 px (desktop cao 36 px, padding ngang 10 px).
- **Focus:** viền ngoài 2 px Review Blue.
- **Needs review:** ô chọn thuộc tính "cần xem" có viền Needs Gold và nền Needs Gold Wash 12%; nhãn thuộc tính có icon
  nguồn 12 px màu Review Blue: `copyframe` (chép từ frame trước), `learned` (học từ ví dụ), `ai` (Claude); rê chuột xem
  chi tiết.

### Navigation
- **Panel tabs:** lưới 6 cột, mỗi tab icon 18 px trên chữ 11 px màu Slate Muted; tab đang chọn chữ + icon Review Blue.
- **Desktop sidebar:** nền Night Navy, mục bo 8 px, mục đang chọn nền Night Navy Raised chữ trắng đậm; các bước cài có
  vòng số 22 px (xong: nền Review Blue Night).

### Icons
Một bộ 64 icon (`docs/design/icons.json` → `scripts/icons_build.py`, trang tra cứu `docs/design/icons.html`; bảng Công cụ
3D chỉ nhận những icon nó dùng): lưới 24 px,
nét 1.8 px, đầu / góc bo tròn, không tô, màu theo chữ (`currentColor`). Cỡ 18 px trong tab và nút lớn, 15 px trong nút
nhỏ, 12 px cạnh chữ (dấu nguồn, cờ, tag).

### Proposal list (signature)
Danh sách đề xuất là trung tâm của bàn duyệt. Mỗi dòng: hàng đầu có checkbox ghi / không ghi, ô màu label 10 px, ô chọn
label, kiểu · điểm, nút icon mắt (visible / occluded) và nút icon Issue khi có cờ; dưới là lưới ô chọn thuộc tính; hàng
chip cờ chỉ khi có cờ. Mục đang chọn khớp với khung đang sáng trên canvas. Phía trên danh sách: số đề xuất, Chọn hết,
Bỏ mục có cờ, icon bàn phím (tooltip phím tắt duyệt).

## Do's and Don'ts

### Do:
- **Do** dùng Review Blue (#2456d6) cho đúng một hành động chính mỗi vùng; nút còn lại là nút trắng viền Hairline.
- **Do** ghép màu trạng thái thành cặp chữ đậm + nền nhạt, luôn kèm chữ hoặc icon.
- **Do** đánh dấu mọi giá trị chưa chắc bằng vàng "cần xem" (#d9a400 / #fff6dc) và hiện nguồn của giá trị.
- **Do** hiện phím tắt trên nút bằng `kbd` (Consolas 11px).
- **Do** giữ panel phẳng bên trong; chỉ khung panel và hộp thoại có bóng.
- **Do** để mọi chữ mới đi qua luồng dịch (tiếng Việt chính, tiếng Anh).
- **Do** lấy icon từ `docs/design/icons.json`; icon mới thêm vào đó rồi chạy `python scripts/icons_build.py`.
- **Do** giữ dòng đề xuất đầu tiên trong khung nhìn khi frame có đề xuất (The Review First Rule).

### Don't:
- **Don't** thêm màu nhấn thứ hai hay gradient; panel nằm cạnh canvas đầy màu nhãn, càng ít màu càng dễ duyệt.
- **Don't** dùng vàng để trang trí: vàng nghĩa là "cần xem".
- **Don't** thêm bóng cho thẻ, mục danh sách hay nút bên trong panel.
- **Don't** dùng hơn hai độ đậm chữ (400, 600) hay cỡ chữ ngoài thang 11–14 px trong panel.
- **Don't** dùng hộp thoại của trình duyệt (confirm / prompt); dùng hộp thoại của panel.
- **Don't** dùng ký tự Unicode hay emoji (↻, ✓, ⓘ, ✦) thay icon.
- **Don't** dùng vạch màu một bên hộp bo góc (border-left, inset shadow); dùng viền đủ 4 cạnh hoặc nền nhạt.
