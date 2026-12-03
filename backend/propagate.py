"""Lan nhãn polygon / mask sang frame kế (0.9.17).

Nhãn bạn đã chốt ở frame trước được dời theo luồng quang học (OpenCV DIS, không cần model) rồi SAM3 tách lại đúng vật
trong hộp mới. SAM3 tách ra khớp mask đã dời (IoU >= REFINE_IOU) thì dùng mask của SAM3 (biên bám ảnh mới); không khớp
thì giữ mask đã dời và gắn cờ để bạn xem. Đề xuất lan thay cho đề xuất mới của cùng label trùng chỗ (cùng vật), giữ
thuộc tính của nhãn cũ. Chỉ là đề xuất: bạn duyệt rồi mới ghi.
"""
from __future__ import annotations

from typing import Any, Optional

import cv2
import numpy as np

from . import geometry as G

REFINE_IOU = 0.5
MERGE_IOU = 0.5
MAX_SIDE = 960          # tính luồng quang học trên ảnh thu nhỏ (nhanh); kết quả phóng lại cỡ gốc


def flow(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Luồng quang học DIS từ src tới dst (cỡ ảnh src): điểm (x, y) của src ứng với (x, y) + flow ở dst."""
    h, w = src.shape[:2]
    k = min(1.0, MAX_SIDE / max(h, w))
    size = (max(8, int(w * k)), max(8, int(h * k)))
    a = cv2.resize(cv2.cvtColor(src, cv2.COLOR_RGB2GRAY), size)
    b = cv2.resize(cv2.cvtColor(dst, cv2.COLOR_RGB2GRAY), size)
    f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(a, b, None)
    return cv2.resize(f, (w, h)) / k


def warp(mask: np.ndarray, back: np.ndarray) -> np.ndarray:
    """Mask của frame trước -> frame này. back = flow(frame này, frame trước) (lấy mẫu ngược, không thủng lỗ)."""
    h, w = mask.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    out = cv2.remap(mask.astype(np.float32), gx + back[..., 0], gy + back[..., 1], cv2.INTER_LINEAR, borderValue=0)
    return out > 0.5


def propagate(engine, state: Any, prev: np.ndarray, cur: np.ndarray, shapes: list[dict], cfgs: list[dict],
              rules: dict, frame: Optional[int] = None) -> tuple[list[dict], list[str]]:
    """shapes: nhãn polygon / mask / rectangle của frame trước (dạng CVAT: type, points, label_id, attributes)."""
    from . import pipeline

    h, w = cur.shape[:2]
    by_id = {c["label_id"]: c for c in cfgs if c.get("supported") and c["shape"] in ("polygon", "mask", "rectangle")}
    todo = [s for s in shapes if s.get("label_id") in by_id and s.get("type") in ("polygon", "mask", "rectangle")]
    if not todo or prev.shape[:2] != cur.shape[:2]:
        return [], []
    back = flow(cur, prev)
    dets, warnings, kept = [], [], 0
    for s in todo:
        m0 = G.rasterize_shape(s, w, h)
        if m0 is None or not m0.any():
            continue
        m = warp(m0, back)
        box = G.mask_bbox(m)
        if box is None:
            continue
        cfg = by_id[s["label_id"]]
        src = frame if frame is not None else "?"
        flags = [{"code": "PROPAGATED", "message": f"Lan từ nhãn của frame {src} (luồng quang học + SAM3 tách lại)." if engine is not None
                  else f"Lan từ nhãn của frame {src} (luồng quang học)."}]
        mask, score = m, 0.6
        if engine is not None and cfg["shape"] != "rectangle":
            try:
                found = engine.segment_box(state, box, None, 0.3, None) or []
            except Exception:  # noqa: BLE001 - SAM3 lỗi: giữ mask đã dời
                found = []
            best = max(found, key=lambda inst: G.mask_iou(inst.mask.astype(bool), m), default=None)
            if best is not None and G.mask_iou(best.mask.astype(bool), m) >= REFINE_IOU:
                mask, score = G.clean_mask(best.mask.astype(bool)), max(0.6, float(best.score))
            else:
                kept += 1
                flags.append({"code": "UNCERTAIN_BOUNDARY", "message": "SAM3 không tách ra vật khớp: giữ mask dời theo chuyển động, kiểm biên."})
        det = pipeline.Det(cfg, mask, score, "propagate", G.mask_bbox(mask) or box, flags)
        dets.append((det, s))
    if not dets:
        return [], []
    props = pipeline.objects_to_proposals([d for d, _ in dets], w, h, rules, warnings)
    for p in props:
        p["from_prev"] = True
    if kept:
        warnings.append(f"{kept} nhãn lan sang mà SAM3 không tách lại được: giữ hình dời theo chuyển động (cờ Biên?).")
    return props, warnings


def merge(fresh: list[dict], spread: list[dict]) -> list[dict]:
    """Đề xuất lan thay đề xuất mới cùng label trùng chỗ (IoU hộp >= MERGE_IOU)."""
    out = [p for p in fresh if not any(q["label_id"] == p["label_id"] and G.box_iou(q["bbox"], p["bbox"]) >= MERGE_IOU for q in spread)]
    return out + spread
