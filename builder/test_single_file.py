#!/usr/bin/env python3
"""Single-file downloads: each app page offers one HTML file that needs no other file from the site."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys

OM = os.environ.get("OMNEVUM_BUILDER") or os.path.dirname(os.path.abspath(__file__))
if OM not in sys.path:
    sys.path.insert(0, OM)
from paths import OUT  # noqa: E402
import single_file  # noqa: E402

sys.path.insert(0, os.path.join(OUT, "scripts"))
from check_pages import csp_gaps  # noqa: E402

errors: list[str] = []


def check(ok, msg):
    if not ok:
        errors.append(msg)


def markup(page: str) -> str:
    """The page without script and style bodies, so only real tags are matched."""
    return re.sub(r"(<(script|style)\b[^>]*>).*?(</\2>)", r"\1\3", page, flags=re.S | re.I)


def check_download(where: str, page: str):
    tags = markup(page)
    check(not re.search(r"<script\b[^>]*\ssrc\s*=", tags, re.I), where + ": a script is still a separate file")
    for link in re.findall(r"<link\b[^>]*>", tags, re.I):
        check('href="data:' in link, where + ": a link to another file: " + link[:100])
    check(not re.search(r"""\s(?:href|src|data-href)\s*=\s*["']\.{1,2}/""", tags), where + ": a relative link would break")
    check(not re.search(r"""<[a-z]+\b[^<>\n]*\s(?:href|src)\s*=\s*\\?["']\.{1,2}/[a-z0-9]""", page), where + ": a script builds a relative link")
    check("data saved on the site is not visible here" in page, where + ": no note about site data")
    check("omn-frame-download\"" not in tags, where + ": the download offers itself")
    check(not re.search(r"serviceWorker\s*\.\s*register\(\s*[\"']", page), where + ": registers a worker file")
    for gap in csp_gaps(page):
        errors.append(where + ": " + gap)


def pin(body: str) -> str:
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()


def check_unit():
    app = "var a = 1;"
    src = (
        '<!doctype html><html lang="en"><head>'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'self\' %s; style-src \'unsafe-inline\'; connect-src \'self\'">'
        '<link rel="stylesheet" href="../../scripts/rebuild/themes.css">\n'
        '<script src="../../scripts/personalize.js"></script>\n'
        '<script src="../../scripts/rebuild/app-frame-boot.js" defer></script>\n'
        '</head><body><a id="back-to-hub" href="../../">Back</a><a href="../mellowmuffle-radio/#w">Radio</a>'
        "<script>%s</script></body></html>" % (pin(app), app)
    ).encode()
    linked = single_file.add_link(src, "demo").decode()
    check('href="./demo.html" download' in linked, "unit: the page has no download link")
    out = single_file.standalone(
        single_file.add_link(src, "demo"), "https://example.test", {"mellowmuffle-radio": "apps"}
    ).decode()
    check_download("unit", out)
    check("https://example.test/apps/mellowmuffle-radio/#w" in out, "unit: a sibling link does not point at the site")
    check("OMNEVUM_STORAGE_MAP" in out, "unit: the storage map is not carried")
    order = [out.find(marker) for marker in ("<script>var a = 1;", "Omnevum vault.", "Shared factory reset.")]
    check(-1 not in order and order == sorted(order), "unit: the deferred frame chain must run after the app")
    blob_page = ('<!doctype html><html><head><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'self\'; connect-src data: blob: https://api.example.com"></head><body></body></html>')
    check(not any("connect-src" in g for g in csp_gaps(blob_page)), "unit: data/blob connect-src is not a network allowance")
    wild_page = blob_page.replace("data: blob: https://api.example.com", "https:")
    check(any("connect-src" in g for g in csp_gaps(wild_page)), "unit: https: connect-src is still flagged")


def check_built():
    reg = os.path.join(OUT, "index.html")
    if not os.path.isfile(reg):
        errors.append("no built site")
        return 0
    hub = open(reg, encoding="utf-8").read()
    catalog = json.loads(re.search(r'id="catalogData">(.*?)</script>', hub, re.S).group(1))
    count = 0
    for a in catalog["apps"]:
        if a.get("form", "single") != "single" or a.get("sensitive"):
            continue
        rel = a["address"].removeprefix("./").rstrip("/")
        folder = rel.rsplit("/", 1)[-1]
        index = open(os.path.join(OUT, rel, "index.html"), encoding="utf-8").read()
        path = os.path.join(OUT, rel, folder + ".html")
        if a["id"] in single_file.NO_DOWNLOAD:
            check(not os.path.exists(path), rel + ": excluded but has a download")
            check("omn-frame-download\"" not in index, rel + ": excluded but links a download")
            continue
        check('href="./%s.html" download' % folder in index, rel + ": no download link")
        if not os.path.isfile(path):
            errors.append(rel + ": no download file")
            continue
        check_download(rel, open(path, encoding="utf-8").read())
        count += 1
    check(count > 0, "no downloads were built")
    return count


def main() -> int:
    check_unit()
    count = check_built()
    if errors:
        for e in errors:
            print("FAIL " + e)
        print("test_single_file: %d problem(s)" % len(errors))
        return 1
    print("test_single_file: OK (%d downloads)" % count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
