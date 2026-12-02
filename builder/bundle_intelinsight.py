"""Assemble sources/apps/APPS-TOOL-IntelInsight-v0.1.0.html from sources/intelinsight/.
Run: python3 builder/bundle_intelinsight.py
Then: python3 builder/build.py"""
import base64, hashlib, os, re, sys
sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
sys.path.insert(0, OM)
from paths import OUT, APPS_DIR
import fetch_tabler

SRC = os.path.join(ROOT, "sources", "intelinsight")
VENDOR = os.path.join(SRC, "vendor")
DEST = os.path.join(APPS_DIR, "APPS-TOOL-IntelInsight-v0.1.0.html")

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


def vendor_block(name, body, global_name):
    return (
        "/* vendor: %s */\n(function(){var module={exports:{}};var exports=module.exports;\n%s\n"
        "window.%s=module.exports;})();\n" % (name, body, global_name)
    )


def build_vendors():
    parts = []
    parts.append(vendor_block("minisearch", read(os.path.join(VENDOR, "minisearch.min.js")), "MiniSearch"))
    parts.append(read(os.path.join(VENDOR, "papaparse.min.js")))
    parts.append(vendor_block("fflate", read(os.path.join(VENDOR, "fflate.min.js")), "fflate"))
    parts.append(
        "(function(){var module={exports:{}};var exports=module.exports;\n"
        + read(os.path.join(VENDOR, "tldts.min.js"))
        + "\nwindow.tldts=module.exports.parse?module.exports:module.exports;})();\n"
    )
    parts.append(read(os.path.join(VENDOR, "ipaddr.min.js")))
    parts.append(read(os.path.join(VENDOR, "diff.min.js")) + "\nwindow.Diff=Diff;\n")
    parts.append(read(os.path.join(VENDOR, "exifr-lite.umd.js")))
    return "\n".join(parts)


def inline_scripts():
    demo = read(os.path.join(SRC, "demo-mode.js"))
    vault = read(os.path.join(OUT, "scripts", "rebuild", "vault.js"))
    defend_catalog = read(os.path.join(SRC, "defend-catalog.js"))
    main = read(os.path.join(SRC, "app-main.js"))
    demo_ui = read(os.path.join(SRC, "demo-ui.js"))
    vendors = build_vendors()
    return [
        ("demo", demo),
        ("vendors", vendors),
        ("vault", vault),
        ("defend-catalog", defend_catalog),
        ("main", main),
        ("demo-ui", demo_ui),
    ]


def build_page():
    ui = re.sub(r"\n\s*", "\n", re.sub(r"/\*.*?\*/", "", read(os.path.join(OUT, "scripts", "ui.css")), flags=re.S).strip())
    extra = read(os.path.join(SRC, "app.css"))
    style = "/* OMNEVUM KIT:BEGIN */\n" + ui + "\n/* OMNEVUM KIT:END */\n/* IntelInsight */\n" + extra
    style_hash = sha_csp(style)
    scripts = inline_scripts()
    script_hashes = [sha_csp(s[1]) for s in scripts]
    csp = (
        "default-src 'none'; script-src %s; style-src '%s'; img-src data: blob:; connect-src 'none'; "
        "worker-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'"
        % (" ".join("'%s'" % h for h in script_hashes), style_hash)
    )
    body = read(os.path.join(SRC, "page-body.html"))
    for tok, slug in (
        ("house", "home"), ("sun", "sun"), ("download", "download"), ("upload", "upload"),
        ("trash", "trash"), ("tool", "tools"), ("briefcase", "briefcase"), ("book", "book"),
        ("lock", "lock"), ("search", "search"), ("topology", "topology-star-3"),
    ):
        body = body.replace("@@ICON:%s@@" % tok, icon(slug))
    script_tags = "".join('<script>\n%s\n</script>\n' % s[1].replace("\r\n", "\n") for s in scripts)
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
<meta name="description" content="Research, verify and connect open evidence on this device.">
<meta name="application-version" content="0.1.0">
<title>IntelInsight Workbench</title>
<link rel="icon" href="{favicon}">
<style>
{style}
</style>
</head>
<body>
<a class="skip" href="#main">Skip</a>
{body}
{lic}
{scripts}
</body>
</html>
""".format(csp=csp, favicon=favicon, style=style, body=body, lic=lic, scripts=script_tags)
    with open(DEST, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("Wrote", DEST, "(%d bytes)" % len(page.encode("utf-8")))


if __name__ == "__main__":
    if not os.path.isdir(SRC):
        sys.exit("missing " + SRC)
    build_page()