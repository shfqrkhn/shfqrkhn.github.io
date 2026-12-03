"""Assemble sources/apps/APPS-APPS-BlipBridge-v0.1.0.html from sources/blipbridge/."""
import base64
import hashlib
import os
import re
import sys

sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
sys.path.insert(0, OM)
from paths import OUT, APPS_DIR
import fetch_tabler

SRC = os.path.join(ROOT, "sources", "blipbridge")
DEST = os.path.join(APPS_DIR, "APPS-APPS-BlipBridge-v0.1.0.html")
TB = {}


def icon(slug):
    if slug not in TB:
        p = os.path.join(fetch_tabler.PACK, "outline", slug + ".svg")
        TB[slug] = fetch_tabler.inner(open(p, "rb").read())
    return '<svg class="tb" viewBox="0 0 24 24" aria-hidden="true" focusable="false">%s</svg>' % TB[slug]


def sha_csp(data):
    b = data.replace("\r\n", "\n").encode("utf-8")
    return "sha256-" + base64.b64encode(hashlib.sha256(b).digest()).decode()


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def inline_scripts():
    demo = read(os.path.join(SRC, "demo-mode.js"))
    sim = read(os.path.join(SRC, "transport-sim.js"))
    main = read(os.path.join(SRC, "app-main.js"))
    demo_ui = read(os.path.join(SRC, "demo-ui.js"))
    return [("demo", demo), ("sim", sim), ("main", main), ("demo-ui", demo_ui)]


def build_page():
    ui = re.sub(
        r"\n\s*",
        "\n",
        re.sub(r"/\*.*?\*/", "", read(os.path.join(OUT, "scripts", "ui.css")), flags=re.S).strip(),
    )
    extra = read(os.path.join(SRC, "app.css"))
    style = "/* OMNEVUM KIT:BEGIN */\n" + ui + "\n/* OMNEVUM KIT:END */\n/* BlipBridge */\n" + extra
    style_block = "\n" + style + "\n"
    style_hash = sha_csp(style_block)
    scripts = inline_scripts()

    def inline_body(js):
        return "\n" + js.replace("\r\n", "\n") + "\n"

    script_hashes = [sha_csp(inline_body(s[1])) for s in scripts]
    csp = (
        "default-src 'none'; script-src %s; style-src '%s'; img-src data: blob:; connect-src 'none'; "
        "worker-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'"
        % (" ".join("'%s'" % h for h in script_hashes), style_hash)
    )
    body = read(os.path.join(SRC, "page-body.html"))
    for tok, slug in (
        ("house", "home"),
        ("sun", "sun"),
        ("trash", "trash"),
        ("remote", "device-tv"),
        ("antenna", "radio"),
        ("device", "device-mobile"),
    ):
        body = body.replace("@@ICON:%s@@" % tok, icon(slug))
    script_tags = "".join("<script>%s</script>\n" % inline_body(s[1]) for s in scripts)
    lic = read(os.path.join(SRC, "licences.html"))
    favicon = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E"
        "%3Cpath fill='none' stroke='%232a5584' stroke-width='2' d='M8 7h8l2 3v11H6V10l2-3z'/%3E%3C/svg%3E"
    )
    page = """<!doctype html>
<html lang="en" data-app data-look="auto">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="color-scheme" content="light dark">
<meta name="description" content="Pair once, then remote, mesh and status views offline on this device.">
<meta name="application-version" content="0.1.0">
<title>BlipBridge Device Companion</title>
<link rel="icon" href="{favicon}">
<style>{style_block}</style>
</head>
<body>
<a class="skip" href="#main">Skip</a>
{body}
{lic}
{scripts}
</body>
</html>
""".format(csp=csp, favicon=favicon, style_block=style_block, body=body, lic=lic, scripts=script_tags)
    with open(DEST, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("Wrote", DEST, "(%d bytes)" % len(page.encode("utf-8")))


if __name__ == "__main__":
    if not os.path.isdir(SRC):
        sys.exit("missing " + SRC)
    build_page()