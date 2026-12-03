"""Biến kết quả SAM3 thành các đề xuất nhãn đúng guideline.

Luồng chung:  prompt theo label -> mask -> khử trùng -> luật guideline -> hình học CVAT.
Mọi đề xuất chỉ là GỢI Ý: người annotate xem lại trên panel rồi mới ghi vào CVAT.
Các trường hợp không chắc được gắn cờ theo đúng bảng Issue type của guideline.
"""
from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass, field
from typing import Any, Optional

import cv2
import numpy as np

from . import geometry as G
from .engines import Engine
from .profiles import norm


log = logging.getLogger("sam3-assist")


def run_prompt(engine: Engine, state: Any, prompt: str, threshold: float, label: str, warnings: Optional[list]) -> list:
    """Chạy một prompt. Prompt lỗi thì bỏ qua và báo trên panel, không làm hỏng cả lượt gợi ý."""
    try:
        return engine.segment_text(state, prompt, threshold)
    except Exception as exc:  # noqa: BLE001 - lỗi của một prompt không được chặn các label khác
        shown = prompt if len(prompt) <= 60 else prompt[:57] + "..."
        message = f"Bỏ qua prompt \"{shown}\" của label '{label}': {str(exc)[:200]}"
        log.warning(message)
        if warnings is not None and message not in warnings:
            warnings.append(message)
        return []


@dataclass
class Det:
    cfg: dict
    mask: np.ndarray
    score: float
    prompt: str
    box: list[float]
    flags: list[dict] = field(default_factory=list)
    occluded: bool = False
    occ_score: Optional[float] = None       # 0.9.17: phần khung bị vật gần hơn che (0..1)
    occ_by: Optional[list] = None           # khung của vật che nhiều nhất


def add_flag(flags: list[dict], code: str, message: str) -> None:
    if not any(f["code"] == code and f["message"] == message for f in flags):
        flags.append({"code": code, "message": message})


# ------------------------------------------------------------ phát hiện -----
def detect(engine: Engine, state: Any, cfgs: list[dict], clean: bool = True, warnings: Optional[list] = None) -> list[Det]:
    dets: list[Det] = []
    for cfg in cfgs:
        for prompt in cfg["prompts"]:
            for inst in run_prompt(engine, state, prompt, cfg["threshold"], cfg["name"], warnings):
                mask = inst.mask.astype(bool)
                if clean and cfg["role"] == "object":
                    mask = G.clean_mask(mask)
                if np.count_nonzero(mask) < cfg["min_area_px"]:
                    continue
                box = G.mask_bbox(mask)
                min_side = cfg.get("min_side_px")
                if box is not None and min_side and cfg["role"] == "object" and max(box[2] - box[0], box[3] - box[1]) < float(min_side):
                    continue   # guideline: nhỏ hơn mức này thì không gán (ví dụ đèn, biển dưới 8 px)
                if box is not None:
                    dets.append(Det(cfg, mask, float(inst.score), prompt, box))
    return dets


def suppress(dets: list[Det], iou_thr: float, class_margin: float) -> list[Det]:
    """Giữ đề xuất điểm cao nhất khi hai mask trùng nhau (cùng label hoặc cùng nhóm loại trừ)."""
    kept: list[Det] = []
    for det in sorted(dets, key=lambda d: d.score, reverse=True):
        duplicate = False
        for other in kept:
            same_label = other.cfg["label_id"] == det.cfg["label_id"]
            same_group = det.cfg.get("group") and det.cfg.get("group") == other.cfg.get("group")
            if not (same_label or same_group) or G.box_inter(det.box, other.box) <= 0:
                continue
            if not same_label and det.cfg["role"] == "lane":
                # Vạch kẻ khác class: so theo phần nằm trong nhau (vạch đơn nằm trong vạch đôi).
                inter = np.count_nonzero(det.mask & other.mask)
                overlap = inter / max(1, min(np.count_nonzero(det.mask), np.count_nonzero(other.mask)))
            else:
                overlap = G.mask_iou(det.mask, other.mask)
            if overlap >= iou_thr:
                duplicate = True
                if not same_label and other.score - det.score < class_margin:
                    add_flag(
                        other.flags,
                        "UNCERTAIN_CLASS",
                        f"Cũng khớp '{det.cfg['name']}' ({det.score:.2f} so với {other.score:.2f}).",
                    )
                break
        if not duplicate:
            kept.append(det)
    return kept


# ------------------------------------------------------- luật guideline -----
def rider_split(dets: list[Det], rules: dict, cfg_by_name: dict[str, dict]) -> None:
    """Người ngồi trên xe hai bánh -> rider; người còn lại -> pedestrian/person."""
    rule = rules.get("rider_split") or {}
    if not rule.get("enabled"):
        return
    walker = cfg_by_name.get(norm(rule.get("pedestrian_label", "")))
    rider = cfg_by_name.get(norm(rule.get("rider_label", "")))
    if not walker or not rider or not walker["enabled"] or not rider["enabled"]:
        return
    vehicle_names = {norm(v) for v in rule.get("vehicle_labels", [])}
    vehicles = [d for d in dets if norm(d.cfg["name"]) in vehicle_names]
    if not vehicles:
        return  # không thấy xe hai bánh: giữ nguyên kết quả theo prompt
    min_overlap = float(rule.get("min_overlap", 0.2))
    for det in dets:
        if det.cfg["label_id"] not in (walker["label_id"], rider["label_id"]):
            continue
        best = 0.0
        for veh in vehicles:
            inter = G.box_inter(det.box, veh.box)
            if inter <= 0:
                continue
            # Phần dưới của người phải chồng lên xe (đang ngồi trên xe, không phải đứng sau xe).
            if det.box[3] < veh.box[1] + 0.2 * (veh.box[3] - veh.box[1]):
                continue
            best = max(best, inter / max(1.0, min(G.box_area(det.box), G.box_area(veh.box))))
        target = rider if best >= min_overlap else walker
        if target["label_id"] != det.cfg["label_id"]:
            det.cfg = target
        if min_overlap * 0.5 <= best < min_overlap * 2:
            add_flag(
                det.flags,
                "UNCERTAIN_CLASS",
                f"{walker['name']} hay {rider['name']}? Mức chồng lên xe hai bánh là {best:.0%}.",
            )


def mark_occluded(dets: list[Det], rules: dict) -> None:
    """Gợi ý kiểm tra occluded (0.9.5).

    occluded xét theo CHÍNH VẬT: bị che một phần nhưng còn ước lượng được hình dạng. Hai khung chồng nhau không có
    nghĩa là vật phía sau bị che (tay trên vô lăng, mặt trước ghế...), nên tool KHÔNG tự đặt occluded theo chồng khung
    nữa: chỉ gắn cờ để bạn (hoặc Claude, nếu bật) xem. Profile cũ muốn giữ cách cũ thì ghi `occluded: {set: true}`.
    """
    rule = rules.get("occluded") or {}
    if not rule.get("enabled"):
        return
    min_ioa = float(rule.get("min_overlap", 0.15))
    for det in dets:
        area = G.box_area(det.box)
        for other in dets:
            if other is det or other.box[3] <= det.box[3]:
                continue
            if area > 0 and G.box_inter(det.box, other.box) / area >= min_ioa:
                inter = det.mask.astype(bool) & other.mask.astype(bool) if det.mask.shape == other.mask.shape and det.mask.size > 1 else None
                if rule.get("set"):
                    det.occluded = True
                add_flag(det.flags, "ATTRIBUTE_CHECK",
                         f"'{other.cfg['name']}' ở gần camera hơn chồng lên khung này. Nếu chính vật bị che mà vẫn ước lượng "
                         "được hình dạng thì đặt occluded; thấy đủ thì giữ visible."
                         + (" Mask hai vật gần như không chạm nhau." if inter is not None and not inter.any() else ""))
                break


def occlusion_scores(dets: list[Det]) -> None:
    """0.9.17: điểm bị che của từng vật (0..1) = phần mask của các vật ở GẦN camera hơn (mép dưới thấp hơn) nằm trong
    khung vật này, chia diện tích khung. Chỉ là con số để học: tool chỉ tự đặt occluded khi đã học được ngưỡng từ các
    nhãn bạn chốt (app.py), độ sâu (nếu có model) sửa lại ai trước ai sau."""
    for det in dets:
        if det.mask.ndim != 2 or det.mask.size <= 1:
            continue
        h, w = det.mask.shape
        x1, y1 = max(0, int(det.box[0])), max(0, int(det.box[1]))
        x2, y2 = min(w, int(math.ceil(det.box[2]))), min(h, int(math.ceil(det.box[3])))
        if x2 <= x1 or y2 <= y1:
            continue
        own = det.mask[y1:y2, x1:x2].astype(bool)
        cover = np.zeros_like(own)
        best, by = 0, None
        for o in dets:
            if o is det or o.mask.shape != det.mask.shape or o.box[3] <= det.box[3] or G.box_inter(det.box, o.box) <= 0:
                continue
            part = o.mask[y1:y2, x1:x2].astype(bool) & ~own
            n = int(part.sum())
            if n > best:
                best, by = n, [round(float(v), 1) for v in o.box]
            cover |= part
        det.occ_score = round(float(cover.sum()) / ((x2 - x1) * (y2 - y1)), 3) if by else 0.0
        det.occ_by = by


def object_attributes(det: Det, box: list[float], width: int, height: int, rules: dict, warnings: list[str]) -> dict:
    attrs: dict[str, str] = {}
    trunc = rules.get("truncated") or {}
    if trunc.get("enabled"):
        attr = norm(trunc.get("attribute", "truncated"))
        touching = G.touches_border(box, width, height, float(trunc.get("border_px", 2)))
        if attr in det.cfg["attributes"]:
            attrs[attr] = "true" if touching else "false"
        elif touching:
            msg = f"Label '{det.cfg['name']}' không có attribute '{attr}' trong task nên không gán được truncated."
            if msg not in warnings:
                warnings.append(msg)
    low = rules.get("low_visibility") or {}
    if low.get("enabled"):
        side = min(box[2] - box[0], box[3] - box[1])
        if side < float(low.get("min_side_px", 12)):
            add_flag(det.flags, "LOW_VISIBILITY", f"Đối tượng rất nhỏ (cạnh ngắn {side:.0f}px).")
        elif det.score < det.cfg["threshold"] + float(low.get("score_margin", 0.08)):
            add_flag(det.flags, "LOW_VISIBILITY", f"Độ tin cậy thấp ({det.score:.2f}).")
    return attrs


# ----------------------------------------------------------- đề xuất --------
def make_proposal(cfg: dict, kind: str, points: list, score: float, bbox: list[float], **extra: Any) -> dict:
    return {
        "label_id": cfg["label_id"],
        "label_name": cfg["name"],
        "type": kind,
        "points": points,
        "score": round(float(score), 3),
        "bbox": [round(float(v), 2) for v in bbox],
        "occluded": bool(extra.get("occluded", False)),
        "attributes": extra.get("attributes", {}),
        "z_order": int(extra.get("z_order", 0)),
        "flags": extra.get("flags", []),
        "checked": bool(extra.get("checked", True)),
        "preview": extra.get("preview"),
    } | ({"occ_score": extra["occ_score"], "occ_by": extra.get("occ_by")} if extra.get("occ_score") is not None else {})


TRUNCATED_NAMES = {"truncated", "truncation", "is truncated", "bi cat", "cat mep", "cut off", "cutoff"}
OCCLUDED_NAMES = {"occluded", "occlusion", "is occluded", "bi che", "che khuat", "bi che khuat"}


def _attr_key(name: str) -> str:
    from .profiles import _ascii

    return norm(_ascii(name)).replace("_", " ")


def auto_attributes(dets: list[Det], width: int, height: int, rules: dict) -> dict[int, dict[str, str]]:
    """Tự điền thuộc tính hay bị quên khi label có chúng: truncated (chạm mép ảnh), occluded (bị vật gần camera hơn che).
    Trả {vị trí det: {tên attribute: 'true'|'false'}}. Tắt bằng rules.auto_attributes.enabled = false trong profile."""
    rule = rules.get("auto_attributes") or {}
    if rule.get("enabled") is False:
        return {}
    border = float(rule.get("border_px", (rules.get("truncated") or {}).get("border_px", 2)))
    min_ioa = float(rule.get("min_overlap", (rules.get("occluded") or {}).get("min_overlap", 0.15)))
    out: dict[int, dict[str, str]] = {}
    for i, det in enumerate(dets):
        off = {_attr_key(a) for a in det.cfg.get("attr_off") or []}   # tự học: bạn hay đổi giá trị tool điền -> thôi tự điền
        names = {_attr_key(a): a for a in det.cfg.get("attributes", []) if _attr_key(a) not in off}
        got: dict[str, str] = {}
        for key, attr in names.items():
            if key in TRUNCATED_NAMES:
                got[attr] = "true" if G.touches_border(G.clamp_box(det.box, width, height), width, height, border) else "false"
            elif key in OCCLUDED_NAMES:
                area = G.box_area(det.box)
                hidden = det.occluded or any(o is not det and o.box[3] > det.box[3] and area > 0 and G.box_inter(det.box, o.box) / area >= min_ioa
                                             for o in dets)
                got[attr] = "true" if hidden else "false"
        if got:
            out[i] = got
    return out


def objects_to_proposals(dets: list[Det], width: int, height: int, rules: dict, warnings: list[str]) -> list[dict]:
    poly_rule = rules.get("polygon") or {}
    eps = float(poly_rule.get("epsilon", 1.5))
    auto = auto_attributes(dets, width, height, rules)
    out = []
    for i, det in enumerate(dets):
        box = G.clamp_box(det.box, width, height)
        attrs = object_attributes(det, box, width, height, rules, warnings)
        filled = {k: v for k, v in auto.get(i, {}).items() if k not in attrs}
        attrs.update(filled)
        common = dict(occluded=det.occluded, attributes=attrs, flags=det.flags, occ_score=det.occ_score, occ_by=det.occ_by)
        shape = det.cfg["shape"]
        if shape == "rectangle":
            adjust = det.cfg.get("box_adjust")
            if adjust:
                # Chỉnh hộp tool đã học từ cách bạn hay kéo các cạnh hộp của label này (xem tab Tự học).
                w, h = box[2] - box[0], box[3] - box[1]
                box = G.clamp_box([box[0] + adjust[0] * w, box[1] + adjust[1] * h, box[2] + adjust[2] * w, box[3] + adjust[3] * h],
                                  width, height)
            proposal = make_proposal(det.cfg, "rectangle", [round(v, 2) for v in box], det.score, box, **common)
            if adjust:
                proposal["box_adjust"] = list(adjust)
            if filled:
                proposal["auto_attributes"] = filled
            out.append(proposal)
        elif shape == "polygon":
            mask = det.mask
            smooth = int(det.cfg.get("smooth_px", poly_rule.get("smooth_px", 0)) or 0)
            if smooth > 0:
                mask = G.smooth_mask(mask, smooth)
            polys = G.mask_to_polygons(mask, eps, det.cfg["min_area_px"])
            max_points = int(det.cfg.get("max_points", poly_rule.get("max_points", 0)) or 0)
            if max_points >= 3:
                polys = [G.limit_points(pl, max_points) for pl in polys]
            if not polys:
                continue
            if len(polys) > 1:
                add_flag(
                    det.flags,
                    "UNCERTAIN_BOUNDARY",
                    f"Đối tượng bị tách thành {len(polys)} mảnh (có thể do che khuất); chỉ lấy mảnh lớn nhất.",
                )
            out.append(make_proposal(det.cfg, "polygon", polys[0], det.score, box, **common))
            if filled:
                out[-1]["auto_attributes"] = filled
        elif shape == "mask":
            out.append(
                make_proposal(
                    det.cfg, "mask", G.encode_cvat_mask(det.mask), det.score, box,
                    preview=G.mask_to_polygons(det.mask, 1.5, 4), **common,
                )
            )
    return out


# -------------------------------------------------------------- vạch kẻ -----
def _lane_merge_radius(cfg: dict, lane_rule: dict) -> int:
    """Khoảng cách gom các mảnh mask cùng label thành một vạch."""
    if cfg.get("merge_px") is not None:
        return int(cfg["merge_px"])
    if cfg["polyline_mode"] == "long_edges":
        return int(lane_rule.get("crosswalk_merge_px", 40))  # các sọc của một crosswalk
    if cfg.get("lane") or cfg["polyline_mode"] == "edges":
        return int(lane_rule.get("double_merge_px", 12))  # hai nét của một vạch đôi
    return 0


def build_lanes(dets: list[Det], image: np.ndarray, rules: dict, cfg_by_name: dict[str, dict]) -> list[dict]:
    """Từ mask vạch kẻ ra polyline theo quy ước của từng label.

    centerline : một đường theo tim vạch (vạch đơn, curb)
    edges      : hai đường theo hai mép ngoài của cả vạch (vạch đôi)
    long_edges : hai đường thẳng theo hai mép dài của cả vùng (crosswalk)
    """
    lane_rule = rules.get("lane") or {}
    color_rule = rules.get("lane_color") or {}
    kind_rule = rules.get("lane_kind") or {}
    step = int(lane_rule.get("sample_step_px", 10))
    max_gap = int(lane_rule.get("max_gap_px", 30))
    join_gap = float(lane_rule.get("join_gap_px", 60))
    label_map = color_rule.get("labels") or {}

    def target_for(kind: str, color: str) -> Optional[dict]:
        name = (label_map.get(kind) or {}).get(color)
        target = cfg_by_name.get(norm(name)) if name else None
        return target if target and target["supported"] else None

    # 1. Màu đo từ pixel thật.
    entries = []
    for det in dets:
        cfg, flags = det.cfg, list(det.flags)
        info = cfg.get("lane") or {}
        if color_rule.get("enabled") and info.get("color"):
            seen = G.classify_marking_color(image, det.mask)
            if seen and seen != info["color"]:
                target = target_for(info.get("kind", ""), seen)
                if target:
                    add_flag(flags, "UNCERTAIN_CLASS",
                             f"Prompt cho '{cfg['name']}' nhưng màu đo được là '{seen}'; đã chuyển sang '{target['name']}'.")
                    cfg = target
        entries.append({"cfg": cfg, "mask": det.mask, "score": det.score, "flags": flags})

    # 2. Gom các mảnh cùng label nằm sát nhau: hai nét của vạch đôi, các sọc của một crosswalk.
    by_label: dict[int, list[dict]] = {}
    for entry in entries:
        by_label.setdefault(entry["cfg"]["label_id"], []).append(entry)
    clusters = []
    for group in by_label.values():
        cfg = group[0]["cfg"]
        for idx in G.cluster_masks([e["mask"] for e in group], _lane_merge_radius(cfg, lane_rule)):
            members = [group[i] for i in idx]
            flags: list[dict] = []
            for m in members:
                for f in m["flags"]:
                    add_flag(flags, f["code"], f["message"])
            clusters.append({
                "cfg": cfg,
                "mask": np.logical_or.reduce([m["mask"] for m in members]),
                "score": max(m["score"] for m in members),
                "flags": flags,
            })

    # 3. Đơn hay đôi: mask gồm hai dải song song thì là vạch đôi.
    if kind_rule.get("enabled", True):
        for c in clusters:
            info = c["cfg"].get("lane") or {}
            if info.get("kind") != "single":
                continue
            fraction = G.count_strips(c["mask"], step=8)
            target = target_for("double", info.get("color", ""))
            if target and fraction >= float(kind_rule.get("min_fraction", 0.5)):
                add_flag(c["flags"], "UNCERTAIN_CLASS",
                         f"Thấy hai nét song song ({fraction:.0%} chiều dài) nên đã chuyển '{c['cfg']['name']}' sang '{target['name']}'.")
                c["cfg"] = target

    # 4. Dựng polyline theo quy ước của label.
    buckets: dict[tuple, dict] = {}
    for c in clusters:
        cfg = c["cfg"]
        mode = cfg["polyline_mode"]
        if mode == "long_edges":
            lines = G.crosswalk_edges(c["mask"])
        elif mode == "edges":
            lines = G.mask_side_edges(c["mask"], step=float(lane_rule.get("edge_step_px", 8)), max_gap=join_gap)
        else:
            lines = [("center", l) for l in G.mask_to_centerlines(c["mask"], step, max_gap)]
        for side, pts in lines:
            bucket = buckets.setdefault((cfg["label_id"], side), {"cfg": cfg, "lines": [], "score": 0.0, "flags": []})
            bucket["lines"].append(pts)
            bucket["mask"] = c["mask"] if bucket.get("mask") is None else (bucket["mask"] | c["mask"])
            bucket["score"] = max(bucket["score"], c["score"])
            for f in c["flags"]:
                add_flag(bucket["flags"], f["code"], f["message"])

    items = []
    for bucket in buckets.values():
        cfg, lines = bucket["cfg"], bucket["lines"]
        if cfg["join_dashes"] and cfg["polyline_mode"] != "long_edges":
            lines = G.join_collinear(lines, join_gap)  # chỉ nối các đoạn cùng một mép
        for line in lines:
            line = G.simplify_polyline(line, float(lane_rule.get("epsilon", 1.5)))
            if len(line) >= 2 and G.polyline_length(line) >= float(lane_rule.get("min_length_px", 20)):
                items.append({"cfg": cfg, "pts": line, "score": bucket["score"], "flags": list(bucket["flags"]),
                              "mask": bucket.get("mask")})
    return items


# 0.9.13: thuộc tính của một label vạch kẻ chung (vd lane có color / style / kind / position) đo từ ảnh
LANE_ATTR = {"color": ("color", "colour", "mau"), "style": ("style", "dash", "pattern", "kieu", "net"),
             "kind": ("kind", "double", "count", "loai"), "position": ("position", "side", "vi tri", "location")}
LANE_VALUE = {"dashed": ("dashed", "dash", "broken", "dotted", "dut", "net dut"), "solid": ("solid", "continuous", "lien", "net lien"),
              "double": ("double", "doi", "kep"), "single": ("single", "don"), "white": ("white", "trang"),
              "yellow": ("yellow", "vang"), "other": ("other", "khac", "unknown"),
              "ego_left": ("ego left", "left ego", "current left", "own left", "egoleft", "trai lan minh"),
              "ego_right": ("ego right", "right ego", "current right", "own right", "egoright", "phai lan minh"),
              "left": ("left", "trai"), "right": ("right", "phai")}


def _plain(v) -> str:
    import unicodedata

    s = norm(str(v)).replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").replace("_", " ")


def _value_like(values: list, want: str) -> Optional[str]:
    words = LANE_VALUE.get(want, (want,))
    exact = next((str(v) for v in values if _plain(v) in words), None)
    return exact or next((str(v) for v in values if any(w in _plain(v).split() or w == _plain(v) for w in words)), None)


def dash_fraction(mask: np.ndarray, pts: np.ndarray) -> float:
    """Tỉ lệ chiều dài polyline có sơn bên dưới: vạch liền gần 1, vạch đứt thường 0.3-0.7."""
    grown = cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    hit = total = 0
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(2, int(np.hypot(*(b - a)) // 4))
        for t in np.linspace(0, 1, n, endpoint=False):
            x, y = (a + (b - a) * t).round().astype(int)
            if 0 <= y < grown.shape[0] and 0 <= x < grown.shape[1]:
                total += 1
                hit += bool(grown[y, x])
    return hit / total if total else 1.0


def lane_attributes(props: list[dict], items: list[dict], image: np.ndarray, width: int) -> None:
    """Điền color / style / kind / position cho polyline vạch kẻ mà label có các thuộc tính đó (giá trị tool đo, luôn nhắc kiểm)."""
    bottoms = []
    for p, it in zip(props, items):
        pts = it["pts"]
        bottoms.append(float(pts[np.argmax(pts[:, 1]), 0]))
    ego = width / 2
    lefts = sorted((x for x in bottoms if x < ego), reverse=True)
    rights = sorted(x for x in bottoms if x >= ego)
    for p, it, bx in zip(props, items, bottoms):
        attrs = [a for a in it["cfg"].get("label_attributes") or [] if a.get("values")]
        mask = it.get("mask")
        if mask is not None:   # mask của cả label: chỉ giữ phần sát đường này (mỗi vạch đo riêng)
            band = np.zeros(mask.shape, np.uint8)
            cv2.polylines(band, [np.round(it["pts"]).astype(np.int32)], False, 1, 25)
            mask = mask.astype(bool) & (band > 0)
        for a in attrs:
            what = next((k for k, words in LANE_ATTR.items() if any(w in _plain(a["name"]) for w in words)), None)
            value = None
            if what == "color" and mask is not None:
                seen = G.classify_marking_color(image, mask)
                value = _value_like(a["values"], seen) if seen else None
            elif what == "style" and mask is not None:
                value = _value_like(a["values"], "solid" if dash_fraction(mask, it["pts"]) >= 0.8 else "dashed")
            elif what == "kind" and mask is not None:
                value = _value_like(a["values"], "double" if G.count_strips(mask, step=8) >= 0.5 else "single")
            elif what == "position":
                side = "left" if bx < ego else "right"
                nearest = (lefts and bx == lefts[0]) or (rights and bx == rights[0])
                value = (_value_like(a["values"], f"ego_{side}") if nearest else None) or _value_like(a["values"], side)
            if value is None or norm(a["name"]) in (p.get("attributes") or {}):
                continue
            p.setdefault("attributes", {})[norm(a["name"])] = value
            p.setdefault("auto_attributes", {})[norm(a["name"])] = value
            if a["name"] not in p.setdefault("review_attributes", []):
                p["review_attributes"].append(a["name"])


def lanes_to_proposals(items: list[dict], width: int, height: int) -> list[dict]:
    out = []
    for item in items:
        pts = item["pts"].copy()
        pts[:, 0] = np.clip(pts[:, 0], 0, width)
        pts[:, 1] = np.clip(pts[:, 1], 0, height)
        bbox = [pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()]
        out.append(
            make_proposal(
                item["cfg"], "polyline", [round(float(v), 2) for v in pts.ravel()], item["score"], bbox,
                flags=item["flags"],
            )
        )
    return out


# ------------------------------------------- cách dựng hình theo guideline (0.9.5) ---
def merge_regions(dets: list[Det], width: int, height: int) -> list[Det]:
    """strategy 'region': các mảnh cùng label nằm gần nhau là một vùng (vd các sọc của một vạch qua đường).
    Gộp mask, lấp khoảng trống giữa các mảnh, lấy viền ngoài."""
    out, by_label = [], {}
    for d in dets:
        if d.cfg.get("strategy") == "region":
            by_label.setdefault(d.cfg["label_id"], []).append(d)
        else:
            out.append(d)
    diag = float(np.hypot(width, height))
    for group in by_label.values():
        cfg = group[0].cfg
        radius = int(cfg.get("merge_px") or max(8, 0.035 * diag))
        for idx in G.cluster_masks([d.mask for d in group], radius):
            members = [group[i] for i in idx]
            mask = np.logical_or.reduce([m.mask.astype(bool) for m in members]).astype(np.uint8)
            k = max(3, radius) | 1
            closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
            filled = closed.copy()
            contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if len(contours) > 1:
                # khoảng cách giữa các sọc rộng hơn bán kính gộp: bao lồi của cả cụm là viền ngoài của vùng
                hull = cv2.convexHull(np.vstack(contours))
                cv2.fillPoly(filled, [hull], 1)
            else:
                cv2.drawContours(filled, contours, -1, 1, -1)
            filled = filled.astype(bool)
            box = G.mask_bbox(filled) or members[0].box
            det = Det(cfg, filled, max(m.score for m in members), members[0].prompt, box)
            for m in members:
                for f in m.flags:
                    add_flag(det.flags, f["code"], f["message"])
            if len(members) > 1:
                add_flag(det.flags, "UNCERTAIN_BOUNDARY", f"Gộp {len(members)} mảnh thành một vùng theo guideline. Kiểm tra viền ngoài.")
            out.append(det)
    return out


def ground_edges(ground_polys: list[list[float]], lane_items: list[dict], width: int, height: int,
                 min_len: float = 40.0) -> list[np.ndarray]:
    """strategy 'edge': mép trái/phải của vùng mặt đường không nằm trên mép ảnh và không trùng vạch sơn."""
    lines = []
    lane_mask = np.zeros((height, width), np.uint8)
    for item in lane_items:
        cv2.polylines(lane_mask, [np.round(item["pts"]).astype(np.int32)], False, 1, 15)
    for flat in ground_polys:
        pts = np.asarray(flat, float).reshape(-1, 2)
        if len(pts) < 3:
            continue
        # đi dọc viền, lấy từng đoạn liên tục không nằm trên mép ảnh
        dense = []
        for a, b in zip(pts, np.roll(pts, -1, axis=0)):
            n = max(1, int(np.hypot(*(b - a)) // 6))
            dense += [a + (b - a) * t for t in np.linspace(0, 1, n, endpoint=False)]
        dense = np.asarray(dense)
        on_border = (dense[:, 0] <= 3) | (dense[:, 0] >= width - 4) | (dense[:, 1] <= 3) | (dense[:, 1] >= height - 4)
        xi = np.clip(dense[:, 0].astype(int), 0, width - 1)
        yi = np.clip(dense[:, 1].astype(int), 0, height - 1)
        painted = lane_mask[yi, xi] > 0
        keep = ~on_border & ~painted
        run: list[np.ndarray] = []
        for ok, p in zip(np.concatenate([keep, [False]]), np.concatenate([dense, dense[:1]])):
            if ok:
                run.append(p)
                continue
            if len(run) >= 2 and G.polyline_length(np.asarray(run)) >= min_len:
                line = np.asarray(run)
                # bỏ đoạn gần như nằm ngang ở xa (đường chân trời của vùng đường), mép đường chạy dọc theo chiều sâu ảnh
                if np.ptp(line[:, 1]) >= 0.25 * max(np.ptp(line[:, 0]), 1.0):
                    lines.append(G.simplify_polyline(line, 2.0))
            run = []
    return lines


def apply_ground_attribute(props: list[dict], cfg: dict) -> None:
    """Một label mặt đường có thuộc tính kiểu 'làn đang đi / làn bên cạnh' (2 giá trị trở lên): vùng liền với xe lấy
    giá trị đầu, các vùng khác lấy giá trị thứ hai, kèm nhắc kiểm tra (Claude sửa lại nếu bật)."""
    attrs = [a for a in cfg.get("label_attributes") or [] if len(a.get("values") or []) >= 2]
    if not attrs or not props:
        return
    # 0.9.13: chọn giá trị theo tên (direct / alternative...), không theo thứ tự trong task: trước đây task khai báo
    # alternative trước direct thì vùng xe đang chạy bị ghi là alternative
    a = next((x for x in attrs if _part_value(x["values"], "direct") and _part_value(x["values"], "alternative")), attrs[0])
    for i, p in enumerate(props):
        part = p.get("drivable_part") or ("direct" if i == 0 else "alternative")
        value = _part_value(a["values"], part) or a["values"][0 if part == "direct" else 1]
        p.setdefault("attributes", {})[norm(a["name"])] = str(value)
        p.setdefault("review_attributes", []).append(a["name"])


PART_WORDS = {"direct": ("direct", "ego", "current", "own", "main", "truc tiep", "dang di", "lan minh"),
              "alternative": ("alt", "adjacent", "other", "side", "neighbo", "ben canh", "lan khac", "khac")}


def _part_value(values: list, part: str) -> Optional[str]:
    import unicodedata

    def plain(v):
        return "".join(c for c in unicodedata.normalize("NFD", norm(str(v))) if unicodedata.category(c) != "Mn").replace("đ", "d")
    return next((str(v) for v in values if any(w in plain(v) for w in PART_WORDS[part])), None)


# -------------------------------------------------------- drivable area -----
def drivable(
    engine: Engine, state: Any, rules: dict, direct_cfg: dict, alt_cfg: Optional[dict],
    obj_dets: list[Det], lane_items: list[dict], width: int, height: int, warnings: list[str],
) -> list[dict]:
    """area/direct = làn xe đang chạy; area/alternative = làn cùng chiều có thể chuyển sang.

    Lấy mask mặt đường, trừ đi các phương tiện/người, cắt theo vạch kẻ làn đã tìm được.
    Mảnh chứa vị trí xe (giữa mép dưới ảnh) là direct. Mảnh nằm bên kia vạch phân chiều bị loại.
    """
    rule = rules.get("drivable") or {}
    road = np.zeros((height, width), bool)
    score = 0.0
    # 0.9.14: luôn tìm cả 'road': prompt theo tên label (vd 'drivable') thường không ra mặt đường
    for prompt in dict.fromkeys(list(direct_cfg["prompts"]) + ["road"]):
        for inst in run_prompt(engine, state, prompt, direct_cfg["threshold"], direct_cfg["name"], warnings):
            road |= inst.mask.astype(bool)
            score = max(score, float(inst.score))
    if not road.any():
        warnings.append("Không tìm thấy mặt đường nên không đề xuất drivable area.")
        return []

    if obj_dets:
        blocked = np.zeros((height, width), np.uint8)
        for det in obj_dets:
            blocked |= det.mask.astype(np.uint8)
        road &= cv2.dilate(blocked, np.ones((5, 5), np.uint8)) == 0

    thick = int(rule.get("barrier_px", 7))
    barrier = np.zeros((height, width), np.uint8)
    separator = np.zeros((height, width), np.uint8)
    separators = {norm(n) for n in rule.get("opposite_separators", [])}
    ignored = {norm(n) for n in rule.get("ignore_lanes", [])}
    for item in lane_items:
        name = norm(item["cfg"]["name"])
        pts = item["pts"]
        if name in ignored or abs(pts[-1][1] - pts[0][1]) < 0.35 * abs(pts[-1][0] - pts[0][0]):
            continue  # bỏ crosswalk và các vạch gần như nằm ngang (vạch dừng)
        ext = G.extend_polyline(pts, float(rule.get("extend_near_px", 1500)), float(rule.get("extend_far_px", 40)))
        line = [np.round(ext).astype(np.int32)]
        cv2.polylines(barrier, line, False, 1, thick)
        if name in separators:
            cv2.polylines(separator, line, False, 1, thick + 2)

    free = (road & (barrier == 0)).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(free, connectivity=4)
    min_area = float(rule.get("min_area_px", 1500))
    comps = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= min_area]
    if not comps:
        warnings.append("Mặt đường tìm được quá nhỏ nên không đề xuất drivable area.")
        return []

    ego = rule.get("ego_point", [0.5, 0.97])
    ex, ey = min(width - 1, int(width * ego[0])), min(height - 1, int(height * ego[1]))
    direct = int(lab[ey, ex]) if int(lab[ey, ex]) in comps else None
    if direct is None:
        window = lab[int(height * 0.7):, int(width * 0.35): int(width * 0.65)]
        counts = {i: int(np.count_nonzero(window == i)) for i in comps}
        best = max(counts, key=counts.get)
        direct = best if counts[best] > 0 else None
    if direct is None:
        warnings.append("Không xác định được làn xe đang chạy (area/direct). Hãy vẽ tay.")
        return []

    grow = np.ones((2 * (thick // 2) + 1,) * 2, np.uint8)
    eps = float(rule.get("polygon_epsilon", 2.0))

    def region(index: int) -> np.ndarray:
        return (cv2.dilate((lab == index).astype(np.uint8), grow) > 0) & road

    def polygon(mask: np.ndarray) -> Optional[list[float]]:
        polys = G.mask_to_polygons(mask, eps, min_area)
        return polys[0] if polys else None

    out = []
    flags: list[dict] = []
    if not barrier.any():
        add_flag(flags, "UNCERTAIN_BOUNDARY", "Không thấy vạch làn để tách; vùng direct có thể đang gồm nhiều làn.")
    direct_mask = region(direct)
    poly = polygon(direct_mask)
    if poly:
        out.append(dict(make_proposal(direct_cfg, "polygon", poly, score, G.mask_bbox(direct_mask), flags=flags), drivable_part="direct"))

    if not alt_cfg or not alt_cfg["enabled"]:
        return out
    has_direct = (lab == direct).any(axis=1)
    skipped = 0
    others = sorted((i for i in comps if i != direct), key=lambda i: -stats[i, cv2.CC_STAT_AREA])
    for index in others[: int(rule.get("max_alternatives", 4))]:
        alt_flags: list[dict] = []
        common = np.flatnonzero(has_direct & (lab == index).any(axis=1))
        if common.size == 0:
            add_flag(alt_flags, "UNCERTAIN_SCOPE", "Không so được vị trí với làn direct; kiểm tra có đúng làn cùng chiều.")
        else:
            opposite = False
            for y in common[[common.size // 4, common.size // 2, (3 * common.size) // 4]]:
                xd = int(np.flatnonzero(lab[y] == direct).mean())
                xc = int(np.flatnonzero(lab[y] == index).mean())
                if separator[y, min(xd, xc): max(xd, xc) + 1].any():
                    opposite = True
                    break
            if opposite:
                skipped += 1
                continue
            if not separator.any():
                add_flag(alt_flags, "UNCERTAIN_SCOPE", "Không thấy vạch phân chiều; kiểm tra vùng này có cùng chiều không.")
        alt_mask = region(index)
        poly = polygon(alt_mask)
        if poly:
            out.append(dict(
                make_proposal(
                    alt_cfg, "polygon", poly, score, G.mask_bbox(alt_mask),
                    flags=alt_flags, checked=not alt_flags,
                ), drivable_part="alternative"))
    if skipped:
        warnings.append(f"Đã bỏ {skipped} vùng đường nằm bên kia vạch phân chiều (đường ngược chiều không phải alternative).")
    return out


# -------------------------------------------------- semantic segmentation ---
def semantic(
    engine: Engine, state: Any, profile: dict, cfgs: list[dict], existing: list[dict],
    width: int, height: int, warnings: list[str],
) -> list[dict]:
    """Mỗi pixel đúng một class: ghép mask theo thứ tự ưu tiên, không chồng lấn, không tự lấp vùng lớn."""
    rules = profile.get("rules", {})
    sem = rules.get("semantic") or {}
    active = [c for c in cfgs if c["enabled"] and c["supported"]]
    cfg_by_name = {norm(c["name"]): c for c in cfgs if c["supported"]}
    dets = detect(engine, state, active, clean=False, warnings=warnings)
    rider_split(dets, rules, cfg_by_name)

    # Ưu tiên cao vẽ sau cùng để đè lên nền (xe đè lên đường, người đè lên xe...).
    priority = [norm(n) for n in sem.get("priority", [])]

    def rank(cfg: dict) -> int:
        name = norm(cfg["name"])
        return priority.index(name) if name in priority else -1  # label lạ: ưu tiên cao nhất

    classes = sorted({d.cfg["label_id"]: d.cfg for d in dets}.values(), key=rank, reverse=True)
    index_of = {c["label_id"]: i + 1 for i, c in enumerate(classes)}
    best_score = {c["label_id"]: 0.0 for c in classes}
    labelmap = np.zeros((height, width), np.int32)
    for cfg in classes:
        for det in sorted((d for d in dets if d.cfg["label_id"] == cfg["label_id"]), key=lambda d: d.score):
            labelmap[det.mask] = index_of[cfg["label_id"]]
            best_score[cfg["label_id"]] = max(best_score[cfg["label_id"]], det.score)

    # Mảnh quá nhỏ: bỏ, rồi lấp các lỗ nhỏ bằng class gần nhất.
    min_region = int(sem.get("min_region_px", 40))
    for value in range(1, len(classes) + 1):
        n, lab, stats, _ = cv2.connectedComponentsWithStats((labelmap == value).astype(np.uint8), connectivity=8)
        small = np.flatnonzero(stats[:, cv2.CC_STAT_AREA] < min_region)
        small = small[small > 0]
        if small.size:
            labelmap[np.isin(lab, small)] = 0

    occupied = np.zeros((height, width), bool)
    if sem.get("respect_existing", True):
        for shape in existing:
            mask = G.rasterize_shape(shape, width, height)
            if mask is not None:
                occupied |= mask
        if occupied.any():
            labelmap[occupied] = -1
            warnings.append("Frame đã có annotation: tool chỉ đề xuất cho các pixel chưa được gán.")

    fill_limit = int(sem.get("fill_gaps_px", 150))
    unlabeled = labelmap == 0
    if fill_limit > 0 and unlabeled.any() and not unlabeled.all():
        n, lab, stats, _ = cv2.connectedComponentsWithStats(unlabeled.astype(np.uint8), connectivity=4)
        small = np.flatnonzero(stats[:, cv2.CC_STAT_AREA] <= fill_limit)
        small = small[small > 0]
        if small.size:
            _, nearest = cv2.distanceTransformWithLabels(
                unlabeled.astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL
            )
            lut = np.zeros(int(nearest.max()) + 1, np.int32)
            lut[nearest[~unlabeled]] = labelmap[~unlabeled]
            holes = np.isin(lab, small)
            labelmap[holes] = lut[nearest[holes]]
    labelmap[labelmap < 0] = 0

    remaining = 100.0 * np.count_nonzero((labelmap == 0) & ~occupied) / (width * height)
    if remaining > float(sem.get("warn_unlabeled_pct", 1.0)):
        warnings.append(
            f"Còn {remaining:.1f}% pixel chưa có class. Tool không tự lấp vùng không chắc: "
            "hãy vẽ tay hoặc tạo Issue cho các vùng này."
        )

    eps = float(sem.get("polygon_epsilon", 1.0))
    merge = bool(sem.get("merge_instances", False))
    out = []
    for cfg in classes:
        class_mask = labelmap == index_of[cfg["label_id"]]
        if not class_mask.any():
            continue
        if merge and cfg["shape"] == "mask":
            pieces = [class_mask]
        else:
            n, lab = cv2.connectedComponents(class_mask.astype(np.uint8), connectivity=8)
            pieces = [lab == i for i in range(1, n)]
        for piece in pieces:
            bbox = G.mask_bbox(piece)
            score = best_score[cfg["label_id"]]
            if cfg["shape"] == "polygon":
                polys = G.mask_to_polygons(piece, eps, 1.0)
                if polys:
                    out.append(make_proposal(cfg, "polygon", polys[0], score, bbox))
            else:
                out.append(
                    make_proposal(
                        cfg, "mask", G.encode_cvat_mask(piece), score, bbox,
                        preview=G.mask_to_polygons(piece, 1.5, 1.0),
                    )
                )
    # Polygon không có lỗ: vùng nhỏ nằm trong vùng lớn phải có z_order cao hơn để không bị che.
    ordered = sorted(out, key=lambda p: -G.box_area(p["bbox"]))
    for z, proposal in enumerate(ordered):
        if proposal["type"] == "polygon":
            proposal["z_order"] = z
    return out


# ------------------------------------------------------------ điều phối -----
def shape_bbox(shape: dict) -> Optional[list[float]]:
    if shape.get("type") == "skeleton":
        shown = [e.get("points") or [] for e in shape.get("elements") or [] if not e.get("outside")]
        shown = [p for p in shown if len(p) >= 2]
        if not shown:
            return None
        xs, ys = [p[0] for p in shown], [p[1] for p in shown]
        return [min(xs), min(ys), max(xs), max(ys)]
    pts = shape.get("points") or []
    if shape.get("type") == "mask" and len(pts) >= 4:
        left, top, right, bottom = pts[-4:]
        return [left, top, right + 1, bottom + 1]
    if len(pts) >= 4:
        xs, ys = pts[0::2], pts[1::2]
        return [min(xs), min(ys), max(xs), max(ys)]
    return None


def mark_existing_duplicates(proposals: list[dict], existing: list[dict], iou_thr: float) -> None:
    for proposal in proposals:
        for shape in existing:
            if shape.get("label_id") != proposal["label_id"] or shape.get("type") != proposal["type"]:
                continue
            bbox = shape_bbox(shape)
            if bbox and G.box_iou(bbox, proposal["bbox"]) >= iou_thr:
                add_flag(proposal["flags"], "DUPLICATE", "Trùng với một annotation đã có trên frame.")
                proposal["checked"] = False
                break


# ------------------------------------------------ luật attribute đo từ ảnh (0.9.4) ---
def fisheye_circle(image: np.ndarray) -> Optional[tuple[float, float, float]]:
    """Ảnh fisheye: vòng ảnh sáng giữa bốn góc tối. Trả (cx, cy, bán kính) hoặc None nếu không phải fisheye."""
    h, w = image.shape[:2]
    gray = image.mean(axis=2) if image.ndim == 3 else image.astype(float)
    k = max(4, min(h, w) // 25)
    corners = [gray[:k, :k], gray[:k, -k:], gray[-k:, :k], gray[-k:, -k:]]
    center = gray[h // 3: 2 * h // 3, w // 3: 2 * w // 3]
    if not all(float(c.mean()) < 18 for c in corners) or float(center.mean()) < 40:
        return None
    lit = gray > 25
    rows = np.where(lit.any(axis=1))[0]
    cols = np.where(lit.any(axis=0))[0]
    if not len(rows) or not len(cols):
        return None
    cx, cy = (cols[0] + cols[-1]) / 2, (rows[0] + rows[-1]) / 2
    radius = max(cols[-1] - cols[0], rows[-1] - rows[0]) / 2
    return float(cx), float(cy), float(radius)


def light_color(image: np.ndarray, box: list[float]) -> Optional[str]:
    """Màu đang sáng của cụm đèn. 0.9.15: chỉ đếm quầng màu quanh lõi rất sáng của bóng đèn (vỏ đèn sơn vàng dưới
    nắng không còn bị tính là đèn vàng). Không thấy bóng nào sáng -> 'none' (mặt đèn quay đi hoặc đèn tắt).
    Hai màu gần ngang nhau -> None: bạn chọn."""
    x1, y1, x2, y2 = [int(round(v)) for v in box]
    crop = image[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
    if crop.size == 0 or crop.ndim != 3:
        return None
    hsv = cv2.cvtColor(np.ascontiguousarray(crop.astype(np.uint8)), cv2.COLOR_RGB2HSV)
    val, sat = hsv[..., 2].astype(int), hsv[..., 1].astype(int)
    # lõi bóng đèn: sáng hơn hẳn phần còn lại của hộp (vỏ đèn dù sáng cũng đều màu, không có điểm nổi bật)
    thr = max(200, min(250, int(np.percentile(val, 50)) + 40))
    core = (val >= thr).astype(np.uint8)
    if np.count_nonzero(core) < 2:
        return "none"
    k = max(3, int(min(crop.shape[:2]) * 0.15) | 1)
    halo = cv2.dilate(core, np.ones((k, k), np.uint8)).astype(bool) & (sat >= 70) & (val >= thr - 25)
    if np.count_nonzero(halo) < 2:
        return None
    hue = hsv[..., 0][halo].astype(float) * 2   # OpenCV: 0..180 -> độ
    # bóng đỏ qua camera thường ra cam (~8-25°), bóng vàng ~30-45° (đo trên ảnh đường thật)
    votes = {"red": np.count_nonzero((hue < 28) | (hue > 330)), "yellow": np.count_nonzero((hue >= 28) & (hue < 65)),
             "green": np.count_nonzero((hue >= 75) & (hue < 210))}
    best = sorted(votes.values())
    if best[-1] < 2 or best[-1] < 1.5 * best[-2]:
        return None
    return max(votes, key=votes.get)


def _pick_value(values: list[str], want: str) -> Optional[str]:
    """Giá trị của attribute khớp ý 'true'/'false'/'red'... ('yes' cho 'true', 'Red' cho 'red')."""
    aliases = {"true": ("true", "yes", "1", "co"), "false": ("false", "no", "0", "khong")}.get(want, (want,))
    for v in values:
        if norm(str(v)) in aliases:
            return str(v)
    return None


def apply_attr_rules(proposals: list[dict], image: np.ndarray, cfgs: list[dict]) -> None:
    """Luật attribute của profile project cần ảnh: vùng viền fisheye, màu đèn. Giá trị tự điền ghi vào auto_attributes."""
    by_id = {c["label_id"]: c for c in cfgs}
    circle = None
    checked = False
    for p in proposals:
        cfg = by_id.get(p.get("label_id")) or {}
        rules = cfg.get("attr_rules") or {}
        if not rules:
            continue
        values = {a["name"]: [str(v) for v in a.get("values") or []] for a in cfg.get("label_attributes") or []}
        box = p.get("bbox")
        filled = dict(p.get("auto_attributes") or {})
        attrs = dict(p.get("attributes") or {})
        review = []
        for name, rule in rules.items():
            vals = values.get(name, [])
            value = None
            if rule == "fisheye_edge" and box:
                if not checked:
                    circle, checked = fisheye_circle(image), True
                if circle:
                    cx, cy, r = circle
                    bx, by = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                    edge = ((bx - cx) ** 2 + (by - cy) ** 2) ** 0.5 > 0.8 * r
                    value = _pick_value(vals, "true" if edge else "false") if vals else ("true" if edge else "false")
            elif rule == "light_color" and box:
                from .attr_measure import light_state

                # 0.9.15: không bóng nào sáng mà thấy rõ các ô đèn -> off; không thấy mặt đèn -> unknown
                color = light_state(image, box)[1]
                if color == "unknown" and not _pick_value(vals, "unknown"):
                    color = None
                value = _pick_value(vals, color) if color else None
                if color == "unknown" or value is None:
                    review.append(name)
            elif rule in ("manual", "unknown_default"):
                review.append(name)
            key = norm(name)
            if value is not None and key not in attrs:
                attrs[key] = value
                filled[key] = value
        if filled:
            p["auto_attributes"] = filled
            p["attributes"] = attrs
        if review:
            p["review_attributes"] = review


def _clean_rules(rules) -> list[dict]:
    out = []
    for r in rules or []:
        if not isinstance(r, dict):
            continue
        labels = [str(x).strip() for x in r.get("labels") or [] if str(x).strip()][:20]
        inside = [str(x).strip() for x in r.get("inside") or [] if str(x).strip()][:3]
        if labels and inside:
            out.append({"labels": labels, "inside": inside, "note": str(r.get("note") or "").strip()[:300]})
    return out


def guideline_exclusions(proposals: list[dict], rules, engine: Optional[Engine], state: Any, shape: tuple) -> int:
    """0.9.16: luật "không gán" của guideline (profile.exclude_when), ví dụ không gán person / hand cho em bé nằm trong
    nôi. Đề xuất thuộc label của luật mà nằm trong vật luật nêu (tìm bằng model theo chữ tiếng Anh) thì bỏ tick và gắn
    cờ GUIDELINE_EXCLUDE. Chỉ gợi ý: bạn vẫn tick lại được. Trả số đề xuất bị bỏ tick."""
    rules = _clean_rules(rules)
    if not rules or engine is None or state is None:
        return 0
    n = 0
    for rule in rules:
        names = {norm(x) for x in rule["labels"]}
        hit = [p for p in proposals if p.get("bbox") and norm(p.get("label_name") or "") in names]
        if not hit:
            continue
        boxes = []
        for prompt in rule["inside"]:
            try:
                found = engine.segment_text(state, prompt, 0.4)
            except Exception:  # noqa: BLE001 - model lỗi: bỏ qua luật này ở frame này
                found = []
            for inst in found:
                ys, xs = np.nonzero(inst.mask)
                if xs.size and inst.mask.shape == tuple(shape):
                    boxes.append([float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)])
        for p in hit:
            b = p["bbox"]
            area = max((b[2] - b[0]) * (b[3] - b[1]), 1e-6)
            for c in boxes:
                w, h = min(b[2], c[2]) - max(b[0], c[0]), min(b[3], c[3]) - max(b[1], c[1])
                if max(w, 0) * max(h, 0) / area >= 0.6:            # phần lớn hộp nằm trong vật (nôi, ghế em bé...)
                    p["checked"] = False
                    add_flag(p.setdefault("flags", []), "GUIDELINE_EXCLUDE",
                             f"Guideline dặn không gán: {rule['note'] or ', '.join(rule['labels']) + ' trong ' + rule['inside'][0]}")
                    n += 1
                    break
    return n


def finalize(proposals: list[dict]) -> list[dict]:
    order = {"polygon": 0, "mask": 0, "polyline": 1, "rectangle": 2}
    proposals.sort(key=lambda p: (order.get(p["type"], 3), p["label_name"], -p["score"]))
    for i, proposal in enumerate(proposals):
        proposal["pid"] = i + 1
    return proposals


def propose(
    engine: Engine, state: Any, image: np.ndarray, profile: dict, cfgs: list[dict], existing: list[dict], refine=None,
    lane_masks=None, smooth_lanes: bool = False, lane_prev: Optional[dict] = None,
) -> dict:
    """0.9.17: refine(dets): sửa mask của vật trước khi thành polygon (SAM-HQ viền mịn).
    lane_masks(cfg lane) -> {label_id: (nguồn, [mask])}: mask vạch từ model làn / UFLDv2 / Mapillary thay cho prompt
    chữ của SAM3 ở các label đó. smooth_lanes: làm mượt đường tim vạch (lanes.smooth), lane_prev = đường của frame trước."""
    started = time.time()
    height, width = image.shape[:2]
    rules = profile.get("rules", {})
    warnings: list[str] = []
    active = [c for c in cfgs if c["enabled"] and c["supported"]]
    cfg_by_name = {norm(c["name"]): c for c in cfgs if c["supported"]}

    if profile.get("mode") == "semantic":
        proposals = semantic(engine, state, profile, cfgs, existing, width, height, warnings)
    else:
        dedup = rules.get("dedup") or {}
        ground_cfgs = [c for c in active if c.get("strategy") == "ground" and c["role"] == "object"]
        extra_lanes: dict = {}
        if lane_masks is not None and any(c["role"] == "lane" for c in active):
            try:
                extra_lanes = {k: v for k, v in (lane_masks([c for c in active if c["role"] == "lane"]) or {}).items() if v and v[1]}
            except Exception as exc:  # noqa: BLE001 - nguồn vạch phụ lỗi: SAM3 làm như cũ
                warnings.append(f"Không dùng được nguồn vạch kẻ phụ: {str(exc)[:120]}")
        dets = detect(engine, state, [c for c in active if c["role"] in ("object", "lane") and c not in ground_cfgs
                                      and c["label_id"] not in extra_lanes], warnings=warnings)
        for c in active:
            if c["label_id"] in extra_lanes:
                src, masks = extra_lanes[c["label_id"]]
                for m in masks:
                    box = G.mask_bbox(m)
                    if box:
                        dets.append(Det(c, m, 0.6, src, box, [{"code": "UNCERTAIN_CLASS", "message":
                                                              f"Vạch lấy từ {src}: màu / nét đứt đo lại từ ảnh, kiểm label."}]))
        dets = suppress(dets, float(dedup.get("iou", 0.6)), float(dedup.get("class_margin", 0.15)))
        dets = merge_regions(dets, width, height)
        objects = [d for d in dets if d.cfg["role"] == "object"]
        rider_split(objects, rules, cfg_by_name)
        if refine is not None:
            try:
                refine(objects)
            except Exception as exc:  # noqa: BLE001 - viền mịn lỗi: giữ mask của SAM3
                warnings.append(f"Không làm viền mịn được (SAM-HQ): {str(exc)[:120]}")
        mark_occluded(objects, rules)
        occlusion_scores(objects)
        lane_dets = [d for d in dets if d.cfg["role"] == "lane"]
        # Vạch nằm trong vùng crosswalk là sọc của crosswalk, không phải vạch làn.
        region_name = norm((rules.get("lane") or {}).get("exclusive_region_label", ""))
        crosswalks = [d.mask for d in lane_dets if norm(d.cfg["name"]) == region_name]
        if crosswalks:
            # Vùng crosswalk = phần giữa hai mép dài, kể cả khoảng trống giữa các sọc.
            region = np.zeros((height, width), bool)
            radius = int((rules.get("lane") or {}).get("crosswalk_merge_px", 40))
            for idx in G.cluster_masks(crosswalks, radius):
                part = np.logical_or.reduce([crosswalks[i] for i in idx])
                region |= part
                edges = G.crosswalk_edges(part)
                if len(edges) == 2:
                    region |= G.polygon_between(edges[0][1], edges[1][1], (height, width))
            lane_dets = [
                d for d in lane_dets
                if norm(d.cfg["name"]) == region_name
                or np.count_nonzero(d.mask & region) < 0.5 * np.count_nonzero(d.mask)
            ]
        # 0.9.5: vạch nằm trong vùng 'region' (vd vạch qua đường) không phải vạch làn
        regions = [d.mask for d in objects if d.cfg.get("strategy") == "region"]
        if regions:
            area = np.logical_or.reduce([r.astype(bool) for r in regions])
            lane_dets = [d for d in lane_dets if d.cfg.get("strategy") == "region"
                         or np.count_nonzero(d.mask & area) < 0.5 * max(np.count_nonzero(d.mask), 1)]
        lane_items = build_lanes(lane_dets, image, rules, cfg_by_name)
        if smooth_lanes and lane_items:
            from . import lanes as lanes_mod

            lanes_mod.smooth(lane_items, fisheye_circle(image), width, height, lane_prev)
        proposals = objects_to_proposals(objects, width, height, rules, warnings)
        lane_props = lanes_to_proposals(lane_items, width, height)
        lane_attributes(lane_props, lane_items, image, width)
        proposals += lane_props
        edge_cfgs = [c for c in active if c.get("strategy") == "edge"]
        ground_polys: list[list[float]] = []
        for gcfg in ground_cfgs or ([dict(edge_cfgs[0], prompts=["road"], name="_road")] if edge_cfgs else []):
            got = drivable(engine, state, rules, gcfg, gcfg if gcfg in ground_cfgs else None, objects, lane_items, width, height, warnings)
            ground_polys += [p["points"] for p in got]
            if gcfg in ground_cfgs:
                apply_ground_attribute(got, gcfg)
                proposals += got
        for ecfg in edge_cfgs:
            have = [p for p in proposals if p["label_id"] == ecfg["label_id"]]
            for line in ground_edges(ground_polys, [i for i in lane_items if i["cfg"].get("strategy") != "edge"], width, height):
                bbox = [float(line[:, 0].min()), float(line[:, 1].min()), float(line[:, 0].max()), float(line[:, 1].max())]
                if any(G.box_iou(bbox, p["bbox"]) > 0.3 for p in have):
                    continue
                prop = make_proposal(ecfg, "polyline", [round(float(v), 2) for v in line.ravel()], 0.5, bbox)
                add_flag(prop["flags"], "UNCERTAIN_BOUNDARY", "Mép của vùng mặt đường (không có vạch sơn): có thể là vỉa hè, lề, hoặc xe đỗ che. Kiểm tra.")
                proposals.append(prop)
        direct = next((c for c in active if c["role"] == "drivable_direct"), None)
        alt = next((c for c in active if c["role"] == "drivable_alt"), None)
        if direct:
            proposals += drivable(engine, state, rules, direct, alt, objects, lane_items, width, height, warnings)
        elif alt:
            warnings.append(f"'{alt['name']}' được suy ra từ vùng direct; hãy bật cả label direct.")
        mark_existing_duplicates(proposals, existing, float(dedup.get("existing_iou", 0.7)))
    apply_attr_rules(proposals, image, cfgs)

    return {
        "width": width,
        "height": height,
        "profile_id": profile["id"],
        "proposals": finalize(proposals),
        "warnings": warnings,
        "seconds": round(time.time() - started, 2),
    }


def interactive(
    engine: Engine, state: Any, image: np.ndarray, profile: dict, cfg: dict,
    box: list[float], mode: str, prompt: Optional[str], existing: Optional[list[dict]] = None,
    negatives: Optional[list[list[float]]] = None,
) -> dict:
    """Người dùng kéo một hộp quanh đối tượng: lấy đúng đối tượng đó ('single') hoặc mọi đối tượng giống nó ('similar')."""
    height, width = image.shape[:2]
    rules = profile.get("rules", {})
    warnings: list[str] = []
    dets = []
    for inst in engine.segment_box(state, box, prompt or None, 0.3, negatives if mode == "similar" else None):
        mask = G.clean_mask(inst.mask.astype(bool)) if cfg["shape"] != "polyline" else inst.mask.astype(bool)
        bbox = G.mask_bbox(mask)
        if bbox is not None:
            dets.append(Det(dict(cfg, role="lane" if cfg["shape"] == "polyline" else "object"), mask, float(inst.score), prompt or "", bbox))
    if mode == "single" and dets:
        best = max(dets, key=lambda d: G.box_iou(d.box, box))
        if G.box_iou(best.box, box) < 0.3:
            add_flag(best.flags, "UNCERTAIN_BOUNDARY", "Kết quả lệch nhiều so với hộp bạn vẽ.")
        dets = [best]
    if not dets:
        warnings.append("Model không tìm thấy đối tượng trong hộp. Thử vẽ hộp sát hơn.")
    if cfg["shape"] == "polyline":
        items = build_lanes(dets, image, rules, {norm(cfg["name"]): cfg})
        proposals = lanes_to_proposals(items, width, height)
    else:
        proposals = objects_to_proposals(dets, width, height, rules, warnings)
    if mode == "similar" and existing:
        # "Tìm tương tự" tìm mọi vật giống mẫu, kể cả những vật đã gán: bỏ tick những đề xuất trùng nhãn có sẵn.
        mark_existing_duplicates(proposals, existing, float((rules.get("dedup") or {}).get("existing_iou", 0.7)))
    return {"width": width, "height": height, "proposals": finalize(proposals), "warnings": warnings}


def interactive_points(
    engine: Engine, state: Any, image: np.ndarray, profile: dict, cfg: dict,
    points: list[list[float]], negatives: list[list[float]], prompt: Optional[str] = None,
) -> dict:
    """Bấm điểm để tách vật: điểm dương thuộc vật, điểm âm không thuộc vật.

    Engine có segment_points (SAM kiểu tương tác) thì dùng nó. Không thì dựng hộp quanh các điểm dương, để SAM3 tìm
    các vật trong hộp, rồi chọn mask chứa nhiều điểm dương nhất và ít điểm âm nhất.
    """
    height, width = image.shape[:2]
    rules = profile.get("rules", {})
    warnings: list[str] = []
    pos = [(min(max(x, 0), width - 1), min(max(y, 0), height - 1)) for x, y in points]
    neg = [(min(max(x, 0), width - 1), min(max(y, 0), height - 1)) for x, y in negatives]
    candidates = []
    if hasattr(engine, "segment_points"):
        try:
            candidates = list(engine.segment_points(state, pos, neg, prompt or None))
        except Exception as exc:  # noqa: BLE001 - quay về cách dựng hộp
            warnings.append(f"Không dùng được SAM 3 Tracker ({exc}), đã chuyển sang cách dựng hộp quanh điểm.")
            candidates = []
    if not candidates:
        xs, ys = [p[0] for p in pos], [p[1] for p in pos]
        pad = max(40.0, 0.08 * min(width, height), 0.6 * max(max(xs) - min(xs), max(ys) - min(ys)))
        box = G.clamp_box([min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad], width, height)
        candidates = list(engine.segment_box(state, box, prompt or None, 0.2, None))

    def fit(inst) -> tuple:
        m = inst.mask.astype(bool)
        inside = sum(1 for x, y in pos if m[int(y), int(x)])
        outside = sum(1 for x, y in neg if m[int(y), int(x)])
        return (inside - 2 * outside, -abs(int(m.sum()) - 1), float(inst.score)) if inside else (-99, 0, 0.0)

    ranked = sorted(candidates, key=fit, reverse=True)
    dets = []
    if ranked and fit(ranked[0])[0] > -99:
        inst = ranked[0]
        mask = G.clean_mask(inst.mask.astype(bool)) if cfg["shape"] != "polyline" else inst.mask.astype(bool)
        for x, y in neg:                                   # cắt bỏ vùng quanh điểm âm còn dính trong mask
            r = max(6, int(0.01 * min(width, height)))
            if mask[int(y), int(x)]:
                yy, xx = np.ogrid[:height, :width]
                mask &= (xx - x) ** 2 + (yy - y) ** 2 > (r * 4) ** 2
        bbox = G.mask_bbox(mask)
        if bbox is not None:
            det = Det(dict(cfg, role="lane" if cfg["shape"] == "polyline" else "object"), mask, float(inst.score), prompt or "", bbox)
            missed = [p for p in pos if not mask[int(p[1]), int(p[0])]]
            if missed:
                add_flag(det.flags, "UNCERTAIN_BOUNDARY", f"{len(missed)} điểm bạn bấm nằm ngoài vật tách được.")
            dets = [det]
    if not dets:
        warnings.append("Không tách được vật ở các điểm này. Thử bấm vào giữa vật, hoặc dùng Vẽ hộp.")
        return {"width": width, "height": height, "proposals": [], "warnings": warnings}
    if cfg["shape"] == "polyline":
        items = build_lanes(dets, image, rules, {norm(cfg["name"]): cfg})
        proposals = lanes_to_proposals(items, width, height)
    else:
        proposals = objects_to_proposals(dets, width, height, rules, warnings)
    return {"width": width, "height": height, "proposals": finalize(proposals), "warnings": warnings}
