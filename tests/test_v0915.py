"""0.9.15: thuộc tính đo từ ảnh khi KHÔNG bật Claude (đèn, biển báo, người trong xe). Trước đây tool không đo nên panel
ghi giá trị mặc định của task (unknown / front / prohibitory), nhìn như tool đoán sai."""
from __future__ import annotations

import cv2
import numpy as np
import pytest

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
        for a, b, top, bot, _iris in M.EYES.values():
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


# ------------------------------------- 0.9.15 (2): ghế, tay của ai, hướng nhìn, dây an toàn, học theo ngữ cảnh ---
SEAT_VALUES = ["driver", "passenger", "rear_left", "rear_right"]
PERSON_SEAT = {"label_id": 8, "name": "person", "label_attributes": [{"name": "seat", "values": SEAT_VALUES}]}
CHILD = {"label_id": 9, "name": "child_seat", "label_attributes": [{"name": "seat", "values": SEAT_VALUES}]}
HAND_WHOSE = {"label_id": 10, "name": "hand", "label_attributes": [{"name": "whose", "values": ["driver", "passenger"]}]}
GAZE = {"label_id": 11, "name": "face", "label_attributes": [{"name": "gaze_zone", "values": [
    "road", "left_mirror", "right_mirror", "rearview_mirror", "instrument_cluster", "center_console", "phone", "other"]}]}


class NoWheel(CabinEngine):
    """Camera nhìn ra hàng ghế sau: không thấy vô lăng, không thấy dây an toàn."""

    def segment_text(self, state, prompt, thr):
        return [] if ("wheel" in prompt or "belt" in prompt) else super().segment_text(state, prompt, thr)


def test_seat_from_steering_wheel_side():
    img = np.full((200, 300, 3), 60, np.uint8)
    eng = CabinEngine()                                    # vô lăng ở nửa trái ảnh
    assert _run(img, PERSON_SEAT, [10, 20, 140, 195], engine=eng, state=1)["attributes"]["seat"] == "driver"
    assert _run(img, PERSON_SEAT, [160, 20, 290, 195], engine=eng, state=1)["attributes"]["seat"] == "passenger"
    got = _run(img, CHILD, [10, 20, 140, 195], engine=eng, state=1)
    assert got["attributes"]["seat"] != "driver", "ghế trẻ em không bao giờ là ghế lái (ảnh 123)"


def test_seat_rear_camera_without_wheel():
    img = np.full((200, 300, 3), 60, np.uint8)
    got = _run(img, CHILD, [200, 40, 290, 190], engine=NoWheel(), state=1)
    assert got["attributes"]["seat"] == "rear_left" and "seat" in got["review_attributes"], "trái ảnh = phải xe, luôn cần xem"


def test_whose_hand_follows_the_person_holding_it():
    img = np.full((200, 300, 3), 60, np.uint8)
    person = {"label_id": 8, "label_name": "person", "bbox": [10, 20, 140, 195], "attributes": {}}
    hand = {"label_id": 10, "label_name": "hand", "bbox": [60, 100, 90, 130], "attributes": {}}
    M.measure([person, hand], img, [PERSON_SEAT, HAND_WHOSE], engine=CabinEngine(), state=1)
    assert person["attributes"]["seat"] == "driver" and hand["attributes"]["whose"] == "driver"


def _face_lm(nose=(50, 60)):
    lm = np.zeros((478, 2))
    lm[234], lm[454], lm[10], lm[152], lm[1] = (0, 50), (100, 50), (50, 0), (50, 100), nose
    for (a, b, top, bot, iris), x in zip(M.EYES.values(), (20, 60)):
        lm[a], lm[b], lm[top], lm[bot], lm[iris] = (x, 40), (x + 20, 40), (x + 10, 37), (x + 10, 43), (x + 10, 40)
    return lm


class PoseFace:
    def __init__(self, nose):
        self.nose = nose

    def detect(self, img):
        return [_face_lm(self.nose)]


def test_gaze_zone_from_head_pose():
    img = np.full((200, 200, 3), 100, np.uint8)
    zone = lambda nose: _run(img, GAZE, [50, 50, 150, 150], face=PoseFace(nose))["attributes"].get("gaze_zone")
    assert zone((50, 60)) == "road"
    assert zone((80, 60)) == "left_mirror" and zone((15, 60)) == "right_mirror"
    assert zone((50, 85)) == "instrument_cluster"
    assert M.head_pose(_face_lm((80, 60)))[0] > 0.5


class Body:
    def __init__(self, score):
        self.score = score

    def estimate(self, img, boxes):
        x1, y1, x2, y2 = boxes[0]
        pts = np.zeros((17, 2))
        pts[5], pts[6] = (x1 + 20, y1 + 30), (x2 - 20, y1 + 30)
        pts[11], pts[12] = (x1 + 30, y2 - 20), (x2 - 30, y2 - 20)
        return [(pts, np.full(17, self.score))]


def test_seatbelt_not_worn_only_when_chest_is_clearly_visible():
    img = np.full((200, 300, 3), 60, np.uint8)
    got = _run(img, PERSON, [120, 20, 260, 190], engine=NoWheel(), state=1, body=Body(0.9))
    assert got["attributes"]["seatbelt"] == "not_worn" and "seatbelt" in got["review_attributes"]
    got = _run(img, PERSON, [120, 20, 260, 190], engine=NoWheel(), state=1, body=Body(0.1))
    assert "seatbelt" not in got["attributes"], "pose không thấy rõ ngực: không đoán not_worn"


def test_learns_from_confirmed_examples_per_camera(tmp_path):
    from backend.memory import ProjectMemory

    mem = ProjectMemory(tmp_path)
    feat = [0.8167, 0.575, 0.3, 0.75]
    for _ in range(3):
        mem.record("p", [{"label": "child_seat", "kind": "object", "final": {"seat": "rear_right"}, "feat": {"seat": feat}, "cam": "300x200"}])
    mem.record("p", [{"label": "child_seat", "kind": "object", "final": {"seat": "passenger"}, "feat": {"seat": feat},
                      "cam": "300x200", "unsure": ["seat"]}])          # giá trị bạn chưa xem: không học
    assert mem.neighbors("p", "child_seat", "seat", "300x200", feat) == ("rear_right", 3, 3)
    assert mem.neighbors("p", "child_seat", "seat", "640x480", feat) is None, "camera khác: không dùng"
    learned = lambda label, attr, f: mem.neighbors("p", label, attr, "300x200", f)
    img = np.full((200, 300, 3), 60, np.uint8)
    got = _run(img, CHILD, [200, 40, 290, 190], engine=NoWheel(), state=1, learned=learned)
    assert got["attributes"]["seat"] == "rear_right", "đo ảnh ra rear_left, 3 ví dụ bạn chốt nói rear_right"
    assert "seat" not in got.get("review_attributes", []) and got["attr_source"]["seat"].startswith("học từ 3")
    assert got["attr_how"]["seat"] == "learned"
    assert got["attr_feat"]["seat"] == feat


def test_few_examples_only_suggest_and_physics_wins():
    img = np.full((200, 300, 3), 60, np.uint8)
    one = lambda label, attr, f: ("rear_right", 1, 1)
    got = _run(img, CHILD, [100, 20, 200, 60], learned=one)         # không model: không đo được
    assert got["attributes"]["seat"] == "rear_right" and "seat" in got["review_attributes"]
    assert got["attr_source"]["seat"].startswith("gợi ý từ 1/1")
    bad = lambda label, attr, f: ("driver", 5, 5)
    assert "seat" not in _run(img, CHILD, [100, 20, 200, 60], learned=bad)["attributes"], "ghế trẻ em không thể là ghế lái"


# -------------------------------- 0.9.15 (3): đọc chữ trên biển, xoá ví dụ đã học ---
def test_sign_text_keywords():
    assert M.text_groups("STOP") == (["priority", "prohibitory", "regulatory"], True, "STOP")
    assert M.text_groups("ONE WAY")[0][0] == "regulatory" and M.text_groups("SCHOOL ZONE")[0] == ["warning"]
    assert M.text_groups("NO PARKING")[0][0] == "prohibitory" and M.text_groups("W 23 ST")[0] == ["information"]
    assert M.text_groups("25")[0][0] == "regulatory", "chỉ có số: biển tốc độ"
    assert M.text_groups("CAMERA")[0] == [], "từ ngắn (CAM, ST) phải khớp nguyên từ"


def test_sign_group_read_from_text():
    pytest.importorskip("rapidocr")
    img = np.full((200, 400, 3), 120, np.uint8)
    img[40:100, 20:180] = 255
    cv2.putText(img, "ONE WAY", (28, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cfg = {"label_id": 2, "name": "traffic_sign", "label_attributes": [
        {"name": "group", "values": ["prohibitory", "warning", "regulatory", "information", "unknown"]}]}
    got = _run(img, cfg, [20, 40, 180, 100])
    assert got["attributes"]["group"] == "regulatory" and "group" not in got.get("review_attributes", [])
    assert len(got["attr_feat"]["group"]) == 15


def test_delete_learned_examples(tmp_path):
    from backend.memory import ProjectMemory

    mem = ProjectMemory(tmp_path)
    for attr in ("seat", "seat", "gaze_zone"):
        mem.record("p", [{"label": "person", "kind": "object", "final": {attr: "driver" if attr == "seat" else "road"},
                          "feat": {attr: [0.1, 0.2]}, "cam": "300x200"}])
    groups = mem.summary("p")["example_groups"]
    assert [(g["attr"], g["count"]) for g in groups] == [("seat", 2), ("gaze zone", 1)] and groups[0]["camera"] == "300x200"
    assert mem.delete_examples("p", groups[0]["key"]) == 2 and mem.summary("p")["context_examples"] == 1
    assert mem.delete_examples("p") == 1 and mem.summary("p")["example_groups"] == []
    assert mem.summary("p")["corrections"] == 0, "chỉ xoá ví dụ theo ngữ cảnh"
