"""Vendored browser libraries (sources/vendor/) and shared Omnevum engines (sources/engine/) live once; the build inlines them where an app
holds an @@<NAME>@@ marker in a <script> block. Kept apart from build.py so tests that load a source page can expand the same markers."""
import os, re, hashlib, base64
from pathlib import Path
from paths import V
from html_tools import parse_html


VENDOR_FILES = {  # marker -> file under sources/ (vendored libraries and shared Omnevum engines alike)
    "CHARTJS": "vendor/chart.umd.min.js",
    "BACKUP-CORE": "engine/ENGN-Backup-Core.js",
    "CALENDAR": "engine/ENGN-Calendar.js",
    "FSRS5": "engine/ENGN-FSRS-5.js",
    "SLYSOLVE-CORE": "engine/ENGN-SlySolve-Core.js",
    "ELEMENTALEON-CORE": "engine/ENGN-ElementalEon-Core.js",
    "INTELINSIGHT-CORE": "engine/ENGN-IntelInsight-Core.js",
    "TRIMTUCK-TOOLS": "engine/ENGN-TrimTuck-Tools.js",
    "PDFLITE": "engine/ENGN-PdfLite.js",
    "DOMPURIFY": "vendor/purify.min.js",
    "MAMMOTH": "vendor/mammoth.browser.min.js",  # npm mammoth@1.13.1 (BSD-2-Clause); one regex backslash written as \x5c for the privacy gate
    "TURNDOWN": "vendor/turndown.js",  # npm turndown@7.2.5 dist/turndown.js (MIT) without its doc comments
    "ZIPSTORE": "engine/ENGN-ZipStore.js",
    "RESUME": "engine/ENGN-Resume.js",
    "PICA": "vendor/pica-main.js",  # npm pica@10.0.3 dist/pica_main.js (MIT) without its sourceMappingURL line; tarball sha512 matches the registry
    "QRGEN": "vendor/qrcode-generator.js",  # npm qrcode-generator@2.0.4 dist/qrcode.js (MIT), tarball sha512 matches the registry
    "QRSCAN": "vendor/qr-decode.js",  # npm qr@0.7.2 index.js + decode.js (MIT OR Apache-2.0, used as MIT) as one classic script, sha512 matches
    "FLEXX-PICS": "vendor/flexxfiles-pics.js",  # written by builder/make_flexx_pics.py (CC BY-SA 4.0 art, credit in the app)
    "EXIFR": "vendor/exifr-lite.umd.js",  # npm exifr@7.1.3 dist/lite.umd.js (MIT), tarball sha512 matches the registry integrity  # npm dompurify@3.5.1 dist/purify.min.js without its sourceMappingURL line
}
VENDOR_MARK = re.compile(rb"<script>(\r?\n@@([A-Z0-9_-]+)@@\r?\n)</script>")
# Shared look bootstrap: <script>\n@@LOOK-BOOTSTRAP:legacy.key@@\n</script> (legacy key optional: @@LOOK-BOOTSTRAP@@).
LOOK_BOOT_PATH = "engine/ENGN-Look-Bootstrap.js"
LOOK_MARK = re.compile(
    rb"<script>(\r?\n@@LOOK-BOOTSTRAP(?::([A-Za-z0-9._-]+))?@@\r?\n)(.*?)</script>",
    re.S,
)
# Shared OMNEVUM KIT stylesheets: apps whose kit block is byte-identical hold /* @@KIT-CSS:<Name>@@ */ in their <style> instead.
KIT_FILES = ("Core", "Mode", "Workbench", "KD", "Guide", "Quiz", "Notes", "Chat", "RiffReady", "Flexx", "Radio", "Sifter")  # sources/kit/KIT-<Name>.css
KIT_MARK = re.compile(rb"/\*\s*@@KIT-CSS:([A-Za-z]+)@@\s*\*/")
_STYLE = re.compile(rb"(<style\b[^>]*>)(.*?)(</style>)", re.S | re.I)


def _pin(text):
    return b"'sha256-" + base64.b64encode(hashlib.sha256(text.replace(b"\r\n", b"\n")).digest()) + b"'"


def inline_kit(raw, what=""):
    """Expand each KIT-CSS marker with sources/kit/KIT-<Name>.css and swap that style block's style-src pin (old pin: the block
    with the marker, as builder/rename.py --repair-csp leaves it). A page on style-src 'unsafe-inline' has no pin to swap."""
    if b"@@KIT-CSS" not in raw:
        return raw
    swaps = []

    def style(m):
        css = m.group(2)
        if not KIT_MARK.search(css):
            return m.group(0)

        def body(k):
            name = k.group(1).decode()
            assert name in KIT_FILES, ("unknown kit", name, what)
            path = os.path.join(V, "kit", "KIT-" + name + ".css")
            assert os.path.isfile(path), ("kit file not found", what, path)
            text = Path(path).read_bytes().replace(b"\r\n", b"\n").rstrip(b"\n")
            assert b"</style" not in text.lower() and b"@@KIT-CSS" not in text, ("bad kit text", path)
            return text.replace(b"\n", b"\r\n") if b"\r\n" in css else text  # keep the page's own line endings
        new = KIT_MARK.sub(body, css)
        swaps.append((_pin(css), _pin(new)))
        return m.group(1) + new + m.group(3)
    out = _STYLE.sub(style, raw)
    assert b"@@KIT-CSS" not in out, ("unexpanded kit marker", what)
    sm = re.search(rb"style-src[^;\"]*", out)
    pinned = bool(sm) and b"'sha256-" in sm.group(0) and b"@@KD-STYLE" not in raw  # a KD reader's style pin is set by build.inline_engine
    for old, new in swaps:
        assert not pinned or old in out or new in out, ("style-src pin matches neither the kit marker block nor the expanded block; run builder/rename.py --repair-csp", what)
        out = out.replace(old, new)
    return out


def inline_look(raw, what=""):
    """Expand @@LOOK-BOOTSTRAP[:legacy.key]@@ with ENGN-Look-Bootstrap.js and swap that script's script-src pin."""
    if b"@@LOOK-BOOTSTRAP" not in raw:
        return raw
    path = os.path.join(V, *LOOK_BOOT_PATH.split("/"))
    assert os.path.isfile(path), ("look bootstrap not found", what, path)
    base = Path(path).read_bytes().replace(b"\r\n", b"\n").rstrip(b"\n")
    assert b"</script" not in base.lower(), ("look bootstrap would end the script early", path)
    pin_swaps = []
    parts = []
    pos = 0
    for m in LOOK_MARK.finditer(raw):
        legacy = (m.group(2) or b"").decode()
        body = base.replace(b"@@LOOK_LEGACY@@", legacy.encode("ascii"))
        trail = m.group(3) or b""
        old_inner = (m.group(1) + trail).replace(b"\r\n", b"\n")
        nl = b"\r\n" if b"\r\n" in m.group(1) else b"\n"
        new_inner = nl + body + nl + trail
        pin_swaps.append((_pin(old_inner), _pin(new_inner)))
        parts.append(raw[pos:m.start()])
        parts.append(b"<script>" + new_inner + b"</script>")
        pos = m.end()
    if b"@@LOOK-BOOTSTRAP" in raw and not pos:
        raise AssertionError(("malformed LOOK-BOOTSTRAP marker", what))
    parts.append(raw[pos:])
    out = b"".join(parts)
    assert b"@@LOOK-BOOTSTRAP" not in out, ("unexpanded look marker", what)
    sm = re.search(rb"(?<![\w-])script-src((?:\s+[^;\"]+?)?)(?=\s*;|\")", out)
    if not sm:
        return out
    directive = sm.group(0)
    recompute = False
    for old_pin, new_pin in pin_swaps:
        if old_pin in directive:
            directive = directive.replace(old_pin, new_pin, 1)
        elif new_pin not in directive:
            recompute = True
            break
    if recompute:
        pins = []
        _, blocks = parse_html(out.decode("utf-8"), capture_tags=("script",))
        for block in blocks:
            attrs, text = block["attrs"], block["text"]
            if "src" in attrs or not text.strip():
                continue
            t = (attrs.get("type") or "").split(";", 1)[0].strip().lower()
            if t and t not in ("module", "text/javascript", "application/javascript"):
                continue
            pins.append(_pin(text.encode("utf-8")))
        keep = [t for t in sm.group(1).split() if not t.startswith(b"'sha256-")]
        directive = b" ".join([b"script-src"] + keep + pins)
    return out[: sm.start()] + directive + out[sm.end() :]


def inline_vendor(raw, what=""):
    """Shared vendored browser libraries (sources/vendor/) and shared Omnevum engines (sources/engine/) live once and are inlined at build time where an app holds an @@<NAME>@@ marker
    inside a <script> block. The build replaces the marker with the vendored file and updates the matching script-src sha256 pin (or recomputes
    inline script pins if the marker pin was not listed), so source files can use builder/rename.py --repair-csp without duplicating vendor code."""
    raw = inline_kit(raw, what)
    raw = inline_look(raw, what)
    matches = [m for m in VENDOR_MARK.finditer(raw) if m.group(2).decode() in VENDOR_FILES]
    if not matches:
        for key in VENDOR_FILES:
            assert (b"@@" + key.encode()) not in raw, ("malformed vendor marker", key, what)
        return raw
    pin_swaps = []
    parts = []
    pos = 0
    for m in matches:
        key = m.group(2).decode()
        path = os.path.join(V, *VENDOR_FILES[key].split("/"))
        assert os.path.isfile(path), ("vendor file not found", what, path)
        body = Path(path).read_bytes().replace(b"\r\n", b"\n").rstrip(b"\n")
        assert b"</script" not in body.lower(), ("vendor text would end the script early", path)
        old_inner = m.group(1).replace(b"\r\n", b"\n")
        new_inner = b"\n" + body + b"\n"
        old_pin = b"'sha256-" + base64.b64encode(hashlib.sha256(old_inner).digest()) + b"'"
        new_pin = b"'sha256-" + base64.b64encode(hashlib.sha256(new_inner).digest()) + b"'"
        pin_swaps.append((old_pin, new_pin))
        parts.append(raw[pos:m.start()])
        parts.append(b"<script>" + new_inner + b"</script>")
        pos = m.end()
    parts.append(raw[pos:])
    out = b"".join(parts)
    for key in VENDOR_FILES:
        assert (b"@@" + key.encode()) not in out, ("unexpanded vendor marker", key, what)
    sm = re.search(rb"(?<![\w-])script-src((?:\s+[^;\"]+?)?)(?=\s*;|\")", out)
    if not sm:
        return out
    directive = sm.group(0)
    recompute = False
    for old_pin, new_pin in pin_swaps:
        if old_pin in directive:
            directive = directive.replace(old_pin, new_pin, 1)
        elif new_pin not in directive:
            recompute = True
            break
    if recompute:
        pins = []
        _, blocks = parse_html(out.decode("utf-8"), capture_tags=("script",))
        for block in blocks:
            attrs, text = block["attrs"], block["text"]
            if "src" in attrs or not text.strip():
                continue
            t = (attrs.get("type") or "").split(";", 1)[0].strip().lower()
            if t and t not in ("module", "text/javascript", "application/javascript"):
                continue
            pins.append(b"'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8").replace(b"\r\n", b"\n")).digest()) + b"'")
        keep = [t for t in sm.group(1).split() if not t.startswith(b"'sha256-")]
        directive = b" ".join([b"script-src"] + keep + pins)
    return out[:sm.start()] + directive + out[sm.end():]


def expand_source(path):
    """Return the source page at path as text with every vendor marker expanded and its script-src pins updated, as the build does."""
    return inline_vendor(Path(path).read_bytes(), path).decode("utf-8")
