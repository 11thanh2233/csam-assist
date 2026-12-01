"""0.9.16: ghế tài xế / tay của ai, luật "không gán" đọc từ guideline của project, kiểm bản mới mỗi lần mở app."""
from __future__ import annotations

import time
from pathlib import Path

import cv2
import numpy as np
import pytest

import backend.attr_measure as M
from backend import autoprofile, pipeline
from backend.engines.base import Instance

SEAT = {"label_id": 8, "name": "person", "label_attributes": [{"name": "seat", "values": ["driver", "passenger", "rear_left", "rear_right"]}]}
HAND = {"label_id": 10, "name": "hand", "label_attributes": [{"name": "whose", "values": ["driver", "passenger"]}]}


class Wheel:
    """Vô lăng ở cột x = 100 (nửa trái ảnh 300 px)."""

    def segment_text(self, state, prompt, thr):
        if "wheel" not in prompt:
            return []
        m = np.zeros((200, 300), np.uint8)
        cv2.ellipse(m, (100, 120), (30, 25), 0, 0, 360, 1, 6)
        return [Instance(mask=m.astype(bool), score=0.9)]


def _p(cfg, box, pid=None):
    return {"id": pid, "label_id": cfg["label_id"], "label_name": cfg["name"], "bbox": box, "attributes": {}}


def test_driver_box_crossing_the_middle_is_still_the_driver():
    """Hộp tài xế to lấn qua giữa ảnh (tâm ở nửa phải) nhưng vô lăng nằm trong hộp: vẫn là ghế lái (trước đây ra passenger)."""
    img = np.full((200, 300, 3), 60, np.uint8)
    person = _p(SEAT, [60, 10, 250, 195])
    M.measure([person], img, [SEAT], engine=Wheel(), state=1)
    assert person["attributes"]["seat"] == "driver"


def test_only_one_driver_per_car_and_hand_follows():
    img = np.full((200, 300, 3), 60, np.uint8)
    near = _p(SEAT, [40, 10, 170, 195], 1)               # vô lăng trong hộp, gần tâm hộp
    far = _p(SEAT, [90, 10, 299, 195], 2)                # cũng chứa vô lăng nhưng tâm xa hơn
    hand = _p(HAND, [200, 120, 230, 150], 3)             # chỉ nằm trong hộp người thứ hai
    M.measure([near, far, hand], img, [SEAT, HAND], engine=Wheel(), state=1)
    assert near["attributes"]["seat"] == "driver" and far["attributes"]["seat"] == "passenger"
    assert "seat" in far["review_attributes"] and any("vô lăng" in f["message"] for f in far["flags"])
    assert hand["attributes"]["whose"] == "passenger", "tay đi theo ghế đã sửa của người chứa nó"
    link = hand["attr_link"]["whose"]
    assert link["id"] == 2 and link["seat"] == "seat" and link["map"] == {"driver": "driver", "passenger": "passenger",
                                                                          "rear_left": "passenger", "rear_right": "passenger"}


def test_hand_goes_to_the_box_holding_most_of_it():
    img = np.full((200, 300, 3), 60, np.uint8)
    driver = _p(SEAT, [0, 10, 160, 195], 1)
    passenger = _p(SEAT, [150, 10, 299, 195], 2)
    hand = _p(HAND, [140, 100, 175, 130], 3)              # tâm ở 157: trong cả hai hộp, phần lớn trong hộp ghế phụ
    M.measure([driver, passenger, hand], img, [SEAT, HAND], engine=Wheel(), state=1)
    assert driver["attributes"]["seat"] == "driver" and hand["attributes"]["whose"] == "passenger"


class Crib:
    def segment_text(self, state, prompt, thr):
        if prompt != "baby crib":
            return []
        m = np.zeros((200, 300), bool)
        m[100:190, 180:290] = True
        return [Instance(mask=m, score=0.8)]


RULE = [{"labels": ["person", "hand"], "inside": ["baby crib"], "note": "Không gán person / hand cho em bé trong nôi."}]


def test_guideline_rule_unticks_baby_in_crib_only():
    baby = {"label_name": "person", "bbox": [200, 120, 260, 180], "checked": True, "flags": []}
    hand = {"label_name": "hand", "bbox": [210, 150, 230, 170], "checked": True, "flags": []}
    driver = {"label_name": "person", "bbox": [10, 10, 150, 190], "checked": True, "flags": []}
    face = {"label_name": "face", "bbox": [205, 125, 225, 145], "checked": True, "flags": []}
    n = pipeline.guideline_exclusions([baby, hand, driver, face], RULE, Crib(), 1, (200, 300))
    assert n == 2 and not baby["checked"] and not hand["checked"] and driver["checked"] and face["checked"]
    assert baby["flags"][0]["code"] == "GUIDELINE_EXCLUDE" and "nôi" in baby["flags"][0]["message"]
    assert pipeline.guideline_exclusions([driver], RULE, None, None, (200, 300)) == 0, "không có model: không đoán"
    assert pipeline._clean_rules([{"labels": ["person"], "inside": []}, "x"]) == [], "luật thiếu vật chứa bị bỏ"


def test_guideline_rules_from_text_and_llm():
    labels = [{"name": "person"}, {"name": "hand"}, {"name": "face"}]
    md = "# Hướng dẫn\n- Không gán nhãn person hoặc hand cho em bé nằm trong nôi.\n- Gán person cho mọi người ngồi trong xe.\n"
    hints = autoprofile.exclude_hints(md, labels)
    assert hints == [{"labels": ["person", "hand"], "text": "Không gán nhãn person hoặc hand cho em bé nằm trong nôi."}]
    llm = {"exclude_when": [{"labels": ["Person", "hand", "baby"], "inside": ["baby crib"], "note": "q"}, {"labels": ["person"]}]}
    built = autoprofile.build(labels, {}, project={"project_id": 7}, markdown=md, llm_data=llm)
    assert built["profile"]["exclude_when"] == [{"labels": ["person", "hand"], "inside": ["baby crib"], "note": "q"}]
    assert built["exclude_hints"] == hints


def test_judge_prompt_mentions_rule():
    from backend import judge

    img = np.zeros((100, 100, 3), np.uint8)
    text, _, _ = judge.build_request(img, [], [], {"exclude_when": RULE}, [], [], {}, "", None)
    assert "DO NOT ANNOTATE person, hand INSIDE baby crib" in text


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from backend import app as A

    with TestClient(A.app, base_url="http://127.0.0.1:8765") as c:
        yield c, A


def test_edit_rules_of_project_profile(client, tmp_path):
    c, A = client
    path = tmp_path / "proj_p77.yaml"
    path.write_text("# đầu file\nid: proj_p77\nmode: mixed\nauto_project: true\ncvat_project: 77\nlabels: []\n", encoding="utf-8")
    A.rt.store.profiles["proj_p77"] = {"id": "proj_p77", "auto_project": True, "cvat_project": 77, "_path": str(path), "labels": []}
    reload = A.rt.store.reload
    A.rt.store.reload = lambda: None
    try:
        r = c.post("/profile/project/exclude", json={"project_id": 77, "rules": RULE + [{"labels": [], "inside": ["x"]}]})
        assert r.status_code == 200 and r.json()["exclude_when"] == RULE
        text = path.read_text(encoding="utf-8")
        assert text.startswith("# đầu file\n") and "baby crib" in text
        assert c.post("/profile/project/exclude", json={"project_id": 78, "rules": []}).status_code == 404
    finally:
        A.rt.store.reload = reload
        A.rt.store.profiles.pop("proj_p77", None)


def test_update_check_runs_on_every_app_start(tmp_path, monkeypatch):
    from desktop import control as C
    from desktop.components import Components
    from desktop.paths import Paths

    class Backend:
        extra_env: dict = {}
        auto_restart = False

    calls = []
    monkeypatch.setattr(C.U, "check", lambda current: calls.append(current) or {"available": False, "version": current})
    paths = Paths(tmp_path / "data", app_dir=Path(__file__).resolve().parent.parent)

    def open_app():
        return C.ControlApi(paths, Components(paths, manifest={}), Backend(), open_site=lambda o: None, on_quit=lambda: None)

    api = open_app()
    api._settings.data["last_update_check"] = time.time()          # vừa kiểm trong ngày
    api.check_update()
    api.check_update()
    assert len(calls) == 1, "mở app: kiểm một lần dù đã kiểm hôm nay; gọi lại trong cùng lần mở thì dùng kết quả cũ"
    open_app().check_update()
    assert len(calls) == 2, "mở lại app: kiểm lại"
    off = open_app()
    off._settings.data["auto_update_check"] = False
    off.check_update()
    assert len(calls) == 2, "tắt tự kiểm thì không hỏi GitHub"
