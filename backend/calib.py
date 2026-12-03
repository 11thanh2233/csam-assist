"""Hiệu chỉnh camera của job 3D (0.9.17): ma trận K (nội) và T (point cloud -> camera) của từng camera.

- Đọc: cùng các dạng mà Công cụ 3D (userscript/tools-3d.user.js) đọc: JSON theo tên camera (K / fx fy cx cy, T 4×4 hoặc
  3×4 / R + t / cam_to_lidar / nuScenes camera_intrinsic + translation + rotation), KITTI calib.txt (P2, R0_rect,
  Tr_velo_to_cam), méo ống kính D (thường hoặc mắt cá), width / height là cỡ ảnh lúc hiệu chỉnh.
- Chiếu: cuboid -> hộp 2D trên ảnh camera (dùng để đối chiếu camera chính xác thay cho dải cột theo góc).
- Tự tính khi bộ dữ liệu không kèm file: từ các cặp (cuboid, hộp 2D của cùng vật trên ảnh). Cặp do bạn vẽ (Công cụ 3D,
  "Vẽ hộp trên ảnh camera") hoặc tool tự ghép cuboid đã đánh với vật SAM3 / bộ dò 2D thấy trên ảnh. Chỉ tính camera
  thường (pinhole): tiêu cự chung fx = fy, tâm ảnh ở giữa, 6 bậc tự do của T. Mắt cá: chưa tự tính được.
Kết quả chỉ là gợi ý: tool hiện sai số (px) để bạn xem trước khi dùng.
"""
from __future__ import annotations

import json
import math
import re
from typing import Optional

import numpy as np


def _flat(v) -> list[float]:
    try:
        return [float(x) for x in np.asarray(v, dtype=float).ravel()]
    except (TypeError, ValueError):
        return []


def _mat3(v) -> Optional[np.ndarray]:
    f = _flat(v) if v is not None else []
    return np.array(f).reshape(3, 3) if len(f) == 9 and all(map(math.isfinite, f)) else None


def _mat4(v) -> Optional[np.ndarray]:
    f = _flat(v) if v is not None else []
    if len(f) == 12:
        f += [0, 0, 0, 1]
    return np.array(f).reshape(4, 4) if len(f) == 16 and all(map(math.isfinite, f)) else None


def inv_rigid(T: np.ndarray) -> np.ndarray:
    out = np.eye(4)
    out[:3, :3] = T[:3, :3].T
    out[:3, 3] = -T[:3, :3].T @ T[:3, 3]
    return out


def quat_r(q) -> np.ndarray:
    w, x, y, z = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _kitti(text: str) -> Optional[dict]:
    rows = {}
    for line in str(text).splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_]+)\s*:\s*(.+)$", line)
        if m:
            try:
                rows[m.group(1)] = [float(x) for x in m.group(2).split()]
            except ValueError:
                continue
    tr = _mat4(rows.get("Tr_velo_to_cam") or rows.get("Tr_velo_cam"))
    if tr is None:
        return None
    rect = np.eye(4)
    rect[:3, :3] = np.array(rows.get("R0_rect") or rows.get("R_rect") or [1, 0, 0, 0, 1, 0, 0, 0, 1]).reshape(3, 3)
    out = {}
    for key, name in (("P0", "image_00"), ("P1", "image_01"), ("P2", "image_02"), ("P3", "image_03")):
        p = rows.get(key)
        if not p or len(p) != 12:
            continue
        P = np.array(p).reshape(3, 4)
        K = P[:, :3]
        shift = np.eye(4)
        shift[:3, 3] = np.linalg.solve(K, P[:, 3])
        out[name] = {"K": K.tolist(), "T": (shift @ rect @ tr).tolist()}
    return out or None


def parse(text: str) -> dict:
    """Văn bản hiệu chỉnh -> {tên camera (chữ thường): {K, T, D, fisheye, w, h}}. Hỏng / trống -> {}."""
    if not str(text or "").strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        data = _kitti(text)
    if not isinstance(data, dict):
        return {}
    src = data.get("cameras") if isinstance(data.get("cameras"), dict) else data
    cams = {}
    for name, c in src.items():
        if not isinstance(c, dict):
            continue
        K = _mat3(c.get("K") or c.get("intrinsic") or c.get("intrinsics") or c.get("camera_matrix") or c.get("camera_intrinsic"))
        if K is None and all(c.get(k) is not None for k in ("fx", "fy", "cx", "cy")):
            K = np.array([[float(c["fx"]), 0, float(c["cx"])], [0, float(c["fy"]), float(c["cy"])], [0, 0, 1]])
        T = _mat4(c.get("T") or c.get("extrinsic") or c.get("extrinsics") or c.get("lidar_to_cam") or c.get("lidar2cam"))
        R = _mat3(c.get("R"))
        if T is None and R is not None and len(_flat(c.get("t"))) == 3:
            T = np.eye(4)
            T[:3, :3], T[:3, 3] = R, _flat(c["t"])
        back = _mat4(c.get("cam_to_lidar") or c.get("cam2lidar"))
        if T is None and back is not None:
            T = inv_rigid(back)
        if T is None and len(_flat(c.get("translation"))) == 3 and len(_flat(c.get("rotation"))) == 4:
            M = np.eye(4)
            M[:3, :3], M[:3, 3] = quat_r(_flat(c["rotation"])), _flat(c["translation"])
            T = inv_rigid(M)
        if K is None or T is None:
            continue
        model = str(c.get("model") or c.get("distortion_model") or "")
        cams[str(name).lower()] = {"K": K, "T": T, "D": [x for x in _flat(c.get("D") or c.get("dist") or c.get("distortion") or []) if math.isfinite(x)],
                                   "fisheye": bool(re.search(r"fish|equidist|kb", model, re.I)),
                                   "w": int(float(c.get("width") or 0)), "h": int(float(c.get("height") or 0))}
    return cams


def match(cams: dict, image_name: str) -> Optional[dict]:
    """Camera trong file khớp tên ảnh (tên camera nằm trong tên ảnh, chọn tên dài nhất)."""
    name = str(image_name or "").lower()
    best = max((k for k in cams if k and k in name), key=len, default=None)
    return cams[best] if best else None


def project(cam: dict, pts: np.ndarray) -> np.ndarray:
    """Điểm (N, 3) toạ độ point cloud -> (N, 2) pixel ở cỡ ảnh lúc hiệu chỉnh; điểm sau camera = NaN."""
    p = np.c_[np.asarray(pts, float)[:, :3], np.ones(len(pts))] @ np.asarray(cam["T"]).T
    z = p[:, 2]
    out = np.full((len(p), 2), np.nan)
    ok = z > 0.1
    a, b = p[ok, 0] / z[ok], p[ok, 1] / z[ok]
    D = list(cam.get("D") or [])
    if cam.get("fisheye"):
        r = np.hypot(a, b)
        th = np.arctan(r)
        k = (D + [0, 0, 0, 0])[:4]
        thd = th * (1 + k[0] * th ** 2 + k[1] * th ** 4 + k[2] * th ** 6 + k[3] * th ** 8)
        s = np.where(r > 1e-9, thd / np.maximum(r, 1e-9), 1.0)
        a, b = a * s, b * s
    elif D:
        k1, k2, p1, p2, k3 = (D + [0, 0, 0, 0, 0])[:5]
        r2 = a * a + b * b
        rad = 1 + k1 * r2 + k2 * r2 ** 2 + k3 * r2 ** 3
        a, b = a * rad + 2 * p1 * a * b + p2 * (r2 + 2 * a * a), b * rad + p1 * (r2 + 2 * b * b) + 2 * p2 * a * b
    K = np.asarray(cam["K"])
    out[ok, 0] = K[0, 0] * a + K[0, 1] * b + K[0, 2]
    out[ok, 1] = K[1, 1] * b + K[1, 2]
    return out


def corners(center, size, yaw: float) -> np.ndarray:
    cx, cy, cz = (float(v) for v in center[:3])
    l, w, h = (float(v) for v in size[:3])
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[cx + dx * c - dy * s, cy + dx * s + dy * c, cz + dz]
                     for dx in (-l / 2, l / 2) for dy in (-w / 2, w / 2) for dz in (-h / 2, h / 2)])


def image_size(cam: dict) -> tuple[float, float]:
    K = np.asarray(cam["K"])
    return float(cam.get("w") or 2 * K[0, 2]), float(cam.get("h") or 2 * K[1, 2])


def box_of(cam: dict, center, size, yaw: float) -> Optional[list[float]]:
    """Hộp 2D (0..1 theo cỡ ảnh) của cuboid trên camera; None khi cuboid nằm sau camera hoặc ngoài ảnh."""
    uv = project(cam, corners(center, size, yaw))
    if np.isnan(uv).any():
        return None
    w, h = image_size(cam)
    x1, y1 = uv.min(0)
    x2, y2 = uv.max(0)
    cx1, cy1, cx2, cy2 = max(x1, 0), max(y1, 0), min(x2, w), min(y2, h)
    if cx2 <= cx1 or cy2 <= cy1 or (cx2 - cx1) * (cy2 - cy1) < 0.3 * (x2 - x1) * (y2 - y1):
        return None
    return [round(cx1 / w, 4), round(cy1 / h, 4), round(cx2 / w, 4), round(cy2 / h, 4)]


def to_json(cams: dict) -> str:
    """Dạng Công cụ 3D đọc được (dán vào ô hiệu chỉnh)."""
    out = {}
    for name, c in cams.items():
        item = {"K": np.round(np.asarray(c["K"]), 4).tolist(), "T": np.round(np.asarray(c["T"]), 6).tolist()}
        if c.get("w"):
            item["width"], item["height"] = int(c["w"]), int(c["h"])
        if c.get("D"):
            item["D"] = list(c["D"])
        if c.get("fisheye"):
            item["model"] = "fisheye"
        out[name] = item
    return json.dumps(out, ensure_ascii=False)


# --------------------------------------------------------- tự tính K, T ---
def _rodrigues(v: np.ndarray) -> np.ndarray:
    th = float(np.linalg.norm(v))
    if th < 1e-12:
        return np.eye(3)
    k = v / th
    Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * Kx + (1 - math.cos(th)) * Kx @ Kx


def _rotvec(R: np.ndarray) -> np.ndarray:
    th = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))
    if th < 1e-9:
        return np.zeros(3)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(th))
    return v * th


def from_yaw(yaw_deg: float, fov_deg: float, w: int, h: int, mount=(0.0, 0.0, 0.0)) -> dict:
    """Camera nhìn theo góc phương vị yaw (0° = đầu xe, dương = bên trái), góc nhìn ngang fov: điểm khởi đầu để tính."""
    a = math.radians(yaw_deg)
    R = np.array([[math.sin(a), -math.cos(a), 0.0], [0.0, 0.0, -1.0], [math.cos(a), math.sin(a), 0.0]])
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = R, -R @ np.asarray(mount, float)
    f = (w / 2) / math.tan(math.radians(max(10.0, min(170.0, fov_deg))) / 2)
    return {"K": np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]]), "T": T, "D": [], "fisheye": False, "w": int(w), "h": int(h)}


def _params(cam: dict) -> np.ndarray:
    T = np.asarray(cam["T"])
    return np.r_[_rotvec(T[:3, :3]), T[:3, 3], math.log(float(np.asarray(cam["K"])[0, 0]))]


def _cam(x: np.ndarray, w: int, h: int) -> dict:
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = _rodrigues(x[:3]), x[3:6]
    f = math.exp(x[6])
    return {"K": np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]]), "T": T, "D": [], "fisheye": False, "w": int(w), "h": int(h)}


def _residuals(x, pairs, w, h):
    cam = _cam(x, w, h)
    out = []
    for p in pairs:
        uv = project(cam, corners(p["center"], p["size"], p["yaw"]))
        if np.isnan(uv).any():
            out += [1.0, 1.0, 1.0, 1.0]
            continue
        x1, y1 = uv.min(0)
        x2, y2 = uv.max(0)
        b = p["box"]
        s = max(b[2] - b[0], b[3] - b[1], 0.02 * w)
        out += [(x1 - b[0]) / s, (y1 - b[1]) / s, (x2 - b[2]) / s, (y2 - b[3]) / s]
    # camera gắn gần lidar (vài mét): phạt nhẹ dịch chuyển xa, để ít cặp vẫn không trôi
    cpos = -_rodrigues(x[:3]).T @ x[3:6]
    out += list(0.1 * cpos)
    return np.array(out)


def fit(pairs: list[dict], w: int, h: int, init: dict) -> dict:
    """pairs: [{center, size, yaw, box: [x1, y1, x2, y2] pixel ở cỡ w × h}]. Trả {cam, residual_px, pairs, ok}."""
    from scipy.optimize import least_squares

    if len(pairs) < 3:
        return {"cam": init, "residual_px": None, "pairs": len(pairs), "ok": False,
                "note": "Cần ít nhất 3 cặp (nên 5–8, trải đều trái / phải / gần / xa)."}
    x0 = _params(init)
    res = least_squares(_residuals, x0, args=(pairs, w, h), loss="soft_l1", f_scale=0.1, max_nfev=400)
    cam = _cam(res.x, w, h)
    err = []
    for p in pairs:
        uv = project(cam, corners(p["center"], p["size"], p["yaw"]))
        if not np.isnan(uv).any():
            b = p["box"]
            err.append(float(np.mean(np.abs(np.r_[uv.min(0), uv.max(0)] - np.asarray(b, float)))))
    px = round(float(np.median(err)), 1) if err else None
    fov = math.degrees(2 * math.atan((w / 2) / float(cam["K"][0, 0])))
    ok = bool(err) and len(err) == len(pairs) and px is not None and px < 0.05 * w and 15 < fov < 175
    return {"cam": cam, "residual_px": px, "pairs": len(pairs), "ok": ok, "fov_deg": round(fov, 1)}


def _iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def pair_up(cam: dict, cuboids: list[dict], dets: list[dict], min_iou: float = 0.1) -> list[dict]:
    """Ghép mỗi cuboid với vật 2D cùng loại (prompt) gần khung chiếu nhất; mỗi vật 2D dùng một lần."""
    w, h = image_size(cam)
    pairs, used = [], set()
    for c in sorted(cuboids, key=lambda c: math.hypot(c["center"][0], c["center"][1])):
        b = box_of(cam, c["center"], c["size"], c["yaw"])
        if b is None:
            continue
        pb = [b[0] * w, b[1] * h, b[2] * w, b[3] * h]
        best, score = None, min_iou
        for i, d in enumerate(dets):
            if i in used or (d.get("label") and c.get("label") and d["label"] != c["label"]):
                continue
            s = _iou(pb, d["box"])
            if s > score:
                best, score = i, s
        if best is not None:
            used.add(best)
            pairs.append(dict(c, box=list(dets[best]["box"])))
    return pairs


def auto_fit(cuboids: list[dict], dets: list[dict], w: int, h: int, yaw_deg: float, fov_deg: float) -> dict:
    """Tự hiệu chỉnh một camera: thử quanh hướng / góc nhìn đoán theo tên camera, ghép cuboid với vật 2D, tính, ghép lại
    bằng kết quả mới (3 vòng, ngưỡng ghép chặt dần)."""
    best = None
    for dyaw in range(-30, 31, 5):
        for k in (0.7, 0.85, 1.0, 1.2, 1.4):
            init = from_yaw(yaw_deg + dyaw, fov_deg * k, w, h)
            pairs = pair_up(init, cuboids, dets, 0.05)
            if best is None or len(pairs) > len(best[1]):
                best = (init, pairs)
    if best is None or len(best[1]) < 3:
        return {"cam": None, "pairs": len(best[1]) if best else 0, "ok": False,
                "note": "Ghép được dưới 3 cặp cuboid ↔ vật trên ảnh: chọn frame có nhiều xe / người rõ, hoặc vẽ cặp bằng tay."}
    cam, got = best[0], None
    for thr in (0.05, 0.2, 0.35):
        pairs = pair_up(cam, cuboids, dets, thr)
        if len(pairs) < 3:
            break
        got = fit(pairs, w, h, cam)
        cam = got["cam"]
    return got or {"cam": None, "pairs": 0, "ok": False, "note": "Không tính được."}
