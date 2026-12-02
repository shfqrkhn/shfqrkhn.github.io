#!/usr/bin/env python3
"""Assemble sources/apps/APPS-GAME-SlySolve-v0.1.0.html from engine + UI scripts."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLY = os.path.join(ROOT, "sources", "slysolve")
DEST = os.path.join(ROOT, "sources", "apps", "APPS-GAME-SlySolve-v0.1.0.html")

def main():
    html = open(DEST, encoding="utf-8").read()
    demo = open(os.path.join(SLY, "demo-mode.js"), encoding="utf-8").read()
    engine = open(os.path.join(SLY, "engine.js"), encoding="utf-8").read()
    loopy = open(os.path.join(SLY, "loopy-bridges.js"), encoding="utf-8").read()
    engine = engine.replace("/*__LOOPY_BRIDGES__*/", loopy)
    ui = open(os.path.join(SLY, "app-ui.js"), encoding="utf-8").read()
    block = "<script>\n" + demo.rstrip() + "\n" + engine.rstrip() + "\n" + ui.rstrip() + "\n</script>"
    def _repl(_match):
        return block + "\n</body>"

    out, n = re.subn(r"<script>\n.*\n</script>\s*</body>", _repl, html, count=1, flags=re.DOTALL)
    if n != 1:
        raise SystemExit("could not replace script block in SlySolve page")
    open(DEST, "w", encoding="utf-8", newline="\n").write(out)
    print("wrote", DEST)

if __name__ == "__main__":
    main()