"""Bộ icon dùng chung (0.9.15): một nguồn docs/design/icons.json -> panel, bảng điều khiển, trang tra cứu.

    python scripts/icons_build.py          # ghi lại các khối icon
    python scripts/icons_build.py --check  # chỉ kiểm: có file chưa khớp nguồn thì thoát mã 1 (test dùng)

Ghi vào:
  - userscript/sam3-cvat-assist.user.js: khối `const ICONS = {...}` giữa hai dấu `icons:begin` / `icons:end`;
  - desktop/ui/control.html: khối `const IC = {...}` giữa hai dấu như trên;
  - userscript/tools-3d.user.js (0.9.16): khối `const ICONS = {...}` chỉ gồm icon script đó gọi bằng `ico('tên')`;
  - docs/design/icons.html: trang tra cứu (tên, nhóm, dùng ở đâu, cỡ 16 / 20 / 24 px, nền sáng / tối).
Không sửa tay các khối này.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "design" / "icons.json"
BEGIN, END = "icons:begin (scripts/icons_build.py)", "icons:end"


def _replace(text: str, start: str, stop: str, body: str) -> str:
    m = re.search(re.escape(start) + r".*?" + re.escape(stop), text, re.S)
    if not m:
        raise SystemExit(f"thiếu dấu {start!r} ... {stop!r}")
    return text[:m.start()] + start + "\n" + body + text[m.end() - len(stop):]


def userscript_block(icons: dict) -> str:
    lines = [f"    {n}: '{'|'.join(v['paths'])}'," for n, v in icons.items()]
    return "  const ICONS = {\n" + "\n".join(lines) + "\n  };\n  "


def control_block(icons: dict) -> str:
    lines = [f"  {n}: '{''.join(f'<path d=\"{d}\"/>' for d in v['paths'])}'," for n, v in icons.items()]
    return "const IC = {\n" + "\n".join(lines) + "\n};\n"


def gallery(data: dict) -> str:
    icons, groups = data["icons"], data["groups"]
    def svg(v, size):
        dash = f' stroke-dasharray="{v["dash"]}"' if v.get("dash") else ""
        paths = "".join(f'<path d="{html.escape(d)}"{dash}/>' for d in v["paths"])
        return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{data["stroke"]}" '
                f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')
    sections = []
    for gid, gname in groups.items():
        cells = "".join(
            f'<figure><div class="sz">{svg(v, 16)}{svg(v, 20)}{svg(v, 24)}</div><div class="dark">{svg(v, 20)}</div>'
            f'<figcaption><code>{html.escape(n)}</code><span>{html.escape(v["use"])}</span></figcaption></figure>'
            for n, v in icons.items() if v["group"] == gid)
        sections.append(f"<section><h2>{html.escape(gname)}</h2><div class=\"grid\">{cells}</div></section>")
    return f"""<!doctype html>
<!-- Sinh tự động bởi scripts/icons_build.py từ docs/design/icons.json. Không sửa tay. -->
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Bộ icon · Label Assist</title>
<style>
  body {{ margin: 0; font: 13px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: #1d2433; background: #f4f6fa; }}
  main {{ max-width: 1080px; margin: 0 auto; padding: 28px 32px 48px; }}
  h1 {{ font-size: 22px; font-weight: 600; margin: 0 0 4px; }} h2 {{ font-size: 15px; font-weight: 600; margin: 28px 0 10px; }}
  p {{ margin: 0; color: #4a5672; max-width: 70ch; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 8px; }}
  figure {{ margin: 0; background: #fff; border: 1px solid #e1e5ee; border-radius: 10px; padding: 12px; display: grid;
           grid-template-columns: 1fr auto; gap: 8px 10px; align-items: center; }}
  .sz {{ display: flex; align-items: center; gap: 10px; color: #1d2433; }}
  .dark {{ background: #0e1a36; color: #fff; border-radius: 8px; padding: 6px; display: flex; }}
  figcaption {{ grid-column: 1 / -1; display: flex; flex-direction: column; gap: 2px; }}
  code {{ font: 12px Consolas, monospace; color: #2456d6; }} figcaption span {{ color: #4a5672; font-size: 12px; }}
  ::selection {{ background: rgba(36, 86, 214, .18); }}
</style>
</head>
<body>
<main>
<h1>Bộ icon của Label Assist</h1>
<p>{len(icons)} icon, lưới 24 px, nét {data["stroke"]} px, đầu và góc bo tròn, không tô. Dùng chung cho panel trong trang gán nhãn
và bảng điều khiển của app desktop. Nguồn: <code>docs/design/icons.json</code>; sau khi sửa chạy <code>python scripts/icons_build.py</code>.
Mỗi ô: cỡ 16 / 20 / 24 px trên nền sáng và 20 px trên nền xanh đêm.</p>
{"".join(sections)}
</main>
</body>
</html>
"""


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(SRC.read_text(encoding="utf-8"))
    icons = data["icons"]
    targets = {
        ROOT / "userscript" / "sam3-cvat-assist.user.js": lambda t: _replace(t, "// " + BEGIN, "// " + END, userscript_block(icons)),
        ROOT / "desktop" / "ui" / "control.html": lambda t: _replace(t, "/* " + BEGIN + " */", "/* " + END, control_block(icons)),
        ROOT / "userscript" / "tools-3d.user.js": lambda t: _replace(t, "// " + BEGIN, "// " + END, userscript_block(
            {n: v for n, v in icons.items() if n in set(re.findall(r"ico\('([a-z]+)'", t))})),
        ROOT / "docs" / "design" / "icons.html": lambda t: gallery(data),
    }
    stale = []
    for path, fn in targets.items():
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        new = fn(old)
        if new != old:
            stale.append(path.relative_to(ROOT).as_posix())
            if "--check" not in sys.argv:
                path.write_text(new, encoding="utf-8", newline="\n")
    if "--check" in sys.argv and stale:
        print("Bộ icon chưa khớp docs/design/icons.json, chạy python scripts/icons_build.py:", ", ".join(stale))
        return 1
    print(f"{len(icons)} icon" + (f"; đã ghi {', '.join(stale)}" if stale and "--check" not in sys.argv else "; đã khớp"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
