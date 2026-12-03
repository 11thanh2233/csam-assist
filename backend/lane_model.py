"""Model làn riêng của project (0.9.17): học từ chính các polyline lane bạn đã duyệt trong job.

- Kiến trúc: LR-ASPP MobileNetV3 (torchvision, BSD), phân vùng theo pixel: mỗi label lane một lớp. Có trọng số khởi đầu
  của model riêng (SAM3_DETECTOR_BASE, Faster R-CNN MobileNetV3 COCO) thì lấy phần backbone của nó làm điểm xuất phát.
- Dữ liệu: ảnh + polyline (đã thu cùng lúc với dữ liệu model riêng), vẽ thành dải dày LINE_PX ở cỡ ảnh học.
- Đánh giá: 20% ảnh giữ lại, F1 theo pixel với dung sai TOL_PX (vạch lệch vài pixel vẫn tính đúng). Label đạt
  F1 >= MIN_F1 và đủ MIN_LINES đường mới được dùng khi gợi ý; label khác SAM3 vẫn làm.
"""
from __future__ import annotations

import json
import logging
import math
import random
import threading
import time

import cv2
import numpy as np

log = logging.getLogger("sam3-assist")
SIZE = (640, 352)          # ảnh học (rộng, cao), chia hết cho 16
LINE_PX = 6
TOL_PX = 4
MIN_LINES = 20
MIN_F1 = 0.5
MIN_STEPS = 800


def lines_of(index: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for it in index:
        for ln in it.get("lines") or []:
            counts[ln["label"]] = counts.get(ln["label"], 0) + 1
    return counts


def raster(item: dict, classes: list[str], size=SIZE, flip: bool = False) -> np.ndarray:
    """Polyline của một ảnh -> nhãn theo pixel (0 = nền, i + 1 = classes[i]) ở cỡ ảnh học."""
    w, h = size
    sx, sy = w / item["w"], h / item["h"]
    m = np.zeros((h, w), np.uint8)
    for ln in item.get("lines") or []:
        if ln["label"] not in classes:
            continue
        pts = np.asarray(ln["points"], np.float32).reshape(-1, 2) * [sx, sy]
        if flip:
            pts[:, 0] = w - pts[:, 0]
        cv2.polylines(m, [np.round(pts).astype(np.int32)], False, classes.index(ln["label"]) + 1, LINE_PX)
    return m


def f1_tol(pred: np.ndarray, gt: np.ndarray, tol: int = TOL_PX) -> tuple[int, int, int]:
    """(tp, fp, fn) theo pixel có dung sai: pixel đoán đúng nếu cách vạch thật <= tol."""
    k = np.ones((2 * tol + 1, 2 * tol + 1), np.uint8)
    gt_d = cv2.dilate(gt.astype(np.uint8), k) > 0
    pr_d = cv2.dilate(pred.astype(np.uint8), k) > 0
    tp = int((pred & gt_d).sum())
    return tp, int(pred.sum()) - tp, int((gt & ~pr_d).sum())


def _build(num_classes: int, torch):
    from torchvision.models.segmentation import lraspp_mobilenet_v3_large

    from .custom_model import base_weights

    model = lraspp_mobilenet_v3_large(weights=None, weights_backbone=None, num_classes=num_classes)
    base = base_weights()
    if base:                    # backbone của Faster R-CNN MobileNetV3 COCO: "backbone.body.N" -> "backbone.N"
        state = torch.load(base, map_location="cpu", weights_only=True)
        mapped = {k.replace("backbone.body.", "backbone.", 1): v for k, v in state.items() if k.startswith("backbone.body.")}
        model.load_state_dict(mapped, strict=False)
    return model


def train(store, profile_id: str, device: str, stop: threading.Event, progress, epochs: int = 20) -> dict:
    import torch

    index = [it for it in store._index(profile_id).values() if it.get("lines")]
    counts = lines_of(index)
    classes = sorted(counts)
    random.Random(1).shuffle(index)
    n_val = max(1, int(len(index) * 0.2))
    val, tr = index[:n_val], index[n_val:]
    folder = store.dir(profile_id) / "data"

    def load(item, flip=False):
        img = cv2.cvtColor(cv2.imread(str(folder / item["file"])), cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, SIZE)
        if flip:
            img = np.ascontiguousarray(img[:, ::-1])
        x = torch.from_numpy(img).permute(2, 0, 1).float().div(255.0)
        x = (x - torch.tensor([0.485, 0.456, 0.406])[:, None, None]) / torch.tensor([0.229, 0.224, 0.225])[:, None, None]
        return x, torch.from_numpy(raster(item, classes, SIZE, flip).astype(np.int64))

    model = _build(len(classes) + 1, torch).to(device)
    weight = torch.tensor([0.05] + [1.0] * len(classes), device=device)       # vạch mảnh: nền nhẹ cân
    batch = 4 if device == "cuda" else 2
    steps_ep = max(1, math.ceil(len(tr) / batch))
    epochs = max(epochs, math.ceil(MIN_STEPS / steps_ep))
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=epochs * steps_ep)
    progress(message="Model làn: bắt đầu học…", epochs=epochs)
    for ep in range(epochs):
        if stop.is_set():
            break
        model.train()
        random.shuffle(tr)
        total = 0.0
        for i in range(0, len(tr), batch):
            if stop.is_set():
                break
            xs, ys = zip(*[load(it, random.random() < 0.5) for it in tr[i:i + batch]])
            out = model(torch.stack(xs).to(device))["out"]
            loss = torch.nn.functional.cross_entropy(out, torch.stack(ys).to(device), weight=weight)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            total += loss.item()
        progress(epoch=ep + 1, loss=round(total / steps_ep, 4), message=f"Model làn: vòng {ep + 1}/{epochs}")
    model.eval()
    stats = {c: [0, 0, 0] for c in classes}
    with torch.no_grad():
        for it in val:
            x, y = load(it)
            pred = model(x[None].to(device))["out"][0].argmax(0).cpu().numpy()
            y = y.numpy()
            for i, c in enumerate(classes, 1):
                tp, fp, fn = f1_tol(pred == i, y == i)
                stats[c] = [a + b for a, b in zip(stats[c], (tp, fp, fn))]
    metrics = {}
    for c, (tp, fp, fn) in stats.items():
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        metrics[c] = {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0}
    usable = [c for c in classes if counts[c] >= MIN_LINES and metrics[c]["f1"] >= MIN_F1]
    meta = {"classes": classes, "metrics": metrics, "usable": usable, "counts": counts, "train_images": len(tr),
            "val_images": len(val), "epochs": epochs, "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"), "size": list(SIZE)}
    torch.save(model.state_dict(), store.dir(profile_id) / "lanes.pt")
    (store.dir(profile_id) / "lanes.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta


def meta_of(store, profile_id: str):
    try:
        return json.loads((store.dir(profile_id) / "lanes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_model(store, profile_id: str, meta: dict, device: str):
    import torch

    model = _build(len(meta["classes"]) + 1, torch)
    model.load_state_dict(torch.load(store.dir(profile_id) / "lanes.pt", map_location="cpu", weights_only=True))
    return model.to(device).eval()


def predict(model, meta: dict, image: np.ndarray, classes: set[str]) -> dict[str, np.ndarray]:
    """{label: mask (H, W) bool ở cỡ ảnh gốc} cho các label đã đạt chuẩn được hỏi."""
    import torch

    h, w = image.shape[:2]
    x = torch.from_numpy(cv2.resize(image, tuple(meta.get("size") or SIZE))).permute(2, 0, 1).float().div(255.0)
    x = (x - torch.tensor([0.485, 0.456, 0.406])[:, None, None]) / torch.tensor([0.229, 0.224, 0.225])[:, None, None]
    device = next(model.parameters()).device
    with torch.no_grad():
        lab = model(x[None].to(device))["out"][0].argmax(0).cpu().numpy().astype(np.uint8)
    lab = cv2.resize(lab, (w, h), interpolation=cv2.INTER_NEAREST)
    return {c: lab == i for i, c in enumerate(meta["classes"], 1) if c in classes and c in meta.get("usable", [])}
