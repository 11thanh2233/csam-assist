"""Đo thuộc tính của nhãn từ chính ảnh, không cần Claude (0.9.15).

Trước đây ngoài truncated / occluded / màu đèn / viền fisheye, tool không đo thuộc tính nào: panel ghi giá trị mặc định
của task (thường là `unknown`, `front`, `prohibitory`, `driver`...), nhìn như tool đoán sai. Module này nhận ra loại
thuộc tính theo TÊN thuộc tính và TÊN giá trị của task (không gắn với một job nào), rồi đo:

  - đèn giao thông: có bóng sáng -> facing front + màu bóng đó; thấy các ô đèn mà không ô nào sáng -> front + off;
    không thấy mặt đèn (nhìn nghiêng / từ sau) -> side (hoặc back) + unknown;
  - biển báo: nhóm biển theo màu + hình (tròn viền đỏ = cấm, tam giác / thoi vàng = cảnh báo, tròn xanh = hiệu lệnh,
    chữ nhật xanh = chỉ dẫn...); mặt sau (xám, không màu) -> facing back;
  - trong xe: dây an toàn, vô lăng, trẻ em trong ghế tìm bằng model phân đoạn theo chữ; mắt mở / nhắm từ điểm mốc mặt;
    kính bằng model phân đoạn.

Giá trị nào không đo chắc thì để trống và đánh dấu "cần xem" (như trước); giá trị đo được nhưng là phỏng đoán (nhóm
biển, facing) vẫn được điền và đánh dấu cần xem. Không có model (engine = None) thì chỉ chạy phần đo bằng màu / hình.
"""
from __future__ import annotations

from typing import Any, Optional

import cv2
import numpy as np

from .pipeline import add_flag, light_color
from .profiles import norm

NEG = ("not", "no", "non", "without", "un", "off", "false", "khong", "chua")
TRUE_WORDS = ("true", "yes", "1", "co")
FALSE_WORDS = ("false", "no", "0", "khong")


def _words(v: str) -> list[str]:
    return norm(str(v)).replace("_", " ").replace("-", " ").split()


def _neg(v: str) -> bool:
    w = _words(v)
    return bool(w) and (w[0] in NEG or any(x in ("not", "no", "without") for x in w))


def pick(values: list[str], *wants: str, negative: Optional[bool] = None) -> Optional[str]:
    """Giá trị của task khớp một trong các từ (theo thứ tự ưu tiên). negative=True/False: chỉ lấy giá trị phủ định /
    khẳng định ('not_worn' khác 'worn'). Từ 'true'/'false' khớp cả yes/no."""
    for want in wants:
        pool = TRUE_WORDS if want == "true" else FALSE_WORDS if want == "false" else (want,)
        for v in values:
            n = " ".join(_words(v))
            if negative is not None and _neg(v) != negative and want not in ("true", "false"):
                continue
            if n in pool or any(n == p or n.startswith(p + " ") or n.endswith(" " + p) or f" {p} " in f" {n} " for p in pool):
                return str(v)
    return None


def _pick_bool(values: list[str], yes: bool, word: str = "") -> Optional[str]:
    """yes/no, true/false, 'worn'/'not_worn', 'on_wheel'/'off_wheel'..."""
    got = pick(values, "true" if yes else "false")
    if got:
        return got
    if word:
        got = pick(values, word, negative=not yes)
        if got:
            return got
    if not yes:
        return next((str(v) for v in values if _neg(v) and "unknown" not in norm(v)), None)
    return next((str(v) for v in values if not _neg(v) and "unknown" not in norm(v) and "other" not in norm(v)), None)


# ------------------------------------------------------------ loại attribute ---
def kind_of(label: str, attr: str, values: list[str]) -> Optional[str]:
    lab, a = norm(label).replace("_", " "), norm(attr).replace("_", " ")
    vals = {" ".join(_words(v)) for v in values}
    if "light" in lab and a in ("color", "colour", "state", "mau"):
        return "light_color"
    if a in ("facing", "orientation", "direction", "view", "huong") and vals & {"front", "back", "side", "rear"}:
        return "light_facing" if "light" in lab else "sign_facing" if "sign" in lab else None
    if "sign" in lab and a in ("group", "category", "type", "class", "kind", "nhom", "loai"):
        return "sign_group"
    if a in ("seat", "seat position", "position", "location", "row", "seating", "seat location")             and any(set(v.split()) & ({"driver", "passenger", "codriver"} | REAR) for v in vals):
        return "seat"
    if a in ("whose", "owner", "belongs to", "belong", "person", "occupant", "of", "hand of", "who")             and any(set(v.split()) & {"driver", "passenger", "codriver"} for v in vals):
        return "whose"
    if "gaze" in a or a in ("attention", "looking", "look", "focus", "eye direction", "view direction", "looking at"):
        return "gaze"
    if "belt" in a:
        return "seatbelt"
    if "wheel" in a:
        return "on_wheel"
    if a in ("occupied", "occupancy", "empty", "status") and "seat" in lab:
        return "occupied"
    if "glass" in a or "kinh" in a:
        return "glasses"
    if a.startswith("eye") and vals & {"open", "closed", "close", "opened"}:
        return "eye_right" if "right" in a else "eye_left" if "left" in a else "eyes"
    return None


# ------------------------------------------------------------ đèn giao thông ---
def light_state(image: np.ndarray, box: list[float]) -> tuple[Optional[str], Optional[str], str]:
    """(facing, màu, ghi chú). facing: front / side / None; màu: red / yellow / green / off / unknown / None."""
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    crop = image[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
    if crop.size == 0 or min(crop.shape[:2]) < 6:
        return None, None, "hộp quá nhỏ để nhìn mặt đèn"
    color = light_color(image, box)
    if color in ("red", "yellow", "green"):
        return "front", color, f"thấy bóng {color} đang sáng"
    if color is None:
        return "front", None, "có bóng sáng nhưng không rõ màu"
    lenses = _dark_lenses(crop)
    if lenses >= 2:
        return "front", "off", f"thấy {lenses} ô đèn, không ô nào sáng"
    return "side", "unknown", "không thấy mặt đèn (nhìn nghiêng / từ sau)"


def _dark_lenses(crop: np.ndarray) -> int:
    """Số ô đèn tối, gần tròn, xếp dọc theo cạnh dài của hộp: mặt đèn quay về camera nhưng không bóng nào sáng."""
    gray = cv2.cvtColor(np.ascontiguousarray(crop.astype(np.uint8)), cv2.COLOR_RGB2GRAY)
    if gray.shape[1] > gray.shape[0]:
        gray = gray.T
    h, w = gray.shape
    thr = min(float(np.percentile(gray, 60)) * 0.6, float(np.percentile(gray, 35)))
    dark = (gray < thr).astype(np.uint8)
    n, _, stats, cents = cv2.connectedComponentsWithStats(dark)
    count = 0
    for i in range(1, n):
        x, y, bw, bh, area = stats[i]
        side = max(bw, bh)
        if not (0.25 * w <= side <= 1.0 * w) or min(bw, bh) < 0.6 * side or area < 0.45 * bw * bh:
            continue
        if abs(cents[i][0] - w / 2) > 0.3 * w:
            continue
        count += 1
    return count


# ---------------------------------------------------------------- biển báo ---
SIGN_GROUPS = {
    "warning": ("warning", "danger", "caution", "canh bao", "nguy hiem"),
    "prohibitory": ("prohibitory", "prohibition", "restrictive", "restriction", "cam"),
    "mandatory": ("mandatory", "obligatory", "hieu lenh"),
    "information": ("information", "informative", "indication", "guide", "direction", "chi dan", "info"),
    "priority": ("priority", "stop", "yield", "give way", "uu tien"),
    "regulatory": ("regulatory", "regulation"),
}


def _colors(crop: np.ndarray) -> dict[str, float]:
    hsv = cv2.cvtColor(np.ascontiguousarray(crop.astype(np.uint8)), cv2.COLOR_RGB2HSV)
    hue, sat, val = hsv[..., 0].astype(int) * 2, hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    vivid = (sat >= 90) & (val >= 60)
    n = max(1, hue.size)
    return {"red": np.count_nonzero(vivid & ((hue < 13) | (hue > 335))) / n,
            "yellow": np.count_nonzero(vivid & (hue >= 13) & (hue < 70)) / n,   # vàng + cam (biển công trường)
            "green": np.count_nonzero(vivid & (hue >= 90) & (hue < 170)) / n,
            "blue": np.count_nonzero(vivid & (hue >= 190) & (hue < 260)) / n,
            "white": np.count_nonzero((sat < 45) & (val >= 160)) / n,
            "std": float(val.std())}


def _shape(mask: np.ndarray) -> str:
    """Hình của vùng màu lớn nhất: circle / triangle / rect / octagon."""
    cnts, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return "rect"
    c = max(cnts, key=cv2.contourArea)
    x, y, bw, bh = cv2.boundingRect(c)
    hull = cv2.convexHull(c)
    fill = cv2.contourArea(hull) / max(1.0, bw * bh)
    verts = len(cv2.approxPolyDP(hull, 0.06 * cv2.arcLength(hull, True), True))
    if fill < 0.62 or verts == 3:
        return "triangle"
    if fill > 0.9 and verts <= 5:
        return "rect"
    return "octagon" if verts >= 7 and fill > 0.8 else "circle"


# ------------------------------------------------------- đọc chữ trên biển (OCR) ---
# RapidOCR (Apache-2.0, model PP-OCR đi kèm gói, chạy onnxruntime trên CPU). Không cài được thì tool bỏ qua bước đọc chữ.
_OCR: dict = {}
SIGN_WORDS = [      # (từ khoá trong chữ đọc được, các nhóm theo thứ tự ưu tiên, chắc chắn?)
    (("STOP",), ["priority", "prohibitory", "regulatory"], True),
    (("YIELD", "GIVE WAY"), ["priority", "warning", "regulatory"], True),
    (("DO NOT ENTER", "WRONG WAY", "NO ENTRY"), ["prohibitory", "regulatory"], True),
    (("NO PARKING", "NO STOPPING", "NO STANDING", "NO TURN", "NO LEFT", "NO RIGHT", "NO U", "NO TRUCK", "CAM"),
     ["prohibitory", "regulatory"], True),
    (("ONE WAY", "SPEED LIMIT", "LIMIT", "ONLY", "KEEP RIGHT", "KEEP LEFT", "MAXIMUM", "TOW", "PARKING", "MPH", "KM/H"),
     ["regulatory", "mandatory", "information"], True),
    (("SCHOOL", "CROSSING", "XING", "SLOW", "CURVE", "MERGE", "ROAD WORK", "DETOUR", "WORK", "CAUTION", "DANGER",
      "PED", "END", "AHEAD", "CHU Y", "NGUY HIEM"), ["warning"], True),
    (("EXIT", " ST", " AVE", " RD", " BLVD", " PL", "STREET", "AVENUE", "ROAD", "HOSPITAL", "PARK"), ["information"], False),
]


def _ocr_engine():
    if "engine" not in _OCR:
        try:
            import logging

            from rapidocr import RapidOCR

            logging.getLogger("RapidOCR").setLevel(logging.ERROR)
            _OCR["engine"] = RapidOCR()
            logging.getLogger("RapidOCR").setLevel(logging.ERROR)     # RapidOCR tự đặt lại mức log khi khởi tạo
        except Exception:  # noqa: BLE001 - chưa cài / không nạp được: bỏ qua bước đọc chữ
            _OCR["engine"] = None
    return _OCR["engine"]


def read_text(crop: np.ndarray) -> tuple[str, float]:
    """(chữ in hoa, độ tin cậy) đọc được trên ảnh cắt của biển; ('', 0) nếu không đọc được / không có OCR.
    Đọc nhanh cả ảnh cắt trước; biển to mà chưa ra chữ thì mới dò từng dòng."""
    eng = _ocr_engine()
    if eng is None or crop.size == 0 or min(crop.shape[:2]) < 10:
        return "", 0.0
    import hashlib

    key = hashlib.sha1(np.ascontiguousarray(crop).tobytes()).hexdigest() + str(crop.shape)
    if key in _OCR:
        return _OCR[key]
    if len(_OCR) > 512:
        for k in [k for k in _OCR if k != "engine"][:256]:
            del _OCR[k]
    _OCR[key] = _read(eng, crop)
    return _OCR[key]


def _read(eng, crop: np.ndarray) -> tuple[str, float]:
    img = np.ascontiguousarray(crop.astype(np.uint8))
    scale = 64 / img.shape[0] if img.shape[0] < 64 else 1.0
    if scale > 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    try:
        r = eng(img, use_det=False, use_cls=False, use_rec=True)
        text, score = " ".join(r.txts or []), float(np.mean(r.scores)) if r.scores else 0.0
        if score < 0.6 and min(crop.shape[:2]) >= 40:
            r = eng(img)
            if r.txts:
                text, score = " ".join(r.txts), float(np.mean(r.scores))
    except Exception:  # noqa: BLE001
        return "", 0.0
    from .profiles import _ascii

    text = _ascii(text).upper().strip()
    return (text, score) if score >= 0.6 and sum(c.isalnum() for c in text) >= 2 else ("", 0.0)


def text_groups(text: str) -> tuple[list[str], bool, str]:
    """(nhóm biển theo chữ, chắc chắn?, từ khoá khớp). Chỉ có số (vd '25', '40'): biển giới hạn tốc độ."""
    padded = f" {text} "
    for words, groups, sure in SIGN_WORDS:
        for w in words:
            if w.strip() and (f" {w.strip()} " in padded if len(w.strip()) <= 3 else w.strip() in padded):
                return groups, sure, w.strip()
    if text.replace(" ", "").isdigit():
        return ["regulatory", "prohibitory"], False, text
    return [], False, ""


def sign_state(image: np.ndarray, box: list[float]) -> tuple[Optional[str], list[str], str]:
    """(facing, các nhóm theo thứ tự ưu tiên, ghi chú). Chữ đọc được trên biển (OCR) thắng màu / hình."""
    got = _sign_by_color(image, box)
    if got[0] != "front":
        return got
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    text, score = read_text(image[max(0, y1):max(0, y2), max(0, x1):max(0, x2)])
    groups, _, word = text_groups(text) if text else ([], False, "")
    if groups:
        return "front", groups, f"đọc được chữ '{text[:30]}'"
    return got


def _sign_by_color(image: np.ndarray, box: list[float]) -> tuple[Optional[str], list[str], str]:
    """(facing, các nhóm theo thứ tự ưu tiên, ghi chú) theo màu + hình."""
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    crop = image[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
    if crop.size == 0 or min(crop.shape[:2]) < 5:
        return None, [], "hộp quá nhỏ"
    c = _colors(crop)
    vivid = c["red"] + c["yellow"] + c["green"] + c["blue"]
    hh, ww = crop.shape[:2]
    if vivid < 0.04 and c["white"] < 0.12:
        thin = min(hh, ww) / max(hh, ww) < 0.25
        return ("side" if thin else "back"), [], "không thấy mặt biển (xám, không màu)"
    hsv = cv2.cvtColor(np.ascontiguousarray(crop.astype(np.uint8)), cv2.COLOR_RGB2HSV)
    hue, sat, val = hsv[..., 0].astype(int) * 2, hsv[..., 1], hsv[..., 2]
    vivid_m = (sat >= 90) & (val >= 60)
    main = max(("red", "yellow", "green", "blue"), key=lambda k: c[k])
    ranges = {"red": (hue < 13) | (hue > 335), "yellow": (hue >= 13) & (hue < 70), "green": (hue >= 90) & (hue < 170),
              "blue": (hue >= 190) & (hue < 260)}
    shape = _shape(vivid_m & ranges[main]) if c[main] >= 0.04 else ("rect" if ww >= hh else "circle")
    wide = ww / max(1, hh) > 1.4
    if c[main] < 0.04:                          # trắng / đen: biển chữ (vd ONE WAY, giới hạn tốc độ kiểu Mỹ)
        groups, why = ["regulatory", "information", "prohibitory"], "biển trắng có chữ"
    elif main == "red":
        if c["red"] > 0.45 and shape in ("octagon", "circle"):
            groups, why = ["priority", "prohibitory", "regulatory"], "biển đỏ đặc (STOP)"
        elif shape == "triangle":
            groups, why = ["warning", "priority"], "tam giác viền đỏ"
        else:
            groups, why = ["prohibitory", "regulatory"], "tròn viền đỏ"
    elif main == "yellow":
        groups, why = ["warning", "priority"], "biển vàng / cam (thoi / tam giác)"
    elif main == "blue":
        groups, why = (["information", "mandatory"], "chữ nhật xanh dương") if wide or shape == "rect" \
            else (["mandatory", "information"], "tròn xanh dương")
    else:
        groups, why = ["information"], "biển xanh lá"
    return "front", groups, why


# ------------------------------------------------------------------ trong xe ---
class _Finder:
    """Tìm vật bằng model phân đoạn theo chữ, nhớ kết quả theo (prompt, ngưỡng) trong một frame."""

    def __init__(self, engine, state, shape):
        self.engine, self.state, self.shape, self.cache = engine, state, shape, {}

    def mask(self, *prompts: str, thr: float = 0.35) -> Optional[np.ndarray]:
        if callable(self.state):          # ảnh chưa mã hoá: chỉ mã hoá khi thật sự cần model
            try:
                self.state = self.state()
            except Exception:  # noqa: BLE001
                self.state = None
        if self.engine is None or self.state is None:
            return None
        out = np.zeros(self.shape, bool)
        for prompt in prompts:
            if (prompt, thr) not in self.cache:
                try:
                    self.cache[(prompt, thr)] = [i.mask.astype(bool) for i in self.engine.segment_text(self.state, prompt, thr)]
                except Exception:  # noqa: BLE001 - model lỗi: coi như không đo được
                    self.cache[(prompt, thr)] = None
            for m in self.cache[(prompt, thr)] or []:
                if m.shape == self.shape:
                    out |= m
        return out


def _box_frac(mask: np.ndarray, box: list[float]) -> float:
    h, w = mask.shape
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    return float(mask[y1:y2, x1:x2].mean())


def _inside(inner: list[float], outer: list[float], pad: float = 0.0) -> bool:
    cx, cy = (inner[0] + inner[2]) / 2, (inner[1] + inner[3]) / 2
    px, py = pad * (outer[2] - outer[0]), pad * (outer[3] - outer[1])
    return outer[0] - px <= cx <= outer[2] + px and outer[1] - py <= cy <= outer[3] + py


OCCUPANT = ("person", "child", "baby", "infant", "kid", "occupant", "passenger", "driver", "human")
CHILD_SEAT = ("child", "infant", "baby", "kid", "booster")
REAR = {"rear", "back", "second", "behind", "row2"}
# MediaPipe: (góc ngoài, góc trong, mi trên, mi dưới, con ngươi) của mắt phải / trái của CHÍNH người trong ảnh
EYES = {"right": (33, 133, 159, 145, 468), "left": (263, 362, 386, 374, 473)}


def _seat_pick(values: list[str], row: str, side: Optional[str] = None) -> Optional[str]:
    """Giá trị ghế: row = driver / passenger / rear (+ side left / right / middle). Không nhầm 'co_driver' với driver,
    'rear_passenger' với ghế phụ trước."""
    for v in values:
        w = set(_words(v))
        if row == "driver":
            ok = ("driver" in w and not w & ({"co"} | REAR)) or w == {"front", "left"}
        elif row == "passenger":
            ok = (("passenger" in w or "codriver" in w or {"co", "driver"} <= w) and not w & REAR) or w == {"front", "right"}
        else:
            ok = bool(w & REAR) and (side is None or side in w or (side == "middle" and bool(w & {"middle", "center", "centre"})))
        if ok:
            return str(v)
    return _seat_pick(values, "rear") if row == "rear" and side else None


def _seat(values: list[str], label: str, box: list[float], image: np.ndarray, finder: _Finder):
    """(giá trị, ghi chú, chưa chắc). Có vô lăng trong ảnh: cùng phía vô lăng + hàng trước = ghế lái. Không thấy vô
    lăng: camera nhìn ra hàng ghế sau. Ghế trẻ em / em bé không bao giờ là ghế lái."""
    h, w = image.shape[:2]
    child = any(c in norm(label) for c in CHILD_SEAT)
    cx, bh = (box[0] + box[2]) / 2 / w, (box[3] - box[1]) / h
    wheel = finder.mask("steering wheel")
    if wheel is None:
        return None, "không có model để tìm vô lăng", True
    if wheel.any():
        wx = float(np.nonzero(wheel)[1].mean()) / w
        # 0.9.16: vô lăng nằm trong bề ngang hộp người = người đó ngồi sau vô lăng (hộp tài xế to, lấn qua giữa ảnh
        # thì so nửa ảnh hay sai); không chồng thì mới so cùng nửa ảnh
        same = box[0] <= wx * w <= box[2] or (cx < 0.5) == (wx < 0.5)
        if bh >= 0.45 or box[3] >= 0.9 * h:
            if same and not child:
                return _seat_pick(values, "driver"), "hàng trước, cùng phía vô lăng", False
            return _seat_pick(values, "passenger"), "hàng trước, khác phía vô lăng", not same
        side = "middle" if 0.4 <= cx <= 0.6 else ("left" if same else "right")
        return _seat_pick(values, "rear", side), "hàng sau (giả định xe lái bên trái)", True
    if any(set(_words(v)) & REAR for v in values):
        side = "middle" if 0.4 <= cx <= 0.6 else ("right" if cx < 0.5 else "left")   # nhìn từ trước ra sau: trái ảnh = phải xe
        return _seat_pick(values, "rear", side), "không thấy vô lăng: coi là camera nhìn ra hàng ghế sau", True
    return None, "không thấy vô lăng nên không biết ghế lái ở phía nào", True


def _one_driver(proposals: list[dict], by_id: dict, finder: _Finder, width: int) -> None:
    """Một xe chỉ có một tài xế: nhiều người cùng được đo là ghế lái thì giữ người gần vô lăng nhất, người kia đổi
    sang ghế phụ và đánh dấu cần xem. Không đụng giá trị học từ ví dụ bạn đã chốt."""
    cands = []
    for p in proposals:
        cfg = by_id.get(p.get("label_id")) or {}
        for a in cfg.get("label_attributes") or []:
            values = [str(v) for v in a.get("values") or []]
            key = norm(a["name"])
            if (p.get("attr_kind") or {}).get(key) != "seat" or (p.get("attr_how") or {}).get(key) != "measured":
                continue
            if _seat_pick([str((p.get("attributes") or {}).get(key, ""))], "driver"):
                cands.append((p, a["name"], key, values))
    if len(cands) < 2:
        return
    wheel = finder.mask("steering wheel")
    if wheel is None or not wheel.any():
        return
    wx = float(np.nonzero(wheel)[1].mean())
    cands.sort(key=lambda c: abs((c[0]["bbox"][0] + c[0]["bbox"][2]) / 2 - wx))
    for p, name, key, values in cands[1:]:
        other = _seat_pick(values, "passenger")
        if other is None:
            continue
        p["attributes"][key] = other
        (p.setdefault("auto_attributes", {}))[key] = other
        if name not in p.setdefault("review_attributes", []):
            p["review_attributes"].append(name)
        add_flag(p.setdefault("flags", []), "ATTRIBUTE_CHECK",
                 f"{name} = {other}: người khác ngồi gần vô lăng hơn nên người này không phải tài xế.")


def _allowed(label: str, kind: str, value: str) -> bool:
    """Giá trị vô lý theo vật lý: ghế trẻ em / em bé không thể là ghế lái."""
    return not (kind == "seat" and any(c in norm(label) for c in CHILD_SEAT) and _seat_pick([value], "driver"))


def _landmarks(face, image: np.ndarray, box: list[float]) -> Optional[np.ndarray]:
    """478 điểm mốc mặt (toạ độ trong ảnh cắt) của mặt trong hộp, hoặc None."""
    if face is None:
        return None
    x1, y1, x2, y2 = box
    pad = 0.3 * max(x2 - x1, y2 - y1)
    h, w = image.shape[:2]
    bx = [int(max(0, x1 - pad)), int(max(0, y1 - pad)), int(min(w, x2 + pad)), int(min(h, y2 + pad))]
    crop = image[bx[1]:bx[3], bx[0]:bx[2]]
    if crop.size == 0 or min(crop.shape[:2]) < 24:
        return None
    try:
        faces = face.detect(np.ascontiguousarray(crop))
    except Exception:  # noqa: BLE001
        return None
    if not faces or len(faces[0]) < 478:
        return None
    return np.asarray(faces[0], float)


def _eyes(lm: np.ndarray) -> dict:
    """Độ mở mắt (cao / rộng) và vị trí con ngươi (-1..1 theo chiều ngang / dọc của mắt) cho từng mắt."""
    out = {}
    for side, (a, b, top, bot, iris) in EYES.items():
        width = float(np.linalg.norm(lm[a] - lm[b]))
        if width < 3:
            continue
        mid = (lm[a] + lm[b]) / 2
        out[side] = {"open": float(np.linalg.norm(lm[top] - lm[bot]) / width),
                     "h": float((lm[iris][0] - mid[0]) / (width / 2)), "v": float((lm[iris][1] - (lm[top][1] + lm[bot][1]) / 2) / width)}
    return out


def _lm_box(lm: np.ndarray) -> list[float]:
    """Hộp bao điểm mốc mặt (cho model hướng nhìn)."""
    return [float(lm[:, 0].min()), float(lm[:, 1].min()), float(lm[:, 0].max()), float(lm[:, 1].max())]


def head_pose(lm: np.ndarray) -> list[float]:
    """[yaw, pitch, con ngươi ngang, con ngươi dọc]. yaw > 0: mũi lệch sang phải ẢNH (người quay sang trái của họ khi
    camera đặt trước mặt); pitch > 0: cúi xuống."""
    left, right, top, chin, nose = lm[234], lm[454], lm[10], lm[152], lm[1]
    half_w = max(1.0, (right[0] - left[0]) / 2)
    half_h = max(1.0, (chin[1] - top[1]) / 2)
    yaw = (nose[0] - (left[0] + right[0]) / 2) / half_w
    pitch = (nose[1] - (top[1] + chin[1]) / 2) / half_h - 0.2
    eyes = _eyes(lm).values()
    ih = float(np.mean([e["h"] for e in eyes])) if eyes else 0.0
    iv = float(np.mean([e["v"] for e in eyes])) if eyes else 0.0
    return [float(np.clip(yaw, -1.5, 1.5)), float(np.clip(pitch, -1.5, 1.5)), float(np.clip(ih, -1.5, 1.5)), float(np.clip(iv, -1, 1))]


def _gaze(values: list[str], pose: list[float]):
    """Vùng nhìn theo góc đầu + con ngươi (xe lái bên trái, camera trước mặt tài xế). Luôn là phỏng đoán đến khi tool
    học đủ ví dụ bạn đã chốt cho đúng xe / camera này."""
    yaw, pitch, ih, iv = pose
    look, down = yaw + 0.6 * ih, pitch + 0.5 * iv
    if down > 0.6 and abs(look) < 0.4:
        return pick(values, "phone", "lap", "down", "mobile"), "cúi nhìn xuống", True
    if down > 0.35:
        if look < -0.3:
            return pick(values, "infotainment", "center console", "console", "radio", "navigation", "center stack", "screen"), \
                "nhìn xuống về phía giữa xe", True
        return pick(values, "instrument cluster", "cluster", "dashboard", "speedometer", "instrument", "down"), "nhìn xuống bảng đồng hồ", True
    if abs(look) <= 0.25:
        sure = abs(look) <= 0.15 and abs(down) <= 0.2
        return pick(values, "road", "front", "forward", "windshield", "ahead", "straight", "road ahead"), "nhìn thẳng", not sure
    if look >= 0.45:
        return pick(values, "left mirror", "left side mirror", "mirror left", "left window", "left"), "quay sang trái", True
    if look <= -0.6:
        return pick(values, "right mirror", "right side mirror", "mirror right", "passenger", "right window", "right"), "quay sang phải", True
    if look < -0.25 and down < 0:
        return pick(values, "rearview mirror", "rear view mirror", "rear mirror", "center mirror", "interior mirror"), \
            "nhìn lên về phía giữa (gương chiếu hậu)", True
    return None, "góc nhìn nằm giữa các vùng", True


TORSO = (5, 6, 12, 11)      # COCO: vai trái, vai phải, hông phải, hông trái


def _torso(body, image: np.ndarray, box: list[float]) -> Optional[np.ndarray]:
    """Đa giác thân trên (vai + hông) khi pose thấy rõ cả hai vai và ít nhất một bên hông."""
    if body is None:
        return None
    try:
        coords, scores = body.estimate(image, [box])[0]
    except Exception:  # noqa: BLE001
        return None
    coords, scores = np.asarray(coords, float), np.asarray(scores, float)
    if len(scores) < 13 or min(scores[5], scores[6]) < 0.4 or max(scores[11], scores[12]) < 0.3:
        return None
    return coords[list(TORSO)]


def _belt(values, p, proposals, image, finder, body):
    """(giá trị, ghi chú, chưa chắc, đặc trưng). Thấy dây -> worn. not_worn chỉ khi pose thấy rõ vai + ngực, model dò ở
    ngưỡng thấp vẫn không thấy dây, và ngực không bị vật khác che."""
    box = p["bbox"]
    m = finder.mask("seat belt", "seatbelt strap")
    if m is None:
        return None, "", True, None
    frac = _box_frac(m, box)
    if frac > 0.005:
        return _pick_bool(values, True, "worn"), "thấy dây an toàn chéo qua người", False, [min(1.0, frac * 50), 1.0]
    torso = _torso(body, image, box)
    if torso is None:
        return None, "model không thấy dây an toàn, pose không thấy rõ ngực: kiểm lại", True, [0.0, 0.0]
    poly = np.zeros(image.shape[:2], np.uint8)
    cv2.fillPoly(poly, [torso.astype(np.int32)], 1)
    area = max(1, int(poly.sum()))
    low = finder.mask("seat belt", "seatbelt strap", "safety belt", thr=0.2)
    belt = float((low & poly.astype(bool)).sum()) / area if low is not None else 0.0
    tb = [float(torso[:, 0].min()), float(torso[:, 1].min()), float(torso[:, 0].max()), float(torso[:, 1].max())]
    covered = any(q is not p and q.get("bbox") and _box_frac(_box_mask(image.shape[:2], q["bbox"]), tb) > 0.4 for q in proposals)
    if belt > 0.002 or covered:
        return None, "có thể có dây hoặc ngực bị che: kiểm lại", True, [min(1.0, belt * 50), 1.0]
    return _pick_bool(values, False, "worn"), "thấy rõ vai và ngực nhưng không thấy dây an toàn", True, [0.0, 1.0]


def _box_mask(shape, box) -> np.ndarray:
    m = np.zeros(shape, bool)
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    m[max(0, y1):max(0, y2), max(0, x1):max(0, x2)] = True
    return m


def _overlap(inner: list[float], outer: list[float]) -> float:
    """Phần diện tích của hộp inner nằm trong hộp outer (0..1)."""
    w = min(inner[2], outer[2]) - max(inner[0], outer[0])
    h = min(inner[3], outer[3]) - max(inner[1], outer[1])
    area = max((inner[2] - inner[0]) * (inner[3] - inner[1]), 1e-6)
    return max(w, 0) * max(h, 0) / area


def _whose_value(values: list[str], seat: str) -> Optional[str]:
    role = "driver" if _seat_pick([seat], "driver") else "passenger" if _seat_pick([seat], "passenger") else "rear"
    return _seat_pick(values, role) or (_seat_pick(values, "passenger") if role == "rear" else None)


def _whose(values, p, proposals, by_id):
    """Tay của ai: người có hộp chứa bàn tay -> ghế của người đó. Hai hộp người chồng nhau (tài xế và ghế phụ):
    lấy hộp chứa nhiều phần bàn tay nhất, bằng nhau thì hộp nhỏ hơn. Ghi attr_link để panel đổi theo khi bạn sửa
    ghế của người đó."""
    hand = p["bbox"]
    people = [q for q in proposals if q is not p and q.get("bbox") and _inside(hand, q["bbox"], 0.1)
              and any(w in norm(q.get("label_name") or "") for w in OCCUPANT)
              and not any(w in norm(q.get("label_name") or "") for w in ("seat", "hand", "face"))]
    if not people:
        return None, "không thấy hộp người chứa bàn tay này", True
    q = min(people, key=lambda q: (-round(_overlap(hand, q["bbox"]), 2),
                                   (q["bbox"][2] - q["bbox"][0]) * (q["bbox"][3] - q["bbox"][1])))
    qcfg = by_id.get(q.get("label_id")) or {}
    for a in qcfg.get("label_attributes") or []:
        seat_values = [str(v) for v in a.get("values") or []]
        if kind_of(qcfg.get("name") or "", a["name"], seat_values) != "seat":
            continue
        seat = (q.get("attributes") or {}).get(norm(a["name"]))
        if not seat:
            break
        p["_link"] = {"id": q.get("id"), "bbox": q["bbox"], "seat": norm(a["name"]),
                      "map": {v: m for v in seat_values for m in [_whose_value(values, v)] if m is not None}}
        return _whose_value(values, seat), f"bàn tay nằm trong hộp {q.get('label_name')} ({seat})",             a["name"] in (q.get("review_attributes") or [])
    name = norm(q.get("label_name") or "")
    role = "driver" if "driver" in name else "passenger" if "passenger" in name else None
    return (_seat_pick(values, role), f"bàn tay nằm trong hộp {q.get('label_name')}", False) if role else \
        (None, "người chứa bàn tay chưa có ghế", True)


# ------------------------------------------------------------- đặc trưng để học ---
def camera_key(image: np.ndarray, filename: str = "") -> str:
    """Phần học tách theo camera: cỡ ảnh + mã camera trong tên file (FV / RV / MVL / MVR / camNN) nếu có."""
    import re

    from .memory import name_tokens

    h, w = image.shape[:2]
    codes = [t for t in name_tokens(filename) if t in ("fv", "rv", "mvl", "mvr", "ir", "rgb") or re.fullmatch(r"cam\d+", t)]
    return f"{w}x{h}:{codes[0]}" if codes else f"{w}x{h}"


def _geom(box: list[float], shape) -> list[float]:
    h, w = shape[:2]
    return [(box[0] + box[2]) / 2 / w, (box[1] + box[3]) / 2 / h, (box[2] - box[0]) / w, (box[3] - box[1]) / h]


def _color(image: np.ndarray, box: list[float]) -> list[float]:
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    crop = image[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
    if crop.size == 0 or crop.ndim != 3:
        return [0.0, 0.0, 0.0, 0.0]
    hsv = cv2.cvtColor(np.ascontiguousarray(crop.astype(np.uint8)), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(float)
    ang = hsv[:, 0] * np.pi / 90
    s = hsv[:, 1] / 255
    return [float((s * np.cos(ang)).mean()), float((s * np.sin(ang)).mean()), float(s.mean()), float(hsv[:, 2].mean() / 255)]


def _sign_feat(image: np.ndarray, box: list[float]) -> Optional[list[float]]:
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    crop = image[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
    if crop.size == 0 or min(crop.shape[:2]) < 5:
        return None
    c = _colors(crop)
    hsv = cv2.cvtColor(np.ascontiguousarray(crop.astype(np.uint8)), cv2.COLOR_RGB2HSV)
    vivid = (hsv[..., 1] >= 90) & (hsv[..., 2] >= 60)
    shape = _shape(vivid) if vivid.mean() >= 0.04 else "rect"
    hh, ww = crop.shape[:2]
    text, _ = read_text(crop)
    groups = text_groups(text)[0] if text else []
    return [c["red"], c["yellow"], c["green"], c["blue"], c["white"], min(1.0, ww / max(1, hh) / 3)] + \
        [1.0 if shape == s else 0.0 for s in ("circle", "triangle", "rect", "octagon")] + \
        [1.0 if groups[:1] == [g] else 0.0 for g in ("priority", "prohibitory", "regulatory", "warning", "information")]


# ------------------------------------------------------------------ chạy ---
LEARN_MIN, LEARN_PURITY = 3, 0.8      # tự điền theo điều đã học khi >= 3 ví dụ gần nhất đồng ý (>= 80%)
GEOMETRY = {"truncated", "truncation", "occluded", "occlusion", "edge zone", "edgezone"}


def project_emb(vec) -> list[float]:
    """0.9.17: véc-tơ ngoại hình (DINOv2, 384 số) rút còn 64 số bằng phép chiếu ngẫu nhiên cố định (giữ gần đúng độ
    giống cosine), chuẩn hoá lại. Đủ để so vật giống vật, nhỏ để lưu nhiều ví dụ."""
    v = np.asarray(vec, np.float32).ravel()
    if v.size > 64:
        v = v @ np.random.RandomState(917).standard_normal((v.size, 64)).astype(np.float32)
    n = float(np.linalg.norm(v))
    return [round(float(x), 3) for x in (v / n if n > 0 else v)]


def measure(proposals: list[dict], image: np.ndarray, cfgs: list[dict], engine=None, state: Any = None, face=None,
            overwrite: bool = False, learned=None, body=None, embed=None, gaze=None, texts=None) -> int:
    """Điền thuộc tính cho từng đề xuất / nhãn. Thứ tự: điều đã học từ nhãn bạn chốt (đủ ví dụ) > đo trên ảnh >
    gợi ý từ ít ví dụ (đánh dấu cần xem) > để trống (giá trị mặc định của task, đánh dấu cần xem).
    learned(label, attr, đặc trưng, ngoại hình) -> (giá trị, số ví dụ đồng ý, số ví dụ gần) | None.
    embed(boxes) -> véc-tơ ngoại hình mỗi hộp (0.9.17, DINOv2; None = không có model): ghi vào attr_emb.
    gaze(hộp mặt) -> (yaw, pitch) độ (0.9.17, L2CS-Net): hướng nhìn đo bằng model thay cho góc đầu từ điểm mốc.
    texts(hộp, [câu]) -> [xác suất] (0.9.17, SigLIP): loại biển báo đoán theo chữ khi đo màu / hình không ra.
    overwrite=False: không đè giá trị tool đã điền trước đó (truncated, occluded...). Mỗi đề xuất được ghi thêm
    attr_kind (loại thuộc tính, để panel biết thuộc tính nào chép được từ frame trước), attr_source (giá trị lấy từ
    đâu) và attr_feat (đặc trưng gửi lại khi bạn ghi, để tool học). Trả số giá trị đã điền."""
    by_id = {c["label_id"]: c for c in cfgs}
    finder = _Finder(engine, state, image.shape[:2])
    face_model = face.get() if face is not None and hasattr(face, "get") else face
    body_model = body.get() if body is not None and hasattr(body, "get") else body
    lms: dict[int, Optional[np.ndarray]] = {}
    filled = 0
    if embed is not None:
        need = [p for p in proposals if p.get("bbox") and "attr_emb" not in p
                and (by_id.get(p.get("label_id")) or {}).get("label_attributes")]
        try:
            vecs = embed([p["bbox"] for p in need]) if need else []
        except Exception:  # noqa: BLE001 - model ngoại hình lỗi: điền như cũ
            vecs = []
        for p, v in zip(need, vecs or []):
            p["attr_emb"] = project_emb(v)
    for phase in (0, 1):                      # 'whose' cần ghế của người đã đo ở lượt đầu
        if phase == 1:
            _one_driver(proposals, by_id, finder, image.shape[1])
        for idx, p in enumerate(proposals):
            cfg = by_id.get(p.get("label_id")) or {}
            box = p.get("bbox")
            if not box or not cfg.get("label_attributes"):
                continue
            label = cfg.get("name") or p.get("label_name") or ""
            attrs = p.setdefault("attributes", {})
            done = dict(p.get("auto_attributes") or {})
            review = list(p.get("review_attributes") or [])
            light = sign = None
            for a in cfg["label_attributes"]:
                name, values = a["name"], [str(v) for v in a.get("values") or []]
                key = norm(name)
                kind = kind_of(label, name, values) or \
                    ("generic" if len(values) >= 2 and key.replace("_", " ") not in GEOMETRY else None)
                if kind is None or (kind == "whose") != (phase == 1):
                    continue
                p.setdefault("attr_kind", {})[key] = kind
                if not overwrite and key in done:
                    continue
                if kind in ("gaze", "eyes", "eye_left", "eye_right") and idx not in lms:
                    lms[idx] = _landmarks(face_model, image, box)
                lm = lms.get(idx)
                value, note, unsure, feat = None, "", True, None
                if kind in ("light_color", "light_facing"):
                    light = light or light_state(image, box)
                    facing, color, note = light
                    if kind == "light_color":
                        value = pick(values, color) if color else None
                        unsure = color in (None, "unknown")
                    else:
                        feat = _geom(box, image.shape)
                        value = (pick(values, "side") or pick(values, "back", "rear")) if facing == "side" else \
                            (pick(values, facing) if facing else None)
                        unsure = facing != "front"
                elif kind in ("sign_group", "sign_facing"):
                    sign = sign or sign_state(image, box)
                    facing, groups, note = sign
                    feat = _sign_feat(image, box)
                    if kind == "sign_facing":
                        value = pick(values, facing) or (pick(values, "back", "rear") if facing == "side" else None) if facing else None
                        unsure = facing != "front"
                    elif facing == "front":
                        value = next((v for g in groups for v in [pick(values, *SIGN_GROUPS[g])] if v), None)
                        if note.startswith("đọc được chữ"):
                            unsure = not text_groups(note.split("'")[1])[1]
                    else:
                        value = pick(values, "unknown", "other")
                        note = note or "không thấy mặt biển"
                    if kind == "sign_group" and texts is not None and (value is None or unsure) and len(values) >= 2 and facing != "side":
                        try:
                            pr = [float(x) for x in texts(box, [f"a photo of a {' '.join(_words(v))} traffic sign." for v in values])]
                        except Exception:  # noqa: BLE001
                            pr = []
                        if pr:
                            k = int(np.argmax(pr))
                            value, unsure = values[k], True
                            note = f"SigLIP đoán loại {values[k]} ({pr[k] / max(1e-9, sum(pr)):.0%}): kiểm lại"
                elif kind == "seat":
                    feat = _geom(box, image.shape)
                    value, note, unsure = _seat(values, label, box, image, finder)
                elif kind == "whose":
                    feat = _geom(box, image.shape)
                    value, note, unsure = _whose(values, p, proposals, by_id)
                    link = p.pop("_link", None)
                    if link:
                        p.setdefault("attr_link", {})[key] = dict(link, name=name)
                elif kind == "seatbelt":
                    value, note, unsure, feat = _belt(values, p, proposals, image, finder, body_model)
                elif kind == "gaze":
                    got = None
                    if gaze is not None:
                        face_box = _lm_box(lm) if lm is not None else box
                        try:
                            got = gaze(face_box)
                        except Exception:  # noqa: BLE001 - model hướng nhìn lỗi: dùng góc đầu như cũ
                            got = None
                    if got is not None:
                        # L2CS: yaw > 0 nhìn về bên trái ảnh, pitch > 0 nhìn lên; đổi về quy ước của _gaze (thêm số 1 cuối
                        # để ví dụ học từ model không trộn với ví dụ đo bằng điểm mốc)
                        feat = [float(np.clip(-got[0] / 50, -1.5, 1.5)), float(np.clip(-got[1] / 50 + 0.05, -1.5, 1.5)), 0.0, 0.0, 1.0]
                        value, note, unsure = _gaze(values, feat[:4])
                        note = f"{note} (L2CS-Net: yaw {got[0]:.0f}°, pitch {got[1]:.0f}°)"
                    elif lm is not None:
                        feat = head_pose(lm)
                        value, note, unsure = _gaze(values, feat)
                    else:
                        note = "không thấy rõ mặt để đo hướng nhìn"
                elif kind == "on_wheel":
                    feat = _geom(box, image.shape)
                    m = finder.mask("steering wheel")
                    if m is not None and m.any():
                        k = max(3, int(0.02 * max(image.shape[:2])) | 1)
                        near = cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
                        on = _box_frac(near, box) > 0.15
                        value = _pick_bool(values, on, "wheel")
                        note, unsure = ("tay chạm vô lăng" if on else "tay không chạm vô lăng"), False
                    elif m is not None:
                        note = "model không thấy vô lăng"
                elif kind == "occupied":
                    feat = _geom(box, image.shape) + _color(image, box)
                    kids = [q for q in proposals if q is not p and q.get("bbox") and _inside(q["bbox"], box)
                            and any(w in norm(q.get("label_name") or "") for w in OCCUPANT)]
                    m = None if kids else finder.mask("baby", "child", "person")
                    full = bool(kids) or (m is not None and _box_frac(m, box) > 0.08)
                    if kids or m is not None:
                        value = pick(values, "occupied", negative=False) or _pick_bool(values, full, "occupied") if full \
                            else (pick(values, "empty") or _pick_bool(values, False, "occupied"))
                        note = "có người / em bé trong ghế" if full else "không thấy ai trong ghế"
                        unsure = not full
                elif kind == "glasses":
                    feat = _geom(box, image.shape) + _color(image, box)
                    m = finder.mask("eyeglasses", "sunglasses")
                    if m is not None:
                        on = _box_frac(m, box) > 0.02
                        value, note, unsure = _pick_bool(values, on, "glasses"), ("thấy kính" if on else "không thấy kính"), not on
                elif kind.startswith("eye"):
                    eyes = _eyes(lm) if lm is not None else {}
                    if eyes:
                        feat = [min(1.0, eyes.get(s, {}).get("open", 0.0) * 3) for s in ("left", "right")]
                        sides = ["left", "right"] if kind == "eyes" else [kind.split("_")[1]]
                        states = [eyes[s]["open"] > 0.18 for s in sides if s in eyes]
                        if states:
                            is_open = all(states)
                            value = pick(values, "open", "opened") if is_open else pick(values, "closed", "close")
                            note, unsure = ("mắt mở" if is_open else "mắt nhắm") + " (đo từ điểm mốc mặt)", False
                else:                                   # generic: không đo được, chỉ học từ nhãn bạn chốt
                    feat = _geom(box, image.shape) + _color(image, box)
                source = "đo trên ảnh" if value is not None else ""
                how = "measured"
                if feat is not None or p.get("attr_emb"):
                    if feat is not None:
                        p.setdefault("attr_feat", {})[name] = [round(float(x), 4) for x in feat]
                    hint = None if not learned else learned(label, name, feat, p["attr_emb"]) if p.get("attr_emb") else learned(label, name, feat)
                    if hint and hint[0] in values and _allowed(label, kind, hint[0]):
                        hv, agree, near = hint
                        if agree >= LEARN_MIN and agree / max(1, near) >= LEARN_PURITY:
                            if value is not None and value != hv:
                                note = f"đo trên ảnh ra {value}, nhưng {agree} ví dụ bạn đã chốt giống vật này là {hv}"
                            value, unsure, source, how = hv, False, f"học từ {agree} ví dụ bạn đã chốt", "learned"
                        elif value is None:
                            value, unsure, how = hv, True, "suggest"
                            source = f"gợi ý từ {agree}/{near} ví dụ (cần {LEARN_MIN} ví dụ đồng ý mới tự điền)"
                if value is not None and not _allowed(label, kind, value):
                    value, note = None, "ghế trẻ em không thể là ghế lái"
                if value is None:
                    if name not in review:
                        review.append(name)
                    if note:
                        add_flag(p.setdefault("flags", []), "ATTRIBUTE_CHECK", f"{name}: {note}.")
                    continue
                attrs[key] = value
                done[key] = value
                p.setdefault("attr_source", {})[key] = source
                p.setdefault("attr_how", {})[key] = how          # mã máy (không bị dịch): measured / learned / suggest
                filled += 1
                if unsure and name not in review:
                    review.append(name)
                elif not unsure and name in review:
                    review.remove(name)
                if note:
                    add_flag(p.setdefault("flags", []), "ATTRIBUTE_CHECK", f"{name} = {value}: {note}.")
            p["auto_attributes"] = done
            if review:
                p["review_attributes"] = review
    return filled
