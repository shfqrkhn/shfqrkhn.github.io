"""Build dist/APPS-LIFE-MellowMuffle-v<version>.html from src/humhaven.html.

Steps: inject curated stations, compute CSP hashes for the one inline script and
style, check size, dashes, unique ids and script syntax. Exit code 1 on any failure.
"""
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from builder.html_tools import parse_html

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "humhaven.html"
CURATED = ROOT / "src" / "curated.json"
MAX_BYTES = 6 * 1024 * 1024
CONNECT = "https://all.api.radio-browser.info https://*.api.radio-browser.info"


def sha(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode() + "'"


class Ids(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.dupes, self.styles, self.handlers = set(), [], 0, []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k == "id":
                if v in self.ids:
                    self.dupes.append(v)
                self.ids.add(v)
            if k == "style":
                self.styles += 1
            if k.startswith("on"):
                self.handlers.append((tag, k))


def build():
    data, errors, version = render(SRC.read_text(encoding="utf-8"))
    if errors:
        print("BUILD FAILED")
        for e in errors:
            print(" -", e)
        return 1
    out = ROOT / "dist" / ("APPS-LIFE-MellowMuffle-v" + version + ".html")
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(data)
    print("OK", out.relative_to(ROOT), len(data), "bytes")
    return 0


def render(html):
    """Return (bytes, errors, version) for a source text."""
    version = re.search(r'const VERSION = "([0-9.]+)";', html).group(1)
    curated = json.loads(CURATED.read_text(encoding="utf-8"))
    html = html.replace("/*CURATED*/[]", json.dumps(curated, ensure_ascii=True, separators=(",", ":")), 1)
    _, blocks = parse_html(html, capture_tags=("script", "style"))
    scripts = [block["text"] for block in blocks if block["tag"] == "script" and "src" not in block["attrs"]]
    styles = [block["text"] for block in blocks if block["tag"] == "style"]
    errors = []
    if len(scripts) != 1 or len(styles) != 1:
        errors.append("expected one inline script and one style")
    csp = ("default-src 'none'; script-src " + sha(scripts[0]) + "; style-src " + sha(styles[0]) +
           "; connect-src " + CONNECT + "; media-src https: data:; img-src 'self' data:; base-uri 'none'; form-action 'none'")
    html = html.replace("<!--CSP-->", '<meta http-equiv="Content-Security-Policy" content="' + csp + '">', 1)
    p = Ids()
    p.feed(html)
    if p.dupes:
        errors.append("duplicate ids: " + ", ".join(p.dupes))
    if p.styles:
        errors.append("style attributes present: %d" % p.styles)
    if p.handlers:
        errors.append("inline event handlers: %r" % p.handlers)
    for ch, name in (("–", "en dash"), ("—", "em dash")):
        if ch in html:
            errors.append(name + " found")
    data = html.encode("utf-8")
    if len(data) > MAX_BYTES:
        errors.append("size %d over budget" % len(data))
    node = shutil.which("node")
    if node:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
            f.write(scripts[0])
        r = subprocess.run([node, "--check", f.name], capture_output=True, text=True)
        Path(f.name).unlink()
        if r.returncode:
            errors.append("script syntax: " + r.stderr.strip()[:400])
    else:
        errors.append("NOT_RUN: node --check (node not found)")
    return data, errors, version


if __name__ == "__main__":
    sys.exit(build())
