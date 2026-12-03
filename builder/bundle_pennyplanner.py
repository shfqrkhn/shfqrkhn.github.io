"""Assemble sources/apps/APPS-FINA-PennyPlanner-v1.5.0.html from sources/pennyplanner/."""
from __future__ import annotations
import base64
import hashlib
import os
import re
import sys

sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
sys.path.insert(0, OM)
from paths import APPS_DIR
from rename import repair_csp

SRC = os.path.join(ROOT, "sources", "pennyplanner")
SCR = os.path.join(SRC, "scripts")
VERSION = "1.5.0"
OUT = os.path.join(APPS_DIR, "APPS-FINA-PennyPlanner-v%s.html" % VERSION)


def read(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def sha_csp(data: str) -> str:
    b = data.replace("\r\n", "\n").encode("utf-8")
    return "sha256-" + base64.b64encode(hashlib.sha256(b).digest()).decode()


def patch_body(html: str) -> str:
    html = html.replace('<p class="ttl">PennyPlanner Budget</p>', '<h1 class="ttl">PennyPlanner Budget</h1>')
    html = html.replace(
        "</header>",
        '</header>\n<div class="ff-demo-bar" role="toolbar" aria-label="Demo and reset">'
        '<p id="demo-banner" class="mut" hidden role="status">Demo ledger</p>'
        '<button type="button" class="btn primary" id="try-demo">Try demo</button>'
        '<button type="button" class="btn" id="exit-demo" hidden>Exit demo</button>'
        '<button type="button" class="ib" id="factory-reset" aria-label="Factory reset" title="Factory reset">'
        '<svg class="tb" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16"/><path d="M10 11v6"/><path d="M14 11v6"/>'
        '<path d="M5 7l1 12a2 2 0 0 0 2 2h8a2 2 0 0 0 2 -2l1 -12"/>'
        '<path d="M9 7v-3a1 1 0 0 1 1 -1h4a1 1 0 0 1 1 1v3"/></svg></button></div>',
        1,
    )
    return html


def build_page() -> str:
    legacy_style = read(os.path.join(SCR, "legacy-styles.css"))
    app_css = read(os.path.join(SRC, "app.css"))
    env_css = read(os.path.join(SRC, "envelope-design.css"))
    style_block = legacy_style + "\n/* PENNY CLEAN-ROOM */\n" + app_css + "\n/* ENVELOPES+TILL */\n" + env_css + "\n"
    style_inline = "\n" + style_block + "\n"

    ff_defaults = read(os.path.join(SCR, "categories.json")).strip()
    content_meta = read(os.path.join(SCR, "content-meta.json")).strip()
    script_chunks = [
        read(os.path.join(SRC, "demo-mode.js")),
        read(os.path.join(SCR, "look.js")),
        read(os.path.join(SRC, "factory-reset.js")),
        read(os.path.join(SCR, "app-bundle.js")),
        read(os.path.join(SCR, "content-meta-boot.js")),
        read(os.path.join(SCR, "retire-boot.js")),
        read(os.path.join(SRC, "demo-ui.js")),
        read(os.path.join(SRC, "envelope-till.js")),
    ]

    def wrap(js: str) -> str:
        return "\n" + js + "\n"

    script_hashes = [sha_csp(wrap(s)) for s in script_chunks]
    csp = (
        "default-src 'none'; script-src %s; style-src 'unsafe-inline'; img-src data: blob:; "
        "font-src data:; connect-src 'none'; frame-src blob:; worker-src blob:; object-src 'none'; "
        "base-uri 'none'; form-action 'none'"
        % " ".join("'%s'" % h for h in script_hashes)
    )

    raw_body = read(os.path.join(SCR, "body-inner.html"))
    if "<footer" in raw_body:
        head, tail = raw_body.split("<footer", 1)
        tail = "<footer" + tail
    else:
        head, tail = raw_body, ""
    json_blocks = (
        '\n<script type="application/json" id="ff-defaults">\n'
        + ff_defaults
        + "\n</script>\n"
        + '<script type="application/json" id="content-meta">'
        + content_meta
        + "</script>\n"
    )
    body = patch_body(head.rstrip() + json_blocks + tail)
    body = re.sub(r"PennyPlanner Budget 1\.4\.28", "PennyPlanner Budget %s" % VERSION, body)
    script_tags = "".join("<script>%s</script>\n" % wrap(s).replace("</script>", "<\\/script>") for s in script_chunks)

    page = f"""<!doctype html>
<html lang="en" data-app data-look="auto" style="--hue:243">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="version" content="{VERSION}-single">
<meta name="theme-color" content="#faf8f4">
<meta name="description" content="PennyPlanner Budget is an offline money tracker for accounts, budgets and reports. Data stays on this device unless you export it.">
<title>PennyPlanner Budget</title>
<link rel="icon" href="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAzMiAzMiI+PHJlY3Qgd2lkdGg9IjMyIiBoZWlnaHQ9IjMyIiByeD0iNCIgZmlsbD0iIzJENkE0NCIvPjxwYXRoIGQ9Ik03IDEwaDE4TTcgMTVoMThNNyAyMWgxOE03IDI1aDE4IiBzdHJva2U9IiNGRkZDRjUiIHN0cm9rZS13aWR0aD0iMiIvPjwvc3ZnPg==" type="image/svg+xml">
<style>{style_inline}</style>
</head>
<body>
{body}
{script_tags}
</body>
</html>
"""
    page, _ = repair_csp(page.replace("\r\n", "\n"))
    return page


def main() -> int:
    os.makedirs(APPS_DIR, exist_ok=True)
    page = build_page()
    open(OUT, "w", encoding="utf-8", newline="\n").write(page)
    import patch_tabler_js

    patch_tabler_js.patch_penny()
    page = open(OUT, encoding="utf-8").read()
    page, _ = repair_csp(page)
    open(OUT, "w", encoding="utf-8", newline="\n").write(page)
    sz = os.path.getsize(OUT)
    print("Wrote %s (%d bytes, %.2f MB)" % (OUT, sz, sz / 1_000_000))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())