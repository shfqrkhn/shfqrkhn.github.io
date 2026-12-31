"""Built app pages allow same-origin fetches (factory reset reads the storage map) and carry an icon link.
Unit checks run anywhere; the built-site checks need site/ (the post-build gate runs this file)."""
import glob
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from html_tools import csp_allow_self_connect, csp_allow_select_attr, ensure_favicon
from paths import OUT

import json

REG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry.json"), encoding="utf-8"))["pages"]


def page(policy):
    return ('<!doctype html><html><head><meta http-equiv="Content-Security-Policy" content="%s"></head><body></body></html>' % policy).encode()


def policy_of(out):
    return re.search(rb'Content-Security-Policy" content="([^"]*)"', out).group(1).decode()


def directive(pol, name):
    for part in pol.split(";"):
        bits = part.split()
        if bits and bits[0] == name:
            return bits[1:]
    return None


class ConnectSrc(unittest.TestCase):
    def test_connect_none_becomes_self(self):
        pol = policy_of(csp_allow_self_connect(page("default-src 'none'; connect-src 'none'; script-src 'self'")))
        self.assertEqual(directive(pol, "connect-src"), ["'self'"])

    def test_connect_self_keeps_hosts(self):
        pol = policy_of(csp_allow_self_connect(page("default-src 'none'; connect-src https://a.example https://b.example")))
        self.assertEqual(directive(pol, "connect-src"), ["'self'", "https://a.example", "https://b.example"])

    def test_connect_absent_is_added(self):
        pol = policy_of(csp_allow_self_connect(page("default-src 'none'; script-src 'self'")))
        self.assertEqual(pol, "default-src 'none'; connect-src 'self'; script-src 'self'")

    def test_connect_absent_keeps_default_sources(self):
        pol = policy_of(csp_allow_self_connect(page("default-src https://cdn.example; script-src 'self'")))
        self.assertEqual(directive(pol, "connect-src"), ["'self'", "https://cdn.example"])

    def test_connect_already_self_unchanged(self):
        raw = page("default-src 'none'; connect-src 'self' https://a.example")
        self.assertEqual(csp_allow_self_connect(raw), raw)

    def test_no_policy_unchanged(self):
        raw = b"<!doctype html><html><head></head></html>"
        self.assertEqual(csp_allow_self_connect(raw), raw)


class SelectStyleAttr(unittest.TestCase):
    """WebKit styles a native <select> through an inline style that a hash-only style-src refuses."""
    def test_select_on_hash_only_page_gets_attr(self):
        raw = page("default-src 'none'; style-src 'self' 'sha256-x'").replace(b"<body>", b"<body><select></select>")
        pol = policy_of(csp_allow_select_attr(raw))
        self.assertEqual(directive(pol, "style-src-attr"), ["'unsafe-inline'"])
        self.assertEqual(directive(pol, "style-src"), ["'self'", "'sha256-x'"])

    def test_script_built_select_gets_attr(self):
        raw = page("default-src 'none'; style-src 'sha256-x'").replace(b"<body>", b"<body><script>document.createElement('select')</script>")
        self.assertEqual(directive(policy_of(csp_allow_select_attr(raw)), "style-src-attr"), ["'unsafe-inline'"])

    def test_no_select_unchanged(self):
        raw = page("default-src 'none'; style-src 'self' 'sha256-x'")
        self.assertEqual(csp_allow_select_attr(raw), raw)

    def test_unsafe_inline_style_unchanged(self):
        raw = page("default-src 'none'; style-src 'self' 'unsafe-inline'").replace(b"<body>", b"<body><select></select>")
        self.assertEqual(csp_allow_select_attr(raw), raw)

    def test_existing_attr_directive_unchanged(self):
        raw = page("default-src 'none'; style-src 'sha256-x'; style-src-attr 'none'").replace(b"<body>", b"<body><select></select>")
        self.assertEqual(csp_allow_select_attr(raw), raw)


class Favicon(unittest.TestCase):
    SVG = b'<path d="M4 4h16v16H4z"/>'

    def test_favicon_added_when_missing(self):
        out = ensure_favicon(page("default-src 'none'; img-src 'self'"), self.SVG, 210)
        self.assertEqual(len(re.findall(rb'<link rel="icon" href="data:image/svg\+xml,', out)), 1)
        self.assertIn(b"hsl%28210", out)

    def test_favicon_not_doubled(self):
        raw = page("default-src 'none'").replace(b"</head>", b'<link rel="icon" href="x.svg"></head>')
        self.assertEqual(ensure_favicon(raw, self.SVG, 10), raw)

    def test_favicon_goes_in_real_head(self):
        raw = page("default-src 'none'").replace(b"<meta", b"<script>var s='</head>';</script><meta").replace(b"</head><body>", b"</head>\n<body>")
        out = ensure_favicon(raw, self.SVG, 10)
        self.assertIn(b"var s='</head>';", out)
        self.assertLess(out.index(b"<meta"), out.index(b'<link rel="icon"'))

    def test_favicon_img_src_allows_data(self):
        pol = policy_of(ensure_favicon(page("default-src 'none'; img-src 'none'"), self.SVG, 10))
        self.assertEqual(directive(pol, "img-src"), ["data:"])

    def test_favicon_href_has_no_quote_or_angle(self):
        href = re.search(rb'<link rel="icon" href="([^"]*)"', ensure_favicon(page("default-src 'none'"), self.SVG, 10)).group(1)
        self.assertNotRegex(href, rb"[<>\"']")


def built_pages(archived):
    for p in REG:
        if p.get("form", "single") == "remote" or p.get("sensitive") or bool(p.get("archived")) != archived or p.get("standalone_sha256"):
            continue
        path = os.path.join(OUT, p["kind"], p["slug"], "index.html")
        if os.path.exists(path):
            with open(path, "rb") as f:
                yield p["id"], f.read()


@unittest.skipUnless(os.path.isdir(os.path.join(OUT, "apps")), "site not built")
class BuiltSite(unittest.TestCase):
    def test_built_pages_allow_self_connect(self):
        bad = []
        for pid, raw in built_pages(False):
            m = re.search(rb'Content-Security-Policy" content="([^"]*)"', raw)
            if not m:
                continue
            pol = m.group(1).decode()
            src = directive(pol, "connect-src")
            if src is None:
                src = directive(pol, "default-src")
            if src is not None and "'self'" not in src:
                bad.append(pid)
        self.assertEqual(bad, [], "pages whose CSP blocks same-origin fetch (factory reset cannot read its storage map)")

    def test_built_pages_have_an_icon(self):
        # sized PNG sets (16 and 32 px) are fine; the build only adds one where none exists (see test_favicon_not_doubled)
        bad = [pid for pid, raw in built_pages(False)
               if not re.search(rb"<link\b[^>]*\brel=[\"']?(?:shortcut\s+)?icon\b", raw, re.I)]
        self.assertEqual(bad, [], "pages without an icon link")


if __name__ == "__main__":
    unittest.main(verbosity=1)
