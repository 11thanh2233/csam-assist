"""Xem trước giao diện (panel trong trang gán nhãn + bảng điều khiển của app) trong trình duyệt thật, không cần CVAT,
GPU hay app desktop. Dùng khi thiết kế / chụp ảnh hướng dẫn.

    python scripts/design_preview.py            # rồi mở http://127.0.0.1:8780/docs/design/preview/

Chạy ba thứ trên máy:
  - backend giả lập (SAM3_ENGINE=mock, cổng 8781, thư viện guideline tạm);
  - ControlApi thật của app desktop trên máy giả lập (tests/desktop_control_helper.py, cổng 8782);
  - trang tĩnh của repo ở cổng 8780, chuyển /be/* tới backend và /ctl tới ControlApi (cùng origin, khỏi CORS).
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT, BE, CTL = 8780, 8781, 8782   # khác cổng của smoke test (8793-8799)


class Handler(SimpleHTTPRequestHandler):
    def _proxy(self, url: str) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) or None
        headers = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "x-api-key", "x-lang", "accept")}
        req = urllib.request.Request(url, data=body, method=self.command, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                status, data, ctype = r.status, r.read(), r.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as e:
            status, data, ctype = e.code, e.read(), e.headers.get("Content-Type", "application/json")
        except OSError as e:
            status, data, ctype = 502, str(e).encode(), "text/plain"
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _route(self) -> bool:
        if self.path.startswith("/be/"):
            self._proxy(f"http://127.0.0.1:{BE}/" + self.path[4:])
            return True
        if self.path.startswith("/ctl"):
            self._proxy(f"http://127.0.0.1:{CTL}/")
            return True
        return False

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/tasks/"):           # trang job giả: /tasks/9/jobs/30?job=road
            self.path = "/docs/design/preview/panel.html"
        if not self._route():
            super().do_GET()

    def do_POST(self):  # noqa: N802
        self._route() or self.send_error(404)

    def do_PATCH(self):  # noqa: N802
        self._route() or self.send_error(404)

    def do_DELETE(self):  # noqa: N802
        self._route() or self.send_error(404)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *_):
        pass


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tmp = Path(tempfile.mkdtemp(prefix="label-assist-preview-"))
    env = dict(os.environ, SAM3_ENGINE="mock", SAM3_PORT=str(BE), SAM3_API_KEY="preview", GUIDELINE_LLM="none",
               SAM3_LIBRARY_DIR=str(tmp / "library"), PYTHONIOENCODING="utf-8")
    procs = [subprocess.Popen([sys.executable, "-m", "backend"], cwd=ROOT, env=env),
             subprocess.Popen([sys.executable, str(ROOT / "tests" / "desktop_control_helper.py"), str(CTL), str(tmp / "ctl")], cwd=ROOT)]
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{BE}/health", timeout=1)
                break
            except OSError:
                time.sleep(0.3)
        print(f"Xem trước: http://127.0.0.1:{PORT}/docs/design/preview/", flush=True)
        ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, directory=str(ROOT))).serve_forever()
    finally:
        for p in procs:
            p.terminate()


if __name__ == "__main__":
    main()
