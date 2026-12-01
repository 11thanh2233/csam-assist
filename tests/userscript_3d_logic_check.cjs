/* Kiểm tra các hàm thuần của panel 3D: lấy ĐÚNG mã nguồn trong userscript (theo acorn) rồi chạy trong vm.
 * Không copy-paste hàm, nên sửa userscript là test này kiểm luôn.
 *   node tests/userscript_3d_logic_check.cjs
 */
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const acorn = require('acorn');

const SRC = path.resolve(__dirname, '..', 'userscript', 'sam3-cvat-assist.user.js');
const src = fs.readFileSync(SRC, 'utf8');
const ast = acorn.parse(src, { ecmaVersion: 2022 });

function sourceOf(name) {
  let found = null;
  (function walk(node) {
    if (!node || typeof node !== 'object' || found) return;
    if (node.type === 'FunctionDeclaration' && node.id && node.id.name === name) { found = node; return; }
    for (const k of Object.keys(node)) {
      if (k === 'loc' || k === 'range') continue;
      const v = node[k];
      if (Array.isArray(v)) v.forEach(walk);
      else if (v && typeof v.type === 'string') walk(v);
    }
  })(ast);
  if (!found) throw new Error('không tìm thấy hàm ' + name);
  return src.slice(found.start, found.end);
}

const ctx = { console };
vm.createContext(ctx);
for (const name of ['lidarBuckets', 'bucketOrder', 'phaseText', 'trackNote', 'tracksShown', 'attrNamed', 'specValues']) {
  vm.runInContext(sourceOf(name), ctx, { filename: name });
}

let pass = 0;
let fail = 0;
function check(name, cond, extra) {
  if (cond) { pass++; console.log('PASS', name); } else { fail++; console.log('FAIL', name, extra === undefined ? '' : JSON.stringify(extra)); }
}

// --- 3 rổ ---
const tracks = [
  { tid: 1, bucket: 'high_confidence', flags: [] },
  { tid: 2, bucket: 'needs_review', flags: [{ code: 'UNCERTAIN_CLASS', message: 'Kích thước khớp nhiều class' }] },
  { tid: 3, bucket: 'suspected_noise', flags: [] },
  { tid: 4, flags: [], checked: true },
  { tid: 5, flags: [{ code: 'LOW_VISIBILITY' }], checked: true },
  { tid: 6, flags: [], checked: false },
];
const b = ctx.lidarBuckets(tracks);
check('lidarBuckets chia 3 rổ', b.high.length === 2 && b.review.length === 2 && b.noise.length === 2, {
  high: b.high.map((t) => t.tid), review: b.review.map((t) => t.tid), noise: b.noise.map((t) => t.tid),
});
check('track bị bỏ tick vào rổ Nghi rác', b.noise.some((t) => t.tid === 6));
check('track có cờ vào rổ Cần xem', b.review.some((t) => t.tid === 5));

// --- thứ tự sắp xếp: Cần xem trước, rồi Nghi rác, rồi Tin cậy ---
const order = tracks.slice().sort((x, y) => ctx.bucketOrder(x) - ctx.bucketOrder(y)).map((t) => t.bucket || 'x');
check('bucketOrder: Cần xem (0) trước Nghi rác (1) trước Tin cậy (2)',
  ctx.bucketOrder({ bucket: 'needs_review' }) === 0 && ctx.bucketOrder({ bucket: 'suspected_noise' }) === 1
  && ctx.bucketOrder({ bucket: 'high_confidence' }) === 2, order);

// --- dòng tiến độ từng pha ---
const t1 = ctx.phaseText('geometry', { done: 20, total: 40 });
const t2 = ctx.phaseText('vision', { done: 5, total: 12 });
const t3 = ctx.phaseText('llm', { done: 18, total: 32 });
check('phaseText pha 1', t1.includes('20/40') && t1.includes('1/3'), t1);
check('phaseText pha 2', t2.includes('5/12') && t2.includes('2/3'), t2);
check('phaseText pha 3', t3.includes('18/32') && t3.includes('3/3'), t3);
check('phaseText không ước lượng ngược', !/\d+\s*(giây|phút|s còn lại)/.test(t1 + t2 + t3));

// --- ghi chú tiếng Việt thay nhãn cờ kỹ thuật ---
check('trackNote ưu tiên lý do của Claude', ctx.trackNote({ llm_reason: 'Pickup with open cargo bed' }) === 'Pickup with open cargo bed');
check('trackNote chỉ lấy câu đầu lý do Claude', ctx.trackNote({ llm_reason: 'Car, not truck. Size 4.6x1.8 needs fixing.' }) === 'Car, not truck.');
{
  const ts = [{ tid: 1, bucket: 'suspected_noise' }, { tid: 2, bucket: 'suspected_noise', single: true }, { tid: 3, bucket: 'high_confidence', single: true }];
  check('tracksShown lọc rổ × dạng', ctx.tracksShown(ts, 'noise', 'single').map((t) => t.tid).join() === '2'
    && ctx.tracksShown(ts, 'all', 'track').map((t) => t.tid).join() === '1' && ctx.tracksShown(ts, 'all', 'all').length === 3);
}
{
  const label = { attributes: [{ id: 7, name: 'glasses', values: ['none', 'sunglasses'], default_value: 'none' }, { id: 8, name: 'side', values: ['left', 'right'] }] };
  const named = ctx.attrNamed(label, [{ spec_id: 7, value: 'sunglasses' }, { spec_id: 99, value: 'x' }]);
  check('attrNamed đổi spec_id ra tên, bỏ spec lạ', JSON.stringify(named) === JSON.stringify({ glasses: 'sunglasses' }));
  const spec = ctx.specValues(label, { glasses: 'sunglasses' });
  check('specValues giữ đủ mọi thuộc tính, thiếu thì lấy mặc định', JSON.stringify(spec) === JSON.stringify([{ spec_id: 7, value: 'sunglasses' }, { spec_id: 8, value: 'left' }]));
}
check('trackNote dịch cờ LOW_VISIBILITY', ctx.trackNote({ flags: [{ code: 'LOW_VISIBILITY' }] }).includes('Ít điểm LiDAR'));
check('trackNote không lộ mã cờ thô', !/LOW_VISIBILITY|ATTRIBUTE_CHECK|UNCERTAIN_CLASS/.test(
  ctx.trackNote({ flags: [{ code: 'LOW_VISIBILITY' }, { code: 'ATTRIBUTE_CHECK', message: 'Cụm điểm dính vật khác: x' }] })));
check('trackNote thêm ghi chú nghi rác từ ảnh', ctx.trackNote({ flags: [], vision2d: { verdict: 'none', camera: 'CAM_FRONT' } })
  .includes('nghi rác'));

// --- 0.9.10: dòng báo phiên đã dừng + tiến độ gửi frame ---
vm.runInContext(sourceOf('pausedText'), ctx, { filename: 'pausedText' });
const up = ctx.phaseText('upload', { done: 12, total: 40 });
check('phaseText bước gửi frame', up.includes('12/40'), up);
const pz = ctx.pausedText({ phase: 'llm', done: 16, total: 40, error: '' });
check('pausedText nói dừng ở đâu và cách tiếp tục', pz.includes('16/40') && pz.includes('Tiếp tục từ chỗ dừng'), pz);
check('pausedText kèm lỗi', ctx.pausedText({ phase: 'llm', done: 0, total: 0, error: 'hết giờ' }).startsWith('Lỗi: hết giờ'));

// --- 0.9.10: chạy cả luồng phiên 3D với backend giả: dừng ở Pha 3, F5, tiếp tục chỉ chạy phần còn thiếu ---
async function sessionFlow() {
  const store = {};
  const calls = [];
  const sess = { frames: new Set(), tracks: 10, judged: 0, final: false, gone: new Set(), n: 0 };
  const env = {
    console, Set, Math, Object, Promise, String, Array, Date, JSON, singleSeq: 0,
    S: { jobId: 7, lidarSession: null, stopRequested: false, tracks: [], trackMeta: null, busy: '' },
    GM_getValue: (k, d) => (k in store ? JSON.parse(JSON.stringify(store[k])) : d),
    GM_setValue: (k, v) => { store[k] = JSON.parse(JSON.stringify(v)); },
    jobRange: () => ({ from: 0, to: 9 }), jobFrames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    l3: () => ({ batch: 5, useLlm: true }), llmOn: () => true, lidarBody: (x) => x,
    fetchCloud: async (f) => ({ frame: f }), fetchContext: async () => '', rememberCamera() {},
    render() {}, notify() {}, persist() {}, setStatus: (t, k) => { env.lastStatus = [t, k]; },
    run: async (_t, fn) => { env.S.busy = 'x'; try { await fn(); } catch (e) { env.lastStatus = [e.message, 'error']; } env.S.busy = ''; },
    lidarBuckets: ctx.lidarBuckets, bucketOrder: ctx.bucketOrder,
    backend: async (method, url, body) => {
      calls.push(`${method} ${url}${body && body.max_batches ? ' x1' : ''}${body && body.retry_failed ? ' retry' : ''}`);
      const m = url.match(/session\/(S\d+)\//);
      if (m && sess.gone.has(m[1])) throw Object.assign(new Error('Phiên 3D không còn'), { status: 404 });
      if (url.endsWith('/init')) { body.frames.forEach((f) => sess.frames.add(f.frame)); return { session_id: `S${++sess.n}` }; }
      if (url.endsWith('/frames')) { body.frames.forEach((f) => sess.frames.add(f.frame)); return {}; }
      if (url.endsWith('/progress')) return { frame_list: [...sess.frames] };
      if (url.endsWith('/geometry')) return { remaining: 0, done: { geometry: sess.frames.size } };
      if (url.endsWith('/vision')) return { skipped: 'chưa có bộ dò 2D' };
      if (url.endsWith('/llm_batch')) {
        if (env.failNextLlm) { env.failNextLlm = false; throw new Error('Backend không phản hồi sau 5 phút.'); }
        sess.judged = Math.min(sess.tracks, sess.judged + 8); sess.final = sess.judged >= sess.tracks;
        if (env.stopAfterLlm) env.S.stopRequested = true;
        return { judged: sess.judged, total: sess.tracks, remaining: sess.tracks - sess.judged, final: sess.final,
          buckets: sess.final ? { high_confidence: 10, needs_review: 0, suspected_noise: 0 } : undefined };
      }
      if (url.endsWith('/result')) {
        env.perFrame = !!(body && body.per_frame);
        return { tracks: [{ tid: 1, bucket: 'high_confidence', shapes: [{ frame: 0, points: [] }], frames: [{ frame: 0, points: [], seen: true }] }],
          singles: [{ frame: 4, label_id: 1, label_name: 'Car', points: [], size: [4, 2, 1.5], confidence: 0.4 }], checked_by: { claude: 1 } };
      }
      return {};
    },
  };
  const fctx = vm.createContext(env);
  for (const name of ['saveLidarSession', 'restoreLidarSession', 'lidarPause', 'lidarFetchResult', 'lidarUpload',
    'lidarTrackSession', 'lidarShowPartial', 'dropLidarSession', 'phaseText', 'pausedText', 'guideMode3d', 'singleTrack']) {
    vm.runInContext(sourceOf(name), fctx, { filename: name });
  }
  // 1) chạy, Claude chạy 1 lô rồi bạn bấm dừng
  env.stopAfterLlm = true;
  await fctx.lidarTrackSession(false);
  const st = env.S.lidarSession;
  check('dừng ở Pha 3: phiên giữ lại, đánh dấu tạm dừng', st && st.sid === 'S1' && st.paused && st.phase === 'llm', st);
  check('Claude gọi từng lô (max_batches 1)', calls.filter((c) => c.includes('llm_batch')).every((c) => c.includes(' x1')), calls);
  check('nhớ phiên theo job', store.lidarSess && store.lidarSess[7] && store.lidarSess[7].sid === 'S1', store);
  // 2) F5: nạp lại trang -> phiên tạm dừng hiện lại
  env.S.lidarSession = null;
  fctx.restoreLidarSession();
  check('tải lại trang: thấy phiên tạm dừng', env.S.lidarSession && env.S.lidarSession.paused && env.S.lidarSession.sid === 'S1');
  // 3) Tiếp tục: không gửi lại frame, không init lại, chạy nốt Claude, ra kết quả, xoá phiên đã nhớ
  env.stopAfterLlm = false; calls.length = 0;
  await fctx.lidarTrackSession(true);
  check('tiếp tục: không tạo phiên mới, không gửi lại frame', !calls.some((c) => c.includes('/init') || c.includes('/frames')), calls);
  check('tiếp tục: chấm lại track Claude lỗi ở lô đầu', calls.some((c) => c.includes('llm_batch') && c.includes('retry')), calls);
  check('tiếp tục: xong, có kết quả, phiên đã đóng', env.S.lidarSession === null && env.S.tracks.length === 2 && calls.some((c) => c.endsWith('/close')), calls);
  check('kết quả lấy kèm cuboid từng frame (per_frame)', env.perFrame === true);
  const single = env.S.tracks.find((t) => t.single);
  check('vật 1 frame: rổ Nghi rác, không tick', single && single.checked === false && single.bucket === 'suspected_noise' && single.frames.length === 1, single);
  check('xong: không còn nhớ phiên', !(store.lidarSess || {})[7]);
  // 4) lỗi hết giờ giữa chừng -> nút tiếp tục; backend khởi động lại (404) -> chạy lại từ đầu, báo rõ
  sess.judged = 0; sess.final = false; env.failNextLlm = true;
  await fctx.lidarTrackSession(false);
  check('hết giờ ở Pha 3: tạm dừng kèm lỗi', env.S.lidarSession && env.S.lidarSession.paused && /5 phút/.test(env.S.lidarSession.error), env.S.lidarSession);
  sess.gone.add(env.S.lidarSession.sid); sess.frames.clear(); calls.length = 0;
  await fctx.lidarTrackSession(true);
  check('phiên mất trên backend: chạy lại từ đầu', calls.some((c) => c.endsWith('/init')) && (env.S.trackMeta.warnings || []).some((w) => w.includes('khởi động lại')), calls);
}

// --- 0.9.11: track -> cuboid từng frame (ghi dạng shape) ---
vm.runInContext(sourceOf('tracksToShapes'), ctx, { filename: 'tracksToShapes' });
const P = (x) => [x, 0, -1, 0, 0, 0, 4.4, 1.8, 1.5, 0, 0, 0, 0, 0, 0, 0];
const tr = [
  { label_id: 1, checked: true, frames: [{ frame: 0, points: P(10), seen: true }, { frame: 1, points: P(11), seen: false }, { frame: 2, points: P(12), seen: true }] },
  { label_id: 2, checked: false, frames: [{ frame: 0, points: P(-5), seen: true }] },
  { label_id: 1, checked: true, single: true, frames: [{ frame: 3, points: P(20), seen: true }] },
];
const noHidden = ctx.tracksToShapes(tr, [], false);
check('shape: bỏ frame nội suy khi không chọn', noHidden.shapes.length === 3 && noHidden.hidden === 1, noHidden);
check('shape: track bỏ tick không ghi', !noHidden.shapes.some((s) => s.track.label_id === 2));
check('shape: vật 1 frame vẫn ghi được', noHidden.shapes.some((s) => s.frame === 3));
check('shape: 16 số mỗi cuboid', noHidden.shapes.every((s) => s.points.length === 16));
const withHidden = ctx.tracksToShapes(tr, [], true);
check('shape: ghi cả frame nội suy, đánh occluded', withHidden.shapes.length === 4 && withHidden.shapes.find((s) => s.frame === 1).occluded === true);
const dedup = ctx.tracksToShapes(tr, [{ frame: 0, label_id: 1, points: P(10.4) }, { frame: 2, label_id: 9, points: P(12) }], false);
check('shape: bỏ cuboid trùng (cùng label, < 1 m)', dedup.dup === 1 && dedup.shapes.length === 2 && !dedup.shapes.some((s) => s.frame === 0), dedup);

// --- 0.9.15: chép thuộc tính bạn đã chốt ở frame trước sang cùng vật ---
{
  const c2 = { console, cfg: {}, S: { jobId: 7 }, store: {}, normName: (x) => String(x).trim().toLowerCase().replace(/[\s_-]+/g, ' ') };
  c2.GM_getValue = (k, d) => (k in c2.store ? c2.store[k] : d);
  c2.GM_setValue = (k, v) => { c2.store[k] = v; };
  const LABELS = [{ id: 1, name: 'child_seat', attributes: [
    { id: 11, name: 'seat', values: ['driver', 'passenger', 'rear_left', 'rear_right'], default_value: 'driver' },
    { id: 12, name: 'occupied', values: ['unknown', 'occupied', 'empty'], default_value: 'unknown' },
    { id: 13, name: 'gaze_zone', values: ['road', 'phone'], default_value: 'road' }] }];
  c2.labelById = (id) => LABELS.find((l) => l.id === id);
  vm.createContext(c2);
  vm.runInContext(src.match(/const STABLE_ATTR_KINDS = [^\n]+/)[0].replace('const ', 'var '), c2);
  for (const n of ['attrNamed', 'boxIou', 'ptsBox', 'unsureNames', 'rememberUnsure', 'confirmedAt', 'propagateAttrs']) {
    vm.runInContext(sourceOf(n), c2, { filename: n });
  }
  // frame 4: tool ghi ghế; bạn sửa seat, để nguyên occupied đang "cần xem"
  const w = { label_id: 1, bbox: [100, 100, 200, 300], toolAttrs: { seat: 'rear_left', occupied: 'occupied' },
    attributes: { seat: 'rear_right', occupied: 'occupied' }, review_attributes: ['occupied'] };
  check('copy: mục cần xem bạn để nguyên = chưa xem', JSON.stringify(c2.unsureNames(w)) === '["occupied","gaze_zone"]', c2.unsureNames(w));
  c2.rememberUnsure([w], [{ id: 55 }]);
  const A = (seat, occ, gaze) => [{ spec_id: 11, value: seat }, { spec_id: 12, value: occ }, { spec_id: 13, value: gaze }];
  const ann = { shapes: [
    { id: 55, frame: 4, label_id: 1, type: 'rectangle', points: [100, 100, 200, 300], attributes: A('rear_right', 'occupied', 'phone') },
    { id: 56, frame: 4, label_id: 1, type: 'rectangle', points: [400, 100, 500, 300], attributes: A('driver', 'empty', 'phone') }], tracks: [] };
  const kinds = { seat: 'seat', occupied: 'occupied', 'gaze zone': 'gaze' };
  const p1 = { label_id: 1, bbox: [102, 100, 202, 300], attr_kind: kinds, attributes: { seat: 'passenger' }, review_attributes: ['seat'] };
  const p2 = { label_id: 1, bbox: [400, 102, 500, 300], attr_kind: kinds, attributes: {} };
  const p3 = { label_id: 1, bbox: [800, 100, 900, 300], attr_kind: kinds, attributes: {} };
  const r = c2.propagateAttrs([p1, p2, p3], ann, 5);
  check('copy: giá trị bạn sửa được chép, hết "cần xem"', p1.attributes.seat === 'rear_right' && p1.attr_source.seat === 'chép từ frame 4'
    && p1.attr_how.seat === 'copied' && !p1.review_attributes.includes('seat'), p1);
  check('copy: không chép mục bạn chưa xem', p1.attributes.occupied === undefined, p1.attributes);
  check('copy: không chép giá trị mặc định của task (nhãn tự làm)', p2.attributes.seat === undefined && p2.attributes.occupied === 'empty', p2.attributes);
  check('copy: không chép thuộc tính đổi liên tục (hướng nhìn)', p1.attributes['gaze zone'] === undefined && p2.attributes['gaze zone'] === undefined);
  check('copy: vật mới (không ghép được) giữ nguyên', Object.keys(p3.attributes).length === 0);
  check('copy: đếm đúng', r && r.n === 2 && r.frame === 4, r);
  // Rà frame: giá trị đã chốt ở frame trước thắng giá trị đo / học
  vm.runInContext(sourceOf('reviewCopy'), c2, { filename: 'reviewCopy' });
  const shapes6 = [{ id: 70, label_id: 1, points: [100, 100, 200, 300], attributes: { seat: 'rear_right' } },
    { id: 71, label_id: 1, points: [400, 100, 500, 300], attributes: { seat: 'driver', occupied: 'unknown' } }];
  const res6 = { kinds: { 70: { kind: kinds, bbox: [100, 100, 200, 300] }, 71: { kind: kinds, bbox: [400, 100, 500, 300] } },
    changes: [{ id: 70, label_id: 1, label_name: 'child_seat', attrs: [{ name: 'seat', old: 'rear_right', new: 'passenger', how: 'measured' }] }] };
  const ch6 = c2.reviewCopy(res6, shapes6, ann, 6);
  check('rà: đo ảnh muốn đổi giá trị bạn đã chốt ở frame trước -> bỏ đề xuất', !ch6.some((c) => c.id === 70), ch6);
  const c71 = ch6.find((c) => c.id === 71);
  check('rà: chép giá trị đã chốt (occupied) sang nhãn cùng vật', c71 && c71.attrs.length === 1 && c71.attrs[0].name === 'occupied'
    && c71.attrs[0].new === 'empty' && c71.attrs[0].how === 'copied', ch6);
  check('copy: quá 5 frame thì thôi', c2.propagateAttrs([{ label_id: 1, bbox: [100, 100, 200, 300], attr_kind: kinds, attributes: {} }], ann, 10) === null);
}

sessionFlow().then(() => {
  console.log(`\n== userscript 3D logic: ${pass} pass, ${fail} fail ==`);
  process.exit(fail ? 1 : 0);
}).catch((e) => { console.log('FAIL sessionFlow', e && e.stack); process.exit(1); });
