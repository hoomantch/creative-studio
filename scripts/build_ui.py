#!/usr/bin/env python3
"""Assemble ui/index.html from fragments under ui/src/.

Layout (always concatenated in this order):
    ui/src/shell_head.html            <!DOCTYPE> .. topbar/rail/dock/toasts .. <main ...>
    ui/src/screens/{home,image,video,motion,system}.html   one <section> per tab
    ui/src/shell_mid.html             </main> .. status bar / modals .. <script>
    ui/src/app/core.js                function studioApp(){ ... const base = {...}; return applyUiExt(base, I18N); }
    ui/src/ext/*.js                   function <name>Ext(I18N){ ... }  (one file per screen, loaded before core.js in the same <script>)
    ui/src/shell_tail.html            </script></body></html>

Usage:
    python scripts\\build_ui.py           # write ui/index.html (atomic)
    python scripts\\build_ui.py --check   # exit 1 if ui/index.html is stale vs fragments

Screen ownership: each screen lives in its own screens/<name>.html and ext/<name>.js;
never edit ui/index.html by hand (it is the build artifact).
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "ui" / "src"
OUT = ROOT / "ui" / "index.html"

SCREENS = ["home", "image", "video", "motion", "agent", "system"]


def read(rel):
    p = SRC / rel
    if not p.exists():
        raise SystemExit(f"build_ui: missing fragment ui/src/{rel}")
    txt = p.read_text(encoding="utf-8")
    if not txt.endswith("\n"):
        txt += "\n"
    return txt


def build():
    parts = [read("shell_head.html")]
    for s in SCREENS:
        parts.append(read(f"screens/{s}.html"))
    parts.append(read("shell_mid.html"))
    # screen extensions first so their function declarations exist when core runs
    for s in SCREENS:
        parts.append(f"/* ---- ui/src/ext/{s}.js ---- */\n")
        parts.append(read(f"ext/{s}.js"))
    parts.append("\n" + read("app/core.js"))
    parts.append(
        "\nfunction applyUiExt(base, I18N){\n"
        "  const names = ['home','image','video','motion','agent','system'];\n"
        "  for (const n of names){\n"
        "    const fn = {home:typeof homeExt==='function'?homeExt:null,"
        "image:typeof imageExt==='function'?imageExt:null,"
        "video:typeof videoExt==='function'?videoExt:null,"
        "motion:typeof motionExt==='function'?motionExt:null,"
        "agent:typeof agentExt==='function'?agentExt:null,"
        "system:typeof systemExt==='function'?systemExt:null}[n];\n"
        "    if (!fn) continue;\n"
        "    const ext = fn(I18N);\n"
        "    if (ext && typeof ext === 'object') Object.defineProperties(base, Object.getOwnPropertyDescriptors(ext));\n"
        "  }\n"
        "  return base;\n"
        "}\n"
    )
    parts.append(read("shell_tail.html"))
    return "".join(parts)


def main():
    html = build()
    if "--check" in sys.argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if cur != html:
            print("STALE: ui/index.html differs from ui/src fragments; run python scripts\\build_ui.py")
            sys.exit(1)
        print("ui/index.html OK (%d bytes)" % len(html.encode("utf-8")))
        return
    fd, tmp = tempfile.mkstemp(prefix="index.", suffix=".tmp", dir=str(OUT.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(html)
        os.replace(tmp, OUT)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    print("wrote ui/index.html (%d bytes)" % len(html.encode("utf-8")))


if __name__ == "__main__":
    main()
