#!/usr/bin/env python3
"""Assemble the DrizzleDiva single-file page (standard library only, same input gives the same output).

    python sources/drizzlediva/scripts/build_page.py

Then run  python builder/build.py , which expands the shared-engine markers and re-pins the page's policy."""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
SRC = ROOT / "src"
VERSION = "0.1.0"
OUT = REPO / "sources" / "apps" / ("APPS-APPS-DrizzleDiva-v%s.html" % VERSION)
sys.path.insert(0, str(REPO / "builder"))
sys.dont_write_bytecode = True
import fetch_tabler  # noqa: E402  the site's own checked icon reader


def rd(name):
    return (SRC / name).read_text(encoding="utf-8").replace("\r\n", "\n").strip()


def pin(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode() + "'"


def icon(m):
    raw = Path(fetch_tabler.PACK, "outline", m.group(1) + ".svg").read_bytes()
    return '<svg class="tb" viewBox="0 0 24 24" aria-hidden="true" focusable="false">%s</svg>' % fetch_tabler.inner(raw)


def build():
    api = rd("api.js")
    hosts = json.loads(re.search(r"const HOSTS = (\[[^\]]*\]);", api).group(1).replace("'", '"'))
    hosts += json.loads(re.search(r"const HOSTS = (\[[^\]]*\]);", rd("feeds.js")).group(1).replace("'", '"'))
    css = "\n" + rd("app.css") + "\n"
    scripts = ["\n%s\n" % s for s in ("@@LOOK-BOOTSTRAP@@", "@@BACKUP-CORE@@", rd("logic.js"), api, rd("land.js"), rd("globe.js"), rd("feeds.js"), rd("around.js"), rd("app.js"))]
    for part in scripts + [css]:
        assert "</script" not in part.lower() and "</style" not in part.lower()
    csp = ("default-src 'none'; script-src %s; style-src %s; img-src data:; connect-src %s; frame-src 'self'; base-uri 'none'; form-action 'none'"
           % (" ".join(map(pin, scripts)), pin(css), " ".join("https://" + h for h in hosts)))
    page = rd("index.html") + "\n"
    page = re.sub(r"@@ICON:([a-z-]+)@@", icon, page)
    for mark, text in (("{{CSP}}", '<meta http-equiv="Content-Security-Policy" content="%s">' % csp), ("{{CSS}}", css), ("{{VERSION}}", VERSION),
                       ("{{SCRIPTS}}", "\n".join("<script>%s</script>" % s for s in scripts))):
        assert page.count(mark) == 1, mark
        page = page.replace(mark, text)
    return page.encode("utf-8")


if __name__ == "__main__":
    data = build()
    OUT.write_bytes(data)
    print("wrote %s (%d bytes)" % (OUT.relative_to(REPO).as_posix(), len(data)))
