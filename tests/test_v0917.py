"""0.9.17: báo bản mới khi mở app, học thuộc tính theo ngoại hình, tag theo SigLIP, occluded 2D / 3D học được,
hiệu chỉnh camera (đọc / chiếu / tự tính), gộp lidar nhiều frame (ICP), hướng theo chuyển động, lane, model tuỳ chọn."""
from __future__ import annotations

import math

import cv2
from pathlib import Path

import numpy as np
import pytest

import backend.attr_measure as M
from backend import lidar, pipeline, tags as tagrules, tracking_3d
from backend.memory import ProjectMemory


# ------------------------------------------------------------ 1. bản mới ---
def test_update_notice_only_when_newer_and_not_skipped(tmp_path, monkeypatch):
    from desktop import control as C
    from desktop.components import Components
    from desktop.paths import Paths

    class Backend:
        extra_env: dict = {}
        auto_restart = False

    newer = {"available": True, "version": "99.0.0"}
    monkeypatch.setattr(C.U, "check", lambda current: dict(newer))
    paths = Paths(tmp_path / "data", app_dir=Path(__file__).resolve().parent.parent)
    api = C.ControlApi(paths, Components(paths, manifest={}), Backend(), open_site=lambda o: None, on_quit=lambda: None)
    api.check_update()
    n = api.update_notice("ui")
    assert n["show"] and n["version"] == "99.0.0" and not n["ready"]
    assert not api.update_notice("ui")["show"], "mỗi nơi chỉ báo một lần mỗi lần mở app"
    assert api.update_notice("tray")["show"], "khay hệ thống báo riêng"
    api2 = C.ControlApi(paths, Components(paths, manifest={}), Backend(), open_site=lambda o: None, on_quit=lambda: None)
    api2._settings.data["skip_version"] = "99.0.0"
    api2.check_update()
    assert not api2.update_notice("ui")["show"], "đã bấm Bỏ qua bản này: không báo"
    monkeypatch.setattr(C.U, "check", lambda current: {"available": False, "version": current})
    api3 = C.ControlApi(paths, Components(paths, manifest={}), Backend(), open_site=lambda o: None, on_quit=lambda: None)
    api3.check_update()
    assert not api3.update_notice("ui")["show"], "đang mới nhất: im lặng"


# ------------------------------------------------- 4. thuộc tính theo ngoại hình ---
COLOR = {"label_id": 3, "name": "car", "label_attributes": [{"name": "colour", "values": ["red", "blue"]}]}


def test_appearance_embedding_learns_attribute(tmp_path):
    mem = ProjectMemory(tmp_path)
    red, blue = [1.0] + [0.0] * 63, [0.0, 1.0] + [0.0] * 62
    items = [{"label": "car", "kind": "object", "final": {"colour": "red"}, "emb": red, "cam": "c1"} for _ in range(3)]
    items += [{"label": "car", "kind": "object", "final": {"colour": "blue"}, "emb": blue, "cam": "c1"} for _ in range(3)]
    items.append({"label": "car", "kind": "object", "final": {"colour": "red"}, "emb": blue, "cam": "c1", "unsure": ["colour"]})
    mem.record("p", items)
    data = mem.load("p")
    assert len(data["emb_examples"]["car|colour|c1"]) == 6, "giá trị bạn chưa xem không được học"
    assert mem.neighbors("p", "car", "colour", "c1", None, emb=red)[:2] == ("red", 3)
    assert mem.neighbors("p", "car", "colour", "c2", None, emb=red) is None, "camera khác: không dùng"
    # measure: ví dụ đủ -> điền theo ngoại hình (generic không đo được gì)
    img = np.full((100, 100, 3), 90, np.uint8)
    p = {"label_id": 3, "label_name": "car", "bbox": [10, 10, 60, 60], "attributes": {}}
    learned = lambda label, attr, feat, emb=None: mem.neighbors("p", label, attr, "c1", feat, emb=emb)  # noqa: E731
    M.measure([p], img, [COLOR], learned=learned, embed=lambda boxes: [blue for _ in boxes])
    assert len(p["attr_emb"]) == 64 and abs(np.linalg.norm(p["attr_emb"]) - 1) < 1e-2
    assert p["attributes"]["colour"] == "blue" and p["attr_how"]["colour"] == "learned"
    assert mem.delete_examples("p") >= 0 and not mem.load("p")["emb_examples"]


def test_project_emb_is_stable_and_keeps_similarity():
    rng = np.random.RandomState(1)
    a = rng.standard_normal(384)
    b = a + 0.1 * rng.standard_normal(384)
    c = rng.standard_normal(384)
    pa, pb, pc = (np.array(M.project_emb(x)) for x in (a, b, c))
    assert M.project_emb(a) == M.project_emb(a)
    assert pa @ pb > 0.9 and abs(pa @ pc) < 0.5


# ------------------------------------------------------------- 5. tag SigLIP ---
WEATHER = {"label_id": 20, "name": "frame", "label_attributes": [{"name": "weather", "values": ["clear", "rain", "fog"]}]}


def test_tag_zero_shot_always_needs_review_and_learned_fills():
    img = np.full((40, 40, 3), 100, np.uint8)
    probs = lambda texts: [0.1 if "rain" not in t else 0.7 for t in texts]  # noqa: E731
    out = tagrules.suggest(img, [WEATHER], look={"probs": probs})[0]
    assert out["attributes"]["weather"] == "rain" and "weather" in out["review"] and "weather" not in out["auto"]
    assert "SigLIP" in out["notes"]["weather"]
    out = tagrules.suggest(img, [WEATHER], look={"probs": probs, "learned": lambda label, attr: ("fog", 4, 4)})[0]
    assert out["attributes"]["weather"] == "fog" and "weather" in out["auto"] and out["learned"]["weather"] == "look"
    weak = tagrules.suggest(img, [WEATHER], look={"learned": lambda label, attr: ("fog", 2, 4)})[0]
    assert "weather" in weak["review"] and "weather" not in weak["attributes"], "ít ví dụ đồng ý: không tự điền"
    assert tagrules.look_prompt("road_type", "Wet-Road") == "a photo where the road type is wet road."


# -------------------------------------------------------- 6. occluded 2D học được ---
def _det(name, box, shape=(100, 100)):
    m = np.zeros(shape, bool)
    m[box[1]:box[3], box[0]:box[2]] = True
    return pipeline.Det({"name": name, "label_id": 1}, m, 0.9, name, [float(v) for v in box])


def test_occlusion_score_from_front_masks():
    back = _det("car", [10, 10, 60, 50])
    front = _det("person", [40, 20, 80, 90])        # mép dưới thấp hơn: ở gần camera hơn
    back.mask[20:50, 40:60] = False                 # phần bị che không nằm trong mask của xe
    pipeline.occlusion_scores([back, front])
    assert back.occ_score == pytest.approx(20 * 30 / (50 * 40), abs=1e-3) and back.occ_by == [40.0, 20.0, 80.0, 90.0]
    assert front.occ_score == 0.0
    prop = pipeline.make_proposal({"label_id": 1, "name": "car"}, "rectangle", [0, 0, 1, 1], 0.9, [0, 0, 1, 1],
                                  occ_score=back.occ_score, occ_by=back.occ_by)
    assert prop["occ_score"] == back.occ_score
    assert "occ_score" not in pipeline.make_proposal({"label_id": 1, "name": "car"}, "rectangle", [0, 0, 1, 1], 0.9, [0, 0, 1, 1])


def test_occluded_threshold_is_learned_from_your_labels(tmp_path):
    mem = ProjectMemory(tmp_path)
    items = [{"label": "car", "kind": "object", "final": {}, "occ_score": s, "occluded": s > 0.3}
             for s in (0.05, 0.1, 0.15, 0.2, 0.4, 0.5, 0.6, 0.7)]
    mem.record("p", items[:6])
    assert mem.occ_threshold("p", "car") is None, "mỗi bên cần đủ ví dụ"
    mem.record("p", items[6:])
    thr, acc, n = mem.occ_threshold("p", "car")
    assert 0.2 < thr < 0.4 and acc == 1.0 and n == 8
    mem.record("p", [{"label": "car", "kind": "object", "final": {}, "occ_score": s, "occluded": s < 0.3} for s in (0.1, 0.12, 0.6, 0.65)])
    assert mem.occ_threshold("p", "car") is None, "bạn chốt không nhất quán: không tự đặt"


# ------------------------------------------------------- 7. occluded 3D theo tia ---
def _wall(x, y0, y1, z0, z1, step=0.1):
    ys, zs = np.meshgrid(np.arange(y0, y1, step), np.arange(z0, z1, step))
    return np.c_[np.full(ys.size, x), ys.ravel(), zs.ravel()]


def test_ray_occlusion_sees_a_blocker_in_front():
    car = _wall(20.0, -1.0, 1.0, -1.5, 0.0)                     # mặt sau của xe ở x = 20 m
    cache = lidar.sky_cache(car)
    free = lidar.ray_occlusion(cache, [21.0, 0, -0.75], [2.0, 2.0, 1.5], 0.0)
    assert free["frac"] == 0.0 and free["inside"] > 100
    blocked = lidar.sky_cache(np.r_[car, _wall(10.0, 0.0, 0.6, -0.8, 0.0, 0.05)])     # vật gần hơn chắn nửa trái
    got = lidar.ray_occlusion(blocked, [21.0, 0, -0.75], [2.0, 2.0, 1.5], 0.0)
    assert 0.2 < got["frac"] < 0.9
    assert lidar.ray_occlusion(cache, [0.3, 0, 0], [1, 1, 1], 0.0) is None, "vật sát cảm biến: không kết luận"
    behind = lidar.ray_occlusion(lidar.sky_cache(_wall(-20.0, -1.0, 1.0, -1.5, 0.0)), [-21.0, 0, -0.75], [2.0, 2.0, 1.5], 0.0)
    assert behind["frac"] == 0.0, "góc phương vị vắt qua ±180°"


def test_tracking_turns_on_occluded_from_rays():
    frames = [{"frame": f, "objects": [{"label_id": 1, "center": [20.0 + 0.1 * f, 0.0, -0.75], "size": [4.0, 1.8, 1.5],
                                        "yaw": 0.0, "points": 50, "cls": "car"}]} for f in range(4)]
    occl = lambda f, c, s, y: {"frac": 0.8 if f == 2 else 0.0, "inside": 30}  # noqa: E731
    out = tracking_3d.build(frames, {}, {1: "car"}, keep_obs=True, occl=occl)
    t = out["tracks"][0]
    assert [x.get("occluded", False) for x in t["_frames"]] == [False, False, True, False]
    assert any(s["occluded"] and s["frame"] == 2 for s in t["shapes"])
    assert any("Lidar" in f["message"] for f in t["flags"])


# ------------------------------------------- 12, 13, 15. hiệu chỉnh camera (K, T) ---
from backend import calib  # noqa: E402

CUBOIDS = [{"center": [x, y, -0.9], "size": [4.2, 1.8, 1.5], "yaw": yaw, "label": "car"}
           for x, y, yaw in ((12, 3, 0.1), (18, -4, 0.0), (25, 1, 3.1), (9, -2, 1.5), (30, -6, 0.2), (15, 6, -0.4), (22, 4, 0.3))]


def test_calib_parse_json_kitti_and_project_box():
    T = [[0, -1, 0, 0], [0, 0, -1, 0], [1, 0, 0, 0], [0, 0, 0, 1]]
    cams = calib.parse('{"CAM_FRONT": {"K": [[1000, 0, 960], [0, 1000, 540], [0, 0, 1]], "T": %s, "width": 1920, "height": 1080}}' % T)
    cam = cams["cam_front"]
    assert np.allclose(calib.project(cam, np.array([[10.0, 0, 0]])), [[960, 540]])
    b = calib.box_of(cam, [10, 0, 0], [2, 2, 2], 0.0)
    assert b[0] < 0.5 < b[2] and b[1] < 0.5 < b[3]
    assert calib.box_of(cam, [-10, 0, 0], [2, 2, 2], 0.0) is None, "sau camera"
    assert calib.match(cams, "images/CAM_FRONT/0001.jpg") is cam
    P2 = "721.5 0 609.5 44.85 0 721.5 172.8 0.2163 0 0 1 0.002745"
    k = calib.parse(f"P2: {P2}\nR0_rect: 1 0 0 0 1 0 0 0 1\nTr_velo_to_cam: 0 -1 0 0 0 0 -1 0 1 0 0 0")["image_02"]
    P = np.array(P2.split(), float).reshape(3, 4)
    X = np.array([10.0, -0.5, -1.2])
    ref = P @ np.r_[-X[1], -X[2], X[0], 1.0]
    assert np.allclose(calib.project(k, X[None])[0], ref[:2] / ref[2], atol=1e-6)
    assert json_roundtrip(cams)


def json_roundtrip(cams):
    again = calib.parse(calib.to_json(cams))
    return np.allclose(again["cam_front"]["T"], cams["cam_front"]["T"]) and again["cam_front"]["w"] == 1920


def test_calib_fit_from_box_pairs_recovers_camera():
    true = calib.from_yaw(5.0, 80.0, 1280, 720, mount=(1.2, 0.0, 0.4))
    pairs = []
    for c in CUBOIDS:
        b = calib.box_of(true, c["center"], c["size"], c["yaw"])
        if b:
            pairs.append(dict(c, box=[b[0] * 1280, b[1] * 720, b[2] * 1280, b[3] * 720]))
    assert len(pairs) >= 5
    got = calib.fit(pairs, 1280, 720, calib.from_yaw(-10.0, 95.0, 1280, 720))
    assert got["ok"] and got["residual_px"] < 3 and abs(got["fov_deg"] - 80) < 3
    assert not calib.fit(pairs[:2], 1280, 720, true)["ok"], "ít hơn 3 cặp: không tính"


def test_calib_auto_fit_pairs_cuboids_with_detections():
    true = calib.from_yaw(20.0, 70.0, 1280, 720)
    dets = []
    for c in CUBOIDS:
        b = calib.box_of(true, c["center"], c["size"], c["yaw"])
        if b:
            dets.append({"box": [b[0] * 1280 + 3, b[1] * 720 - 2, b[2] * 1280 - 2, b[3] * 720 + 3], "label": "car"})
    dets.append({"box": [10, 10, 60, 80], "label": "car"})                 # vật không có cuboid
    got = calib.auto_fit(CUBOIDS, dets, 1280, 720, 0.0, 90.0)              # đoán hướng lệch 20°
    assert got["ok"] and got["pairs"] >= 4 and abs(got["fov_deg"] - 70) < 6


# --------------------------------------------- 11, 14. ICP, chuyển động xe mình ---
def _scene(seed=0):
    rng = np.random.RandomState(seed)
    walls = [np.c_[np.full(800, 15.0), rng.uniform(-10, 10, 800), rng.uniform(-1.5, 2, 800)],
             np.c_[rng.uniform(-10, 30, 1500), np.full(1500, 8.0), rng.uniform(-1.5, 2, 1500)],
             np.c_[rng.uniform(-10, 30, 1500), np.full(1500, -7.0), rng.uniform(-1.5, 2, 1500)],
             np.c_[rng.uniform(4, 30, 3000), rng.uniform(-7, 8, 3000), np.full(3000, -1.8) + rng.normal(0, 0.02, 3000)]]
    return np.vstack(walls)


def test_icp_finds_ego_motion():
    world = _scene()
    a = 0.05
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    t = np.array([1.5, 0.2, 0.0])
    moved = (world - t) @ R                      # xe đi tới 1.5 m và quay 0.05 rad: điểm cũ nhìn từ vị trí mới
    r = lidar.icp(moved, world)
    assert r["ok"] and np.allclose(r["T"][:3, 3], t, atol=0.1) and abs(math.atan2(r["T"][1, 0], r["T"][0, 0]) - a) < 0.01
    assert not lidar.icp(world[:50], world)["ok"], "quá ít điểm: không kết luận"


def test_session_tracks_in_world_and_back_to_local():
    from backend import lidar_session

    sess = lidar_session.Session("s", {"car": 1}, {1: "car"}, {}, {}, {1: "car"})
    world = _scene()
    for f in range(4):                                       # xe mình chạy thẳng 2 m mỗi frame; xe kia đỗ ở x = 20
        sess.frames.append((f, world - [2.0 * f, 0, 0]))
    poses = lidar_session.ego_motion(sess)
    assert sorted(poses) == [0, 1, 2, 3] and abs(poses[3][0, 3] - 6.0) < 0.2
    parked = lambda f: {"label_id": 1, "center": [20.0 - 2.0 * f, 2.0, -1.0], "size": [4.0, 1.8, 1.5], "yaw": 0.0,  # noqa: E731
                        "points": 80, "cls": "car", "source": "centerpoint"}
    sess.detected = {f: {"objects": [parked(f)]} for f in range(4)}
    sess.rule["ego_motion"] = True
    sw = lidar_session.sweeps_for(sess, 2, n=1)
    assert sw and abs(sw[0][1] - 0.5) < 1e-9 and abs(np.median(sw[0][0][:, 0]) - np.median(sess.frames[2][1][:, 0])) < 0.3
    out = lidar_session.run_geometry(sess)
    assert out["tracks"] == 1
    t = sess.track["tracks"][0]
    xs = [s["points"][0] for s in t["_frames"]]
    assert np.allclose(xs, [20, 18, 16, 14], atol=0.3), "cuboid về lại toạ độ point cloud của từng frame"
    assert all(abs(s["points"][5]) < 0.2 for s in t["_frames"]), "xe đỗ: không bị quay theo chuyển động biểu kiến"
    assert t["_obs"][0] is not None and "_local" not in t["_obs"][0]


# ------------------------------------------------------ 8, 9. lan mask, Mask R-CNN ---
from backend import custom_model, propagate as PR  # noqa: E402
from backend.engines.base import Instance  # noqa: E402

CAR_POLY = {"label_id": 5, "name": "car", "shape": "polygon", "supported": True, "enabled": True, "threshold": 0.4,
            "min_area_px": 20, "role": "object", "prompts": ["car"]}


def _frames(dx=6):
    rng = np.random.RandomState(3)
    base = (rng.rand(120, 160, 3) * 255).astype(np.uint8)
    base = cv2.GaussianBlur(base, (5, 5), 0)
    cur = np.roll(base, dx, axis=1)
    return base, cur


class Refiner:
    """SAM3 giả: tách ra đúng hình chữ nhật trong hộp được hỏi."""

    def segment_box(self, state, box, *_):
        m = np.zeros((120, 160), bool)
        x1, y1, x2, y2 = (int(round(v)) for v in box)
        m[y1:y2, x1:x2] = True
        return [Instance(mask=m, score=0.88)]


def test_propagate_moves_polygon_with_motion_and_keeps_label():
    prev, cur = _frames(6)
    shape = {"type": "polygon", "points": [40, 30, 90, 30, 90, 80, 40, 80], "label_id": 5}
    props, warn = PR.propagate(Refiner(), None, prev, cur, [shape], [CAR_POLY], {}, frame=7)
    assert len(props) == 1 and not warn
    p = props[0]
    assert abs(p["bbox"][0] - 46) <= 2 and abs(p["bbox"][2] - 96) <= 2, "hộp dời theo chuyển động 6 px"
    assert p["label_id"] == 5 and p["type"] == "polygon" and any(f["code"] == "PROPAGATED" for f in p["flags"])
    fresh = [{"label_id": 5, "bbox": [45, 30, 95, 80]}, {"label_id": 5, "bbox": [0, 0, 20, 20]}]
    merged = PR.merge(fresh, props)
    assert len(merged) == 2 and merged[-1] is p, "đề xuất mới trùng chỗ bị thay bằng đề xuất lan"


def test_mask_rcnn_only_when_most_boxes_have_polygons(tmp_path):
    store = custom_model.CustomStore(tmp_path)
    img = np.zeros((50, 60, 3), np.uint8)
    info = store.add_samples("p", [("a", img, [{"label": "car", "bbox": [5, 5, 30, 30], "poly": [5, 5, 30, 5, 30, 30, 5, 30]},
                                                {"label": "car", "bbox": [35, 10, 55, 40]}])])
    assert info["polygons"] == 1
    index = list(store._index("p").values())
    assert not custom_model.use_masks(index)
    store.add_samples("p", [("a", img, [{"label": "car", "bbox": [5, 5, 30, 30], "poly": [5, 5, 30, 5, 30, 30, 5, 30]}])])
    assert custom_model.use_masks(list(store._index("p").values()))
    b = {"bbox": [5, 5, 30, 30], "poly": [5, 5, 30, 5, 30, 30, 5, 30]}
    m = custom_model.poly_mask(b, 50, 60)
    assert m[10, 10] == 1 and m[40, 40] == 0 and custom_model.poly_mask(b, 50, 60, flip=True)[10, 49] == 1


# --------------------------------------------- 16. tỉ lệ sửa theo thuộc tính / camera ---
def test_attr_stats_count_tool_values_you_fixed(tmp_path):
    mem = ProjectMemory(tmp_path)
    mem.record("p", [{"label": "car", "kind": "object", "final": {"colour": "red"}, "tool": {"colour": "red"}, "cam": "c1"},
                     {"label": "car", "kind": "object", "final": {"colour": "blue"}, "tool": {"colour": "red"}, "cam": "c1"},
                     {"label": "car", "kind": "object", "final": {"colour": "blue"}, "tool": {"colour": "red"}, "cam": "c1", "unsure": ["colour"]}])
    row = mem.summary("p")["attr_stats"][0]
    assert (row["label"], row["attr"], row["camera"], row["n"], row["fixed"], row["rate"]) == ("car", "colour", "c1", 2, 1, 0.5)


# ------------------------------------------------ 17–20. lane: mượt, Mapillary, UFLDv2, model làn ---
from backend import lane_model, lanes  # noqa: E402


def test_fit_curve_smooths_and_keeps_direction():
    y = np.linspace(400, 100, 12)
    x = 300 + 0.001 * (y - 250) ** 2 + np.random.RandomState(0).normal(0, 1.0, 12)
    x[5] += 40                                               # một điểm lệch
    out = lanes.fit_curve(np.c_[x, y])
    assert out is not None and out[0][1] > out[-1][1], "giữ chiều từ dưới lên"
    ref = 300 + 0.001 * (out[:, 1] - 250) ** 2
    assert np.max(np.abs(out[:, 0] - ref)) < 2.5
    wiggle = np.c_[300 + 40 * np.sin(np.linspace(0, 12, 30)), np.linspace(400, 100, 30)]
    assert lanes.fit_curve(wiggle) is None, "đường cong phức tạp: giữ nguyên"
    undist, redist = lanes.fisheye_maps(1000, 1000, (500, 500, 480))
    p = np.array([[700.0, 800.0], [520.0, 510.0]])
    assert np.allclose(redist(undist(p)), p, atol=1e-6)
    prev = [np.c_[np.full(10, 310.0), np.linspace(400, 100, 10)]]
    mixed = lanes.blend_prev(np.c_[np.full(10, 300.0), np.linspace(400, 100, 10)], prev)
    assert np.allclose(mixed[:, 0], 303.0)


def test_semseg_masks_go_to_matching_lane_labels():
    lab = np.zeros((60, 80), np.int32)
    lab[30:60, 10:13] = 24                     # vạch
    lab[30:60, 60:63] = 24
    lab[50:58, 20:50] = 23                     # vạch qua đường
    id2 = {23: "Lane Marking - Crosswalk", 24: "Lane Marking - General", 13: "Road"}
    cfgs = [{"label_id": 1, "name": "white line", "polyline_mode": "centerline", "min_area_px": 10},
            {"label_id": 2, "name": "crosswalk", "polyline_mode": "long_edges", "min_area_px": 10}]
    got = lanes.semseg_masks(lab, id2, cfgs)
    assert len(got[1]) == 2 and len(got[2]) == 1 and got[2][0][52, 30]


def test_ufld_decode_rows_to_points():
    cfg = lanes.UFLD["culane"]
    grid, rows = 200, 72
    loc = np.full((1, grid, rows, 4), -10.0, np.float32)
    ex = np.zeros((1, 2, rows, 4), np.float32)
    loc[0, 100, :, 1] = 10.0                     # làn 1 ở giữa ảnh mọi hàng
    ex[0, 1, :, 1] = 1.0
    out = lanes.ufld_decode(loc, ex, 1640, 590, cfg)
    assert len(out) == 1 and np.allclose(out[0][:, 0], (100.5) / 199 * 1640, atol=1) and out[0][0, 1] == pytest.approx(0.42 * 590)
    masks = lanes.lines_to_masks(out, 590, 1640)
    assert masks[0][500, 828]
    x = lanes.ufld_preprocess(np.zeros((590, 1640, 3), np.uint8), cfg)
    assert x.shape == (1, 3, 320, 1600)


def test_lane_raster_and_tolerant_f1():
    item = {"w": 1280, "h": 704, "lines": [{"label": "lane", "points": [640, 700, 640, 0]}, {"label": "other", "points": [0, 0, 10, 10]}]}
    m = lane_model.raster(item, ["lane"], (640, 352))
    assert m[200, 320] == 1 and m[2, 2] == 0
    gt = np.zeros((50, 50), bool)
    gt[:, 20] = True
    pred = np.zeros((50, 50), bool)
    pred[:, 23] = True                          # lệch 3 px: vẫn đúng
    tp, fp, fn = lane_model.f1_tol(pred, gt)
    assert fp == 0 and fn == 0 and tp == 50
    assert lane_model.lines_of([item]) == {"lane": 1, "other": 1}


def test_pipeline_uses_extra_lane_masks_instead_of_sam3():
    class NoLane:
        def segment_text(self, state, prompt, thr):
            assert "line" not in prompt, "label đã có nguồn vạch phụ: không hỏi SAM3"
            return []

    cfg = {"label_id": 1, "name": "white line", "role": "lane", "shape": "polyline", "enabled": True, "supported": True,
           "prompts": ["white line"], "threshold": 0.4, "polyline_mode": "centerline", "join_dashes": False, "min_area_px": 10}
    m = np.zeros((100, 100), bool)
    m[10:90, 48:52] = True
    res = pipeline.propose(NoLane(), None, np.zeros((100, 100, 3), np.uint8), {"id": "p", "rules": {}}, [cfg], [],
                           lane_masks=lambda cfgs: {1: ("UFLDv2", [m])}, smooth_lanes=True)
    lines = [p for p in res["proposals"] if p["type"] == "polyline"]
    assert len(lines) == 1 and any("UFLDv2" in f["message"] for f in lines[0]["flags"])


# ------------------------------------------------------ 21, 22. biển báo theo chữ, hướng nhìn ---
SIGN = {"label_id": 30, "name": "traffic sign", "label_attributes": [{"name": "type", "values": ["speed_limit", "stop", "yield"]}]}
GAZE = {"label_id": 31, "name": "face", "label_attributes": [{"name": "gaze", "values": ["road", "left mirror", "phone"]}]}


def test_sign_type_from_siglip_needs_review():
    img = np.full((100, 100, 3), 128, np.uint8)
    p = {"label_id": 30, "label_name": "traffic sign", "bbox": [20, 20, 70, 70], "attributes": {}}
    M.measure([p], img, [SIGN], texts=lambda box, prompts: [0.9 if "stop" in t else 0.1 for t in prompts])
    assert p["attributes"]["type"] == "stop" and "type" in p["review_attributes"], "đoán theo chữ: luôn để bạn kiểm"


def test_gaze_from_l2cs_angles():
    img = np.full((100, 100, 3), 128, np.uint8)
    p = {"label_id": 31, "label_name": "face", "bbox": [20, 20, 70, 70], "attributes": {}}
    M.measure([p], img, [GAZE], gaze=lambda box: (0.0, -2.0))
    assert p["attributes"]["gaze"] == "road" and len(p["attr_feat"]["gaze"]) == 5
    q = {"label_id": 31, "label_name": "face", "bbox": [20, 20, 70, 70], "attributes": {}}
    M.measure([q], img, [GAZE], gaze=lambda box: (-35.0, 0.0))            # L2CS yaw âm: nhìn sang phải ảnh = trái của họ
    assert q["attributes"]["gaze"] == "left mirror"


# --------------------------------------------------- 19–23. thành phần tuỳ chọn mới ---
def test_new_optional_components_and_env(tmp_path):
    from desktop import components as C
    from desktop.paths import Paths

    for k in ("siglip", "samhq", "semseg", "depthl", "onnxlane", "gaze"):
        assert k in C.COMPONENTS and not C.COMPONENTS[k]["required"]
    assert C.PICK_SUFFIX["gaze"] == (".pkl", ".pth", ".pt") and "onnxlane" in C.ONNX_FILE_KINDS
    assert "chỉ nghiên cứu" in C.ONNX_MODELS["gaze"]["choices"]["l2cs-gaze360"]["license"]
    paths = Paths(tmp_path / "data", app_dir=Path(__file__).resolve().parent.parent)
    comps = C.Components(paths, manifest={})
    env = comps.backend_env()
    assert env["SAM3_DEPTH_MODEL"] == str(paths.depth) and env["SAM3_SIGLIP_MODEL"] == str(paths.siglip)
    weights = tmp_path / "l2cs.pkl"
    weights.write_bytes(b"x")
    comps.use_onnx("gaze", weights)
    assert comps.backend_env()["SAM3_GAZE_MODEL"] == str(weights)
