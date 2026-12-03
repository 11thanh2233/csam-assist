/*
 * Bảng điều khiển của bản desktop (desktop/ui/control.html) chạy trong trình duyệt giả với ControlApi thật:
 * máy giả lập đã cài 0.6.0 với PyTorch cũ -> khung "Có gì mới", báo cần cập nhật PyTorch, có bản app mới.
 *   node tests/desktop_control_smoke.cjs
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const assert = require('assert');
const { spawn } = require('child_process');
const { JSDOM, VirtualConsole } = require('jsdom');

// Python của máy đang chạy test: Windows chỉ có 'python' (không có 'python3'), Linux/macOS có 'python3'.
// Đặt biến môi trường PYTHON để dùng trình thông dịch khác (venv, py -3.12...).
const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');

const ROOT = path.resolve(__dirname, '..');
const PORT = 8795;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(fn, what, timeout = 15000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) { /* thử lại */ } await sleep(100); }
  throw new Error('Hết thời gian chờ: ' + what);
}
const apiErrors = [];
async function call(method, args) {
  const r = await fetch(`http://127.0.0.1:${PORT}/`, { method: 'POST', body: JSON.stringify({ method, args }) });
  const out = await r.json();
  if (out && out.__error) { apiErrors.push(method + ': ' + out.__error); throw new Error(method + ': ' + out.__error); }
  return out;
}
process.on('unhandledRejection', (e) => { apiErrors.push(String(e && e.message || e)); });

async function main() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sam3-control-smoke-'));
  const helper = spawn(PY, [path.join(ROOT, 'tests', 'desktop_control_helper.py'), String(PORT), tmp], { cwd: ROOT, stdio: 'inherit' });
  try {
    for (let i = 0; i < 60; i++) { try { await call('status', []); break; } catch (e) { await sleep(200); } }
    const errors = [];
    const vc = new VirtualConsole();
    vc.on('jsdomError', (e) => errors.push(String(e.message || e)));
    const html = fs.readFileSync(path.join(ROOT, 'desktop', 'ui', 'control.html'), 'utf8');
    const dom = new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc, url: 'http://127.0.0.1/' });
    const win = dom.window, doc = win.document;
    win.alert = (m) => errors.push('alert: ' + m);
    win.confirm = () => true;
    win.pywebview = { api: new Proxy({}, { get: (_, name) => (...args) => call(name, args) }) };
    win.dispatchEvent(new win.Event('pywebviewready'));

    // Khung "Có gì mới" (đang lên từ 0.6.0) với mục 0.7.0 của CHANGELOG
    await until(() => !doc.getElementById('newsModal').classList.contains('hidden'), 'khung có gì mới');
    const version = fs.readFileSync(path.join(ROOT, 'backend', '__init__.py'), 'utf8').match(/__version__ = "([^"]+)"/)[1];
    assert.ok(doc.getElementById('newsTitle').textContent.includes(version), 'tiêu đề có bản hiện tại');
    assert.match(doc.getElementById('newsBody').textContent, /Không tải lại thứ đã có/);
    assert.ok(doc.querySelectorAll('#newsBody li').length >= 4, 'danh sách thay đổi được hiện thành mục');
    // 0.9: đóng bằng bấm ra ngoài khung (không phải kéo xuống nút Đã xem)
    doc.getElementById('newsModal').dispatchEvent(new win.MouseEvent('mousedown', { bubbles: true }));
    assert.ok(doc.getElementById('newsModal').classList.contains('hidden'), 'bấm ngoài khung thì đóng');
    await sleep(300);
    assert.strictEqual((await call('whats_new', [])).show, false, 'đã xem thì không hiện lại');

    // Bảng điều khiển: PyTorch cần cập nhật (bản ghim 2.14.1, máy có 2.13.0), có bản app mới
    await until(() => !doc.getElementById('todoBanner').classList.contains('hidden'), 'báo cần cập nhật PyTorch');
    assert.match(doc.getElementById('todoBanner').textContent, /PyTorch 2\.14\.1, máy đang có 2\.13\.0/);
    assert.match(doc.getElementById('comps').textContent, /Có bản mới/);
    // 0.9.6: nhận lại người, độ sâu, pose toàn thân; 0.9.8: RT-DETR (tải), ONNX 2D / 3D (chọn file);
    // 0.9.17: SigLIP 2, SAM-HQ, Mask2Former, Depth Large (tải), UFLDv2, L2CS-Net (chọn file)
    assert.strictEqual(doc.querySelectorAll('#comps .ccard').length, 17, 'mỗi thành phần một thẻ');
    assert.strictEqual([...doc.querySelectorAll('#comps .ccard button')].filter((b) => /Chọn file \.onnx/.test(b.textContent)).length, 3,
      '0.9.8: thẻ ONNX (2D, 3D, 0.9.17: làn UFLDv2) có nút chọn file .onnx (không tải qua bộ cài)');
    assert.strictEqual([...doc.querySelectorAll('#comps .ccard button')].filter((b) => /Chọn file \.pkl/.test(b.textContent)).length, 1,
      '0.9.17: L2CS-Net chọn file .pkl');
    assert.match(doc.getElementById('comps').textContent, /Lọc rác job 3D bằng ảnh camera \(RT-DETR\)/);
    assert.doesNotMatch(doc.getElementById('todoBanner').textContent, /ONNX|onnx|RT-DETR/, 'ONNX / RT-DETR không làm hiện banner cần cập nhật');
    await until(() => /Có bản mới 99\.0\.0/.test(doc.getElementById('updDetail').textContent), 'thông tin bản mới');
    assert.ok(doc.querySelector('#updDetail .notes b'), 'ghi chú bản mới hiện dạng định dạng');
    assert.ok(!doc.getElementById('updBadge').classList.contains('hidden'));
    assert.ok(!doc.getElementById('dot-settings').classList.contains('hidden'), 'chấm báo ở mục Cài đặt khi có bản mới');
    // 0.9: Tổng quan có khối trạng thái backend với số liệu GPU
    assert.match(doc.getElementById('hero').textContent, /Backend đang chạy/);
    assert.match(doc.getElementById('hero').textContent, /SAM 3 trên NVIDIA GeForce RTX 2060/);
    assert.match(doc.getElementById('hero').textContent, /3,0 GB \/ 6,0 GB/);
    assert.match(doc.getElementById('pill').textContent, /Backend đang chạy/);
    // 0.9.1: thống kê công việc ở Tổng quan (panel đếm), có biểu đồ 7 ngày
    await until(() => /Nhãn đã ghi/.test(doc.getElementById('statsBody').textContent), 'thống kê hôm nay');
    assert.match(doc.getElementById('statsBody').textContent, /126.*48.*48 phút.*90%/s);
    assert.strictEqual(doc.querySelectorAll('#statsBody .week .wd').length, 7);
    assert.match(doc.getElementById('weekLine').textContent, /7 ngày: 186 nhãn, khoảng 68 phút tiết kiệm/);

    // Trình cài: bước quét liệt kê từng thành phần, bước chọn chỉ chọn sẵn cái cần
    win.openWizard(1);
    await until(() => doc.querySelectorAll('#scanBox tr').length === 17, 'kết quả quét');
    assert.match(doc.getElementById('scanBox').textContent, /cần cập nhật/);
    assert.match(doc.getElementById('scanBox').textContent, /đã có, đúng bản|chưa có/);
    win.go(4);
    await until(() => doc.querySelectorAll('#pick input[data-k]').length === 17, 'bảng chọn thành phần');
    const torch = doc.querySelector('#pick input[data-k="torch"]');
    assert.ok(torch.checked && torch.disabled, 'PyTorch bắt buộc cập nhật: chọn sẵn, không bỏ được');
    for (const k of ['onnx2d', 'onnx3d']) {
      const box = doc.querySelector(`#pick input[data-k="${k}"]`);
      assert.ok(!box.checked && box.disabled, `${k}: chọn file ở trang Thành phần, không tải ở bước cài`);
    }
    await until(() => /Tải về khoảng/.test(doc.getElementById('estimate').textContent), 'ước lượng dung lượng');
    // 0.8.3: cột trái hiện các bước (bước qua có dấu ✓, bước đang làm đánh dấu), trang hoàn tất, mục lục ở bảng điều khiển
    assert.ok(!doc.getElementById('stepbar').classList.contains('hidden') && doc.getElementById('dashnav').classList.contains('hidden'));
    assert.strictEqual(doc.querySelectorAll('#stepbar li.done').length, 3, 'bước 4: ba bước trước đã xong');
    assert.match(doc.querySelector('#stepbar li[aria-current="step"]').textContent, /Thành phần/);
    assert.ok(doc.querySelectorAll('#machine .check').length >= 2, 'kiểm tra máy dạng danh sách');
    assert.match(doc.getElementById('machineSys').textContent, /Ổ đĩa trống/, '0.9.4: bước 1 có kiểm tra ổ đĩa, RAM...');
    win.go(6);
    assert.strictEqual(doc.querySelectorAll('#stepbar li.done').length, 5);
    assert.match(doc.querySelector('.step[data-step="6"]').textContent, /Sẵn sàng/);
    assert.ok(!doc.getElementById('doneDash').classList.contains('hidden'), 'mở từ app (không phải bộ cài): có nút về bảng điều khiển');
    assert.strictEqual(doc.getElementById('doneCvat').textContent, 'Mở trang gán nhãn');
    // 0.9.1: bước Sẵn sàng tự chạy thử model trên ảnh mẫu
    await until(() => /Mọi thứ hoạt động/.test(doc.getElementById('selftestW').textContent), 'kiểm tra nhanh ở bước Sẵn sàng');
    assert.match(doc.getElementById('selftestW').textContent, /SAM 3 trên NVIDIA GeForce RTX 2060 · 0,4 giây/);
    assert.ok((await call('status', [])).last_selftest.ok, 'lưu kết quả lần cuối');
    win.showDash();
    assert.ok(!doc.getElementById('dashnav').classList.contains('hidden') && doc.getElementById('stepbar').classList.contains('hidden'));
    // 0.9: thanh bên sáu trang, mỗi lúc chỉ hiện một trang, nhớ trang đang mở
    const navs = [...doc.querySelectorAll('#dashnav button')];
    assert.strictEqual(navs.length, 6);
    for (const b of navs) {
      b.click();
      const shown = [...doc.querySelectorAll('#dash .page')].filter((p) => !p.classList.contains('hidden'));
      assert.deepStrictEqual(shown.map((p) => p.dataset.page), [b.dataset.page], 'chỉ hiện trang ' + b.dataset.page);
      assert.strictEqual(b.getAttribute('aria-current'), 'page');
    }
    assert.strictEqual(win.localStorage.getItem('sam3.page'), 'settings', 'nhớ trang đang mở');
    // Alt+2: chuyển trang bằng phím
    doc.dispatchEvent(new win.KeyboardEvent('keydown', { key: '2', altKey: true, bubbles: true }));
    assert.strictEqual(win.eval('PAGE'), 'sites');
    assert.match(doc.getElementById('sites').textContent, /CVAT edufun.*CVAT · https:\/\/cvat\.edufun\.ai/s, 'trang có nhãn nền tảng');
    win.goPage('home');
    assert.ok(doc.querySelectorAll('#dash svg.ico').length > 20, 'bộ icon đã vẽ');
    assert.strictEqual(doc.querySelectorAll('i[data-ic]').length, 0, 'không còn chỗ icon chưa vẽ');
    // 0.8.0: job gần đây, dùng chung trong nhóm, hỗ trợ/sao lưu/đồng bộ
    await until(() => /Job 12/.test(doc.getElementById('recent').textContent), 'job gần đây');
    assert.match(doc.getElementById('recent').textContent, /Mở tiếp/);

    // 0.9: backend lỗi -> khối lỗi nói nguyên nhân, các bước sửa có nút, chấm đỏ ở Tổng quan
    await call('_test_crash', []);
    await win.refresh();
    const prob = doc.getElementById('problemCard');
    assert.ok(!prob.classList.contains('hidden') && doc.getElementById('hero').classList.contains('hidden'));
    assert.match(prob.textContent, /Máy thiếu thư viện Microsoft Visual C\+\+/);
    assert.match(prob.textContent, /E_BACKEND_EXIT · 0xC0000135 STATUS_DLL_NOT_FOUND/, 'mã lỗi gọn như bản mẫu');
    assert.match(prob.textContent, /Tải từ Microsoft/);
    assert.ok(!doc.getElementById('dot-home').classList.contains('hidden'));
    assert.match(doc.getElementById('pill').className, /bad/);
    [...prob.querySelectorAll('button')].find((b) => /Thử lại/.test(b.textContent)).click();
    await until(() => doc.getElementById('problemCard').classList.contains('hidden'), 'thử lại thì hết lỗi');
    await until(() => /Đang khởi động lại backend|Đang bật backend/.test(doc.getElementById('toasts').textContent), 'nút có phản hồi');

    // 0.9: trang Hỗ trợ có khung xem nhật ký, lọc chỉ lỗi
    win.goPage('support');
    assert.match(doc.getElementById('selftestD').textContent, /Mọi thứ hoạt động/, 'trang Hỗ trợ hiện kết quả kiểm tra lần cuối');
    await until(() => /Ổ đĩa trống/.test(doc.getElementById('machineD').textContent), '0.9.4: trang Hỗ trợ tự kiểm tra máy');
    await win.runSelftest('selftestD', doc.getElementById('selftestBtn'));
    assert.match(doc.getElementById('toasts').textContent, /Kiểm tra nhanh: mọi thứ hoạt động/);
    await until(() => doc.querySelectorAll('#logView div').length >= 3, 'nhật ký backend');
    assert.ok(!/old crash from yesterday/.test(doc.getElementById('logView').textContent), '0.9.2: mặc định chỉ lần chạy này, lỗi cũ không lẫn vào');
    win.toggleAllRuns();
    assert.match(doc.getElementById('logView').textContent, /old crash from yesterday/, 'bật Mọi lần chạy thì thấy');
    win.toggleAllRuns();
    win.copyLog();
    await until(async () => ((await call('_test_copied', [])) || []).length === 1, 'chép nhật ký qua app');
    assert.match((await call('_test_copied', []))[0], /Loaded 6 profiles/);
    assert.match(doc.getElementById('toasts').textContent, /Đã chép nhật ký/);
    win.toggleErrOnly();
    assert.strictEqual(doc.querySelectorAll('#logView div').length, 1, 'chỉ dòng lỗi');
    assert.match(doc.getElementById('logView').textContent, /exited with/);
    assert.match(doc.getElementById('errOnlyText').textContent, /Chỉ lỗi · 1/);
    win.toggleErrOnly();
    doc.getElementById('logFilter').value = 'profiles';
    win.renderLog();
    assert.ok(doc.querySelector('#logView mark'), 'tô chữ đang lọc');

    // 0.9.1: trang Giới thiệu (bấm số phiên bản ở thanh bên): giấy phép SAM 3 và phần mềm đi kèm
    doc.getElementById('ver').click();
    assert.strictEqual(win.eval('PAGE'), 'about');
    await until(() => doc.querySelectorAll('#licTable tbody tr').length > 10, 'bảng giấy phép');
    assert.match(doc.getElementById('licTable').textContent, /SAM 3 \(Meta\).*SAM License.*Tải khi cần/s);
    assert.match(doc.getElementById('aboutVer').textContent, /Phiên bản \d+\.\d+\.\d+/);
    await win.showSamLicense();
    assert.match(doc.getElementById('newsBody').textContent, /SAM License/);
    win.closeModal('newsModal');
    // 0.9: Ctrl+K mở bảng lệnh, gõ để lọc (không dấu cũng được), Enter chạy, Esc đóng
    doc.dispatchEvent(new win.KeyboardEvent('keydown', { key: 'k', ctrlKey: true, bubbles: true }));
    assert.ok(!doc.getElementById('palette').classList.contains('hidden'), 'Ctrl+K mở bảng lệnh');
    assert.strictEqual(doc.activeElement, doc.getElementById('palInput'), 'gõ được ngay');
    doc.getElementById('palInput').value = 'thanh phan';
    win.renderPalette();
    assert.match(doc.getElementById('palList').textContent, /Đi tới Thành phần/);
    doc.getElementById('palInput').dispatchEvent(new win.KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    assert.ok(doc.getElementById('palette').classList.contains('hidden'));
    assert.strictEqual(win.eval('PAGE'), 'comps');
    win.openPalette();
    doc.dispatchEvent(new win.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    assert.ok(doc.getElementById('palette').classList.contains('hidden'), 'Esc đóng bảng lệnh');

    // 0.9: xoá trang làm ngay, có Hoàn tác; hỏi xác nhận bằng hộp thoại của app (Esc là huỷ)
    win.goPage('sites');
    await win.removeSite(0);
    assert.strictEqual((await call('status', [])).sites.length, 0);
    const undo = [...doc.querySelectorAll('#toasts button')].find((b) => b.textContent === 'Hoàn tác');
    assert.ok(undo, 'có nút Hoàn tác');
    undo.click();
    await until(async () => true, '');
    await sleep(300);
    assert.strictEqual((await call('status', [])).sites.length, 1, 'hoàn tác thì trang quay lại');
    const asking = win.removeComp('face');
    assert.ok(!doc.getElementById('askModal').classList.contains('hidden'));
    assert.strictEqual(doc.activeElement, doc.getElementById('askOk'), 'tiêu điểm ở nút chính: Enter là đồng ý');
    doc.dispatchEvent(new win.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    assert.strictEqual(await asking, undefined);
    assert.ok(doc.getElementById('askModal').classList.contains('hidden'), 'Esc huỷ hộp xác nhận');
    win.setLanShare(true);
    await until(() => /key: /.test(doc.getElementById('lanBox').textContent), 'thông tin chia sẻ LAN');
    assert.ok(doc.getElementById('lanShare').checked);
    win.setLanShare(false);
    await until(() => doc.getElementById('lanBox').textContent === '', 'tắt chia sẻ');
    win.doReport();
    await until(() => /bao-loi-.*\.zip/.test(doc.getElementById('supportMsg').textContent), 'tạo gói báo lỗi');
    assert.strictEqual(doc.querySelector('#startSeg [aria-pressed="true"]').dataset.v, 'cvat');
    assert.strictEqual(doc.getElementById('idleMin').value, '15');
    // 0.9.9: SAM3 ở job 3D: mặc định Tự động, đổi được, backend nhận qua biến môi trường
    assert.strictEqual(doc.getElementById('sam3Mode3d').value, 'auto');
    await win.setSetting('sam3_3d_mode', 'always');
    assert.strictEqual((await call('status', [])).sam3_3d_mode, 'always');
    assert.strictEqual((await call('_test_backend_env', [])).SAM3_3D_SAM3_MODE, 'always');
    await win.setSetting('sam3_3d_mode', 'auto');
    assert.ok(doc.getElementById('autoRestart').checked && doc.getElementById('autoBackend').checked);
    await win.setSetting('auto_restart_backend', false);
    assert.strictEqual((await call('status', [])).auto_restart_backend, false);
    await win.setTheme('dark');
    assert.strictEqual(doc.documentElement.dataset.theme, 'dark');
    assert.strictEqual((await call('status', [])).theme, 'dark');
    await win.setTheme('system');
    assert.strictEqual(doc.documentElement.dataset.theme, undefined);
    // 0.9.3: AI soạn guideline cấu hình ngay trong app; key vào Windows Credential Manager, backend nhận qua biến môi trường
    win.goPage('settings');
    await until(() => (doc.querySelector('#llmSeg [aria-pressed="true"]') || {}).dataset?.v === 'none', 'mục AI soạn guideline');
    assert.match(doc.getElementById('llmState').textContent, /Đang tắt/);
    win.pickLlm('anthropic');
    assert.ok(doc.getElementById('llmKey') && doc.getElementById('llmModel'), 'ô API key và model');
    doc.getElementById('llmKey').value = 'sk-ant-smoke';
    await win.saveLlm(null);
    await until(() => /Đang bật/.test(doc.getElementById('llmState').textContent), 'đã bật AI');
    assert.strictEqual((await call('_test_keys', []))['guideline-llm-api-key'], 'sk-ant-smoke');
    assert.strictEqual((await call('_test_backend_env', [])).GUIDELINE_LLM, 'anthropic');
    assert.ok([...doc.querySelectorAll('#toasts button')].some((b) => b.textContent === 'Bật lại backend'), 'nhắc bật lại backend');
    assert.ok(!doc.getElementById('llmKey').value && /Đã lưu/.test(doc.getElementById('llmKey').placeholder), 'không hiện lại key');
    win.pickLlm('none');
    await until(() => /Đang tắt/.test(doc.getElementById('llmState').textContent), 'tắt AI');
    assert.strictEqual((await call('_test_backend_env', [])).GUIDELINE_LLM, undefined);
    // 0.9.3: mở CVAT ở localhost khi Docker chưa chạy: kiểm tra từng bước rồi khởi động giúp
    await call('add_site', ['CVAT máy này', 'localhost:8080']);
    await win.refresh();
    const li = win.eval("S.sites.findIndex((s) => s.url.includes('localhost'))");
    await win.openSite(li);
    await until(() => !doc.getElementById('localModal').classList.contains('hidden'), 'hộp CVAT local');
    await until(() => doc.querySelectorAll('#localChecks .check').length === 5, 'năm bước kiểm tra');
    assert.match(doc.getElementById('localChecks').textContent, /WSL2.*Ubuntu.*Docker Desktop đã cài.*Docker đang chạy.*App sẽ mở Docker Desktop/s);
    assert.ok(!doc.getElementById('localStart').disabled, 'khởi động được');
    win.localStart(doc.getElementById('localStart'));
    await until(() => doc.getElementById('localModal').classList.contains('hidden'), 'CVAT sẵn sàng thì đóng hộp và mở trang', 20000);
    assert.match(doc.getElementById('toasts').textContent, /CVAT đã sẵn sàng/);
    assert.ok((await call('cvat_local_progress', [])).log.some((l) => /Đang mở Docker Desktop/.test(l)));
    await call('remove_site', ['http://localhost:8080']);
    await win.refresh();
    // 0.8.1: đổi sang English ngay trong bảng điều khiển, không còn chữ tiếng Việt; đổi lại thì về tiếng Việt
    const VI = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
    const leftovers = () => {
      const texts = [];
      const walker = doc.createTreeWalker(doc.body, win.NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) if (walker.currentNode.parentNode.tagName !== 'SCRIPT') texts.push(walker.currentNode.nodeValue);
      doc.querySelectorAll('[title],[placeholder],[aria-label]').forEach((el) => ['title', 'placeholder', 'aria-label'].forEach((a) => el.getAttribute(a) && texts.push(el.getAttribute(a))));
      return texts.map((t) => ['Tiếng Việt', 'Ngôn ngữ'].reduce((x, w) => x.split(w).join(''), t)).filter((t) => VI.test(t));
    };
    await win.setLang('en');
    await until(() => /Recent jobs/.test(doc.body.textContent) && /Share this machine/.test(doc.body.textContent), 'giao diện English');
    assert.strictEqual(doc.querySelectorAll('#dashnav button').length, 6, 'đổi ngôn ngữ vẫn còn thanh bên');
    assert.strictEqual(doc.querySelectorAll('i[data-ic]').length, 0, 'đổi ngôn ngữ vẫn còn icon');
    // giờ tương đối dịch được dù đứng chung đoạn với tên trang (không phụ thuộc múi giờ của máy chạy test)
    const now = new Date(), pad = (n) => String(n).padStart(2, '0');
    const stamp = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`;
    doc.getElementById('recent').innerHTML = win.jobRow({ job: 7, task: 1, site: 'CVAT edufun', at: stamp }, 0);
    assert.match(doc.getElementById('recent').textContent, /CVAT edufun · (just now|1 min ago)$/m);
    // trang đang mở được nạp lại dữ liệu sau khi đổi ngôn ngữ (Giới thiệu, thống kê)
    win.goPage('about');
    await until(() => /Label suggestions.*SAM License.*Downloaded/s.test(doc.getElementById('licTable').textContent), 'bảng giấy phép tiếng Anh');
    win.goPage('home');
    await until(() => /Labels saved/.test(doc.getElementById('statsBody').textContent), 'thống kê tiếng Anh');
    win.openPalette();
    assert.match(doc.getElementById('palList').textContent, /Go to Components/);
    win.closeModal('palette');
    await sleep(600);
    assert.strictEqual(doc.documentElement.lang, 'en');
    assert.deepStrictEqual(leftovers(), [], 'bảng điều khiển English còn tiếng Việt');
    assert.strictEqual((await call('ui_lang', [])), 'en', 'app nhớ ngôn ngữ');
    await win.setLang('vi');
    await until(() => /Job gần đây/.test(doc.body.textContent), 'về tiếng Việt');
    assert.deepStrictEqual(errors, [], 'không có lỗi JS: ' + errors.join('\n'));
    assert.deepStrictEqual(apiErrors, [], 'không có lỗi API: ' + apiErrors.join('\n'));
    console.log('DESKTOP CONTROL SMOKE: PASS');
  } finally {
    helper.kill();
  }
}
main().then(() => process.exit(0)).catch((e) => { console.error(e); process.exit(1); });
