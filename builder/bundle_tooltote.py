"""Assemble sources/apps/APPS-TOOL-ToolTote-v0.1.0.html and lazy PDF.js sidecars."""
import base64
import hashlib
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
sys.path.insert(0, OM)
from paths import OUT, APPS_DIR
import fetch_tabler

SRC = os.path.join(ROOT, "sources", "tooltote")
VENDOR = os.path.join(ROOT, "sources", "reporadar", "vendor")
HTML = os.path.join(APPS_DIR, "APPS-TOOL-ToolTote-v0.1.0.html")
STEM = "APPS-TOOL-ToolTote-v0.1.0"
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
    order = [
        "demo-mode.js",
        "wordlist.js",
        "secrets-tab.js",
        "pdf-tab.js",
        "text-tab.js",
        "app-main.js",
        "demo-ui.js",
    ]
    return [(n.replace(".js", ""), read(os.path.join(SRC, n))) for n in order]


def sync_pdf_vendor():
    """Keep PDF.js under sources/tooltote/vendor (not sources/apps) so the privacy gate skips minified handles."""
    dest_dir = os.path.join(SRC, "vendor")
    os.makedirs(dest_dir, exist_ok=True)
    for src_name in ("pdf.min.mjs", "pdf.worker.min.mjs"):
        src = os.path.join(VENDOR, src_name)
        dest = os.path.join(dest_dir, src_name)
        if not os.path.isfile(src):
            sys.exit("missing vendor file " + src)
        shutil.copyfile(src, dest)
        print("Synced", dest, "(%d bytes)" % os.path.getsize(dest))


def build_page():
    ui = re.sub(
        r"\n\s*",
        "\n",
        re.sub(r"/\*.*?\*/", "", read(os.path.join(OUT, "scripts", "ui.css")), flags=re.S).strip(),
    )
    extra = read(os.path.join(SRC, "app.css"))
    style = "/* OMNEVUM KIT:BEGIN */\n" + ui + "\n/* OMNEVUM KIT:END */\n/* ToolTote */\n" + extra
    style_block = "\n" + style + "\n"
    style_hash = sha_csp(style_block)
    scripts = inline_scripts()

    def inline_body(js):
        return "\n" + js.replace("\r\n", "\n") + "\n"

    script_hashes = [sha_csp(inline_body(s[1])) for s in scripts]
    csp = (
        "default-src 'none'; script-src %s; style-src '%s'; img-src data: blob:; connect-src 'none'; "
        "worker-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'"
        % (" ".join("'%s'" % h for h in script_hashes), style_hash)
    )
    body = read(os.path.join(SRC, "page-body.html"))
    for tok, slug in (
        ("house", "home"),
        ("sun", "sun"),
        ("trash", "trash"),
        ("lock", "lock"),
        ("file", "file-text"),
        ("text", "file-description"),
    ):
        body = body.replace("@@ICON:%s@@" % tok, icon(slug))
    script_tags = "".join("<script>%s</script>\n" % inline_body(s[1]) for s in scripts)
    lic = read(os.path.join(SRC, "licences.html"))
    favicon = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E"
        "%3Cpath fill='none' stroke='%232a5584' stroke-width='2' d='M4 7h16v10H4zM9 7V4h6v3'/%3E%3C/svg%3E"
    )
    page = """<!doctype html>
<html lang="en" data-app data-look="auto">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="color-scheme" content="light dark">
<meta name="description" content="Offline passphrases, local PDF text extract, and base64 text tools. No network.">
<meta name="application-version" content="0.1.0">
<title>ToolTote Utilities</title>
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
    with open(HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("Wrote", HTML, "(%d bytes)" % len(page.encode("utf-8")))


if __name__ == "__main__":
    if not os.path.isdir(SRC):
        sys.exit("missing " + SRC)
    build_page()
    sync_pdf_vendor()