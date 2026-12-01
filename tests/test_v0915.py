"""0.9.15: thuộc tính đo từ ảnh khi KHÔNG bật Claude (đèn, biển báo, người trong xe). Trước đây tool không đo nên panel
ghi giá trị mặc định của task (unknown / front / prohibitory), nhìn như tool đoán sai."""
from __future__ import annotations

import cv2
import numpy as np

import backend.attr_measure as M
from backend.engines.base import Instance

LIGHT = {"label_id": 1, "name": "traffic_light", "label_attributes": [
    {"name": "color", "values": ["red", "yellow", "green", "off", "unknown"]}, {"name": "facing", "values": ["front", "side", "back"]}]}
SIGN = {"label_id": 2, "name": "traffic_sign", "label_attributes": [
    {"name": "group", "values": ["prohibitory", "warning", "mandatory", "information", "unknown"]},
    {"name": "facing", "values": ["front", "side", "back"]}]}
PERSON = {"label_id": 3, "name": "person", "label_attributes": [{"name": "seatbelt", "values": ["unknown", "worn", "not_worn"]}]}
HAND = {"label_id": 4, "name": "hand", "label_attributes": [{"name": "on_wheel", "values": ["unknown", "yes", "no"]}]}
SEAT = {"label_id": 5, "name": "child_seat", "label_attributes": [{"name": "occupied", "values": ["unknown", "occupied", "empty"]}]}
FACE = {"label_id": 6, "name": "face", "label_attributes": [{"name": "eye_left", "values": ["unknown", "open", "closed"]},
                                                            {"name": "eye_right", "values": ["unknown", "open", "closed"]}]}


def _run(img, cfg, box, **kw):
    p = {"label_id": cfg["label_id"], "label_name": cfg["name"], "bbox": box, "attributes": {}}
    M.measure([p] + kw.pop("others", []), img, [cfg, *kw.pop("cfgs", [])], **kw)
    p["attributes"] = {k.replace(" ", "_"): v for k, v in p["attributes"].items()}   # khoá đã chuẩn hoá (norm)
    return p


def _housing(lit=None, lenses=False):
    img = np.full((160, 120, 3), 90, np.uint8)
    img[20:140, 40:80] = (220, 180, 30)                     # vỏ sơn vàng
    for i, cy in enumerate((40, 80, 120)):
        if lenses or (lit and i == 2):
            cv2.circle(img, (60, cy), 13, (25, 25, 25), -1)  # ô đèn tối
    if lit:
        cv2.circle(img, (60, 120), 9, lit, -1)
        cv2.circle(img, (60, 120), 4, (255, 255, 255), -1)
    return img


def test_light_lit_front_and_color():
    p = _run(_housing((40, 230, 90)), LIGHT, [40, 20, 80, 140])
    assert p["attributes"] == {"color": "green", "facing": "front"}


def test_light_front_but_off():
    p = _run(_housing(lenses=True), LIGHT, [40, 20, 80, 140])
    assert p["attributes"] == {"color": "off", "facing": "front"}, "thấy rõ các ô đèn mà không ô nào sáng: off"


def test_light_side_is_unknown():
    p = _run(_housing(), LIGHT, [40, 20, 80, 140])
    assert p["attributes"] == {"color": "unknown", "facing": "side"}
    assert "color" in p["review_attributes"]


def test_sign_groups_by_colour_and_shape():
    img = np.full((120, 300, 3), 120, np.uint8)
    cv2.circle(img, (50, 60), 30, (220, 20, 20), -1)
    cv2.circle(img, (50, 60), 22, (250, 250, 250), -1)        # tròn viền đỏ
    img[30:90, 120:280] = (20, 60, 200)                       # chữ nhật xanh dương
    assert _run(img, SIGN, [18, 28, 82, 92])["attributes"] == {"group": "prohibitory", "facing": "front"}
    assert _run(img, SIGN, [118, 28, 282, 92])["attributes"]["group"] == "information"


def test_sign_back_side():
    img = np.full((100, 100, 3), 110, np.uint8)
    p = _run(img, SIGN, [20, 20, 80, 80])
    assert p["attributes"] == {"group": "unknown", "facing": "back"}


class CabinEngine:
    """Giả lập model phân đoạn: dây an toàn chéo người, vô lăng bên trái, em bé trong ghế."""

    def segment_text(self, state, prompt, thr):
        m = np.zeros((200, 300), np.uint8)
        if "belt" in prompt:
            cv2.line(m, (150, 40), (220, 160), 1, 8)
        elif "wheel" in prompt:
            cv2.ellipse(m, (60, 120), (40, 30), 0, 0, 360, 1, 6)
        elif prompt == "baby":
            m[60:120, 240:290] = 1
        else:
            return []
        return [Instance(mask=m.astype(bool), score=0.9)]


def test_cabin_attributes_without_claude():
    img = np.full((200, 300, 3), 60, np.uint8)
    eng = CabinEngine()
    assert _run(img, PERSON, [120, 20, 260, 190], engine=eng, state=1)["attributes"]["seatbelt"] == "worn"
    assert _run(img, HAND, [20, 95, 50, 125], engine=eng, state=1)["attributes"]["on_wheel"] == "yes"
    assert _run(img, HAND, [150, 170, 180, 198], engine=eng, state=1)["attributes"]["on_wheel"] == "no"
    assert _run(img, SEAT, [230, 50, 299, 130], engine=eng, state=1)["attributes"]["occupied"] == "occupied"
    baby = {"label_id": 7, "label_name": "infant", "bbox": [10, 10, 40, 40]}
    assert _run(img, SEAT, [0, 0, 60, 60], others=[baby], cfgs=[{"label_id": 7, "name": "infant"}])["attributes"]["occupied"] == "occupied"


def test_no_model_leaves_value_for_review():
    p = _run(np.zeros((200, 300, 3), np.uint8), PERSON, [120, 20, 260, 190])
    assert "seatbelt" not in p["attributes"] and p["review_attributes"] == ["seatbelt"]


class FakeFace:
    def __init__(self, gap):
        self.gap = gap

    def detect(self, img):
        lm = np.zeros((478, 2))
        for a, b, top, bot in M.EYES.values():
            lm[a], lm[b] = (10, 30), (30, 30)
            lm[top], lm[bot] = (20, 30 - self.gap / 2), (20, 30 + self.gap / 2)
        return [lm]


def test_eyes_open_closed_from_landmarks():
    img = np.full((200, 200, 3), 100, np.uint8)
    assert _run(img, FACE, [50, 50, 150, 150], face=FakeFace(7))["attributes"] == {"eye_left": "open", "eye_right": "open"}
    assert _run(img, FACE, [50, 50, 150, 150], face=FakeFace(1))["attributes"] == {"eye_left": "closed", "eye_right": "closed"}


def test_value_matching_keeps_negatives_apart():
    assert M._pick_bool(["unknown", "not_worn", "worn"], True, "worn") == "worn"
    assert M._pick_bool(["unknown", "not_worn", "worn"], False, "worn") == "not_worn"
    assert M._pick_bool(["unknown", "on_wheel", "no_on_wheel"], False, "wheel") == "no_on_wheel"
    assert M._pick_bool(["unknown", "on_wheel", "no_on_wheel"], True, "wheel") == "on_wheel"


def test_kind_by_name_works_for_any_job():
    assert M.kind_of("Traffic Light", "Colour", ["Red", "Green"]) == "light_color"
    assert M.kind_of("traffic_sign", "facing", ["front", "back"]) == "sign_facing"
    assert M.kind_of("driver", "seat_belt", ["yes", "no"]) == "seatbelt"
    assert M.kind_of("person", "weather", ["sunny"]) is None
