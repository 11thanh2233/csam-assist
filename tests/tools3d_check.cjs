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
  window.close();
  console.log('TOOLS 3D CHECK: PASS');
})().catch((e) => { console.error(e); console.log('TOOLS 3D CHECK: FAIL'); process.exit(1); });
