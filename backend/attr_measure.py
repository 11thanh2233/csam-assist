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


def sign_state(image: np.ndarray, box: list[float]) -> tuple[Optional[str], list[str], str]:
    """(facing, các nhóm theo thứ tự ưu tiên, ghi chú)."""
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
    """Tìm vật bằng model phân đoạn theo chữ, nhớ kết quả theo prompt trong một frame."""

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
            if prompt not in self.cache:
                try:
                    self.cache[prompt] = [i.mask.astype(bool) for i in self.engine.segment_text(self.state, prompt, thr)]
                except Exception:  # noqa: BLE001 - model lỗi: coi như không đo được
                    self.cache[prompt] = None
            for m in self.cache[prompt] or []:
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


def _inside(inner: list[float], outer: list[float]) -> bool:
    cx, cy = (inner[0] + inner[2]) / 2, (inner[1] + inner[3]) / 2
    return outer[0] <= cx <= outer[2] and outer[1] <= cy <= outer[3]


OCCUPANT = ("person", "child", "baby", "infant", "kid", "occupant", "passenger", "driver", "human")
# MediaPipe: (góc ngoài, góc trong, mi trên, mi dưới) của mắt phải / trái của CHÍNH người trong ảnh
EYES = {"right": (33, 133, 159, 145), "left": (263, 362, 386, 374)}


def _eye_open(face, image: np.ndarray, box: list[float]) -> Optional[dict]:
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
    if not faces or len(faces[0]) < 400:
        return None
    lm = np.asarray(faces[0], float)
    out = {}
    for side, (a, b, top, bot) in EYES.items():
        width = np.linalg.norm(lm[a] - lm[b])
        if width < 3:
            continue
        out[side] = float(np.linalg.norm(lm[top] - lm[bot]) / width) > 0.18
    return out


# ------------------------------------------------------------------ chạy ---
def measure(proposals: list[dict], image: np.ndarray, cfgs: list[dict], engine=None, state: Any = None, face=None,
            overwrite: bool = False) -> int:
    """Điền thuộc tính đo được cho từng đề xuất / nhãn. overwrite=False: không đè giá trị tool đã điền trước đó
    (truncated, occluded...). Trả số giá trị đã điền."""
    by_id = {c["label_id"]: c for c in cfgs}
    finder = _Finder(engine, state, image.shape[:2])
    face_model = face.get() if face is not None and hasattr(face, "get") else face
    eye_cache: dict[int, Optional[dict]] = {}
    filled = 0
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
            if not overwrite and key in done:
                continue
            kind = kind_of(label, name, values)
            if kind is None:
                continue
            value, note, unsure = None, "", True
            if kind in ("light_color", "light_facing"):
                light = light or light_state(image, box)
                facing, color, note = light
                if kind == "light_color":
                    value = pick(values, color) if color else None
                    unsure = color in (None, "unknown")
                elif facing == "side":
                    value = pick(values, "side") or pick(values, "back", "rear")
                else:
                    value = pick(values, facing) if facing else None
                    unsure = facing is None
            elif kind in ("sign_group", "sign_facing"):
                sign = sign or sign_state(image, box)
                facing, groups, note = sign
                if kind == "sign_facing":
                    value = pick(values, facing) or (pick(values, "back", "rear") if facing == "side" else None) if facing else None
                    unsure = facing != "front"
                elif facing == "front":
                    value = next((v for g in groups for v in [pick(values, *SIGN_GROUPS[g])] if v), None)
                else:
                    value = pick(values, "unknown", "other")
                    note = note or "không thấy mặt biển"
            elif kind == "seatbelt":
                m = finder.mask("seat belt", "seatbelt strap")
                if m is not None and _box_frac(m, box) > 0.005:
                    value, note, unsure = _pick_bool(values, True, "worn"), "thấy dây an toàn chéo qua người", False
                elif m is not None:
                    note = "model không thấy dây an toàn trong hộp: kiểm lại"
            elif kind == "on_wheel":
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
                m = finder.mask("eyeglasses", "sunglasses")
                if m is not None:
                    on = _box_frac(m, box) > 0.02
                    value, note, unsure = _pick_bool(values, on, "glasses"), ("thấy kính" if on else "không thấy kính"), not on
            elif kind.startswith("eye"):
                if idx not in eye_cache:
                    eye_cache[idx] = _eye_open(face_model, image, box)
                eyes = eye_cache[idx]
                if eyes:
                    sides = ["left", "right"] if kind == "eyes" else [kind.split("_")[1]]
                    states = [eyes[s] for s in sides if s in eyes]
                    if states:
                        is_open = all(states)
                        value = pick(values, "open", "opened") if is_open else pick(values, "closed", "close")
                        note, unsure = ("mắt mở" if is_open else "mắt nhắm") + " (đo từ điểm mốc mặt)", False
            if value is None:
                if name not in review:
                    review.append(name)
                if note:
                    add_flag(p.setdefault("flags", []), "ATTRIBUTE_CHECK", f"{name}: {note}.")
                continue
            attrs[key] = value
            done[key] = value
            filled += 1
            if unsure and name not in review:
                review.append(name)
            if note:
                add_flag(p.setdefault("flags", []), "ATTRIBUTE_CHECK", f"{name} = {value}: {note}.")
        p["auto_attributes"] = done
        if review:
            p["review_attributes"] = review
    return filled
