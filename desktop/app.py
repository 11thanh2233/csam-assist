"""Cửa sổ của app (pywebview, dùng trình duyệt Edge WebView2 có sẵn trong Windows).

  python -m desktop            bảng điều khiển; mở CVAT từ đây
  python -m desktop --setup    trình cài lần đầu (bộ cài gọi sau khi chép file)
  python -m desktop --tray     chạy nền ở khay hệ thống (khi tự bật cùng Windows)
"""
from __future__ import annotations

import argparse
import time
import logging
import sys
import threading
from pathlib import Path

from backend import __version__
from backend.i18n import install_log_filter, norm_lang, tr

from .backend_proc import BackendProcess
from .bridge import Bridge, Store, origin_of
from .components import Components
from .control import ControlApi
from .paths import Paths

log = logging.getLogger("sam3-desktop")
MUTEX_NAME = "SAM3CvatAssistDesktopMutex"


def single_instance() -> bool:
    """Giữ một mutex tên cố định (bộ cài dùng nó để nhắc tắt app trước khi cập nhật). False nếu app đã chạy."""
    if sys.platform != "win32":
        return True
    import ctypes

    from ctypes import wintypes as w

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes, kernel32.CreateMutexW.restype = [w.LPVOID, w.BOOL, w.LPCWSTR], w.HANDLE
    single_instance.handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    return ctypes.get_last_error() != 183          # ERROR_ALREADY_EXISTS


def set_clipboard(text: str) -> None:
    """Panel trong cửa sổ CVAT chép qua đây. Dùng chung hàm đã khai báo đủ kiểu với nút chép của bảng điều khiển
    (bản cũ thiếu kiểu tham số nên trên Windows 64-bit báo OverflowError: int too long to convert)."""
    if sys.platform != "win32":
        return
    from .control import win_copy

    win_copy(str(text or ""))


class DesktopApp:
    def __init__(self, setup_mode: bool = False, tray: bool = False):
        import webview

        self.webview = webview
        self.paths = Paths().ensure()
        logging.basicConfig(filename=self.paths.logs / "app.log", level=logging.INFO, encoding="utf-8",
                            format="%(asctime)s %(levelname)s %(message)s")
        install_log_filter()                         # app.log luôn là tiếng Anh kỹ thuật
        # Mốc đầu mỗi lần chạy: trang Hỗ trợ dùng để mặc định chỉ hiện nhật ký của lần chạy này (lỗi cũ không lẫn vào)
        log.info("===== %s app %s starting =====", time.strftime("%Y-%m-%d %H:%M:%S"), __version__)
        self.comps = Components(self.paths)
        self.backend = BackendProcess(self.comps)
        self.backend.on_change = self._backend_changed
        self.setup_mode, self.start_hidden = setup_mode, tray
        self.cvat_window = None
        self.tray_icon = None
        self.quitting = False
        self.api = ControlApi(self.paths, self.comps, self.backend, open_site=self.open_cvat, on_quit=self.quit,
                              setup_mode=setup_mode)
        self.shim = (self.paths.app / "desktop" / "shim.js").read_text(encoding="utf-8")
        self.userscript = (self.paths.app / "userscript" / "sam3-cvat-assist.user.js").read_text(encoding="utf-8")
        tools = self.paths.app / "userscript" / "tools-3d.user.js"     # 0.9.13: công cụ 3D chạy cùng panel
        if tools.exists():
            self.userscript += "\n" + tools.read_text(encoding="utf-8")
        self.store = Store(self.paths.store)

    # ------------------------------------------------------------ windows ---
    def run(self) -> None:
        webview = self.webview
        webview.settings["ALLOW_DOWNLOADS"] = True
        html = (self.paths.app / "desktop" / "ui" / "control.html").read_text(encoding="utf-8")
        # Gọn một cửa sổ: đã cài đủ thì mở thẳng CVAT, bảng điều khiển nằm ở khay hệ thống và nút "SAM3" trong trang.
        straight = (not self.setup_mode and not self.start_hidden and (self.comps.status()["ready"] or self.backend.remote)
                    and self.api._settings.data.get("start_mode", "cvat") == "cvat" and self.api._settings.data["sites"])
        first = ""
        if straight:
            from . import cvat_local

            st = self.api._settings.data
            first = st.get("last_url") or st["sites"][0]["url"]
            if cvat_local.is_this_machine(first) and not cvat_local.http_ok(first, 2):
                # CVAT trên máy này chưa chạy: mở bảng điều khiển với hộp kiểm tra Docker / WSL2 thay vì trang lỗi kết nối
                straight = False
                self.api.cvat_local_pending = cvat_local.origin_of(first)
        self.control = webview.create_window(
            "Label Assist" + (tr(" - Cài đặt", self.api._lang()) if self.setup_mode else ""), html=html, js_api=self.api,
            width=980, height=760, min_size=(760, 560), hidden=self.start_hidden or bool(straight),
            text_select=True)                        # pywebview mặc định chặn bôi đen: cần để chép nhật ký, key, lỗi
        if straight:
            self.open_cvat(first)
        self.control.events.closing += self._on_control_closing
        if not self.setup_mode:
            self._start_tray()
        icon = self.paths.app / "desktop" / "ui" / "icon.ico"      # icon cửa sổ và taskbar (thay icon của Python)
        webview.start(self._after_start, private_mode=False, storage_path=str(self.paths.webview), debug=False,
                      icon=str(icon) if icon.exists() else None)
        self.backend.stop()
        if self.tray_icon:
            self.tray_icon.stop()

    def _after_start(self) -> None:
        _signal_ready()
        from . import safe_update

        safe_update.mark_boot_ok(self.paths.data, __version__)    # script cập nhật đợi dấu này để biết bản mới chạy được
        note = safe_update.take_rollback_note(self.paths.data)
        if note:
            log.warning("Update %s -> %s did not start; rolled back", note.get("from"), note.get("to"))
            self.api.note_rollback(note)
            self.notify("Đã quay về bản cũ", f"Bản {note.get('to', '?')} không mở được nên app đã quay về bản {__version__}.")
        self.api._pick_folder = self._pick_folder
        self.api._pick_file = self._pick_file
        self.api._pick_onnx_file = self._pick_onnx_file
        try:
            self.api._prepare()
        except Exception:  # noqa: BLE001
            log.exception("Chuẩn bị dữ liệu lỗi")
        if not self.setup_mode:
            try:
                self.api.check_update()          # mỗi lần mở app (và mỗi ngày nếu để mở lâu), tắt được trong bảng điều khiển
                n = self.api.update_notice("tray")
                if n["show"]:                    # 0.9.17: chỉ báo khi có bản mới chưa cài; không có gì thì im lặng
                    self.notify("Có bản mới " + n["version"], "Mở bảng điều khiển: Cài đặt → Cập nhật.")
            except Exception:  # noqa: BLE001
                log.exception("Kiểm bản mới lỗi")

    def _pick_folder(self):
        kind = getattr(getattr(self.webview, "FileDialog", None), "FOLDER", None) or self.webview.FOLDER_DIALOG
        res = self.control.create_file_dialog(kind)
        return res[0] if res else None

    def _pick_file(self, save: bool, name: str):
        fd = getattr(self.webview, "FileDialog", None)
        kind = (getattr(fd, "SAVE", None) if save else getattr(fd, "OPEN", None)) or \
            (self.webview.SAVE_DIALOG if save else self.webview.OPEN_DIALOG)
        res = self.control.create_file_dialog(kind, save_filename=name or "", file_types=("Zip (*.zip)",))
        if not res:
            return None
        return res if isinstance(res, str) else res[0]

    def _pick_onnx_file(self, suffixes=(".onnx",)):
        fd = getattr(self.webview, "FileDialog", None)
        kind = getattr(fd, "OPEN", None) or self.webview.OPEN_DIALOG
        pattern = ";".join(f"*{s}" for s in suffixes)
        res = self.control.create_file_dialog(kind, file_types=(("ONNX" if suffixes == (".onnx",) else "Model") + f" ({pattern})",))
        if not res:
            return None
        return res if isinstance(res, str) else res[0]

    def _on_control_closing(self):
        if self.setup_mode or self.quitting or self.tray_icon is None:
            self.quit(close_windows=False)
            return True
        self.control.hide()                       # còn biểu tượng ở khay: chỉ ẩn bảng điều khiển
        return False

    def open_cvat(self, origin: str) -> None:
        if origin_of(origin) not in self.api._settings.origins():
            return
        if self.cvat_window is not None:
            try:
                self.cvat_window.load_url(origin)
                bring_to_front(self.cvat_window)
                return
            except Exception:  # noqa: BLE001 - cửa sổ đã bị đóng
                self.cvat_window = None
        bridge = Bridge(self.store, self.backend, self.api._settings.origins, self._cvat_url, set_clipboard,
                        notifier=self.notify, show_control=self.show_control,
                        lang=self.api._lang, set_lang=lambda v: self.api.set_setting("lang", v))
        self.bridge = bridge
        self.cvat_window = self.webview.create_window("Label Assist", url=origin, js_api=bridge,
                                                      width=1500, height=950, min_size=(900, 600),
                                                      text_select=True)   # bôi đen được như trình duyệt (tên task, ghi chú, panel)
        self.cvat_window.events.loaded += self._inject
        self.cvat_window.events.closed += self._cvat_closed

    def _cvat_url(self) -> str:
        try:
            return self.cvat_window.get_current_url() or ""
        except Exception:  # noqa: BLE001
            return ""

    def _cvat_closed(self) -> None:
        self.cvat_window = None

    def _inject(self) -> None:
        url = self._cvat_url()
        if origin_of(url) not in self.api._settings.origins():
            log.info("Không tiêm bảng vào %s (không nằm trong danh sách trang gán nhãn)", origin_of(url))
            return
        self.api._record_visit(url)
        code = self.bridge._boot_script(self.shim, self.userscript, __version__)
        try:
            run = getattr(self.cvat_window, "run_js", None) or self.cvat_window.evaluate_js
            run(code)
        except Exception:  # noqa: BLE001
            log.exception("Tiêm bảng vào job lỗi")

    def show_control(self) -> None:
        bring_to_front(self.control)

    def _tray_open_cvat(self) -> None:
        from . import cvat_local

        url = self.api._settings.data.get("last_url") or (self.api._settings.data["sites"] or [{"url": ""}])[0]["url"]
        if url and cvat_local.is_this_machine(url) and not cvat_local.http_ok(url, 2):
            # CVAT trên máy này chưa chạy: hiện hộp kiểm tra / khởi động trong bảng điều khiển
            self.api.cvat_local_pending = cvat_local.origin_of(url)
            self.show_control()
            try:
                self.control.evaluate_js("typeof checkPendingLocal === 'function' && checkPendingLocal()")
            except Exception:  # noqa: BLE001
                log.exception("Cannot show the local CVAT check")
            return
        self.open_cvat(url)

    def _backend_changed(self, state: str) -> None:
        """Backend tắt bất thường khi bảng điều khiển đang ẩn: báo qua khay hệ thống để người dùng biết."""
        if state == "error" and not self.quitting:
            p = self.backend.problem or {}
            self.notify("Backend đã dừng", p.get("title") or "Mở bảng điều khiển để xem cách sửa.")

    def notify(self, title: str, text: str) -> None:
        """Thông báo Windows (qua biểu tượng ở khay hệ thống)."""
        icon = self.tray_icon
        try:
            if icon is not None and getattr(icon, "HAS_NOTIFICATION", True):
                icon.notify(tr(text, self.api._lang()), tr(title, self.api._lang()))
        except Exception:  # noqa: BLE001
            log.info("Không hiện được thông báo: %s - %s", title, text)

    # --------------------------------------------------------------- tray ---
    def _start_tray(self) -> None:
        try:
            import pystray
            from PIL import Image
        except Exception:  # noqa: BLE001 - không có khay thì đóng cửa sổ là thoát app
            return
        icon_path = self.paths.app / "desktop" / "ui" / "icon.png"
        image = Image.open(icon_path) if icon_path.exists() else Image.new("RGB", (64, 64), (37, 99, 235))
        lang = self.api._lang()
        menu = pystray.Menu(
            pystray.MenuItem(tr("Mở bảng điều khiển", lang), lambda: self.show_control(), default=True),
            pystray.MenuItem(tr("Mở trang gán nhãn", lang), lambda: self._tray_open_cvat()),
            pystray.MenuItem(tr("Thoát", lang), lambda: self.quit()),
        )
        self.tray_icon = pystray.Icon("sam3-cvat-assist", image, "Label Assist", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def quit(self, close_windows: bool = True) -> None:
        if self.quitting:
            return
        self.quitting = True
        self.backend.stop()
        if close_windows:
            for w in list(self.webview.windows):
                try:
                    w.destroy()
                except Exception:  # noqa: BLE001
                    pass


def _saved_lang() -> str:
    """Ngôn ngữ đã chọn (đọc thẳng file cài đặt, dùng khi app chưa mở cửa sổ)."""
    try:
        import json
        return json.loads(Paths().settings.read_text(encoding="utf-8")).get("lang", "vi")
    except Exception:  # noqa: BLE001
        return "vi"


APP_ID = "SAM3CvatAssist.App"
READY_EVENT = "Local\\SAM3Assist-Ready"


def set_app_identity() -> None:
    """Windows nhận cửa sổ là của Label Assist (icon và tên riêng trên taskbar), không phải của pythonw.exe."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except (AttributeError, OSError):
        pass


def _signal_ready() -> None:
    """Báo cho Label Assist.exe đóng màn hình chờ: cửa sổ của app đã hiện."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        from ctypes import wintypes as w

        k = ctypes.WinDLL("kernel32")
        k.OpenEventW.argtypes, k.OpenEventW.restype = [w.DWORD, w.BOOL, w.LPCWSTR], w.HANDLE
        k.SetEvent.argtypes = k.CloseHandle.argtypes = [w.HANDLE]
        handle = k.OpenEventW(0x0002, False, READY_EVENT)       # EVENT_MODIFY_STATE
        if handle:
            k.SetEvent(handle)
            k.CloseHandle(handle)
    except (AttributeError, OSError):
        pass


def bring_to_front(window) -> None:
    """Hiện cửa sổ và đưa lên trên cùng (cửa sổ đã mở nhưng nằm sau cửa sổ khác thì bấm "Mở" mới thấy phản ứng)."""
    for step in (window.show, window.restore):
        try:
            step()
        except Exception:  # noqa: BLE001 - cửa sổ không thu nhỏ thì restore báo lỗi, bỏ qua
            pass
    try:
        window.on_top = True                     # mẹo của pywebview: bật rồi tắt "luôn trên cùng" để kéo cửa sổ lên
        window.on_top = False
    except Exception:  # noqa: BLE001
        pass


def _save_lang(lang: str) -> None:
    """Ghi ngôn ngữ vào cài đặt của app (panel và bảng điều khiển dùng chung)."""
    import json
    path = Paths().ensure().settings
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data["lang"] = lang
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="Label Assist")
    ap.add_argument("--setup", action="store_true")
    ap.add_argument("--tray", action="store_true")
    ap.add_argument("--lang", choices=("vi", "en"))      # ngôn ngữ chọn trong bộ cài
    args = ap.parse_args(argv)
    if args.lang:
        _save_lang(args.lang)
    if not args.setup and not single_instance():
        if sys.platform == "win32":
            import ctypes

            lang = norm_lang(_saved_lang())
            ctypes.windll.user32.MessageBoxW(None, tr("Label Assist đang chạy. Bấm vào biểu tượng ở khay hệ thống để mở.", lang),
                                             "Label Assist", 0x40)
        _signal_ready()                           # đóng màn hình chờ của SAM3 Assist.exe
        return 0
    set_app_identity()
    DesktopApp(setup_mode=args.setup, tray=args.tray).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
