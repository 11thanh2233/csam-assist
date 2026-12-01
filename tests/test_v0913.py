"""0.9.13: rà tag + thuộc tính của nhãn đã có, fisheye có một góc bị thân xe che, tự học từ chỉnh tay."""
import base64
import json
from pathlib import Path

import cv2
import numpy as np
import pytest


def _attr(name, values, i=0):
    return {"id": 500 + i, "name": name, "input_type": "select", "mutable": True, "values": values, "default_value": values[0]}


def _b64(image):
    ok, buf = cv2.imencode(".jpg", image)
    return base64.b64encode(buf.tobytes()).decode()


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient

    from backend.app import app

    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        yield c


LABELS = [
    {"id": 2, "name": "face", "type": "rectangle", "attributes": [_attr("glasses", ["none", "glasses", "sunglasses"], 1),
                                                                    _attr("gaze_zone", ["road", "mirror", "other"], 2)]},
    {"id": 4, "name": "hand", "type": "rectangle", "attributes": [_attr("side", ["left", "right"], 3)]},
    {"id": 6, "name": "camera", "type": "tag", "attributes": [_attr("value", ["front", "fisheye_left", "fisheye_right"], 4)]},
]
PROFILE = {"id": "proj_attr", "mode": "mixed", "rules": {}, "defaults": {},
           "labels": [{"name": "face", "shape": "rectangle"}, {"name": "hand", "shape": "rectangle"}, {"name": "camera", "shape": "tag"}]}


def test_attributes_review_suggests_changes_only(client, monkeypatch):
    from backend import app as A
    from backend.judge import Judge, Usage

    seen = {}

    class LLM:
        sees_images = True
        provider, model = "anthropic", "claude"
        last_usage = None

        def complete(self, system, text, images=None, max_tokens=0):
            seen["text"] = text
            return json.dumps({"objects": [{"id": 1, "attributes": {"glasses": "sunglasses", "gaze_zone": "road"}},
                                           {"id": 2, "keep": False, "attributes": {"side": "left"}}],
                               "tags": {"camera": {"value": "fisheye_left"}}})

    monkeypatch.setattr(A.rt, "judge", Judge(LLM(), Usage(Path(A.settings.library_dir) / "memory" / "_u13.json", 0)))
    shapes = [{"id": 71, "label_id": 2, "type": "rectangle", "points": [100, 100, 300, 300],
               "attributes": {"glasses": "none", "gaze_zone": "road"}},
              {"id": 72, "label_id": 4, "type": "rectangle", "points": [500, 400, 560, 470], "attributes": {"side": "left"}}]
    body = {"labels": LABELS, "profile_inline": PROFILE, "image_b64": _b64(np.full((720, 1280, 3), 90, np.uint8)),
            "shapes": shapes, "tags": [{"id": 9, "label_id": 6, "attributes": {"value": "front"}}], "filename": "B05_05780_MVL.png"}
    out = client.post("/attributes/review", json=body).json()
    assert "EXISTING ANNOTATIONS" in seen["text"] and '"missing"' not in seen["text"], "không đòi tìm vật sót"
    assert "fisheye" in seen["text"] and "B05_05780_MVL.png" in seen["text"]
    assert out["checked"] == 2
    got = [{k: v for k, v in c.items() if k != "feat"} for c in out["changes"]]      # 0.9.15: kèm đặc trưng để tool học
    assert got == [{"id": 71, "label_id": 2, "label_name": "face", "bbox": [100, 100, 300, 300],
                    "attrs": [{"name": "glasses", "old": "none", "new": "sunglasses", "unsure": False, "source": "Claude", "how": "llm"}]}], \
        "chỉ trả thuộc tính đổi giá trị; keep=false bị bỏ qua (nhãn đã có thì không xoá)"
    assert out["tags"][0]["id"] == 9 and out["tags"][0]["attrs"] == [{"name": "value", "old": "front", "new": "fisheye_left"}]

    monkeypatch.setattr(A.rt, "judge", Judge(None, Usage(Path(A.settings.library_dir) / "memory" / "_u13b.json", 0)))
    out = client.post("/attributes/review", json=body).json()
    assert out["changes"] == [] and any("Chưa bật Claude" in w for w in out["warnings"])


def test_fisheye_with_one_bright_corner():
    from backend import tags as T

    img = np.zeros((480, 640, 3), np.uint8)
    cv2.circle(img, (320, 240), 300, (130, 130, 130), -1)
    img[400:, :160] = 150                      # thân xe sáng che góc dưới trái
    assert T.fisheye_like(img)
    assert not T.fisheye_like(np.full((480, 640, 3), 120, np.uint8))


def test_ground_attribute_by_name_not_order():
    from backend import pipeline as P

    cfg = {"label_attributes": [{"name": "type", "values": ["alternative", "direct"]}]}
    props = [{"drivable_part": "direct"}, {"drivable_part": "alternative"}]
    P.apply_ground_attribute(props, cfg)
    assert [p["attributes"]["type"] for p in props] == ["direct", "alternative"], "task khai báo alternative trước direct"
    viet = [{"drivable_part": "direct"}, {"drivable_part": "alternative"}]
    P.apply_ground_attribute(viet, {"label_attributes": [{"name": "loại", "values": ["làn bên cạnh", "làn đang đi"]}]})
    assert viet[0]["attributes"]["loại"] == "làn đang đi" and viet[1]["attributes"]["loại"] == "làn bên cạnh"


def test_lane_attributes_measured_from_image():
    from backend import pipeline as P

    h, w = 400, 800
    image = np.zeros((h, w, 3), np.uint8)
    mask_l = np.zeros((h, w), bool)
    mask_r = np.zeros((h, w), bool)
    for y in range(100, 400):                       # vạch trái: vàng, liền
        mask_l[y, 300:306] = True
    for y in range(100, 400):                       # vạch phải: trắng, đứt (sơn 40 px, hở 40 px)
        if (y // 40) % 2 == 0:
            mask_r[y, 500:506] = True
    image[mask_l] = (230, 200, 30)
    image[mask_r] = (240, 240, 240)
    attrs = [{"name": "color", "values": ["white", "yellow", "other"]}, {"name": "style", "values": ["solid", "dashed"]},
             {"name": "kind", "values": ["single", "double"]}, {"name": "position", "values": ["ego_left", "ego_right", "left", "right"]}]
    cfg = {"label_id": 1, "name": "lane", "label_attributes": attrs}
    items = [{"cfg": cfg, "pts": np.array([[303, 100], [303, 399]], float), "mask": mask_l},
             {"cfg": cfg, "pts": np.array([[503, 100], [503, 399]], float), "mask": mask_l | mask_r},
             {"cfg": cfg, "pts": np.array([[100, 150], [60, 399]], float), "mask": None}]
    props = [{"attributes": {}} for _ in items]
    P.lane_attributes(props, items, image, w)
    assert props[0]["attributes"] == {"color": "yellow", "style": "solid", "kind": "single", "position": "ego_left"}
    assert props[1]["attributes"]["color"] == "white" and props[1]["attributes"]["style"] == "dashed", \
        "mask chung của label: chỉ đo phần sát đường này"
    assert props[1]["attributes"]["position"] == "ego_right" and props[2]["attributes"] == {"position": "left"}
    assert "style" in props[0]["review_attributes"], "giá trị đo được: vẫn nhắc kiểm"


def test_lidar_size_habits(tmp_path):
    from backend import lidar_session as LS
    from backend.memory import ProjectMemory

    m = ProjectMemory(tmp_path)
    cars = [{"cls": "car", "size": [4.6 + 0.02 * i, 1.9, 1.6]} for i in range(6)]
    trucks = [{"cls": "truck", "size": [8.0, 2.5, 3.2]} for _ in range(5)]
    m.record_lidar_sizes("p", 1, cars + trucks)
    m.record_lidar_sizes("p", 1, cars + trucks)                      # đọc lại cùng job: không cộng dồn
    sizes = m.lidar_sizes("p")
    assert sizes["car"]["n"] == 6 and sizes["truck"]["size"] == [8.0, 2.5, 3.2]
    tracks = [{"label_name": "Car", "size": [1.9, 4.7, 1.6], "bucket": "high_confidence"},       # hướng ngược: vẫn khớp
              {"label_name": "car", "size": [8.1, 2.5, 3.1], "bucket": "high_confidence"}]
    assert LS.apply_size_habits(tracks, sizes) == 1
    assert "notes" not in tracks[0]
    assert tracks[1]["bucket"] == "needs_review" and tracks[1]["size_hint"] == sizes["car"]["size"]
    assert "cỡ giống truck hơn" in tracks[1]["notes"][0]


def test_memory_record_key_dedupes(tmp_path):
    from backend.memory import ProjectMemory

    m = ProjectMemory(tmp_path)
    item = {"label": "camera", "kind": "tag", "final": {"value": "fisheye_left"}, "filename": "B05_00001_MVL.png", "key": "tag:1:0:6"}
    m.record("p", [item])
    m.record("p", [item])
    assert m.load("p")["values"]["camera|value"] == {"fisheye_left": 1}, "mở lại job: không đếm trùng"


def test_tools_3d_script_served(client):
    r = client.get("/tools-3d.user.js")
    assert r.status_code == 200 and "@name         Label Assist 3D tools" in r.text and "@grant        none" in r.text
    assert "/tools-3d.user.js" in client.get("/").text
