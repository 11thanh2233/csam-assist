/* 0.9.13: script công cụ 3D (userscript/tools-3d.user.js) nạp không lỗi, không làm gì ở trang không phải job 3D,
 * hàm xoay cuboid giữ khung, và bảng chữ có bản tiếng Anh.
 *   node tests/tools3d_check.cjs
 */
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { JSDOM } = require('jsdom');

const SRC = fs.readFileSync(path.resolve(__dirname, '..', 'userscript', 'tools-3d.user.js'), 'utf8');

(async () => {
  const errors = [];
  const dom = new JSDOM('<!doctype html><html><head></head><body><div id="root"></div></body></html>',
    { url: 'http://localhost:8080/tasks/1/jobs/2', runScripts: 'outside-only', pretendToBeVisual: true });
  const { window } = dom;
  window.addEventListener('error', (e) => errors.push(e.message));
  window.console.error = (...a) => errors.push(a.join(' '));
  window.eval(SRC);
  window.eval(SRC);                                         // nạp hai lần (desktop + Tampermonkey): lần sau bỏ qua
  await new Promise((r) => setTimeout(r, 1300));             // vòng kiểm job chạy ít nhất một lần
  assert.deepStrictEqual(errors, [], 'không lỗi khi trang chưa có job 3D');
  assert.ok(!window.document.querySelector('.la3d'), 'không có view 3D: không hiện bảng');

  const rot = window.__la3dRotated;
  const p = [1, 2, 0.8, 0, 0, 0.5, 4.5, 1.9, 1.6, 0, 0, 0, 0, 0, 0, 0];
  const r90 = rot(p, Math.PI / 2, true);
  assert.ok(Math.abs(r90[5] - (0.5 + Math.PI / 2)) < 1e-9 && r90[6] === 1.9 && r90[7] === 4.5, '+90°: đổi chỗ dài / rộng');
  assert.deepStrictEqual(r90.slice(0, 3), [1, 2, 0.8], 'giữ tâm');
  const r180 = rot([0, 0, 0, 0, 0, 3, 4, 2, 1], Math.PI, true);
  assert.ok(r180[5] > -Math.PI && r180[5] <= Math.PI && r180[6] === 4, '180°: góc trong (-π, π], giữ cỡ');
  assert.strictEqual(rot([0, 0, 0, 0, 0, 3, 4, 2, 1], Math.PI, false)[5], 3 + Math.PI, 'keyframe track: không chuẩn hoá góc');
  assert.ok(/I18N_DATA = \{/.test(SRC) && SRC.includes('"Công cụ 3D":"3D tools"'), 'bảng dịch đã nhúng');

  // 0.9.16: chiếu cuboid lên ảnh camera theo hiệu chỉnh dán vào (lidar: x trước, y trái, z lên; camera: x phải, y xuống, z trước)
  const { parseCalib, camPoint, corners, EDGES } = window.__la3dProject;
  const T = [[0, -1, 0, 0], [0, 0, -1, 0], [1, 0, 0, 0], [0, 0, 0, 1]];
  const got = parseCalib(JSON.stringify({ CAM01: { K: [[1000, 0, 960], [0, 1000, 540], [0, 0, 1]], T, width: 1920, height: 1080 } }));
  const cam = got.cams.cam01;
  assert.ok(cam && !got.error && cam.w === 1920, 'đọc K, T, cỡ ảnh; tên camera không phân biệt hoa thường');
  assert.deepStrictEqual([...camPoint(cam, [10, 0, 0])], [960, 540], 'điểm thẳng trước camera ở tâm ảnh');
  assert.deepStrictEqual([...camPoint(cam, [10, 1, 0])].map(Math.round), [860, 540], 'điểm lệch trái của xe nằm bên trái ảnh');
  assert.strictEqual(camPoint(cam, [-5, 0, 0]), null, 'điểm sau camera không vẽ');
  const inv = parseCalib(JSON.stringify({ cam01: { fx: 1000, fy: 1000, cx: 960, cy: 540, cam_to_lidar: [[0, 0, 1, 0], [-1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 0, 1]] } })).cams.cam01;
  assert.deepStrictEqual([...inv.T].map((v) => v + 0), T.flat(), 'cam_to_lidar được đảo ngược đúng');
  const fish = parseCalib(JSON.stringify({ cam01: { K: [1000, 0, 960, 0, 1000, 540, 0, 0, 1], T: T.slice(0, 3), D: [0, 0, 0, 0], model: 'fisheye' } })).cams.cam01;
  assert.ok(fish.fisheye && Math.abs(camPoint(fish, [1, 1, 0])[0] - (960 - 1000 * Math.PI / 4)) < 1e-6, 'mắt cá: ảnh theo góc (equidistant), T 3×4 nhận được');
  assert.ok(parseCalib('{"cam01": {"K": [1, 2]}}').error && parseCalib('{').error, 'hiệu chỉnh hỏng: báo lỗi, không vẽ');
  const c = corners([0, 0, 0, 0, 0, Math.PI / 2, 4, 2, 1]);
  assert.strictEqual(EDGES.length, 12, '12 cạnh');
  assert.deepStrictEqual([...c[1]].map((v) => Math.round(v * 1e6) / 1e6 + 0), [1, 2, -0.5], 'góc đầu cuboid xoay 90° theo yaw');
  window.close();
  console.log('TOOLS 3D CHECK: PASS');
})().catch((e) => { console.error(e); console.log('TOOLS 3D CHECK: FAIL'); process.exit(1); });
