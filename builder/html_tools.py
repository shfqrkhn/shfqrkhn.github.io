"""Small HTML-parser helpers shared by build and source-analysis checks."""
from html.parser import HTMLParser


class _TagParser(HTMLParser):
    def __init__(self, capture_tags):
        super().__init__(convert_charrefs=False)
        self.capture_tags = {tag.lower() for tag in capture_tags}
        self.tags = []
        self.blocks = []
        self._active = []

    def handle_starttag(self, tag, attrs):
        values = {}
        for name, value in attrs:
            values.setdefault(name.lower(), value)
        self.tags.append((tag, values))
        if tag in self.capture_tags:
            block = {"tag": tag, "attrs": values, "chunks": [], "line": self.getpos()[0]}
            self.blocks.append(block)
            self._active.append(block)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        for block in self._active:
            block["chunks"].append(data)

    def handle_entityref(self, name):
        self.handle_data("&%s;" % name)

    def handle_charref(self, name):
        self.handle_data("&#%s;" % name)

    def handle_endtag(self, tag):
        for index in range(len(self._active) - 1, -1, -1):
            if self._active[index]["tag"] == tag:
                del self._active[index:]
                break


def parse_html(source, capture_tags=("script", "style", "template")):
    """Return actual start-tag attributes and text blocks captured by HTMLParser.

    Attribute dictionaries preserve the first value for duplicate names, as
    browsers do. Text from nested elements is included in parent captures such
    as a template containing a gzip payload.
    """
    parser = _TagParser(capture_tags)
    parser.feed(source)
    parser.close()
    blocks = [
        {"tag": block["tag"], "attrs": block["attrs"], "text": "".join(block["chunks"]), "line": block["line"]}
        for block in parser.blocks
    ]
    return parser.tags, blocks


# ---- CSP and head helpers used by build.py (bytes in, bytes out)
import re as _re
from urllib.parse import quote as _quote

_CSP_META = _re.compile(rb'(<meta[^>]+http-equiv=["\']Content-Security-Policy["\'][^>]+content=")([^"]*)(")', _re.I)


def _edit_csp(out, fn):
    """Apply fn(policy: bytes) -> bytes to the page's CSP meta content; a page without one is returned unchanged."""
    m = _CSP_META.search(out)
    if not m:
        return out
    return out[:m.start(2)] + fn(m.group(2)) + out[m.end(2):]


def _directive(policy, name):
    return _re.search(rb"(?:^|;)\s*(" + _re.escape(name) + rb")((?:\s+[^;]*)?)(?=;|$)", policy, _re.I)


def csp_add_source(out, name, source, after=b"default-src"):
    """Make directive `name` allow `source`, keeping every source it already lists ('none' is dropped).
    A policy without the directive gains it right after `after` (default-src when `after` is absent)."""
    def fn(policy):
        m = _directive(policy, name)
        if m:
            parts = m.group(2).split()
            if source in parts:
                return policy
            parts = [source] + [p for p in parts if p != b"'none'"]
            return policy[:m.start(2)] + b" " + b" ".join(parts) + policy[m.end(2):]
        # An absent directive falls back to default-src, so the new one starts from those sources to stay no narrower.
        # With no default-src either, nothing restricts the fetch and the policy is left alone.
        d = _directive(policy, b"default-src")
        if not d:
            return policy
        parts = [source] + [p for p in d.group(2).split() if p not in (b"'none'", source)]
        a = _directive(policy, after) or d
        return policy[:a.end()] + b"; " + name + b" " + b" ".join(parts) + policy[a.end():]
    return _edit_csp(out, fn)


def csp_allow_self_connect(out):
    """Same-origin fetches (reset.js reads scripts/rebuild/storage-map.json) need connect-src 'self'."""
    return csp_add_source(out, b"connect-src", b"'self'")


_ICON_LINK = _re.compile(rb"<link\b[^>]*\brel=[\"']?(?:(?:shortcut|alternate)\s+)?icon[\"'\s>]", _re.I)


def ensure_favicon(out, svg_inner, hue):
    """Give a page with no icon link its own hub icon as a data-URI favicon, so browsers stop asking for /favicon.ico.
    svg_inner is the inner geometry of a vendored 24 px outline icon; the stroke takes the page hue."""
    end = _re.search(rb"</head>(?=\s*<body\b)", out, _re.I)  # the real head end, not a "</head>" inside an inline script
    if not end:
        end = _re.search(rb"</head>", out, _re.I)
    if _ICON_LINK.search(out[:end.start()] if end else b"") or not end:
        return out
    svg = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="hsl(%d 55%% 35%%)" '
           b'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' % int(hue)) + svg_inner + b"</svg>"
    href = b"data:image/svg+xml," + _quote(svg, safe="=:/").encode("ascii")
    out = out[:end.start()] + b'<link rel="icon" href="' + href + b'">\n' + out[end.start():]
    return csp_add_source(out, b"img-src", b"data:")


def csp_allow_select_attr(out):
    """WebKit renders a native <select> with an inline style, which a hash-only style-src refuses (console error on
    every load). style-src-attr 'unsafe-inline' allows style attributes only; <style> elements stay hash-pinned."""
    if not _re.search(rb"<select\b|createElement\(\s*[\"']select[\"']", out, _re.I):
        return out

    def fn(policy):
        s = _directive(policy, b"style-src")
        if not s or b"'unsafe-inline'" in s.group(2).split() or _directive(policy, b"style-src-attr"):
            return policy
        return policy[:s.end()] + b"; style-src-attr 'unsafe-inline'" + policy[s.end():]
    return _edit_csp(out, fn)
