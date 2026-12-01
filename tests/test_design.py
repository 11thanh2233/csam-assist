"""0.9.15: bộ icon dùng chung (docs/design/icons.json -> scripts/icons_build.py) khớp với panel và bảng điều khiển."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICONS = set(json.loads((ROOT / "docs" / "design" / "icons.json").read_text(encoding="utf-8"))["icons"])
PANEL = (ROOT / "userscript" / "sam3-cvat-assist.user.js").read_text(encoding="utf-8")
CONTROL = (ROOT / "desktop" / "ui" / "control.html").read_text(encoding="utf-8")


def test_icon_blocks_match_source():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "icons_build.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_panel_uses_only_known_icons():
    used = set(re.findall(r"ico\('([a-z]+)'", PANEL))
    tabs = re.search(r"const tabs = \[(.*?)\];", PANEL, re.S).group(1)                 # tab: [id, tên, icon]
    used |= set(re.findall(r"\['[a-z]+', '[^']+', '([a-z]+)'\]", tabs))
    used |= set(re.findall(r"(?:copied|learned|llm): '([a-z]+)'", PANEL))         # SRC_ICON
    assert used and used <= ICONS, used - ICONS


def test_control_uses_only_known_icons():
    used = set(re.findall(r"\bic\('([a-z]+)'", CONTROL)) | set(re.findall(r'data-ic="([a-z]+)"', CONTROL))
    page = re.search(r"const PAGE_ICONS = \{([^}]*)\}", CONTROL).group(1)
    used |= set(re.findall(r": '([a-z]+)'", page))
    assert used and used <= ICONS, used - ICONS


def test_no_glyphs_standing_in_for_icons():
    code = PANEL[:PANEL.index("const I18N_DATA")]
    for ch in "↻≈✦ⓘ✓":
        assert ch not in code, ch
