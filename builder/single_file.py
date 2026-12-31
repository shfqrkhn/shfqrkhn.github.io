"""One HTML file per app, to keep and open from disk: the built page with the shared frame inlined.

A file: page has no origin and no sibling files, so nothing may be loaded by path. The shared scripts and styles go inline with
their CSP pins, the storage map is carried in the page (fetch cannot read a file), links to the site become full addresses and the
hub link is hidden. The service worker is not carried: sw-update.js registers only over https or on localhost.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re

from html_tools import parse_html
from paths import OUT, V

# id -> reason. A page listed here gets no download and no link.
NO_DOWNLOAD: dict[str, str] = {
    "planepeeper-flight-map": "The hosted entry point is already the single-file build.",
}

NOTE = ("Downloaded copy: data saved on the site is not visible here, and the site does not see data saved here. "
        "Move data with this app's own export and import. Network features may not work.")
BOOT_CSS = ("tokens.css", "app-frame.css", "themes.css")
BOOT_JS = ("vault.js", "reset.js", "reset-ui.js", "demo-mode.js", "sw-update.js", "app-frame.js")
BOOT_TAG = b'<script src="../../scripts/rebuild/app-frame-boot.js" defer></script>'
SCRIPT_TAG = re.compile(rb'<script src="\.\./\.\./scripts/(?:rebuild/)?([a-z-]+\.js)"></script>')
STYLE_TAG = re.compile(rb'<link rel="stylesheet" href="\.\./\.\./scripts/rebuild/([a-z-]+\.css)">')
DOWNLOAD_LINK = re.compile(rb'<a class="omn-frame-download"[^>]*>[^<]*</a>')
FOOTER = b'<footer class="omn-frame-kit" data-omnevum-injected="1">'


def file_name(folder: str) -> str:
    return folder + ".html"


def add_link(page: bytes, folder: str) -> bytes:
    """The page on the site offers its download from the frame footer, which is made where a page has none."""
    link = ('<a class="omn-frame-download" href="./%s" download>Download as one file</a>' % file_name(folder)).encode()
    start = page.rfind(FOOTER)
    if start >= 0:
        end = page.index(b"</footer>", start)
        return page[:end] + link + page[end:]
    end = page.rfind(b"</body>")
    assert end >= 0, ("a page without a body end", folder)
    return page[:end] + FOOTER + link + b"</footer>\n" + page[end:]


def _read(*parts: str) -> bytes:
    with open(os.path.join(*parts), "rb") as f:
        return f.read().replace(b"\r\n", b"\n")


def _asset(name: str) -> bytes:
    if name == "personalize.js":
        return _read(OUT, "scripts", name)
    if name == "demo-mode.js":  # the copy under site/ is written late in the build
        return _read(V, "engine", name)
    return _read(OUT, "scripts", "rebuild", name)


def _block(tag: str, body: bytes) -> bytes:
    assert b"</" + tag.encode() not in body.lower(), ("inlined text would end its block early", body[:80])
    return b"<" + tag.encode() + b">" + body + b"</" + tag.encode() + b">"


def _script(name: str) -> bytes:
    out = _block("script", _asset(name))
    if name == "reset.js":
        data = json.dumps(json.loads(_read(V, "rebuild", "storage-map.json")), separators=(",", ":")).replace("<", "\\u003c")
        out = _block("script", ("window.OMNEVUM_STORAGE_MAP=%s;" % data).encode()) + b"\n" + out
    return out


def _before(page: bytes, mark: bytes, extra: bytes, last: bool = False) -> bytes:
    i = page.rfind(mark) if last else page.find(mark)
    assert i >= 0, ("mark not found", mark)
    return page[:i] + extra + page[i:]


def _pin_blocks(page: bytes) -> bytes:
    """Allow every inline script and style the file now holds: add the missing hashes to the page's own policy."""
    text = page.decode("utf-8")
    _, blocks = parse_html(text, capture_tags=("script", "style"))
    wanted: dict[bytes, list[bytes]] = {b"script-src": [], b"style-src": []}
    for block in blocks:
        kind = (block["attrs"].get("type") or "").split(";", 1)[0].strip().lower()
        if block["tag"] == "script" and (kind not in ("", "module", "text/javascript") or "src" in block["attrs"]):
            continue
        body = block["text"].encode("utf-8").replace(b"\r\n", b"\n")
        token = b"'sha256-" + base64.b64encode(hashlib.sha256(body).digest()) + b"'"
        wanted[b"script-src" if block["tag"] == "script" else b"style-src"].append(token)
    meta = re.search(rb'http-equiv="Content-Security-Policy"\s+content="([^"]*)"', page)
    assert meta, "a page without a policy"
    policy = meta.group(1)
    for directive, tokens in wanted.items():
        found = re.search(rb"(?<![\w-])" + directive + rb"(?![\w-])[^;]*", policy)
        assert found, ("the policy needs " + directive.decode())
        have = found.group(0).split()
        if b"'unsafe-inline'" in have and not any(t.startswith(b"'sha256-") for t in have):
            continue  # a hash would switch unsafe-inline off
        add = b"".join(b" " + t for t in dict.fromkeys(tokens) if t not in have)
        policy = policy[:found.end()] + add + policy[found.end():]
    return page[:meta.start(1)] + policy + page[meta.end(1):]


def standalone(page: bytes, site_url: str, folders: dict[str, str]) -> bytes:
    """The built page (with or without its download link) as one file. folders maps each page folder to its kind."""
    site = site_url.rstrip("/").encode()
    page = DOWNLOAD_LINK.sub(b"", page)
    # links first, so the selectors inside the frame scripts stay as written
    page = re.sub(rb"""(?<=["'])\.\./([a-z0-9-]+)/""",
                  lambda m: site + b"/" + folders[m[1].decode()].encode() + b"/" + m[1] + b"/" if m[1].decode() in folders else m[0], page)
    page = re.sub(rb"""<a\b[^<>]*\bid=["']back-to-hub["'][^<>]*>""", lambda m: re.sub(rb"""\s+href=["']\.\./\.\./["']""", b"", m[0]), page)
    page = re.sub(rb"""\bhref=(["'])\.\./\.\./(library/)""", lambda m: b"href=" + m[1] + site + b"/" + m[2], page)
    page = re.sub(rb"""\bhref=(["'])\.\./\.\./\1""", lambda m: b"href=" + m[1] + site + b"/" + m[1], page)

    page = STYLE_TAG.sub(lambda m: _block("style", _asset(m[1].decode())), page)
    page = SCRIPT_TAG.sub(lambda m: _script(m[1].decode()), page)
    if BOOT_TAG in page:  # deferred on the site, so its chain runs after the app: put it at the end of the body
        page = page.replace(BOOT_TAG, b"")
        page = _before(page, b"</head>", b"".join(_block("style", _asset(n)) + b"\n" for n in BOOT_CSS))
        page = _before(page, b"</body>", b"".join(_script(n) + b"\n" for n in BOOT_JS), last=True)
    assert not re.search(rb"""(?:src|href)=["']\.\./\.\./scripts/""", page.split(b"<body", 1)[0]), "a frame file was not inlined"
    page = _before(page, b"</head>", b'<meta name="robots" content="noindex">\n' + _block("style", b"#back-to-hub{display:none!important}.omn-frame-download-note{margin:1rem;font-size:.875rem}") + b"\n")
    note = b'<p class="omn-frame-download-note">' + NOTE.encode() + b"</p>\n"
    start = page.rfind(FOOTER)
    page = page[:start] + note + page[start:] if start >= 0 else _before(page, b"</body>", note, last=True)
    return _pin_blocks(page)
