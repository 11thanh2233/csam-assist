"""0.9.14: phản hồi sau 0.9.13 — job 3D cả job không đẩy hết vào Nghi rác (camera cam01…, dò góc lệch), drivable
luôn dựng theo mặt đường, tag camera không đoán 'front' khi task có fisheye, tên biến môi trường SAM3_*."""
from __future__ import annotations

import numpy as np

import backend.camera_rig as CR
import backend.lidar_session as LS
import backend.lidar_vision as LV
from test_v098 import _session

FRONT_BACKWARD = {"cameras": [{"name": "CAM_FRONT.jpg", "yaw": 180.0, "fov": 70.0}], "source": "preset"}
TWO_CARS = [{"box": [40, 10, 120, 80], "score": 0.9, "coco_id": 2}, {"box": [76, 20, 94, 70], "score": 0.9, "coco_id": 2}]


def test_camnn_names_get_directions():
    rig = CR.build_rig(["cam01.jpg", "cam03.jpg", "cam05.jpg"], {}, None)
    assert rig["source"] == "preset" and [c["yaw"] for c in rig["cameras"]] == [0.0, 5.0, 135.0]
    part = CR.build_rig(["cam01.jpg", "cam02.jpg"], {}, None)
    assert [c["name"] for c in part["cameras"]] == ["cam01.jpg"] and part["notes"], "cam02 không có trong bảng: bỏ qua, có ghi chú"


def test_unknown_cameras_do_not_mark_noise():
    sess = _session(n_frames=6)
    out = LS.run_vision(sess, LV.MockVision(), {"cameras": [], "source": "none"}, None, limit=50)
    assert out["skipped"] and out["remaining"] == 0
    assert "suspected_noise" not in {t["bucket"] for t in LS.result(sess)["tracks"]}


def test_object_outside_every_camera_is_unseen_not_noise():
    sess = _session(n_frames=6, cars=((12, 0), (25, -1)))
    LS.run_vision(sess, LV.MockVision(), FRONT_BACKWARD, 0.0, limit=50)     # góc sai: không camera nào chiếu tới
    res = LS.result(sess)
    assert {t["vision2d"]["verdict"] for t in res["tracks"]} == {"no_image"}
    assert "suspected_noise" not in {t["bucket"] for t in res["tracks"]}
    assert res["checked_by"]["camera"] == 0


def test_whole_job_session_estimates_camera_offset():
    sess = _session(n_frames=6, cars=((12, 0), (25, -1)))
    out = LS.run_vision(sess, LV.MockVision(TWO_CARS), FRONT_BACKWARD, None, limit=50)
    assert sess.rule["offset_deg"] == 180.0 and sess.rule["offset_source"] == "estimated"
    assert out["camera"]["offset"] == 180.0 and out["camera"]["cameras"] == ["CAM_FRONT.jpg"]
    assert {t["vision2d"]["verdict"] for t in sess.track["tracks"]} == {"confirmed"}


def test_estimate_falls_back_when_no_clear_winner():
    sess = _session(n_frames=6, cars=((12, 0), (25, -1)))
    LS.run_vision(sess, LV.MockVision(), FRONT_BACKWARD, None, limit=50)    # bộ dò không thấy gì: không đoán bừa
    assert sess.rule["offset_source"] == "default" and sess.rule["offset_deg"] == 0.0


def test_camera_tag_not_front_when_task_has_fisheye_values():
    from backend import tags

    img = np.full((120, 160, 3), 128, np.uint8)                           # ảnh thường, không viền tối
    cfg = {"label_id": 1, "name": "camera", "tag_rules": {"value": "camera"},
           "label_attributes": [{"name": "value", "values": ["front", "fisheye_front", "fisheye_left"]}]}
    got = tags.suggest(img, [cfg])[0]
    assert "value" not in got["attributes"] and "value" in got["review"] and got["notes"]["value"]
    plain = dict(cfg, label_attributes=[{"name": "value", "values": ["front", "rear"]}])
    assert tags.suggest(img, [plain])[0]["attributes"]["value"] == "front", "task không có fisheye: giữ như cũ"


def test_auto_profile_without_strategy_builds_drivable_from_road():
    from backend import profiles

    profile = {"id": "proj_x", "mode": "mixed", "auto_project": True, "defaults": {}, "rules": {},
               "labels": [{"name": "drivable", "shape": "polygon", "prompts": ["drivable"]},
                          {"name": "road_curb", "shape": "polyline", "prompts": ["curb"]}]}
    profile["_index"] = {profiles.norm(e["name"]): e for e in profile["labels"]}
    labels = [{"id": 1, "name": "drivable", "type": "polygon", "attributes": []},
              {"id": 2, "name": "road_curb", "type": "polyline", "attributes": []}]
    cfgs = {c["name"]: c for c in profiles.resolve_labels(profile, labels)}
    assert cfgs["drivable"]["strategy"] == "ground" and cfgs["road_curb"]["strategy"] == "edge"
    hand = dict(profile, auto_project=False)                               # profile viết tay: không đoán
    assert profiles.resolve_labels(hand, labels)[0]["strategy"] is None


def test_drivable_always_searches_road():
    from backend import pipeline

    seen = []

    def fake_run(engine, state, prompt, thr, name, warnings):
        seen.append(prompt)
        return []
    orig = pipeline.run_prompt
    pipeline.run_prompt = fake_run
    try:
        cfg = {"name": "drivable", "prompts": ["drivable"], "threshold": 0.5}
        pipeline.drivable(None, None, {}, cfg, None, [], [], 64, 48, [])
    finally:
        pipeline.run_prompt = orig
    assert seen == ["drivable", "road"]


def test_env_var_names_kept():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for p in ("backend/app.py", "backend/engines/__init__.py", "backend/lidar_assist.py", "backend/i18n/en.json"):
        text = (root / p).read_text(encoding="utf-8")
        assert "model_API_KEY" not in text and "model_ENGINE" not in text and "model_IDLE" not in text, p
