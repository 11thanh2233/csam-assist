"""Vạch kẻ đường (0.9.17): thêm nguồn mask cho label lane và làm mượt đường vạch.

Nguồn mask cho label lane (dùng nguồn đầu tiên có, thay cho prompt chữ của SAM3; không nguồn nào thì như cũ):
  1. Model làn riêng của project (lane_model.py, học từ polyline lane bạn đã duyệt) cho label nó đã đạt chuẩn.
  2. UFLDv2 (file ONNX bạn chọn, xuất từ repo Ultra-Fast-Lane-Detection-v2, bản CULane / TuSimple): điểm của tối đa 4
     làn -> vẽ thành dải mask.
  3. Mask2Former Mapillary Vistas (thành phần "Phân vùng đường", chỉ nghiên cứu): lớp vạch kẻ chung, vạch qua đường, lề.
Mask từ các nguồn này không biết màu / nét đứt: luật màu / đơn-đôi của profile (build_lanes) vẫn chạy để đổi label.

Làm mượt (fit_curve): ảnh mắt cá thì nắn thẳng điểm (mô hình equidistant theo vòng ảnh) trước, fit đa thức bậc 2
x = f(y) bỏ điểm lệch, rồi trả về toạ độ ảnh gốc. Fit lệch nhiều (> MAX_FIT_PX) thì giữ đường cũ. Có đường của frame
trước (cùng label, gần chỗ) thì trộn nhẹ để vạch không giật giữa hai frame.
"""
from __future__ import annotations

import math
from typing import Optional

import cv2
import numpy as np

MAX_FIT_PX = 3.0
PREV_WEIGHT = 0.3
LINE_PX = 8              # bề dày dải mask vẽ từ điểm UFLD

# ------------------------------------------------------------ nắn mắt cá ---


def fisheye_maps(width: int, height: int, circle: Optional[tuple[float, float, float]]):
    """(nắn, trả lại) cho điểm (N, 2). circle = (cx, cy, r) vòng ảnh mắt cá; None -> hàm đồng nhất.
    Giả sử ống kính equidistant 180°: r_ảnh = f·θ, f = r_vòng / (π/2); nắn: r_thẳng = f·tan(θ) (cắt ở 80°)."""
    if not circle:
        ident = lambda p: np.asarray(p, float)  # noqa: E731
        return ident, ident
    cx, cy, rc = circle
    f = rc / (math.pi / 2)
    lim = math.radians(80)

    def undist(p):
        p = np.asarray(p, float)
        d = p - [cx, cy]
        r = np.hypot(d[:, 0], d[:, 1])
        th = np.minimum(r / f, lim)
        s = np.where(r > 1e-9, f * np.tan(th) / np.maximum(r, 1e-9), 1.0)
        return d * s[:, None] + [cx, cy]

    def redist(p):
        p = np.asarray(p, float)
        d = p - [cx, cy]
        r = np.hypot(d[:, 0], d[:, 1])
        s = np.where(r > 1e-9, f * np.arctan(r / f) / np.maximum(r, 1e-9), 1.0)
        return d * s[:, None] + [cx, cy]
    return undist, redist


def fit_curve(pts: np.ndarray, undist=None, redist=None) -> Optional[np.ndarray]:
    """Đa thức bậc 2 x = a·y² + b·y + c trên điểm đã nắn (vạch gần dọc ảnh); vạch nằm ngang thì đổi vai x / y.
    None khi quá ít điểm hoặc fit lệch > MAX_FIT_PX (đường cong phức tạp: giữ nguyên)."""
    p = np.asarray(pts, float)
    if len(p) < 4:
        return None
    q = undist(p) if undist else p
    span = np.ptp(q, axis=0)
    flip = span[0] > span[1]                       # vạch ngang: x là biến
    a, b = (q[:, 0], q[:, 1]) if flip else (q[:, 1], q[:, 0])
    if np.ptp(a) < 10:
        return None
    keep = np.ones(len(a), bool)
    for _ in range(2):
        c = np.polyfit(a[keep], b[keep], 2 if keep.sum() >= 5 else 1)
        err = np.abs(np.polyval(c, a) - b)
        keep = err <= max(2.0, 2.5 * np.median(err[keep]) + 1e-6)
        if keep.sum() < 4:
            return None
    if float(np.median(np.abs(np.polyval(c, a[keep]) - b[keep]))) > MAX_FIT_PX:
        return None
    n = max(4, min(40, int(np.ptp(a) // 15) + 2))
    t = np.linspace(a[keep].min(), a[keep].max(), n)
    if a[0] > a[-1]:
        t = t[::-1]                                 # giữ chiều của đường gốc
    out = np.c_[np.polyval(c, t), t] if not flip else np.c_[t, np.polyval(c, t)]
    return redist(out) if redist else out


def blend_prev(pts: np.ndarray, prev: list[np.ndarray], max_px: float = 30.0) -> np.ndarray:
    """Trộn nhẹ với đường cùng label của frame trước nếu hai đường gần nhau (khoảng cách trung bình <= max_px)."""
    best, gap = None, max_px
    for q in prev:
        q = np.asarray(q, float)
        if len(q) < 2:
            continue
        d = np.array([np.min(np.hypot(*(q - p).T)) for p in pts])
        if d.mean() < gap:
            best, gap = q, d.mean()
    if best is None:
        return pts
    near = np.array([best[np.argmin(np.hypot(*(best - p).T))] for p in pts])
    return (1 - PREV_WEIGHT) * pts + PREV_WEIGHT * near


def smooth(items: list[dict], circle=None, width: int = 0, height: int = 0, prev: Optional[dict] = None) -> int:
    """Làm mượt các đường tim vạch (centerline) của build_lanes. prev = {label_id: [đường của frame trước]}. Trả số đường đã đổi."""
    undist, redist = fisheye_maps(width, height, circle)
    n = 0
    for it in items:
        if it["cfg"].get("polyline_mode") not in (None, "centerline"):
            continue
        got = fit_curve(it["pts"], undist if circle else None, redist if circle else None)
        if got is None:
            continue
        if prev and prev.get(it["cfg"]["label_id"]):
            got = blend_prev(got, prev[it["cfg"]["label_id"]])
        it["pts"] = got
        n += 1
    return n


# --------------------------------------------------- Mapillary (Mask2Former) ---
def semseg_masks(label_map: np.ndarray, id2label: dict, lane_cfgs: list[dict]) -> dict[int, list[np.ndarray]]:
    """Lớp Mapillary -> mask cho label lane của task: vạch qua đường -> label crosswalk (polyline long_edges hoặc tên
    có crosswalk / zebra); lề (curb) -> label tên có curb; vạch kẻ khác -> label lane đầu tiên còn lại (luật màu /
    đơn-đôi của profile đổi label sau). Mỗi vùng liền là một mask."""
    names = {int(k): str(v).lower() for k, v in id2label.items()}
    cross = [k for k, v in names.items() if "crosswalk" in v or "zebra" in v]
    curb = [k for k, v in names.items() if v.startswith("curb") or v == "curb"]
    marks = [k for k, v in names.items() if ("lane marking" in v or v.startswith("marking")) and k not in cross]
    is_cross = lambda c: c.get("polyline_mode") == "long_edges" or any(w in str(c["name"]).lower() for w in ("crosswalk", "zebra"))  # noqa: E731
    is_curb = lambda c: "curb" in str(c["name"]).lower() or "lề" in str(c["name"]).lower()  # noqa: E731
    want = {"cross": next((c for c in lane_cfgs if is_cross(c)), None), "curb": next((c for c in lane_cfgs if is_curb(c)), None),
            "mark": next((c for c in lane_cfgs if not is_cross(c) and not is_curb(c)), None)}
    out: dict[int, list[np.ndarray]] = {}
    for kind, ids in (("cross", cross), ("curb", curb), ("mark", marks)):
        cfg = want[kind]
        if cfg is None or not ids:
            continue
        m = np.isin(label_map, ids)
        n, comp = cv2.connectedComponents(m.astype(np.uint8))
        parts = [comp == i for i in range(1, n) if int((comp == i).sum()) >= int(cfg.get("min_area_px") or 30)]
        if parts:
            out.setdefault(cfg["label_id"], []).extend(parts)
    return out


# ---------------------------------------------------------------- UFLDv2 ---
# Cấu hình gốc của repo Ultra-Fast-Lane-Detection-v2 (MIT): ảnh vào 1600×320 (CULane) / 800×320 (TuSimple),
# lưới cột 200 / 100, 72 / 56 hàng neo, 4 làn.
UFLD = {
    "culane": {"input": (1600, 320), "crop_ratio": 0.6, "row_anchor": np.linspace(0.42, 1, 72), "col_anchor": np.linspace(0, 1, 81)},
    "tusimple": {"input": (800, 320), "crop_ratio": 0.8, "row_anchor": np.linspace(160, 710, 56) / 720, "col_anchor": np.linspace(0, 1, 41)},
}


def ufld_preprocess(image: np.ndarray, cfg: dict) -> np.ndarray:
    """Ảnh RGB -> tensor (1, 3, H, W): thu nhỏ theo crop_ratio rồi lấy phần dưới (như repo gốc), chuẩn hoá ImageNet."""
    w, h = cfg["input"]
    full_h = int(h / cfg["crop_ratio"])
    x = cv2.resize(image, (w, full_h)).astype(np.float32) / 255.0
    x = x[full_h - h:]
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    return x.transpose(2, 0, 1)[None].astype(np.float32)


def ufld_decode(loc_row: np.ndarray, exist_row: np.ndarray, width: int, height: int, cfg: dict, local: int = 1) -> list[np.ndarray]:
    """Đầu ra hàng neo của UFLDv2 -> danh sách làn (mỗi làn mảng (N, 2) pixel của ảnh gốc). Chỉ dùng nhánh hàng (làn
    dọc ảnh, đủ cho camera trước); nhánh cột (làn ngang) bỏ qua. loc_row (1, griding, rows, lanes), exist_row (1, 2, rows, lanes)."""
    loc, ex = loc_row[0], exist_row[0]
    grid, rows, lanes = loc.shape
    present = ex.argmax(0)                          # (rows, lanes): 1 = có làn ở hàng này
    out = []
    for j in range(lanes):
        if present[:, j].sum() <= rows / 2:
            continue
        pts = []
        for k in range(rows):
            if not present[k, j]:
                continue
            c = int(loc[:, k, j].argmax())
            idx = np.arange(max(0, c - local), min(grid, c + local + 1))
            p = np.exp(loc[idx, k, j] - loc[idx, k, j].max())
            pos = float((p * idx).sum() / p.sum()) + 0.5
            pts.append([pos / (grid - 1) * width, cfg["row_anchor"][k] * height])
        if len(pts) >= 4:
            out.append(np.array(pts))
    return out


def lines_to_masks(lines: list[np.ndarray], height: int, width: int, px: int = LINE_PX) -> list[np.ndarray]:
    out = []
    for ln in lines:
        m = np.zeros((height, width), np.uint8)
        cv2.polylines(m, [np.round(ln).astype(np.int32)], False, 1, px)
        out.append(m.astype(bool))
    return out


class UFLDv2:
    """File ONNX UFLDv2 bạn chọn (thành phần "Làn đường UFLDv2"). Kiểu CULane / TuSimple đoán theo cỡ ảnh vào."""

    name = "ufldv2"

    def __init__(self, path: str, providers=None):
        self.path, self.providers = path, providers

    def load(self) -> "UFLDv2":
        import onnxruntime as ort

        self.session = ort.InferenceSession(self.path, providers=self.providers or ["CPUExecutionProvider"])
        inp = self.session.get_inputs()[0]
        self.input = inp.name
        w = inp.shape[-1] if isinstance(inp.shape[-1], int) else 1600
        self.cfg = UFLD["tusimple"] if w <= 1000 else UFLD["culane"]
        self.outs = [o.name for o in self.session.get_outputs()]
        return self

    def lanes(self, image: np.ndarray) -> list[np.ndarray]:
        h, w = image.shape[:2]
        res = dict(zip(self.outs, self.session.run(None, {self.input: ufld_preprocess(image, self.cfg)})))
        loc = next((v for k, v in res.items() if "loc_row" in k), None)
        ex = next((v for k, v in res.items() if "exist_row" in k), None)
        if loc is None or ex is None:                       # tên output khác: lấy theo thứ tự của repo gốc
            vals = list(res.values())
            loc, ex = vals[0], vals[2] if len(vals) > 2 else vals[1]
        return ufld_decode(loc, ex, w, h, self.cfg)
