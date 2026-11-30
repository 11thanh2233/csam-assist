// ==UserScript==
// @name         Label Assist 3D tools
// @namespace    label-assist-3d-tools
// @version      0.9.13
// @description  Công cụ cho job 3D: cỡ / màu điểm, vòng khoảng cách, khoá chọn, xoay cuboid, kéo cạnh, đặt xuống đất, copy sang frame khác.
// @match        https://cvat.edufun.ai/*
// @match        https://app.cvat.ai/*
// @match        http://localhost/*
// @match        http://127.0.0.1/*
// @include      /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\]|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?\/.*$/
// @run-at       document-idle
// @noframes
// @grant        none
// ==/UserScript==

/*
 * Công cụ thao tác cho job 3D (0.9.13), gộp từ ba extension đã được tác giả đồng ý cho dùng:
 *   - "CVAT 3D helpers" 1.2.0: cỡ / độ sáng điểm, chỉ giữ điểm quanh cuboid, đặt cuboid xuống đất, copy cuboid sang frame,
 *     tô tên camera đang nhìn, chế độ bay;
 *   - "CVAT Annotator Toolbar" (phần 3D): điểm trắng, vòng bán kính, khoá chọn khi rê chuột, xoay hướng cuboid, đổi shape <-> track;
 *   - "CVAT 3D Tools" 1.1.11: tô màu theo độ cao, kéo cạnh cuboid ở Top/Side/Front, cuboid mới tự đặt xuống đất.
 * Không lấy: "Lên backlog" (cần server + repo riêng), điểm hình trái tim, lưới mặt đất, chiếu cuboid lên ảnh theo bộ hiệu chỉnh
 * cài cứng của một bộ dữ liệu.
 * Chạy TRONG TRANG (@grant none) vì phải đọc store Redux / three.js của trang. Chỉ đổi cách hiển thị trên máy bạn, trừ các nút
 * sửa cuboid (xoay, kéo cạnh, đặt xuống đất, đổi loại, copy): những nút đó sửa annotation như thao tác tay, Ctrl+Z để hoàn tác.
 */
(function labelAssist3dTools() {
  'use strict';
  if (window.__la3dTools) return;
  window.__la3dTools = true;

  // <i18n-catalog> phần này do scripts/i18n_build.py sinh, đừng sửa tay
  const I18N_DATA = {"codes":{},"strings":{" (bỏ qua {0} keyframe khoá)":" (skipped {0} locked keyframes)","Bay: chuột nhìn · WASD · Q/E · Shift · Z/Esc thoát":"Fly: mouse to look · WASD · Q/E · Shift · Z/Esc to exit","Bán kính (m), cách nhau bằng dấu phẩy":"Radii (m), comma-separated","Chuột nhìn, WASD đi, Q/E lên xuống, Shift nhanh, Z/Esc thoát":"Mouse to look, WASD to move, Q/E down/up, Shift faster, Z/Esc to exit","Chưa chọn cuboid.":"No cuboid selected.","Chưa chọn cuboid: bấm vào cuboid (hoặc chọn ở danh sách bên phải)":"No cuboid selected: click a cuboid (or pick one in the list on the right)","Chưa vào job 3D":"Not in a 3D job","Chế độ bay (Z)":"Fly mode (Z)","Chỉ giữ điểm quanh cuboid":"Only points around cuboid","Chỉ giữ điểm quanh cuboid #{0}":"Showing only points around cuboid #{0}","Chọn cuboid (bấm vào nó) rồi bấm nút.":"Select a cuboid (click it), then press a button.","Copy mọi cuboid sang frame…":"Copy all cuboids to frame…","Copy {0} cuboid từ frame {1} sang frame:":"Copy {0} cuboids from frame {1} to frame:","Cuboid mới tự đặt xuống đất":"New cuboids snap to the ground","Cuboid đang khoá (lock): mở khoá rồi làm lại":"The cuboid is locked: unlock it and try again","Công cụ 3D":"3D tools","Cỡ / độ sáng: dùng nút Point cloud có sẵn của trang (trên khung Perspective).":"Size / brightness: use the site's own Point cloud button (above the Perspective view).","Cỡ điểm ":"Point size ","Frame này không có cuboid.":"This frame has no cuboids.","Frame đích không hợp lệ.":"Invalid target frame.","Giữ label, thuộc tính, vị trí; Ctrl+Z để hoàn tác":"Keeps label, attributes, position; Ctrl+Z to undo","Hiện tất cả điểm":"Show all points","Khoá chọn khi rê chuột":"Keep selection while hovering","Không tìm thấy cuboid ở frame này":"Cuboid not found on this frame","Không tìm thấy mặt đất.":"Ground not found.","Không đọc được các keyframe của track":"Could not read the track's keyframes","Kéo cạnh cuboid ở Top/Side/Front":"Drag cuboid edges in Top/Side/Front","Lỗi: {0}":"Error: {0}","Màu gốc":"Original colors","Màu theo độ cao":"Color by height","Màu điểm":"Point color","Thu nhỏ":"Minimize","Track đang outside ở frame này: chuyển tới frame track còn hiện rồi làm lại":"The track is outside on this frame: go to a frame where it is visible and try again","Vòng khoảng cách":"Distance rings","Xoay Perspective nhìn về phía đầu xe rồi bấm: tô đúng tên camera đang nhìn":"Turn the Perspective view toward the vehicle front, then press: the camera you look through gets highlighted","Xoay cả track (mọi keyframe)":"Rotate the whole track (all keyframes)","Điểm trắng":"White points","Đã copy {0} cuboid sang frame {1} (nhớ lưu).":"Copied {0} cuboids to frame {1} (remember to save).","Đã thoát chế độ bay":"Left fly mode","Đã xoay {0} cho {1} keyframe của track #{2}{3}":"Rotated {0} on {1} keyframes of track #{2}{3}","Đã xoay {0}. Ctrl+Z để hoàn tác":"Rotated {0}. Ctrl+Z to undo","Đã đặt cuboid #{0} xuống đất (z = {1})":"Put cuboid #{0} on the ground (z = {1})","Đã đổi #{0} shape → track #{1}: tua các frame sau để chỉnh khung, đặt outside khi vật ra khỏi tầm nhìn. Ctrl+S để lưu.":"Changed #{0} shape → track #{1}: step through later frames to adjust the box, set outside when the object leaves the view. Ctrl+S to save.","Đã đổi #{0} track → shape #{1}. Ctrl+S để lưu.":"Changed #{0} track → shape #{1}. Ctrl+S to save.","Đầu xe = {0}° (lưu cho trang này).":"Vehicle front = {0}° (saved for this site).","Đặt cuboid xuống mặt đất":"Put cuboid on the ground","Đặt hướng đầu xe = hướng đang nhìn":"Set vehicle front = current view direction","Đổi Shape ↔ Track":"Switch Shape ↔ Track","Đổi đầu cuboid, giữ khung (Alt+R)":"Flip the cuboid heading, keep the box (Alt+R)","Độ sáng ":"Brightness ","Ẩn (hiện lại bằng phím tắt, mặc định Alt+M; đổi ở Cài đặt panel)":"Hide (show again with the shortcut, Alt+M by default; change it in panel Settings)","Ẩn các điểm ở xa cuboid đang chọn (cách 1 m)":"Hide points away from the selected cuboid (1 m margin)"}};
  // Bộ máy dịch dùng chung cho panel và bảng điều khiển của app. Cách khớp giống hệt backend/i18n/__init__.py.
  // makeI18n({strings: {vi: en}, codes: {vi: 'E_...'}}) -> { tr(text), code(text, status), withCode(msg, code) }
  function makeI18n(data) {
    'use strict';
    const VI = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
    const PH = /(?<!\{)\{(\d+)\}(?!\})/g;
    const DEFAULT_CODES = { 400: 'E_BAD_REQUEST', 401: 'E_AUTH', 403: 'E_FORBIDDEN', 404: 'E_NOT_FOUND', 409: 'E_CONFLICT',
      413: 'E_TOO_LARGE', 422: 'E_VALIDATION', 429: 'E_BUSY', 500: 'E_INTERNAL', 503: 'E_UNAVAILABLE' };
    const lit = (s) => s.replace(/\{\{/g, '{').replace(/\}\}/g, '}');
    // khoảng trắng trong mẫu khớp mềm (chữ đã vào trang có thể mất/thêm dấu cách ở đầu, cuối)
    const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s*');
    const wordsOf = (lits) => [...new Set(lits.join(' ').split(/\s+/).filter(Boolean))].sort((x, y) => y.length - x.length);
    const exact = new Map();
    const codes = new Map();
    const templates = [];
    const strings = (data && data.strings) || {};
    const codeOf = (data && data.codes) || {};
    for (const vi of Object.keys(strings)) {
      const en = strings[vi];
      const code = codeOf[vi] || null;
      PH.lastIndex = 0;
      if (PH.test(vi)) {
        const pieces = vi.split(/(?<!\{)\{(\d+)\}(?!\})/);
        const lits = pieces.filter((_, i) => i % 2 === 0).map(lit);
        if (!lits.some((x) => VI.test(x))) continue;
        const idx = pieces.filter((_, i) => i % 2 === 1).map(Number);
        const pattern = lits.map((l, i) => reEsc(l) + (i < lits.length - 1 ? '([\\s\\S]*?)' : '')).join('');
        templates.push({ words: wordsOf(lits), rx: new RegExp('^\\s*' + pattern + '\\s*$'), en, code, idx, nl: vi.includes('\n'), weight: lits.join('').length });
      } else {
        const braces = vi.includes('{{') || vi.includes('}}');
        const key = (braces ? lit(vi) : vi).trim();
        exact.set(key, (braces ? lit(en) : en).trim());
        if (code) codes.set(key, code);
      }
    }
    templates.sort((a, b) => b.weight - a.weight);
    // Mẫu có thẻ HTML: thêm từng đoạn chữ giữa các thẻ, để chữ đã nằm trong trang (từng nút chữ) vẫn dịch được
    const TAG = /<[^>]+>/;
    for (const vi of Object.keys(strings)) {
      if (!vi.includes('<')) continue;
      const a = vi.split(TAG), b = String(strings[vi]).split(TAG);
      if (a.length !== b.length) continue;
      a.forEach((seg, i) => {
        if (!VI.test(seg) || !seg.trim()) return;
        PH.lastIndex = 0;
        if (PH.test(seg)) {                               // đoạn có chỗ biến: thêm thành mẫu
          const pieces = seg.split(/(?<!\{)\{(\d+)\}(?!\})/);
          const lits = pieces.filter((_, j) => j % 2 === 0).map(lit);
          const idx = pieces.filter((_, j) => j % 2 === 1).map(Number);
          const pattern = lits.map((l, j) => reEsc(l) + (j < lits.length - 1 ? '([\\s\\S]*?)' : '')).join('');
          templates.push({ words: wordsOf(lits), rx: new RegExp('^\\s*' + pattern + '\\s*$'), en: b[i].trim(), code: null, idx, nl: seg.includes('\n'), weight: lits.join('').length });
        } else if (!exact.has(lit(seg).trim())) exact.set(lit(seg).trim(), lit(b[i]).trim());
      });
    }
    templates.sort((a, b) => b.weight - a.weight);

    function fill(t, groups, depth) {
      const vals = {};
      let clean = true;
      t.idx.forEach((n, i) => { const v = tr0(groups[i], depth + 1); if (VI.test(v)) clean = false; vals[n] = v; });
      const text = t.en.replace(PH, (m, n) => (n in vals ? vals[n] : m)).replace(/\{\{/g, '{').replace(/\}\}/g, '}');
      return [text, clean];
    }
    const mmemo = new Map(), tmemo = new Map();
    function match(core, depth) {
      if (mmemo.has(core)) return mmemo.get(core);
      const res = matchRaw(core, depth);
      if (mmemo.size > 20000) mmemo.clear();
      mmemo.set(core, res);
      return res;
    }
    function matchRaw(core, depth) {
      if (exact.has(core)) return [exact.get(core), true];
      const low = core.charAt(0).toLowerCase() + core.slice(1);
      if (low !== core && exact.has(low)) { const en = exact.get(low); return [en.charAt(0).toUpperCase() + en.slice(1), true]; }
      let partial = null;
      const multi = core.includes('\n');
      for (const t of templates) {
        if (multi && !t.nl) continue;                   // nhiều dòng: chỉ mẫu nhiều dòng, còn lại tách dòng
        if (!t.words.every((w) => core.includes(w))) continue;   // lọc nhanh: mọi chữ cố định phải có mặt
        const m = t.rx.exec(core);
        if (!m) continue;
        const [text, clean] = fill(t, m.slice(1), depth);
        if (clean) return [text.trim(), true];
        if (partial === null) partial = text.trim();
      }
      return [partial, false];
    }
    const SENT = /(?<=[.!?])\s+/;
    const CLAUSE = /(?<=[:;])\s+/;
    const SUFFIX = /^([\s\S]*?)(\s*(?:<!--[\s\S]*?-->|\*\([^)]*\)\*))$/;
    const VIG = new RegExp(VI.source, 'gi');
    const COMMA = /,\s+/;
    const MD = /^(\s*(?:#{1,6}\s+|[-*]\s+(?:\[[ x]\]\s+)?|>\s?|\d+\.\s+)?)([\s\S]*?)(\s*)$/;
    function tr0(text, depth) {
      if (!text || typeof text !== 'string' || !VI.test(text) || depth > 40) return text;
      if (tmemo.has(text)) return tmemo.get(text);
      const res = tr1(text, depth);
      if (tmemo.size > 20000) tmemo.clear();
      tmemo.set(text, res);
      return res;
    }
    function tr1(text, depth) {
      const lead = text.slice(0, text.length - text.trimStart().length);
      const trail = text.slice(text.trimEnd().length);
      const core0 = text.trim();
      const cm = /^([\s\S]*?)(\s*\(E_[A-Z0-9_]+\))$/.exec(core0);   // giữ nguyên mã lỗi ở cuối: "... (E_GPU_OOM)"
      if (cm && cm[1]) return lead + tr0(cm[1], depth) + cm[2] + trail;
      const core = core0;
      const [hit, clean] = match(core, depth);
      if (clean) return lead + hit + trail;
      let best = hit;
      if (core.includes('\n')) {
        const flat = core.replace(/\s+/g, ' ');            // đoạn văn xuống dòng trong HTML
        const [h2, c2] = match(flat, depth);
        if (c2) return lead + h2 + trail;
      }
      if (core.includes('\n')) return lead + core.split('\n').map((l) => tr0(l, depth + 1)).join('\n') + trail;
      const seg = segment(core, depth);
      if (best === null || count(seg) < count(best)) best = seg;   // khớp một phần hay tách đoạn: lấy bản ít tiếng Việt hơn
      return lead + best + trail;
    }
    const count = (x) => (x.match(VIG) || []).length;
    // Tách ở ranh giới câu/vế, rồi ghép lại đoạn liền nhau dài nhất có trong bộ dịch
    function spans(core, depth) {
      const pieces = core.split(/(?<=[.!?:;])(\s+)/);
      const texts = pieces.filter((_, i) => i % 2 === 0), seps = pieces.filter((_, i) => i % 2 === 1).concat(['']);
      const n = texts.length;
      if (n < 2) return null;
      const out = [];
      let i = 0;
      while (i < n) {
        let j = n;
        for (j = Math.min(n, i + 8); j > i; j--) {     // đoạn ghép tối đa 8 câu/vế
          let cand = '';
          for (let k = i; k < j; k++) cand += texts[k] + (k < j - 1 ? seps[k] : '');
          if (j - i === 1) { out.push(tr0(cand, depth + 1) + seps[j - 1]); break; }
          const [hit, clean] = match(cand.trim(), depth);
          if (clean) { out.push(hit + seps[j - 1]); break; }
        }
        i = j;
      }
      return out.join('');
    }
    // Không khớp nguyên câu: tách theo cấu trúc (đầu dòng Markdown, đuôi chú thích, ô bảng, câu, vế, danh sách, ngoặc)
    function segment(core, depth) {
      const m = MD.exec(core);
      if (m && m[1] && m[2]) return m[1] + tr0(m[2], depth + 1) + m[3];
      const sm = SUFFIX.exec(core);
      if (sm && sm[1].trim()) return tr0(sm[1], depth + 1) + tr0(sm[2], depth + 1);
      if (core.startsWith('|') && core.endsWith('|') && core.split('|').length - 1 >= 3) {
        return '|' + core.slice(1, -1).split('|').map((c) => tr0(c, depth + 1)).join('|') + '|';
      }
      let out = spans(core, depth);
      if (out === null) { const parts = core.split(COMMA); out = parts.length > 1 ? parts.map((p) => tr0(p, depth + 1)).join(', ') : core; }
      if (VI.test(out)) out = out.replace(/\(([^()]*)\)/g, (mm, inner) => { const t = tr0(inner, depth + 1); return '(' + (VI.test(t) ? inner : t) + ')'; });
      return out;
    }
    const cache = new Map();
    function tr(text) {
      if (typeof text !== 'string' || !VI.test(text)) return text;
      if (cache.has(text)) return cache.get(text);
      const out = tr0(text, 0);
      if (cache.size > 5000) cache.clear();
      cache.set(text, out);
      return out;
    }
    function code(text, status) {
      if (typeof text === 'string' && text.trim()) {
        const core = text.trim();
        const tail = /\((E_[A-Z0-9_]+)\)$/.exec(core);   // thông báo đã kèm mã
        if (tail) return tail[1];
        if (codes.has(core)) return codes.get(core);
        for (const t of templates) if (t.code && t.words.every((w) => core.includes(w)) && t.rx.test(core)) return t.code;
        for (const part of core.split(SENT)) if (codes.has(part.trim())) return codes.get(part.trim());
      }
      return DEFAULT_CODES[status || 500] || `E_HTTP_${status}`;
    }
    const withCode = (msg, c) => (c && !String(msg).includes(c) ? `${msg} (${c})` : String(msg));
    return { tr, code, withCode, hasVietnamese: (s) => VI.test(s || '') };
  }
  // </i18n-catalog>
  const I18N = typeof makeI18n === 'function' && typeof I18N_DATA === 'object' ? makeI18n(I18N_DATA) : { tr: (t) => t };
  const tr = (t) => (document.documentElement.dataset.laLang === 'en' ? I18N.tr(t) : t);

  const LS = {
    get(k, d) { try { const v = localStorage.getItem('la3d.' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem('la3d.' + k, JSON.stringify(v)); } catch (e) { /* bộ nhớ trình duyệt đầy */ } },
  };
  const opt = Object.assign({ size: 1, bright: 1, color: 'orig', rings: false, radii: '30,40,50', lock: true, edges: true,
    snapNew: true, allKeys: true }, LS.get('opt', {}));
  const saveOpt = () => LS.set('opt', opt);

  // ---- store Redux của trang (qua cây React gắn ở #root) ----
  let store = null;
  function findStore() {
    if (store && store.getState) return store;
    const root = document.getElementById('root');
    if (!root) return null;
    const key = Object.keys(root).find((k) => k.startsWith('__reactContainer$'));
    const stack = [key ? root[key] : root._reactRootContainer && root._reactRootContainer._internalRoot && root._reactRootContainer._internalRoot.current];
    for (let steps = 0; stack.length && steps < 20000; steps++) {
      const f = stack.pop();
      if (!f) continue;
      const p = f.memoizedProps;
      const cand = p && (p.store || (p.value && p.value.store));
      if (cand && typeof cand.getState === 'function' && typeof cand.dispatch === 'function') { store = cand; return store; }
      if (f.sibling) stack.push(f.sibling);
      if (f.child) stack.push(f.child);
    }
    return null;
  }

  // ---- mặt đất: RANSAC + bình phương tối thiểu, trả hàm z = f(x, y) ----
  function fitGround(arr) {
    const n = Math.floor(arr.length / 3);
    let seed = 1;
    const rnd = (m) => { seed = (seed * 1664525 + 1013904223) % 4294967296; return Math.floor((seed / 4294967296) * m); };
    const s = [];
    for (let i = 0; i < Math.min(4000, n); i++) { const j = (n <= 4000 ? i : rnd(n)) * 3; s.push(arr[j], arr[j + 1], arr[j + 2]); }
    const m = s.length / 3;
    let best = null, bestIn = 0;
    for (let it = 0; it < 200 && m >= 3; it++) {
      const [p, q, r] = [rnd(m) * 3, rnd(m) * 3, rnd(m) * 3];
      const u = [s[q] - s[p], s[q + 1] - s[p + 1], s[q + 2] - s[p + 2]];
      const w = [s[r] - s[p], s[r + 1] - s[p + 1], s[r + 2] - s[p + 2]];
      let [a, b, c] = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
      const len = Math.hypot(a, b, c);
      if (len < 1e-9) continue;
      [a, b, c] = (c < 0 ? [-a, -b, -c] : [a, b, c]).map((x) => x / len);
      if (c < 0.85) continue;
      const d = -(a * s[p] + b * s[p + 1] + c * s[p + 2]);
      let cnt = 0;
      for (let i = 0; i < s.length; i += 3) if (Math.abs(a * s[i] + b * s[i + 1] + c * s[i + 2] + d) <= 0.15) cnt++;
      if (cnt > bestIn) { bestIn = cnt; best = { a, b, c, d }; }
    }
    if (!best) return null;
    let [sxx, sxy, sx, syy, sy, k, sxz, syz, sz] = [0, 0, 0, 0, 0, 0, 0, 0, 0];
    for (let i = 0; i < s.length; i += 3) {
      const [x, y, z] = [s[i], s[i + 1], s[i + 2]];
      if (Math.abs(best.a * x + best.b * y + best.c * z + best.d) > 0.15) continue;
      sxx += x * x; sxy += x * y; sx += x; syy += y * y; sy += y; k++; sxz += x * z; syz += y * z; sz += z;
    }
    const det3 = (q) => q[0] * (q[4] * q[8] - q[5] * q[7]) - q[1] * (q[3] * q[8] - q[5] * q[6]) + q[2] * (q[3] * q[7] - q[4] * q[6]);
    const D = det3([sxx, sxy, sx, sxy, syy, sy, sx, sy, k]);
    if (Math.abs(D) < 1e-9) return (x, y) => -(best.a * x + best.b * y + best.d) / best.c;
    const pp = det3([sxz, sxy, sx, syz, syy, sy, sz, sy, k]) / D;
    const qq = det3([sxx, sxz, sx, sxy, syz, sy, sx, sz, k]) / D;
    const rr = det3([sxx, sxy, sxz, sxy, syy, syz, sx, sy, sz]) / D;
    return (x, y) => pp * x + qq * y + rr;
  }

  // cuboid: [cx, cy, cz, rx, ry, rz(yaw), dài, rộng, cao, ...]. Xoay 180° / ±90° giữ nguyên khung (90° đổi chỗ dài / rộng)
  function rotated(points, delta, wrap) {
    const p = points.slice();
    let a = p[5] + delta;
    if (wrap) { while (a > Math.PI) a -= 2 * Math.PI; while (a <= -Math.PI) a += 2 * Math.PI; }
    p[5] = a;
    if (Math.abs(Math.abs(delta) - Math.PI / 2) < 1e-6) [p[6], p[7]] = [p[7], p[6]];
    return p;
  }

  // màu theo độ cao so với mặt đất (m), bảng màu của "CVAT 3D Tools"
  const HEIGHT_STOPS = [[-0.45, 0x314f9b], [-0.05, 0x5085ef], [0.24, 0x479ff6], [0.58, 0x25d9e9], [1.13, 0x9d87ff],
    [1.9, 0xc58aff], [3.2, 0xffbd69], [6.0, 0xf9e0b9]];
  function heightColors(pos, ground, Color) {
    const stops = HEIGHT_STOPS.map(([hgt, hex]) => [hgt, new Color(hex)]);
    const out = new Float32Array(pos.length);
    for (let o = 0; o < pos.length; o += 3) {
      const rel = pos[o + 2] - ground(pos[o], pos[o + 1]);
      if (!Number.isFinite(rel)) continue;
      const hgt = Math.max(stops[0][0], Math.min(stops[stops.length - 1][0], rel));
      let i = 1;
      while (i < stops.length - 1 && hgt > stops[i][0]) i++;
      const [a, lo] = stops[i - 1], [b, hi] = stops[i];
      const f = (hgt - a) / (b - a);
      out[o] = lo.r + (hi.r - lo.r) * f; out[o + 1] = lo.g + (hi.g - lo.g) * f; out[o + 2] = lo.b + (hi.b - lo.b) * f;
    }
    return out;
  }

  // khoá chọn: chỉ cho "canvas.selected" ngay sau một cú click; loại do rê chuột (đi ngang box khác sang Top/Side/Front) bị chặn
  let clickAt = -1e9;
  window.addEventListener('click', (e) => { if (e.target && e.target.tagName === 'CANVAS') clickAt = performance.now(); }, true);
  window.addEventListener('pointerdown', (e) => { if (e.target && e.target.tagName === 'CANVAS') clickAt = performance.now(); }, true);
  window.addEventListener('canvas.selected', (e) => {
    if (!active || !opt.lock || performance.now() - clickAt < 400) return;
    e.stopImmediatePropagation();
  }, true);

  let active = null;
  function start() {
    const st = findStore();
    const canvas = st && st.getState().annotation && st.getState().annotation.canvas && st.getState().annotation.canvas.instance;
    const view = canvas && canvas.view;
    if (!view || !view.views || !view.views.perspective || !view.views.perspective.renderer) return null;
    const P = view.views.perspective;
    const V3 = P.camera.position.constructor;
    const cleanups = [];
    const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); cleanups.push(() => t.removeEventListener(ev, fn, o)); };
    const clouds = () => Object.values(view.views).flatMap((v) => (v && v.scene ? v.scene.children.filter((c) => c.isPoints && !c.userData.la3dRing) : []));
    const mainCloud = () => P.scene.children.find((c) => c.isPoints && !c.userData.la3dRing);
    const activeID = () => { const id = view.model.data.activeElement && view.model.data.activeElement.clientID; return id === null || id === undefined ? null : +id; };
    const stateOf = (id) => view.model.objects.find((s) => s.clientID === id);
    const edit = (state, points) => P.renderer.domElement.dispatchEvent(new CustomEvent('canvas.edited', { detail: { state, points } }));
    const grounds = new WeakMap();
    const groundOf = (cloud) => {
      if (!cloud) return null;
      if (!grounds.has(cloud.geometry)) grounds.set(cloud.geometry, fitGround(cloud.geometry.getAttribute('position').array));
      return grounds.get(cloud.geometry);
    };

    // ---- bảng nổi ----
    const el = (tag, attrs, ...kids) => {
      const n = document.createElement(tag);
      for (const [k, v] of Object.entries(attrs || {})) {
        if (k === 'text') n.textContent = tr(v); else if (k === 'title') n.title = tr(v);
        else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (v !== false && v !== undefined) n.setAttribute(k, v === true ? '' : v);
      }
      for (const c of kids) if (c) n.append(typeof c === 'string' ? tr(c) : c);
      return n;
    };
    const panel = el('div', { class: 'la3d' });
    const style = el('style', {});
    style.textContent = '.la3d{position:fixed;z-index:9998;top:70px;right:340px;width:236px;padding:8px 10px;border-radius:8px;background:#162333;'
      + 'color:#edf5ff;font:12px/1.45 system-ui,sans-serif;box-shadow:0 2px 10px #0006}.la3d button{font:inherit;padding:3px 6px;border-radius:5px;'
      + 'border:1px solid #3a5372;background:#203247;color:#edf5ff;cursor:pointer}.la3d button:hover{background:#2b4563}.la3d .g{display:grid;gap:4px;margin-top:6px}'
      + '.la3d .r{display:flex;gap:4px;align-items:center}.la3d .r>*{flex:1}.la3d label{display:flex;gap:6px;align-items:center}.la3d input[type=range]{width:100%}'
      + '.la3d .mut{color:#aebfd4}.la3d input[type=text],.la3d select{font:inherit;background:#0f1a26;color:#edf5ff;border:1px solid #3a5372;border-radius:4px}'
      + '.la3d[hidden],.la3d [hidden]{display:none!important}.la3d-facing{background:#0958d9!important}.la3d-facing span{color:#fff!important}';
    const status = el('div', { class: 'mut', style: 'margin-top:6px', text: 'Chọn cuboid (bấm vào nó) rồi bấm nút.' });
    const toast = (msg) => { status.textContent = tr(msg); };
    const btn = (text, title, fn) => el('button', { type: 'button', text, title, onclick: fn });
    const check = (text, key, after) => el('label', {}, el('input', { type: 'checkbox', checked: !!opt[key],
      onchange: (e) => { opt[key] = e.target.checked; saveOpt(); if (after) after(); } }), text);
    const sizeVal = el('span', { text: `${Math.round(opt.size * 100)}%` });
    const brightVal = el('span', { text: `${Math.round(opt.bright * 100)}%` });
    const sliders = el('div', {},
      el('div', {}, 'Cỡ điểm ', sizeVal),
      el('input', { type: 'range', min: '0.5', max: '5', step: '0.1', value: String(opt.size),
        oninput: (e) => { opt.size = +e.target.value; sizeVal.textContent = `${Math.round(opt.size * 100)}%`; saveOpt(); applyPoints(); } }),
      el('div', {}, 'Độ sáng ', brightVal),
      el('input', { type: 'range', min: '0.5', max: '3', step: '0.1', value: String(opt.bright),
        oninput: (e) => { opt.bright = +e.target.value; brightVal.textContent = `${Math.round(opt.bright * 100)}%`; saveOpt(); applyPoints(); } }));
    const siteNote = el('div', { class: 'mut', text: 'Cỡ / độ sáng: dùng nút Point cloud có sẵn của trang (trên khung Perspective).' });
    const colorSel = el('select', { onchange: (e) => { opt.color = e.target.value; saveOpt(); applyPoints(); } },
      el('option', { value: 'orig', text: 'Màu gốc' }), el('option', { value: 'white', text: 'Điểm trắng' }),
      el('option', { value: 'height', text: 'Màu theo độ cao' }));
    colorSel.value = opt.color;
    const radii = el('input', { type: 'text', value: opt.radii, style: 'width:80px', title: 'Bán kính (m), cách nhau bằng dấu phẩy',
      onchange: (e) => { opt.radii = e.target.value; saveOpt(); applyPoints(); } });
    const isoBtn = btn('Chỉ giữ điểm quanh cuboid', 'Ẩn các điểm ở xa cuboid đang chọn (cách 1 m)', () => toggleIsolate());
    const flyBtn = btn('Chế độ bay (Z)', 'Chuột nhìn, WASD đi, Q/E lên xuống, Shift nhanh, Z/Esc thoát', () => setFly(!fly.on));
    const body = el('div', {},
      sliders, siteNote,
      el('div', { class: 'r', style: 'margin-top:4px' }, el('span', { text: 'Màu điểm' }), colorSel),
      el('div', { class: 'r' }, check('Vòng khoảng cách', 'rings', () => applyPoints()), radii),
      check('Khoá chọn khi rê chuột', 'lock'),
      check('Kéo cạnh cuboid ở Top/Side/Front', 'edges'),
      check('Cuboid mới tự đặt xuống đất', 'snapNew'),
      el('div', { class: 'g' },
        el('div', { class: 'r' }, btn('↻ 180°', 'Đổi đầu cuboid, giữ khung (Alt+R)', () => rotate(Math.PI)),
          btn('+90°', 'Alt+T', () => rotate(Math.PI / 2)), btn('−90°', 'Alt+Shift+T', () => rotate(-Math.PI / 2))),
        check('Xoay cả track (mọi keyframe)', 'allKeys'),
        btn('Đặt cuboid xuống mặt đất', '', () => toGround()),
        btn('Đổi Shape ↔ Track', 'Giữ label, thuộc tính, vị trí; Ctrl+Z để hoàn tác', () => convertType()),
        isoBtn,
        btn('Copy mọi cuboid sang frame…', '', () => copyCuboids()),
        flyBtn,
        btn('Đặt hướng đầu xe = hướng đang nhìn', 'Xoay Perspective nhìn về phía đầu xe rồi bấm: tô đúng tên camera đang nhìn', () => setFront())),
      status);
    const minBtn = btn('–', 'Thu nhỏ', () => { saved.min = !saved.min; body.hidden = saved.min; minBtn.textContent = saved.min ? '+' : '–'; LS.set('panel', saved); });
    const head = el('div', { style: 'display:flex;gap:4px;align-items:center;cursor:move;user-select:none' },
      el('b', { style: 'flex:1', text: 'Công cụ 3D' }), minBtn, btn('×', 'Ẩn (hiện lại bằng phím tắt, mặc định Alt+M; đổi ở Cài đặt panel)', () => toggle(true)));
    // 0.9.14: ẩn / hiện như Alt+P của panel: chỉ ẩn bảng, các chức năng (màu điểm, khoá chọn...) vẫn chạy
    const toggle = (hide) => { panel.hidden = hide === undefined ? !panel.hidden : hide; LS.set('hidden', panel.hidden); };
    on(document, 'la3d-toggle', () => toggle());
    panel.append(head, body);
    document.head.appendChild(style);
    document.body.appendChild(panel);
    cleanups.push(() => { panel.remove(); style.remove(); });
    const saved = LS.get('panel', {});
    body.hidden = !!saved.min; minBtn.textContent = saved.min ? '+' : '–';
    panel.hidden = !!LS.get('hidden', false);
    if (saved.left !== undefined) Object.assign(panel.style, { left: `${saved.left}px`, top: `${saved.top}px`, right: 'auto' });
    on(head, 'pointerdown', (e) => {
      if (e.target.closest('button')) return;
      const box = panel.getBoundingClientRect();
      const dx = e.clientX - box.left, dy = e.clientY - box.top;
      head.setPointerCapture(e.pointerId);
      const move = (ev) => {
        saved.left = Math.min(Math.max(0, ev.clientX - dx), innerWidth - 40);
        saved.top = Math.min(Math.max(0, ev.clientY - dy), innerHeight - 20);
        Object.assign(panel.style, { left: `${saved.left}px`, top: `${saved.top}px`, right: 'auto' });
      };
      head.addEventListener('pointermove', move);
      head.addEventListener('pointerup', () => { head.removeEventListener('pointermove', move); LS.set('panel', saved); }, { once: true });
    });

    // ---- điểm: cỡ, độ sáng, màu, vòng bán kính ----
    const siteControls = () => !!document.querySelector('.cvat-image-adjust-points-trigger');
    function rings(points) {
      const want = opt.rings ? String(opt.radii).split(',').map(Number).filter((r) => r > 0 && r <= 500).sort((a, b) => a - b) : [];
      const key = want.join(',');
      const old = points.children.filter((c) => c.userData.la3dRing);
      if (old.length && old[0].userData.la3dRing === key) return;
      for (const c of old) { points.remove(c); c.geometry.dispose(); c.material.dispose(); }
      if (!want.length) return;
      const pos = points.geometry.getAttribute('position');
      if (!pos || !pos.count) return;
      const g = groundOf(points);
      const z0 = g ? g(0, 0) : 0;
      const Pts = points.constructor, Geo = points.geometry.constructor, Attr = pos.constructor, Mat = [].concat(points.material)[0].constructor;
      const colors = [0x2fbf71, 0xff8a3d, 0xe5484d, 0x8b5cf6];          // xanh lá < cam < đỏ < tím
      want.forEach((r, k) => {
        const n = Math.ceil((2 * Math.PI * r) / 0.1);
        const arr = new Float32Array(n * 3);
        for (let i = 0; i < n; i++) { const a = (2 * Math.PI * i) / n; arr[3 * i] = r * Math.cos(a); arr[3 * i + 1] = r * Math.sin(a); arr[3 * i + 2] = z0; }
        const geo = new Geo();
        geo.setAttribute('position', new Attr(arr, 3));
        const ring = new Pts(geo, new Mat({ size: 2, sizeAttenuation: false, color: colors[Math.min(k, colors.length - 1)] }));
        ring.userData.la3dRing = key;
        ring.raycast = () => {};                                           // bấm chọn không trúng vòng
        points.add(ring);
      });
    }
    function paint(cloud) {
      const m = cloud.material, geo = cloud.geometry;
      if (!m || !m.color) return;
      const site = siteControls();
      if (!m.userData.la3d) m.userData.la3d = { size: m.size, color: m.color.getHex(), vc: m.vertexColors };
      const orig = m.userData.la3d;
      if (!site) m.size = orig.size * opt.size;
      const colorAttr = geo.getAttribute('color');
      const wantHeight = opt.color === 'height';
      if (wantHeight && geo.userData.la3dColor !== 'height') {
        const g = groundOf(cloud);
        if (g) {
          const pos = geo.getAttribute('position');
          const arr = heightColors(pos.array, g, m.color.constructor);
          if (colorAttr) { if (!geo.userData.la3dOrig) geo.userData.la3dOrig = colorAttr.array.slice(); colorAttr.array.set(arr); colorAttr.needsUpdate = true; }
          else geo.setAttribute('color', new pos.constructor(arr, 3));
          geo.userData.la3dColor = 'height';
        }
      } else if (!wantHeight && geo.userData.la3dColor === 'height') {
        if (geo.userData.la3dOrig && colorAttr) { colorAttr.array.set(geo.userData.la3dOrig); colorAttr.needsUpdate = true; } else geo.deleteAttribute('color');
        delete geo.userData.la3dColor;
      }
      const vc = opt.color === 'white' ? false : (wantHeight && geo.userData.la3dColor === 'height' ? true : orig.vc);
      if (m.vertexColors !== vc) { m.vertexColors = vc; m.needsUpdate = true; }
      if (opt.color === 'white' || !site) {
        m.color.setHex(opt.color === 'white' ? 0xffffff : orig.color);
        if (!site) m.color.multiplyScalar(opt.bright);
      }
    }
    function restorePoints() {
      for (const cloud of clouds()) {
        const m = cloud.material, geo = cloud.geometry, o = m && m.userData.la3d;
        if (geo.userData.la3dColor === 'height') { opt.color = 'orig'; paint(cloud); }
        if (o) { m.size = o.size; m.color.setHex(o.color); if (m.vertexColors !== o.vc) { m.vertexColors = o.vc; m.needsUpdate = true; } delete m.userData.la3d; }
        for (const c of cloud.children.filter((x) => x.userData.la3dRing)) { cloud.remove(c); c.geometry.dispose(); c.material.dispose(); }
      }
      opt.color = colorSel.value;
    }
    function applyPoints() {
      const site = siteControls();
      sliders.hidden = site; siteNote.hidden = !site;
      for (const cloud of clouds()) { paint(cloud); rings(cloud); }
    }

    // ---- chỉ giữ điểm quanh cuboid đang chọn ----
    let isolated = null, isolatedKey = '';
    function updateIsolation() {
      const cloud = mainCloud();
      if (!cloud) return;
      const obj = isolated === null ? null : view.drawnObjects && view.drawnObjects[isolated];
      const mesh = obj && obj.cuboid && obj.cuboid.perspective;
      if (!mesh) { if (cloud.geometry.index) cloud.geometry.setIndex(null); isolatedKey = ''; return; }
      const key = cloud.geometry.uuid + mesh.matrixWorld.elements.join();
      if (key === isolatedKey && cloud.geometry.index) return;
      isolatedKey = key;
      const inv = mesh.matrixWorld.clone().invert().multiply(cloud.matrixWorld);
      const lim = [0.5 + 1 / mesh.scale.x, 0.5 + 1 / mesh.scale.y, 0.5 + 1 / mesh.scale.z];
      const pos = cloud.geometry.getAttribute('position');
      const v = new V3();
      const idx = [];
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(inv);
        if (Math.abs(v.x) <= lim[0] && Math.abs(v.y) <= lim[1] && Math.abs(v.z) <= lim[2]) idx.push(i);
      }
      cloud.geometry.setIndex(idx);
    }
    function toggleIsolate() {
      if (isolated !== null) { isolated = null; isoBtn.textContent = tr('Chỉ giữ điểm quanh cuboid'); toast('Hiện tất cả điểm'); return; }
      const id = activeID();
      if (id === null) { toast('Chưa chọn cuboid.'); return; }
      isolated = id;
      isoBtn.textContent = tr('Hiện tất cả điểm');
      toast(`Chỉ giữ điểm quanh cuboid #${id}`);
    }

    // ---- đặt cuboid xuống đất ----
    function toGround() {
      const id = activeID();
      const state = id === null ? null : stateOf(id);
      const g = groundOf(mainCloud());
      if (!state) { toast('Chưa chọn cuboid.'); return; }
      if (!g) { toast('Không tìm thấy mặt đất.'); return; }
      const pts = [...state.points];
      pts[2] = g(pts[0], pts[1]) + pts[8] / 2;
      edit(state, pts);
      toast(`Đã đặt cuboid #${id} xuống đất (z = ${pts[2].toFixed(2)})`);
    }
    // cuboid mới vẽ: tự đặt đáy xuống mặt đất (cả khung nháp lúc đang vẽ)
    const snapNew = (event) => {
      const state = event.detail && event.detail.state;
      const g = groundOf(mainCloud());
      if (!opt.snapNew || !g || !state || state.shapeType !== 'cuboid' || state.label) return;
      const p = state.points;
      if (p && p[8] > 0 && Number.isFinite(p[8])) p[2] = g(p[0], p[1]) + p[8] / 2;
    };
    on(P.renderer.domElement, 'canvas.drawn', snapNew, true);
    const origRay = view.renderRayCaster;
    if (typeof origRay === 'function') {
      view.renderRayCaster = function renderRayCaster(...args) {
        origRay.apply(this, args);
        const draw = view.model && view.model.data && view.model.data.drawData;
        if (!opt.snapNew || !draw || !draw.enabled || draw.initialState || Number.isInteger(draw.redraw)) return;
        const draft = view.cube && view.cube.perspective;
        const g = groundOf(mainCloud());
        if (draft && draft.name === 'drawTemplate' && g) draft.position.z = g(draft.position.x, draft.position.y) + draft.scale.z / 2;
      };
      cleanups.push(() => { view.renderRayCaster = origRay; });
    }

    // ---- xoay hướng cuboid / đổi shape <-> track (qua cvat-core của trang) ----
    let busy = false;
    function ctx() {
      const ann = st.getState().annotation;
      const id = ann.annotations && ann.annotations.activatedStateID;
      const states = (ann.annotations && ann.annotations.states) || [];
      return { job: ann.job && ann.job.instance, frame: ann.player && ann.player.frame ? ann.player.frame.number : null,
        state: id == null ? null : states.find((x) => x.clientID === id) || null };
    }
    const isCuboid = (s) => !!s && String(s.shapeType).toLowerCase() === 'cuboid' && s.points && s.points.length >= 9;
    const isTrack = (s) => !!s && String(s.objectType).toLowerCase() === 'track';
    async function refresh(c) {
      const fresh = (await c.job.annotations.get(c.frame, false, [])) || [];
      let history;
      try { history = await c.job.actions.get(); } catch (e) { /* bản cũ không có lịch sử */ }
      st.dispatch({ type: 'UPDATE_ANNOTATIONS_SUCCESS', payload: { states: fresh, history } });
    }
    async function keyframesOf(job, id, from) {
      const at = async (f) => ((await job.annotations.get(f, true, [])) || []).find((x) => x.clientID === id) || null;
      const cur = await at(from);
      if (!cur || !cur.keyframes) return null;
      const keys = [];
      let f = cur.keyframes.first != null ? cur.keyframes.first : from;
      for (let guard = 0; f != null && guard < 10000; guard++) {
        const s = f === from ? cur : await at(f);
        if (!s) break;
        if (s.keyframe) keys.push(s);
        const next = s.keyframes ? s.keyframes.next : null;
        f = next != null && next > f ? next : null;
      }
      return keys;
    }
    async function guarded(fn) {
      const c = ctx();
      if (busy) return;
      if (!c.job || c.frame == null) { toast('Chưa vào job 3D'); return; }
      if (!isCuboid(c.state)) { toast('Chưa chọn cuboid: bấm vào cuboid (hoặc chọn ở danh sách bên phải)'); return; }
      if (c.state.lock) { toast('Cuboid đang khoá (lock): mở khoá rồi làm lại'); return; }
      busy = true;
      try { await fn(c); } catch (err) { console.error('[Label Assist 3D]', err); toast(`Lỗi: ${err.message}`); } finally { busy = false; }
    }
    const rotate = (delta) => guarded(async (c) => {
      const label = delta > 3 ? '180°' : delta > 0 ? '+90°' : '−90°';
      const id = c.state.clientID;
      if (isTrack(c.state) && opt.allKeys) {
        const keys = await keyframesOf(c.job, id, c.frame);
        if (!keys || !keys.length) { toast('Không đọc được các keyframe của track'); return; }
        let changed = 0, skipped = 0;
        for (const s of keys) {
          if (s.outside) continue;
          if (s.lock) { skipped++; continue; }
          s.points = rotated(s.points, delta, false);            // không chuẩn hoá góc: giữ hiệu số góc giữa các keyframe
          await s.save();
          changed++;
        }
        await refresh(c);
        toast(`Đã xoay ${label} cho ${changed} keyframe của track #${id}` + (skipped ? tr(` (bỏ qua ${skipped} keyframe khoá)`) : ''));
      } else {
        const fresh = ((await c.job.annotations.get(c.frame, false, [])) || []).find((x) => x.clientID === id);
        if (!fresh) { toast('Không tìm thấy cuboid ở frame này'); return; }
        fresh.points = rotated(fresh.points, delta, true);
        await fresh.save();
        await refresh(c);
        toast(`Đã xoay ${label}. Ctrl+Z để hoàn tác`);
      }
    });
    // tạo object mới TRƯỚC, xoá object cũ SAU: lỗi giữa chừng không mất dữ liệu
    const convertType = () => guarded(async (c) => {
      const f = c.frame, oldId = c.state.clientID, toTrack = !isTrack(c.state);
      const cur = ((await c.job.annotations.get(f, true, [])) || []).find((x) => x.clientID === oldId);
      if (!cur) { toast('Không tìm thấy cuboid ở frame này'); return; }
      if (!toTrack && cur.outside) { toast('Track đang outside ở frame này: chuyển tới frame track còn hiện rồi làm lại'); return; }
      const ObjectState = cur.constructor;
      const neo = new ObjectState({ objectType: toTrack ? 'track' : 'shape', shapeType: cur.shapeType, source: 'manual', zOrder: cur.zOrder || 0,
        label: cur.label, points: cur.points.slice(), frame: f, occluded: !!cur.occluded, attributes: Object.assign({}, cur.attributes || {}),
        descriptions: cur.descriptions || [] });
      const [newId] = await c.job.annotations.put([neo]);
      await cur.delete(f, false);
      await refresh(c);
      st.dispatch({ type: 'ACTIVATE_OBJECT', payload: { activatedStateID: newId, activatedElementID: null, activatedAttributeID: null } });
      toast(toTrack ? `Đã đổi #${oldId} shape → track #${newId}: tua các frame sau để chỉnh khung, đặt outside khi vật ra khỏi tầm nhìn. Ctrl+S để lưu.`
        : `Đã đổi #${oldId} track → shape #${newId}. Ctrl+S để lưu.`);
    });

    // ---- copy mọi cuboid của frame này sang frame khác ----
    async function copyCuboids() {
      const ann = st.getState().annotation;
      const job = ann.job.instance;
      const from = ann.player.frame.number;
      const cuboids = ann.annotations.states.filter((s) => s.shapeType === 'cuboid' && !s.outside);
      if (!cuboids.length) { toast('Frame này không có cuboid.'); return; }
      const to = Number(prompt(tr(`Copy ${cuboids.length} cuboid từ frame ${from} sang frame:`), String(from + 1)));
      if (!Number.isInteger(to) || to === from || !ann.job.frameNumbers.includes(to)) { toast('Frame đích không hợp lệ.'); return; }
      const ObjectState = cuboids[0].constructor;
      await job.annotations.put(cuboids.map((s) => new ObjectState({ attributes: s.attributes, points: [...s.points], occluded: s.occluded,
        outside: false, objectType: 'shape', shapeType: 'cuboid', label: s.label, zOrder: s.zOrder, rotation: s.rotation, frame: to,
        elements: [], source: s.source })));
      toast(`Đã copy ${cuboids.length} cuboid sang frame ${to} (nhớ lưu).`);
    }

    // ---- kéo cạnh cuboid ở Top / Side / Front ----
    function pickEdge(mesh, camera, bounds, axes, cx, cy) {
      mesh.updateWorldMatrix(true, false);
      camera.updateWorldMatrix(true, false);
      const local = mesh.position.clone(), world = local.clone();
      const x = cx - bounds.left, y = cy - bounds.top;
      const project = (axis, side, alongAxis, along, depth) => {
        local.setScalar(0).setComponent(axis, side).setComponent(alongAxis, along).setComponent(axes[2], depth);
        world.copy(local).applyMatrix4(mesh.matrixWorld).project(camera);
        return { x: (world.x + 1) * bounds.width / 2, y: (1 - world.y) * bounds.height / 2, z: world.z };
      };
      let best = null;
      for (const [i, axis] of axes.slice(0, 2).entries()) {
        const alongAxis = axes[1 - i];
        for (const depth of [-0.5, 0.5]) {
          for (const side of [-1, 1]) {
            const a = project(axis, side * 0.5, alongAxis, -0.5, depth), b = project(axis, side * 0.5, alongAxis, 0.5, depth);
            if ((a.z < -1 && b.z < -1) || (a.z > 1 && b.z > 1)) continue;
            const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy);
            if (len < 10) continue;
            const along = ((x - a.x) * dx + (y - a.y) * dy) / len, inset = Math.min(12, len * 0.3);
            if (along < inset || along > len - inset) continue;
            const nx = -dy / len, ny = dx / len, dist = Math.abs((x - a.x) * nx + (y - a.y) * ny);
            if (dist > 9 || (best && dist >= best.dist)) continue;
            const opp = project(axis, -side * 0.5, alongAxis, -0.5, depth);
            const ppu = ((a.x - opp.x) * nx + (a.y - opp.y) * ny) / mesh.scale.getComponent(axis);
            if (!Number.isFinite(ppu) || Math.abs(ppu) < 0.01) continue;
            best = { axis, side, nx, ny, ppu, dist };
          }
        }
      }
      return best;
    }
    (function mountEdgeResize() {
      const ctl = new AbortController();
      const listen = { capture: true, signal: ctl.signal };
      const model = view.model;
      const cursors = new Map();
      let drag = null;
      const setCursor = (cv, edge) => {
        if (edge) {
          if (!cursors.has(cv)) cursors.set(cv, cv.style.cursor);
          const dir = Math.round(Math.atan2(edge.ny, edge.nx) / (Math.PI / 4));
          cv.style.cursor = ['ew-resize', 'nwse-resize', 'ns-resize', 'nesw-resize'][(dir + 4) % 4];
        } else if (cursors.has(cv)) { cv.style.cursor = cursors.get(cv); cursors.delete(cv); }
      };
      const findEdge = (cv, camera, axes, ev) => {
        if (!opt.edges || !model || model.mode !== 'idle') return null;
        const cid = model.data.activeElement && model.data.activeElement.clientID;
        if (cid == null) return null;
        const id = Number(cid), object = view.drawnObjects && view.drawnObjects[id];
        const mesh = object && object.cuboid && object.cuboid.perspective;
        if (!mesh || !mesh.visible || object.data.lock || object.data.hidden || object.data.outside) return null;
        const bounds = cv.getBoundingClientRect();
        if (!bounds.width || !bounds.height) return null;
        const edge = pickEdge(mesh, camera, bounds, axes, ev.clientX, ev.clientY);
        return edge && { edge, id, object, mesh };
      };
      const same = (a) => {
        const object = view.drawnObjects && view.drawnObjects[a.id];
        if (model.data.imageID !== a.frame || !object || object.cuboid !== a.cuboid) return false;
        const pts = object.data.points;
        return pts === a.points || (pts && pts.length === a.points.length && pts.every((v, i) => v === a.points[i]));
      };
      const applySize = (a, amount) => {
        const { axis, side } = a.edge;
        const prev = a.scale.getComponent(axis);
        const next = Math.max(Math.min(prev, 0.02), prev + amount);
        const scale = a.scale.clone().setComponent(axis, next);
        const center = a.center.clone().addScaledVector(a.direction, side * (next - prev) / 2);
        a.cuboid.setPosition(center.x, center.y, center.z);
        a.cuboid.setScale(scale.x, scale.y, scale.z);
        if (view.updateResizeHelperPos) view.updateResizeHelperPos();
        if (view.updateRotationHelperPos) view.updateRotationHelperPos();
        return { center, scale, changed: Math.abs(next - prev) > 1e-6 };
      };
      const finish = (commit) => {
        if (!drag) return;
        const a = drag;
        drag = null;
        setCursor(a.canvas, null);
        if (a.canvas.hasPointerCapture(a.pointer)) a.canvas.releasePointerCapture(a.pointer);
        const ok = commit && model.mode === 'edit';
        if (model.mode === 'edit') model.mode = 'idle';
        if (!same(a)) return;
        const state = model.objects && model.objects.find((s) => Number(s.clientID) === a.id);
        if (!ok || !a.latest || !a.latest.changed || !state || state.lock) { if (a.latest) applySize(a, 0); return; }
        const pts = [...state.points];
        pts.splice(0, 3, a.latest.center.x, a.latest.center.y, a.latest.center.z);
        pts.splice(6, 3, a.latest.scale.x, a.latest.scale.y, a.latest.scale.z);
        edit(state, pts);
      };
      for (const [name, axes] of Object.entries({ side: [0, 2, 1], front: [1, 2, 0], top: [0, 1, 2] })) {
        const rv = view.views[name];
        const cv = rv && rv.renderer && rv.renderer.domElement, camera = rv && rv.camera;
        if (!cv || !camera || !camera.isOrthographicCamera) continue;
        cv.addEventListener('pointermove', (ev) => { if (!drag) { const hit = findEdge(cv, camera, axes, ev); setCursor(cv, hit && hit.edge); } }, listen);
        cv.addEventListener('pointerleave', () => { if (!drag) setCursor(cv, null); }, listen);
        cv.addEventListener('wheel', (ev) => { if (drag && drag.canvas === cv) { ev.preventDefault(); ev.stopImmediatePropagation(); } }, Object.assign({ passive: false }, listen));
        cv.addEventListener('pointerdown', (ev) => {
          if (ev.button !== 0 || drag) return;
          const hit = findEdge(cv, camera, axes, ev);
          if (!hit) return;
          ev.preventDefault();
          ev.stopImmediatePropagation();
          const { edge, id, object, mesh } = hit;
          drag = { canvas: cv, edge, id, cuboid: object.cuboid, points: object.data.points, frame: model.data.imageID, pointer: ev.pointerId,
            x: ev.clientX, y: ev.clientY, center: mesh.position.clone(), scale: mesh.scale.clone(),
            direction: mesh.position.clone().setScalar(0).setComponent(edge.axis, 1).applyQuaternion(mesh.quaternion), latest: null };
          model.mode = 'edit';
          setCursor(cv, edge);
          cv.setPointerCapture(ev.pointerId);
        }, listen);
        cv.addEventListener('lostpointercapture', (ev) => { if (drag && ev.pointerId === drag.pointer) finish(false); }, listen);
      }
      window.addEventListener('pointermove', (ev) => {
        if (!drag || ev.pointerId !== drag.pointer) return;
        if (model.mode !== 'edit' || !same(drag)) { finish(false); return; }
        drag.latest = applySize(drag, ((ev.clientX - drag.x) * drag.edge.nx + (ev.clientY - drag.y) * drag.edge.ny) / drag.edge.ppu);
        ev.stopImmediatePropagation();
      }, listen);
      window.addEventListener('pointerup', (ev) => { if (drag && ev.pointerId === drag.pointer) { ev.stopImmediatePropagation(); finish(true); } }, listen);
      window.addEventListener('pointercancel', (ev) => { if (drag && ev.pointerId === drag.pointer) finish(false); }, listen);
      window.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && drag) { ev.preventDefault(); ev.stopImmediatePropagation(); finish(false); } }, listen);
      window.addEventListener('blur', () => finish(false), listen);
      cleanups.push(() => { finish(false); ctl.abort(); for (const cv of cursors.keys()) setCursor(cv, null); });
    })();

    // ---- tô tên camera đang nhìn ----
    // hướng camera (độ) so với đầu xe, +90 = trái. Hai kiểu tên: cam01… và CAM_* (kiểu nuScenes)
    const CAMERAS = { cam01: 0, cam03: 5, cam06: 60, cam07: -60, cam05: 135, cam08: -135, cam09: 180,
      cam_front: 0, cam_front_left: 55, cam_front_right: -55, cam_back_left: 110, cam_back_right: -110, cam_back: 180 };
    const angleDist = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
    const rawYaw = () => {
      const d = P.camera.getWorldDirection(new V3()).add(new V3(0, 1, 0).applyQuaternion(P.camera.quaternion));
      return Math.atan2(d.x, -d.y) * 180 / Math.PI;
    };
    const fronts = LS.get('front', {});
    let lastYaw = null, lastNames = '';
    function setFront() { fronts[location.host] = Math.round(rawYaw()); LS.set('front', fronts); lastYaw = null; toast(`Đầu xe = ${fronts[location.host]}° (lưu cho trang này).`); }
    function updateHighlight() {
      const yaw = Math.round(rawYaw() - (fronts[location.host] || 0));
      const headers = document.querySelectorAll('.cvat-context-image-header');
      const names = [...headers].map((x) => x.textContent).join();
      if (yaw === lastYaw && names === lastNames) return;
      lastYaw = yaw; lastNames = names;
      const nearest = Math.min(...Object.values(CAMERAS).map((a) => angleDist(a, yaw)));
      headers.forEach((x) => {
        const m = x.textContent.match(/cam_[a-z_]+|cam\d{2}/i);
        const id = m && m[0].toLowerCase();
        x.classList.toggle('la3d-facing', !!id && id in CAMERAS && angleDist(CAMERAS[id], yaw) <= nearest + 10);
      });
    }

    // ---- chế độ bay ----
    const fly = { on: false, yaw: 0, pitch: 0, keys: new Set(), last: 0 };
    const MOVE = { KeyW: [1, 0, 0], KeyS: [-1, 0, 0], KeyD: [0, 1, 0], KeyA: [0, -1, 0], KeyE: [0, 0, 1], KeyQ: [0, 0, -1] };
    function setFly(enabled) {
      if (enabled === fly.on) return;
      fly.on = enabled;
      fly.keys.clear();
      if (enabled) {
        const d = P.camera.getWorldDirection(new V3());
        fly.yaw = Math.atan2(d.y, d.x);
        fly.pitch = Math.asin(Math.max(-1, Math.min(1, d.z)));
        fly.last = performance.now();
        P.controls.enabled = false;
        Promise.resolve(P.renderer.domElement.requestPointerLock()).catch(() => {});
        toast('Bay: chuột nhìn · WASD · Q/E · Shift · Z/Esc thoát');
      } else {
        if (document.pointerLockElement) document.exitPointerLock();
        const c = P.camera.position;
        const t = c.clone().addScaledVector(P.camera.getWorldDirection(new V3()), 5);
        P.controls.enabled = true;
        P.controls.setLookAt(c.x, c.y, c.z, t.x, t.y, t.z, false);
        toast('Đã thoát chế độ bay');
      }
    }
    on(window, 'keydown', (e) => {
      const typing = /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.target.isContentEditable;
      if (typing) return;
      if (e.altKey && !e.ctrlKey && !e.metaKey && (e.code === 'KeyR' || e.code === 'KeyT')) {
        e.preventDefault(); e.stopPropagation();
        if (!e.repeat) rotate(e.code === 'KeyR' ? Math.PI : (e.shiftKey ? -Math.PI / 2 : Math.PI / 2));
        return;
      }
      if (!fly.on) {
        if (e.code === 'KeyZ' && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); e.stopImmediatePropagation(); setFly(true); }
        return;
      }
      if (e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      if (e.code === 'KeyZ' || e.code === 'Escape') setFly(false); else fly.keys.add(e.code);
    }, true);
    on(window, 'keyup', (e) => { fly.keys.delete(e.code); if (fly.on) e.stopImmediatePropagation(); }, true);
    on(document, 'mousemove', (e) => {
      if (!fly.on || (!document.pointerLockElement && !(e.buttons & 1))) return;
      fly.yaw -= e.movementX * 0.002;
      fly.pitch = Math.max(-1.5, Math.min(1.5, fly.pitch - e.movementY * 0.002));
    });
    function updateFly() {
      if (!fly.on) return;
      const now = performance.now(), dt = Math.min((now - fly.last) / 1000, 0.1);
      fly.last = now;
      const cam = P.camera;
      const fwd = new V3(Math.cos(fly.pitch) * Math.cos(fly.yaw), Math.cos(fly.pitch) * Math.sin(fly.yaw), Math.sin(fly.pitch));
      const right = new V3().crossVectors(fwd, cam.up).normalize();
      const move = new V3();
      fly.keys.forEach((k) => { const a = MOVE[k]; if (a) move.addScaledVector(fwd, a[0]).addScaledVector(right, a[1]).addScaledVector(cam.up, a[2]); });
      if (move.lengthSq()) cam.position.addScaledVector(move.normalize(), 8 * (fly.keys.has('ShiftLeft') || fly.keys.has('ShiftRight') ? 4 : 1) * dt);
      cam.lookAt(cam.position.clone().add(fwd));
    }

    // ---- vòng lặp: trang tạo đám điểm mới mỗi lần đổi frame ----
    let raf = 0, lastCloud = null, lastSite = null, lastPaint = 0;
    (function loop() {
      const cloud = mainCloud();
      const site = siteControls();
      const now = performance.now();
      if (cloud !== lastCloud || site !== lastSite || now - lastPaint > 500) { lastCloud = cloud; lastSite = site; lastPaint = now; applyPoints(); }
      updateIsolation();
      updateHighlight();
      updateFly();
      raf = requestAnimationFrame(loop);
    }());
    cleanups.push(() => cancelAnimationFrame(raf));

    function destroy() {
      setFly(false);
      isolated = null;
      updateIsolation();
      restorePoints();
      document.querySelectorAll('.la3d-facing').forEach((x) => x.classList.remove('la3d-facing'));
      cleanups.forEach((f) => f());
      if (active && active.destroy === destroy) active = null;
      closed = true;
    }
    return { alive: () => document.contains(P.renderer.domElement), destroy };
  }

  // Trang một trang (SPA): bật khi mở job 3D, gỡ khi rời job. Bấm × thì tắt tới lần tải lại trang.
  let closed = false;
  setInterval(() => {
    if (active && !active.alive()) { active.destroy(); active = null; closed = false; }
    if (!active && !closed && /\/jobs\/\d+/.test(location.pathname)) {   // job 2D: start() trả null ngay (không có view perspective)
      try { active = start(); } catch (err) { console.error('[Label Assist 3D]', err); }
    }
  }, 1000);
  window.__la3dRotated = rotated;      // để test kiểm hàm xoay
}());
