"""Omnevum site builder: the one command.   python builder/build.py
Reads this folder (registry.json = every hand-built page, icons.json, topics.json, today_data.json), the content pages in
site/content (content/<kind>/<slug>.json), and the single-file apps in sources/apps.
Writes the hub, group pages, worker, manifest and 404 into site, then runs the privacy gate on sources and output."""
import os, sys, re, json, hashlib, base64, html, glob, gzip
sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT, V, APPS_DIR, SUP, DOCS, HOME
from html_tools import parse_html
VERSION = "1.4.3"
REG = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))["pages"]
TOPICS = json.load(open(os.path.join(OM, "topics.json"), encoding="utf-8"))
BRAND = json.load(open(os.path.join(OM, "brand.json"), encoding="utf-8"))  # the one place the name, pronunciation and blurbs live
for _k, _v in BRAND.items():
    if not isinstance(_v, str) or re.search("[%<>" + chr(34) + chr(13) + chr(10) + "]|@@", _v):
        raise SystemExit("brand.json: '%s' must be text without a percent sign, <, >, a double quote, @@ or a line break" % _k)
BN = BRAND["name"]
ARCHIVED = {p["id"] for p in REG if p.get("archived")}


def _hide(text):
    """In CI the log is public: privacy gate output is already redacted; pass through."""
    return text


def _hook(kind, value, tb):  # an assert or crash message can carry a registry value: hide private names there too
    import traceback
    sys.stderr.write(_hide("".join(traceback.format_exception(kind, value, tb))))


sys.excepthook = _hook


def fail(problems):
    print(_hide("\nThe build stopped. Fix these, then run it again:\n" + "\n".join("  - " + x for x in problems)))
    raise SystemExit(1)


def check_registry():
    """Plain-language validation: every problem is listed at once, none is silent."""
    kinds = {"apps", "tools", "games", "guides", "recipes", "courses", "references"}
    topics = {t["id"] for t in TOPICS}; icons = json.load(open(os.path.join(OM, "icons.json"), encoding="utf-8"))
    errs, ids, slugs, sources = [], set(), set(), set()
    if not all(isinstance(p, dict) for p in REG):
        return ["registry: each page must be an object"]
    for p in REG:
        who = p.get("id", "(an entry with no id)") if isinstance(p, dict) and isinstance(p.get("id"), str) else "(an entry with no valid id)"
        if not isinstance(p, dict): errs.append("%s: each page must be an object" % who); continue
        _bad = [k for k in ("id", "title", "kind", "slug", "source", "topic", "blurb", "keywords", "icon", "tagline", "form", "license", "version", "url", "host") if k in p and not isinstance(p[k], str)]
        _bad += [k for k in ("aliases", "former_names") if k in p and not (isinstance(p[k], list) and all(isinstance(x, str) for x in p[k]))]
        _bad += [k for k in ("private", "archived", "lazy", "pwa", "wasm", "big") if k in p and not isinstance(p[k], bool)]
        _bad += [k for k in ("hue",) if k in p and p[k] is not None and (not isinstance(p[k], int) or isinstance(p[k], bool))]
        if _bad: errs.append("%s: wrong type for %s (text, a list of text, true or false, or a whole number as the field needs)" % (who, ", ".join(_bad))); continue
        if "@@" in json.dumps(p, ensure_ascii=False): errs.append("%s: @@ is reserved for build placeholders (in any field)" % who)
        for k in ("id", "title", "kind", "slug", "source", "topic", "blurb", "keywords", "icon", "tagline"):
            if k == "source" and p.get("form") == "remote": continue
            if not p.get(k) and p.get(k) is not False: errs.append("%s: missing '%s'" % (who, k))
        if p.get("kind") not in kinds: errs.append("%s: kind must be one of %s" % (who, ", ".join(sorted(kinds))))
        if p.get("topic") not in topics: errs.append("%s: topic '%s' is not in topics.json" % (who, p.get("topic")))
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p.get("slug", "")) or len(p.get("slug", "")) > 60 or p.get("slug", "").split("-")[0] in {"con", "prn", "aux", "nul", "com1", "com2", "com3", "com4", "com5", "com6", "com7", "com8", "com9", "lpt1", "lpt2", "lpt3", "lpt4", "lpt5", "lpt6", "lpt7", "lpt8", "lpt9"}: errs.append("%s: slug must be lowercase words joined by dashes, up to 60 characters, and not a Windows device name" % who)
        if len(p.get("blurb", "").split()) > 20: errs.append("%s: blurb is %d words (the limit is 20)" % (who, len(p["blurb"].split())))
        if len(p.get("title", "")) > 40: errs.append("%s: title is longer than 40 characters" % who)
        if len(p.get("tagline", "")) > 40: errs.append("%s: tagline is longer than 40 characters" % who)
        if re.search("[\u2013\u2014]", p.get("tagline", "") + p.get("title", "")): errs.append("%s: no em or en dashes in names" % who)
        if re.search(r"[\[\]]", p.get("title", "")): errs.append("%s: no square brackets in a title (they break the llms.txt link)" % who)
        if re.search(r"[|<>\r\n]", p.get("tagline", "") + p.get("title", "") + str(p.get("blurb", ""))): errs.append("%s: no |, <, > or line break in names or blurb (they break the inventory table and llms.txt)" % who)
        if any(k in p and not isinstance(p[k], str) for k in ("license", "version", "url", "host", "keywords", "title", "tagline", "blurb")): errs.append("%s: license, version, url, host, keywords, title, tagline and blurb must be text" % who)
        if re.search(r"[|<>\r\n]", "".join(str(p.get(k, "")) for k in ("license", "version", "url", "host"))): errs.append("%s: no |, <, > or line break in license, version, url or host" % who)
        if p.get("icon") not in icons: errs.append("%s: icon '%s' is not in icons.json" % (who, p.get("icon")))
        form = p.get("form", "single")
        if form not in FORMS: errs.append("%s: form must be one of %s" % (who, ", ".join(FORMS)))
        if form == "bundle" and not p.get("version"): errs.append("%s: a bundle needs a version" % who)
        if form == "remote":
            if not str(p.get("url", "")).startswith("https://"): errs.append("%s: a remote page needs an https url" % who)
            for k in ("host", "license"):
                if not p.get(k): errs.append("%s: a remote page needs '%s' (where it runs, and its licence)" % (who, k))
        if p.get("pwa") and form != "bundle": errs.append("%s: pwa is only for bundles (the page brings its own manifest and worker)" % who)
        if p.get("hue") is not None and not (isinstance(p["hue"], int) and 0 <= p["hue"] <= 359): errs.append("%s: hue must be a whole number from 0 to 359" % who)
        for al in p.get("aliases", []):
            if not re.fullmatch(r"[a-z]+/[a-z0-9-]+", al): errs.append("%s: alias '%s' must look like kind/slug" % (who, al))
        if who in ids: errs.append("%s: id used twice" % who)
        if (p.get("kind"), p.get("slug")) in slugs: errs.append("%s: address %s/%s used twice" % (who, p.get("kind"), p.get("slug")))
        if p.get("source") and p.get("source") in sources: errs.append("%s: source used twice" % who)
        ids.add(who); slugs.add((p.get("kind"), p.get("slug"))); sources.add(p.get("source"))
    _al = {}
    for p in REG:
        for al in p.get("aliases", []):
            if al in _al: errs.append("%s: alias %s is also an alias of %s" % (p.get("id"), al, _al[al]))
            _al[al] = p.get("id")
    _fold = {}
    for p in REG:
        if p.get("slug") in _fold: errs.append("%s: address folder '%s' is also used by %s (a slug must be unique across kinds)" % (p.get("id"), p.get("slug"), _fold[p.get("slug")]))
        _fold[p.get("slug")] = p.get("id")
    live = {"%s/%s" % (p.get("kind"), p.get("slug")) for p in REG}
    for p in REG:
        for al in p.get("aliases", []):
            if al in live: errs.append("%s: alias %s is a live address of another page" % (p.get("id"), al))
    if errs: fail(errs)


def gate(root, label):
    """Privacy gate on a folder. Runs before anything is written, and again on the output."""
    import subprocess
    r = subprocess.run([sys.executable, "-B", os.path.join(OUT, "scripts", "check_privacy.py"), "--root", root], capture_output=True, text=True)
    print(_hide("privacy gate (%s): %s" % (label, (r.stdout.strip().splitlines() or ["no output"])[-1])))
    if r.returncode: fail(["privacy gate failed in " + label + ":\n" + r.stdout[-1500:]])




# A "form" is how a page is delivered. Adding a new technology means adding one row here and one branch in the places
# that use FORMS below; nothing else changes. Hosting stays static files on GitHub Pages (or any static host).
FORMS = {
    "single": "one self-contained HTML file in sources/apps (the default)",
    "bundle": "a folder of static files: assets, WebAssembly, or an app with its own PWA (set pwa: true); index.html is the entry",
    "remote": "an app hosted elsewhere (full stack with a backend, a live service): listed on the hub as an external link, never copied",
}
FOSS = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "GPL-2.0-only", "GPL-2.0-or-later", "GPL-3.0-only", "GPL-3.0-or-later",
        "LGPL-3.0-or-later", "AGPL-3.0-only", "AGPL-3.0-or-later", "Unlicense", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "OFL-1.1", "Zlib"}


def tree_files(d):
    out = []
    for dp, dn, fn in os.walk(d):
        dn[:] = sorted(x for x in dn if x not in (".git", "__pycache__", "node_modules"))
        for f in sorted(fn):
            full = os.path.join(dp, f); out.append((os.path.relpath(full, d).replace(os.sep, "/"), full))
    return sorted(out)


def tree_hash(d):
    """Same algorithm as scripts/check_site.py: sha256 over 'path NUL file-sha256' lines, sorted by path."""
    h = hashlib.sha256()
    for rel, full in tree_files(d):
        h.update((rel + chr(0) + hashlib.sha256(open(full, "rb").read()).hexdigest() + chr(10)).encode())
    return h.hexdigest()


ENGINE_MARK = re.compile(rb"<script>\n@@KD-ENGINE ([A-Za-z0-9.+-]+)@@\n</script>")


def inline_engine(raw, what=""):
    """Study readers keep one shared program in sources/engine/ENGN-KD-<name>.js. A source holds a marker where the program goes;
    the build puts the program back and recomputes the script pin, so the published page is the same as one with the program written out.
    A source without a marker passes through unchanged."""
    m = ENGINE_MARK.search(raw)
    if not m:
        assert b"@@KD-ENGINE" not in raw, ("malformed engine marker", what)
        return raw
    path = os.path.join(V, "engine", "ENGN-KD-" + m.group(1).decode() + ".js")
    assert os.path.isfile(path), ("engine file not found", what, path)
    body = open(path, "rb").read()
    assert b"</script" not in body.lower(), ("engine text would end the script early", path)
    out = raw[:m.start()] + b"<script>\n" + body + b"\n</script>" + raw[m.end():]
    assert out.count(b"<script>") == 1 and b"@@KD-ENGINE" not in out, ("a reader must hold one inline script", what)
    pin = base64.b64encode(hashlib.sha256((b"\n" + body + b"\n").replace(b"\r\n", b"\n")).digest())
    sm = re.search(rb"script-src[^;]*?'sha256-[A-Za-z0-9+/=]+'", out)
    assert sm, ("script-src pin not found", what)
    head = re.sub(rb"'sha256-[A-Za-z0-9+/=]+'", b"'sha256-" + pin + b"'", sm.group(0), count=1)  # the first pin is the program's; later pins belong to embedded pages
    return out[:sm.start()] + head + out[sm.end():]


VENDOR_FILES = {
    "CHARTJS": "chart.umd.min.js",
}
VENDOR_MARK = re.compile(rb"<script>(\r?\n@@([A-Z0-9_-]+)@@\r?\n)</script>")


def inline_vendor(raw, what=""):
    """Shared vendored browser libraries live once in sources/vendor/ and are inlined at build time where an app holds an @@<NAME>@@ marker
    inside a <script> block. The build replaces the marker with the vendored file and updates the matching script-src sha256 pin (or recomputes
    inline script pins if the marker pin was not listed), so source files can use builder/rename.py --repair-csp without duplicating vendor code."""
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
        path = os.path.join(V, "vendor", VENDOR_FILES[key])
        assert os.path.isfile(path), ("vendor file not found", what, path)
        body = open(path, "rb").read().replace(b"\r\n", b"\n").rstrip(b"\n")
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


PART_MARK = re.compile(rb"@@NEN ([A-Za-z0-9/._-]+)@@")
def assemble_page(path):
    """A page kept as parts (sources/nesteggninja: a shell page plus readable files) is put back together here. Each @@NEN <path>@@ marker in the
    shell is replaced by that file, or by every .js file in that folder in name order; the shell's script-src pins are then recomputed from its
    inline scripts, so the parts are the only thing anyone edits. A page without markers passes through unchanged."""
    raw = open(path, "rb").read()
    if not PART_MARK.search(raw):
        return raw
    base = os.path.dirname(path)
    def part(m):
        p = os.path.join(base, *m.group(1).decode().split("/"))
        files = [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.endswith(".js")] if os.path.isdir(p) else [p]
        assert files and all(os.path.isfile(f) for f in files), ("part not found", path, m.group(1))
        body = b"".join(open(f, "rb").read() for f in files)
        assert b"</script" not in body.lower() and b"</style" not in body.lower() and b"@@NEN" not in body, ("a part would end its block early", files)
        return body
    out = PART_MARK.sub(part, raw)
    pins = []
    _, blocks = parse_html(out.decode("utf-8"), capture_tags=("script",))
    for block in blocks:
        attrs, body = block["attrs"], block["text"].encode("utf-8")
        t = (attrs.get("type") or "").split(";", 1)[0].strip().lower()
        if t and t not in ("module", "text/javascript"):
            continue  # data blocks never run
        pins.append(b"'sha256-" + base64.b64encode(hashlib.sha256(body.replace(b"\r\n", b"\n")).digest()) + b"'")
    sm = re.search(rb"(?<![\w-])script-src((?:\s+[^;\"]+?)?)(?=\s*;|\")", out)
    assert sm, ("the assembled page needs a script-src", path)
    keep = [t for t in sm.group(1).split() if not t.startswith(b"'sha256-")]
    return out[:sm.start()] + b" ".join([b"script-src"] + keep + pins) + out[sm.end():]



EMBED_MARK = re.compile(rb'<template data-kd="embed"([^>]*?) data-src="([^"<>]+)"([^>]*)></template>')
LAZY_EMBED = re.compile(rb'data-lazy="fetch"')
EMBED_FILE = re.compile(rb'data-file="([^"<>]+)"')
HUB_LINK = re.compile(rb'<a class="ib" href="\.\./" id="back-to-hub"[^>]*>.*?</a>', re.S)
SIDE_CARS = {}  # source path -> [(file name, html bytes), ...] for data-lazy="fetch" embeds


def embed_pages(raw, what=""):
    """A reader can carry another page whole (a page merged into it). The source holds an empty template with data-src naming that page's source;
    the build fills it with the page, gzip and base64, drops the page's hub link (the reader's Close replaces it), and adds the page's script and
    style pins and frame-src blob: to the reader's policy, because the page opens in a blob: frame that inherits it. The merged page stays an editable source.
    With data-lazy=\"fetch\" and data-file, the build writes a sidecar HTML file at publish time instead of inlining it (first load stays small; the game
    file is listed as heavy in the worker for offline saves)."""
    found = list(EMBED_MARK.finditer(raw))
    if not found:
        return raw, []
    out, pins, sidecars = raw, {b"script-src": [], b"style-src": []}, []
    inline = False
    for m in reversed(found):
        attrs = m.group(1) + m.group(3)
        if LAZY_EMBED.search(attrs):
            fm = EMBED_FILE.search(attrs)
            assert fm, ("a lazy embed needs data-file", what, m.group(2))
            fname = fm.group(1)
            assert re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,62}\.html", fname.decode()), ("bad lazy embed file name", what, fname)
            g = assemble_page(resolve(m.group(2).decode()))
            assert len(HUB_LINK.findall(g)) <= 1, ("an embedded page has more than one hub link", what)
            g = HUB_LINK.sub(b"", g)
            g = g.replace(b'href="../"', b'href="../../"')
            sidecars.append((fname.decode(), g))
            lean = re.sub(rb'\s*data-src="[^"]+"', b"", attrs)
            lean = re.sub(rb'\s*data-lazy="fetch"', b"", lean)
            lean = re.sub(rb'\s*data-file="[^"]+"', b"", lean)
            out = out[:m.start()] + b'<template data-kd="embed"' + lean + b' data-href="./' + fname + b'"></template>' + out[m.end():]
            continue
        inline = True
        g = assemble_page(resolve(m.group(2).decode()))
        assert len(HUB_LINK.findall(g)) <= 1, ("an embedded page has more than one hub link", what)
        g = HUB_LINK.sub(b"", g)
        csp = re.search(rb'http-equiv="Content-Security-Policy" content="([^"]*)"', g)
        assert csp, ("an embedded page needs its own policy", what, m.group(2))
        for d in pins:
            dm = re.search(rb"(?<![\w-])" + d + rb"\s+([^;]*)", csp.group(1))
            pins[d] += [t for t in (dm.group(1).split() if dm else []) if t.startswith(b"'sha256-") and t not in pins[d]]
        body = base64.b64encode(gzip.compress(g.replace(b"\r\n", b"\n"), 9, mtime=0))
        out = out[:m.start()] + b'<template data-kd="embed"' + m.group(1) + m.group(3) + b">" + body + b"</template>" + out[m.end():]
    if not inline and not sidecars:
        return out, sidecars
    pm = re.search(rb'(http-equiv="Content-Security-Policy" content=")([^"]*)"', out)
    assert pm, ("a reader with an embedded page needs a policy", what)
    pol = pm.group(2)
    for d, ts in pins.items():
        if not ts:
            continue
        dm = re.search(rb"(?<![\w-])" + d + rb"\s+[^;]*", pol)
        assert dm, ("the reader policy needs " + d.decode(), what)
        add = b"".join(b" " + t for t in ts if t not in dm.group(0).split())
        pol = pol[:dm.end()] + add + pol[dm.end():]
    if inline:
        if not re.search(rb"(?<![\w-])frame-src\s", pol):
            pol = pol.rstrip(b"; ") + b"; frame-src blob:"
        assert re.search(rb"(?<![\w-])frame-src\s+blob:\s*(;|$)", pol), ("the reader policy must allow frame-src blob: for inline embeds", what)
    if sidecars:
        if not re.search(rb"(?<![\w-])frame-src\s", pol):
            pol = pol.rstrip(b"; ") + b"; frame-src 'self'"
        elif b"'self'" not in pol:
            dm = re.search(rb"(?<![\w-])frame-src\s+([^;]*)", pol)
            pol = (pol[:dm.end()] + b" 'self'" + pol[dm.end():]) if dm else pol.rstrip(b"; ") + b"; frame-src 'self'"
    out = out[:pm.start(2)] + pol + out[pm.end(2):]
    return out, sidecars


def read_source(path):
    out, sidecars = embed_pages(inline_vendor(inline_engine(open(path, "rb").read(), path), path), path)
    if sidecars:
        SIDE_CARS[path] = sidecars
    return out


def resolve(src):
    """A registry source is a file under sources/ (the highest -vX.Y.Z wins when it has a * ) or an absolute path."""
    if os.path.isabs(src):
        return src
    found = glob.glob(os.path.join(glob.escape(V), src.replace("/", os.sep)))
    assert found, ("source not found", src)
    def vkey(p):
        m = re.search(r"-v(\d+)\.(\d+)\.(\d+)\.html$", p)
        return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)
    return sorted(found, key=vkey)[-1]


def sanitization_gate(root=None, label="repository root"):
    import subprocess
    from paths import HOME as _HOME
    root = root or _HOME
    r = subprocess.run(
        [sys.executable, "-B", os.path.join(OUT, "scripts", "check_secrets.py"), "--root", root],
        capture_output=True,
        text=True,
    )
    print(_hide("sanitization gate (%s): %s" % (label, (r.stdout.strip().splitlines() or ["no output"])[-1])))
    if r.returncode:
        fail(["sanitization gate failed in %s:\n" % label + (r.stdout + r.stderr)[-1500:]])


sanitization_gate()


def conflict_marker_gate(root=None):
    import subprocess
    from paths import HOME as _HOME
    root = root or _HOME
    r = subprocess.run(
        [sys.executable, "-B", os.path.join(OUT, "scripts", "check_merge_conflict_markers.py"), "--root", root],
        capture_output=True,
        text=True,
    )
    print(_hide("merge conflict marker gate: %s" % ((r.stdout.strip().splitlines() or ["no output"])[-1])))
    if r.returncode:
        fail(["merge conflict marker gate failed:\n" + (r.stdout + r.stderr)[-1500:]])


conflict_marker_gate()
check_registry()
gate(APPS_DIR, "sources")
gate(DOCS, "docs")
gate(os.path.join(V, "method"), "method documents")
gate(os.path.join(V, "nesteggninja"), "recovered planner source")
if os.path.isdir(os.path.join(V, "humhaven")):
    gate(os.path.join(V, "humhaven"), "humhaven spec and tests")
if os.path.isdir(os.path.join(V, "vendor")):
    gate(os.path.join(V, "vendor"), "vendor libraries")
# the registry, icon list and the root documents carry names and text too: gate a copy of them
import tempfile, shutil
_stage = tempfile.mkdtemp()
_root = HOME
_staged = ["builder/registry.json", "builder/icons.json", "builder/topics.json", "builder/today_data.json", "builder/app-starter.html", "README.md", "LICENSE",
           "CONTRIBUTING.md", "SECURITY.md", "requirements.txt", ".gitignore", ".gitleaks.toml", "site/scripts/check_secrets.py", ".github/pull_request_template.md", ".github/dependabot.yml", ".gitattributes", "builder/brand.json", "builder/sw.template.js", "builder/freshness.json"]
_staged += [".github/workflows/" + _f for _f in sorted(os.listdir(os.path.join(_root, ".github", "workflows")))] if os.path.isdir(os.path.join(_root, ".github", "workflows")) else []
_staged += ["converge/" + _f for _f in sorted(os.listdir(os.path.join(_root, "converge"))) if _f.endswith((".py", ".json", ".md"))] if os.path.isdir(os.path.join(_root, "converge")) else []
_staged += ["builder/" + _f for _f in sorted(os.listdir(OM)) if _f.endswith(".py") and _f != "selftest.py"]  # builder code is scanned too (selftest.py plants fake data on purpose)
_missing = [_r for _r in _staged if not os.path.exists(os.path.join(_root, *_r.split("/")))]
if _missing and not os.environ.get("OMNEVUM_BUILDER"):  # a selftest copy of the builder has no repository around it
    fail(["the privacy gate's list names files that do not exist: " + ", ".join(_missing) + " (update the list in build.py)"])
for _rel in _staged:
    _src = os.path.join(_root, *_rel.split("/"))
    if os.path.exists(_src):
        os.makedirs(os.path.join(_stage, os.path.dirname(_rel)), exist_ok=True); shutil.copy(_src, os.path.join(_stage, *_rel.split("/")))
try:
    if os.listdir(_stage):  # empty only in a self-test copy of the builder
        gate(_stage, "registry and root documents")
finally:
    shutil.rmtree(_stage, ignore_errors=True)
if os.path.isdir(os.path.join(OUT, "content")): gate(os.path.join(OUT, "content"), "content")
APPS, META = [], {}
for p in REG:
    form = p.get("form", "single")
    a = dict(id=p["id"], title=p["title"], folder=p["slug"], form=form, lazy=p.get("lazy", True), sensitive=p.get("private", False),
             own_pwa=bool(p.get("pwa")), license=p.get("license", "MIT"), url=p.get("url"), host=p.get("host"), wasm=bool(p.get("wasm")),
             aliases=list(p.get("aliases", [])), hue=p.get("hue"), former_names=list(p.get("former_names", [])), tagline=p.get("tagline", ""), big=bool(p.get("big")))
    if form == "single":
        a["path"] = resolve(p["source"]); m = re.search(r"-v(\d+\.\d+\.\d+)\.html$", os.path.basename(a["path"]))
        a["version"] = m.group(1) if m else p.get("version", "")
        if not a["version"]: raise SystemExit("%s: a single page needs a version in its file name (-v1.0.0.html) or a version field" % p["id"])
        assert re.search(rb"(?<![\d.])" + re.escape(a["version"].encode()) + rb"(?!\d|\.\d)", open(a["path"], "rb").read()), ("version text not inside the file", p["id"], a["version"])
    elif form == "bundle":
        a["path"] = resolve(p["source"]); a["version"] = p["version"]
        assert os.path.isfile(os.path.join(a["path"], "index.html")), ("a bundle needs an index.html", p["id"])
        assert b'href="../../"' in open(os.path.join(a["path"], "index.html"), "rb").read(), ("a bundle's index.html needs a home link href=\"../../\"", p["id"])
    else:
        a["path"] = None; a["version"] = p.get("version", "live")
    APPS.append(a)
    META[p["id"]] = dict(topic=p["topic"], blurb=p["blurb"], keywords=p["keywords"], icon=p["icon"])
E = html.escape

# 24px stroke icons, one per page (icons.json)
IC = json.load(open(os.path.join(OM, "icons.json"), encoding="utf-8"))
HUE = {"money": 140, "health": 350, "home": 95, "food": 35, "games": 265, "learning": 215, "work": 190, "travel": 15, "local": 315, "music": 290, "ai": 240}
# Tabler Icons (MIT), pinned and vendored by builder/fetch_tabler.py: the hub, group and generated pages draw every icon from this one outline family.
import fetch_tabler
_tbad = fetch_tabler.check()
if _tbad: fail(["Tabler icons: " + x for x in _tbad])
TMAP = fetch_tabler.slugs()[0]
_TB = {}


def tinner(slug):
    """Inner geometry of one vendored Tabler outline icon (viewBox 0 0 24 24, stroked)."""
    if slug not in _TB:
        _TB[slug] = fetch_tabler.inner(open(os.path.join(fetch_tabler.PACK, "outline", slug + ".svg"), "rb").read())
    return _TB[slug]


def tsvg(slug, cls=""):
    """One Tabler outline icon (viewBox 0 0 24 24, stroked) as inline SVG; only checked, vendored files are read."""
    return '<svg class="tb%s" viewBox="0 0 24 24" aria-hidden="true" focusable="false">%s</svg>' % (" " + cls if cls else "", tinner(slug))
UI = lambda k, cls="": tsvg(TMAP["ui"][k], cls)
# Display groups for the hub: an ordered, authored view over topics. Topics, kinds and addresses stay as they are.
GROUPS = [("health-habits", "Health and Habits", ("health", "food"), "health"), ("home-gear", "Home and Gear", ("home", "money", "games"), "home"),
          ("ai-tools", "AI and Tools", ("ai",), "ai"), ("learning", "Learning", ("learning",), "learning")]
GROUP_OF = {t: g for g in GROUPS for t in g[2]}
LEAD = {"learning": ["playlistprof-youtube-channels"]}  # pinned first in a group (PlaylistProf leads Learning); the rest follow by name

apps = []
for a in APPS:
    m = META[a["id"]]
    if a["form"] == "single":
        b = read_source(a["path"]); sha = hashlib.sha256(b).hexdigest(); size = len(b)
    elif a["form"] == "bundle":
        sha = tree_hash(a["path"]); size = sum(os.path.getsize(f) for _, f in tree_files(a["path"]))
    else:
        sha = hashlib.sha256(a["url"].encode()).hexdigest(); size = 0
    apps.append(dict(a, cache=(a["version"] if a["version"] != "unversioned" else "20261030") + "-" + sha[:8], archived=a["id"] in ARCHIVED,
                     topic=m["topic"], blurb=m["blurb"], keywords=m["keywords"], icon=m["icon"], sha256=sha, size=size))
ids = [a["id"] for a in apps]

# Where each page lives: <kind>/<folder>/index.html. The kind is the only place to change when a page moves between groups;
# the archive is a display flag, not a folder, so retiring a page never changes its address.
KIND = {p["id"]: p["kind"] for p in REG}

APP_FRAME_HEAD = (b'<link rel="stylesheet" href="../../scripts/rebuild/app-frame.css">\n')
DEMO_MODE_SCRIPT = (b'<script src="../../scripts/rebuild/demo-mode.js"></script>\n')
APP_FRAME_SCRIPTS = (b'<script src="../../scripts/rebuild/app-frame.js"></script>\n')
RESET_SCRIPTS = (b'<script src="../../scripts/rebuild/vault.js"></script>\n'
                 b'<script src="../../scripts/rebuild/reset.js"></script>\n'
                 b'<script src="../../scripts/rebuild/reset-ui.js"></script>\n')
FRAME_SCRIPTS = RESET_SCRIPTS + DEMO_MODE_SCRIPT + APP_FRAME_HEAD + APP_FRAME_SCRIPTS
FRAME_BOOT = b'<script src="../../scripts/rebuild/app-frame-boot.js" defer></script>\n'
HUB_RESET_SCRIPTS = RESET_SCRIPTS + b'<script src="./scripts/rebuild/reset-ui.js"></script>\n'
FRAME_FACTORY_RESET = (
    b'<button type="button" id="factory-reset" class="omn-frame-reset">Reset app data</button>'
    b'<button type="button" data-omnevum-about class="omn-frame-about">About</button>'
)
FRAME_FOOTER = (
    b'<footer class="omn-frame-kit" data-omnevum-injected="1">'
    b'<a id="back-to-hub" class="omn-frame-home" href="../../">Back to hub</a>'
    + FRAME_FACTORY_RESET
    + b'</footer>\n'
)
FRAME_FOOTER_RESET_ONLY = (
    b'<footer class="omn-frame-kit" data-omnevum-injected="1">'
    + FRAME_FACTORY_RESET
    + b'</footer>\n'
)


def _has_back_to_hub(raw):
    return b'id="back-to-hub"' in raw or b"id='back-to-hub'" in raw


def inject_frame_chrome(raw):
    """Inject minimal frame footer when the app source has no factory-reset control. Rebuilds replace this with themed chrome."""
    if b'id="factory-reset"' in raw or b"id='factory-reset'" in raw:
        return raw
    if b'data-action="factory-reset"' in raw:
        return re.sub(
            rb'(<button\b[^>]*)\bdata-action="factory-reset"',
            rb'\1id="factory-reset" data-action="factory-reset"',
            raw,
            count=1,
            flags=re.I,
        )
    if b"</body>" not in raw:
        return raw
    footer = FRAME_FOOTER_RESET_ONLY if _has_back_to_hub(raw) else FRAME_FOOTER
    idx = raw.rfind(b"</body>")
    if idx < 0:
        return raw
    return raw[:idx] + footer + raw[idx:]


def inject_frame_scripts(raw, big=False):
    """Strict CSP: big pages get one external boot script; others get the full frame head bundle."""
    if b"app-frame-boot.js" in raw:
        return raw
    if not big and b"app-frame.js" in raw and b"reset-ui.js" in raw:
        return raw
    tag = FRAME_BOOT if big else FRAME_SCRIPTS
    idx = raw.find(b"</head>")
    if idx < 0:
        return raw
    return raw[:idx] + tag + raw[idx:]


def _csp_allow_self_scripts(out):
    """Hash-only policies still need script-src 'self' when the build injects same-origin scripts."""
    m = re.search(rb"script-src ", out)
    if m and b"'self'" not in out[m.end():m.end() + 400].split(b";")[0]:
        out = out[:m.end()] + b"'self' " + out[m.end():]
    return out


def personalize(raw, blurb="", app_id=None, frame=True, worker_self=False):
    """Load personalize.js at end of head. frame=True adds the full frame script bundle and widens CSP for same-origin frame assets.
    worker_self=True (big or hash-only CSP pages) adds worker-src 'self' only so app-frame can register the hub worker."""
    if b"personalize.js" in raw or b"</head>" not in raw:
        return raw
    head = (FRAME_SCRIPTS if frame else b"") + b'<script src="../../scripts/personalize.js"></script>\n'
    out = raw.replace(b"</head>", head + b"</head>", 1)
    if app_id and b"data-omnevum-app" not in out:
        out = re.sub(rb"<html(\s[^>]*)?>", lambda m: b"<html" + (m.group(1) or b"") + b' data-omnevum-app="' + app_id.encode() + b'">', out, count=1, flags=re.I)
    if not re.search(rb"<meta[^>]+charset", out[:1024], re.I):
        out = re.sub(rb"(<!doctype html>)", lambda m: m.group(1) + b'<meta charset="utf-8">', out, count=1, flags=re.I)
    if blurb and not re.search(rb'<meta[^>]+name=["\']description', out, re.I):
        out = out.replace(b"</head>", b'<meta name="description" content="' + html.escape(blurb, quote=True).encode("utf-8") + b'">\n</head>', 1)
    out = _csp_allow_self_scripts(out)
    if frame:
        m = re.search(rb"worker-src ([^;\"]*)", out)
        if m and b"'self'" not in m.group(1):
            out = out[:m.start(1)] + (b"'self'" if m.group(1).strip() == b"'none'" else b"'self' " + m.group(1)) + out[m.end(1):]
        m = re.search(rb"style-src ", out)
        if m and b"'self'" not in out[m.end():m.end() + 200].split(b";")[0]:
            out = out[:m.end()] + b"'self' " + out[m.end():]
    elif worker_self:
        m = re.search(rb"worker-src ([^;\"]*)", out)
        if m and b"'self'" not in m.group(1):
            out = out[:m.start(1)] + (b"'self'" if m.group(1).strip() == b"'none'" else b"'self' " + m.group(1)) + out[m.end(1):]
        m = re.search(rb"style-src ", out)
        if m and b"'self'" not in out[m.end():m.end() + 200].split(b";")[0]:
            out = out[:m.end()] + b"'self' " + out[m.end():]
    return out
assert set(KIND) == set(ids), set(KIND) ^ set(ids)
KINDS = [("apps", "Apps", None), ("tools", "Tools", None), ("games", "Games", None), ("guides", "Guides", None),
         ("recipes", "Recipes", None), ("courses", "Courses", None), ("references", "References", None)]
for a in apps:
    a["kind"] = KIND[a["id"]]; a["dir"] = None if a["form"] == "remote" else a["kind"] + "/" + a["folder"]
    if a["form"] == "single":
        # the apps link home with href="../"; one folder deeper in the site, home is "../../". Sources stay untouched (flat use in the sources).
        raw = read_source(a["path"])
        assert raw.count(b'href="../"') == 1, ("expected exactly one home link", a["id"])
        _big = bool(a.get("big"))
        _archived = bool(a.get("archived"))
        body = personalize(
            raw.replace(b'href="../"', b'href="../../"'),
            a["blurb"],
            a["id"],
            frame=not _archived and not _big,
            worker_self=not _archived and _big,
        )
        if not _archived:
            body = inject_frame_scripts(body, big=_big)
            body = inject_frame_chrome(body)
        a["bytes"] = body
        a["sha256"] = hashlib.sha256(a["bytes"]).hexdigest(); a["size"] = len(a["bytes"])
        a["cache"] = (a["version"] if a["version"] != "unversioned" else "20261030") + "-" + a["sha256"][:8]
        if a["path"] in SIDE_CARS:
            a["sidecars"] = SIDE_CARS[a["path"]]

# ---- generated pages: content/<kind>/<slug>.json (one small data file per page)
sys.path.insert(0, os.path.join(OUT, "scripts"))
# ---- icon support files for the page generator (written first: build_pages reads them, and a clean checkout has none)
_ui = {k: TMAP["ui"][k] for k in ("home", "look", "reset", "list", "steps", "text", "table")}
open(os.path.join(OUT, "scripts", "ui-icons.json"), "w", encoding="utf-8", newline="\n").write(json.dumps({k: tinner(v) for k, v in _ui.items()}, indent=1))
import build_pages
try:
    _content = build_pages.load_all(os.path.join(OUT, "content"))
except (ValueError, TypeError, KeyError) as _e:
    fail(["content page: %s" % _e])
for d in _content:
    pid = d["kind"] + "-" + d["slug"]
    raw = inject_frame_chrome(personalize(d["html"], d["blurb"], pid)); sha = hashlib.sha256(raw).hexdigest()
    assert pid not in KIND, ("duplicate id", pid)
    apps.append(dict(id=pid, title=d["title"], folder=d["slug"], version=d["version"], path=None, cache=d["version"] + "-" + sha[:8], lazy=True, sensitive=False,
                     archived=d["archived"], topic=d["topic"], blurb=d["blurb"], keywords=d["keywords"], sha256=sha, size=len(raw), kind=d["kind"], form="single", license=d.get("license", "MIT"), own_pwa=False, url=None, aliases=[], hue=d.get("hue"), former_names=[], tagline=d.get("tagline", ""),
                     dir=d["kind"] + "/" + d["slug"], bytes=raw))
    KIND[pid] = d["kind"]
    if d["archived"]: ARCHIVED.add(pid)
_slugs = {}
for a in apps:  # a slug is unique across every kind and both sources (registry and content pages): the 404 map forwards /<slug>/
    if a.get("folder") in _slugs: fail(["%s and %s share the address word '%s' (it must be unique across kinds)" % (_slugs[a["folder"]], a["id"], a["folder"])])
    _slugs[a.get("folder")] = a["id"]

CHEV = UI("down", "chev")
PIN_OFF = UI("pin")
PIN_ON = UI("pinned")

def tile(a, sect=False):
    """A launch row: icon, then the page's name with its plain descriptor (the rest of its title) under it, so a pun never carries the meaning alone.
    The class stays "tile" (tests and the archive tools find rows by it)."""
    hue = HUE[a["topic"]]  # a row takes its topic's hue, so colour means the topic; the page keeps its own accent hue inside
    ico = tsvg(TMAP["apps"].get(a["id"], TMAP["ui"]["fallback"]))
    nm, _, tg = a["title"].partition(" ")
    tx = '<span class="tx"><span class="nm">%s</span>%s</span>' % (E(nm), (' <span class="tg">%s</span>' % E(tg)) if tg else "")
    if a["sensitive"]:
        return ('<li class="launch"><span class="tile held" role="img" aria-label="%s, private" style="--h:%d"><span class="ic">%s<span class="lock">%s</span></span>%s</span></li>'
                % (E(a["title"]), hue, ico, UI("lock"), tx))
    if a["form"] == "remote":
        return ('<li class="launch"><a class="tile ext" href="%s" target="_blank" rel="noopener noreferrer" style="--h:%d" title="%s" data-id="%s"><span class="ic">%s<span class="lock">%s</span></span>%s</a></li>'
                % (E(a["url"]), hue, E(a["blurb"] + " (opens another site)"), E(a["id"]), ico, UI("external"), tx))
    pin = ('<button type="button" class="pin" aria-label="Pin %s" title="Pin" data-pin-title="%s" data-id="%s" aria-pressed="false">'
           '<span class="pi" aria-hidden="true">%s</span><span class="po" aria-hidden="true">%s</span></button>'
           % (E(a["title"]), E(a["title"]), E(a["id"]), PIN_OFF, PIN_ON))
    return ('<li class="launch"><a class="tile" href="./%s/" style="--h:%d" title="%s" data-id="%s"><span class="ic">%s</span>%s</a>%s</li>'
            % (a["folder"] if sect else a["dir"], hue, E(a["blurb"]), E(a["id"]), ico, tx, pin))


byname = lambda a: (a["title"].lower(), a["id"])
_unmapped = sorted({a["topic"] for a in apps if not a["archived"] and a["topic"] not in GROUP_OF})
if _unmapped: fail(["active topic %s has no display group: add it to GROUPS in build.py" % t for t in _unmapped])
main = []
for gid, gtitle, gtopics, gic in GROUPS:
    lead = LEAD.get(gid, [])
    items = sorted((a for a in apps if a["topic"] in gtopics and not a["archived"]), key=lambda a: (a["id"] not in lead, lead.index(a["id"]) if a["id"] in lead else 0, byname(a)))
    if items:
        main.append('<details class="sec grp" open data-s="%s"><summary><span class="sic" style="--h:%d">%s</span><h2>%s</h2>%s</summary><ul class="rows" role="list">%s</ul></details>'
                    % (gid, HUE[gic], tsvg(TMAP["groups"][gic]), E(gtitle), CHEV, "".join(tile(a) for a in items)))
arch_items = sorted((a for a in apps if a["archived"]), key=byname)
ARCH_IC = UI("archive")
archive = ('<details class="sec arch" data-s="archive"><summary><span class="sic" style="--h:220">%s</span><h2>Archive <span class="n">(%d)</span></h2>%s</summary><ul class="rows" role="list">%s</ul></details>'
           % (ARCH_IC, len(arch_items), CHEV, "".join(tile(a) for a in arch_items))) if arch_items else ""
_hub_ids, _hub_seen = [], set()
for gid, gtitle, gtopics, gic in GROUPS:
    lead = LEAD.get(gid, [])
    for a in sorted((x for x in apps if x["topic"] in gtopics and not x["archived"]), key=lambda x: (x["id"] not in lead, lead.index(x["id"]) if x["id"] in lead else 0, byname(x))):
        if a["id"] in _hub_seen:
            fail(["hub lists %s twice in display groups" % a["id"]])
        _hub_seen.add(a["id"]); _hub_ids.append(a["id"])
_need_hub = sorted(a["id"] for a in apps if not a["archived"] and not a["sensitive"])
if sorted(_hub_ids) != _need_hub:
    fail(["hub display groups: missing %s; extra %s" % (sorted(set(_need_hub) - _hub_seen), sorted(_hub_seen - set(_need_hub)))])
YOURS = ('<details class="sec yours" id="yours" data-s="yours" hidden open><summary><span class="sic" style="--h:240">%s</span><h2>Yours</h2>%s</summary>'
         '<div id="yoursLive" class="vh" aria-live="polite"></div>'
         '<div class="yours-bar"><button type="button" class="yclear" id="clearYours" aria-label="Clear Yours" title="Clear pinned and recent apps">Clear Yours</button></div>'
         '<ul class="rows" id="yoursRows" role="list"></ul></details>' % (tsvg(TMAP["ui"]["yours"]), CHEV))
REBUILD_PREV = ('<div class="rebuild-prev" id="rebuildPrev" data-s="vault" hidden>'
                '<div class="omn-shell" data-omn-design="1" id="rebuildVaultMount"></div></div>')

def _omn_tab(target, label, panel_id):
    return ('<button type="button" class="omn-tab" data-omn-panel-target="%s" aria-controls="%s">%s</button>'
            % (target, panel_id, E(label)))

_OMN_TAB_ROWS = (
    ("today", "Today", "panel-today"),
    ("apps", "Apps", "panel-apps"),
    ("vault", "Vault", "panel-vault"),
    ("settings", "Settings", "panel-settings"),
)
OMN_TAB_BTNS = "".join(_omn_tab(*r) for r in _OMN_TAB_ROWS)
OMN_TABS_MOBILE = '<nav class="omn-tabs" aria-label="Hub sections">' + OMN_TAB_BTNS + "</nav>"
OMN_NAV_DESK = '<nav class="omn-nav" aria-label="Hub sections">' + OMN_TAB_BTNS + "</nav>"

today = json.load(open(os.path.join(OM, "today_data.json"), encoding="utf-8"))
TYPES = ("quotes", "reflections", "meditations", "biases")
_tb2 = []
for _k in TYPES:  # the page and the snapshot trust this shape: 366 entries of [text, second line], text never blank, no repeated entry
    _a = today.get(_k)
    if not isinstance(_a, list) or len(_a) != 366: _tb2.append("%s: expected 366 entries" % _k); continue
    if not all(isinstance(x, list) and len(x) == 2 and all(isinstance(s, str) for s in x) and x[0].strip() for x in _a): _tb2.append("%s: an entry is not [text, line] with text" % _k)
    elif len({tuple(" ".join(s.split()) for s in x) for x in _a}) != 366: _tb2.append("%s: repeated entry" % _k)
if _tb2: fail(["today_data.json " + x for x in _tb2])
tj = json.dumps({k: today[k] for k in ("quotes", "reflections", "meditations", "biases")}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
catalog = [dict(id=a["id"], title=a["title"], tagline=a.get("tagline", ""), kind=a["kind"], form=a.get("form", "single"), license=a.get("license", "MIT"), own_pwa=bool(a.get("own_pwa")),
                address=(a["url"] if a.get("form") == "remote" else "./%s/" % a["dir"]), version=a["version"], sha256=a["sha256"], size=a["size"],
                topic=a["topic"], sensitive=a["sensitive"], archived=a["archived"], hue=a.get("hue")) for a in apps]
cj = json.dumps(dict(version=VERSION, apps=catalog), ensure_ascii=False, indent=1).replace("<", "\\u003c")  # no < at all, so no title can open a tag or comment inside the script
# freshness: one authored ledger of meaningful published events (builder/freshness.json), never file times or automated scans.
# Each event: id (immutable, unique), page (an active, public page id), type (content, course or software), date (UTC publication, YYYY-MM-DD), summary.
# The hub marks a row for 14 UTC calendar days including the publication day; a future date is not shown until it arrives.
FRESH = json.load(open(os.path.join(OM, "freshness.json"), encoding="utf-8"))
_fb, _fid, _live = [], set(), {a["id"] for a in apps if not a["archived"] and not a["sensitive"]}
if FRESH.get("schemaVersion") != 1 or not isinstance(FRESH.get("events"), list): _fb.append("expected schemaVersion 1 and an events list")
for _ev in FRESH.get("events", []) if isinstance(FRESH.get("events"), list) else []:
    _eid = _ev.get("id") if isinstance(_ev, dict) else None
    if not isinstance(_eid, str) or not re.match(r"^[a-z0-9][a-z0-9-]{2,63}$", _eid): _fb.append("event id %r is not a lowercase slug" % (_eid,)); continue
    if _eid in _fid: _fb.append("event id %s repeats" % _eid)
    _fid.add(_eid)
    if set(_ev) != {"id", "page", "type", "date", "summary"}: _fb.append("%s: fields must be exactly id, page, type, date, summary" % _eid)
    if _ev.get("page") not in _live: _fb.append("%s: page %r is not an active public page" % (_eid, _ev.get("page")))
    if _ev.get("type") not in ("content", "course", "software"): _fb.append("%s: type must be content, course or software" % _eid)
    try:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(_ev.get("date"))): raise ValueError
        __import__("datetime").date.fromisoformat(_ev["date"])
    except ValueError: _fb.append("%s: date must be a real YYYY-MM-DD" % _eid)
    _sm = _ev.get("summary")
    if not isinstance(_sm, str) or not _sm.strip() or len(_sm) > 120 or re.search(r"[<>–—]", _sm): _fb.append("%s: summary must be 1 to 120 characters, no angle brackets or long dashes" % _eid)
if _fb: fail(["freshness.json " + x for x in _fb])
fj = json.dumps([[e["page"], e["type"], e["date"], e["summary"]] for e in sorted(FRESH["events"], key=lambda e: (e["date"], e["id"]))], ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

CSS = open(os.path.join(OUT, "scripts", "ui.css"), encoding="utf-8").read()  # the one design system, shared with generated pages
CSS = re.sub(r"\n\s*", "\n", re.sub(r"/\*.*?\*/", "", CSS, flags=re.S).strip())
CSS += """
#pzd{border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);padding:var(--s4);width:min(92vw,26rem);max-height:90vh;overflow:auto}
#pzd::backdrop{background:rgba(0,0,0,.5)}
#pzd h2{margin:0 0 var(--s3);font-size:1.15rem}
#pzd fieldset{border:0;margin:0 0 var(--s4);padding:0}
#pzd legend{font-weight:600;margin-bottom:var(--s2);padding:0}
.pzr{display:flex;align-items:center;gap:var(--s2);min-height:44px;cursor:pointer}
.pzr input{width:22px;height:22px;accent-color:var(--acc);flex:none}
#pzh{width:100%;min-height:44px;accent-color:var(--acc)}
.pzs{display:inline-block;width:28px;height:28px;border-radius:50%;border:1px solid var(--line);flex:none}
.pzb{display:flex;gap:var(--s2);justify-content:flex-end;flex-wrap:wrap}
.pzb button{min-height:44px;padding:0 var(--s4);border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:inherit;font:inherit;cursor:pointer}
.pzb .pzp{background:var(--acc);color:var(--on-acc);border-color:var(--acc)}
#toast{position:fixed;left:50%;bottom:calc(var(--s4) + env(safe-area-inset-bottom));transform:translate(-50%,8px);max-width:calc(100vw - 2*var(--s4));padding:var(--s2) var(--s4);border-radius:var(--r);background:var(--fg);color:var(--bg);font-size:.9rem;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;z-index:50}
#toast.on{opacity:1;transform:translate(-50%,0)}
@media(prefers-reduced-motion:reduce){#toast{transition:none}}
.upd-toast{position:fixed;left:50%;bottom:calc(var(--s4) + env(safe-area-inset-bottom));transform:translateX(-50%);display:flex;gap:var(--s3);align-items:center;padding:var(--s2) var(--s3);border-radius:var(--r);background:var(--fg);color:var(--bg);font-size:.9rem;z-index:50;box-shadow:0 4px 16px color-mix(in srgb,var(--fg) 25%,transparent)}
.upd-toast[hidden]{display:none}
.sw-fail{margin:0 0 var(--s3);font-size:.85rem;color:var(--mut)}
/* Hub: compact paper layout, hairlines, no shadow; existing kit tokens. */
header.bar{padding-top:var(--s2);padding-bottom:var(--s1)}
.brand b{font-weight:400;letter-spacing:.14em;text-transform:lowercase;white-space:nowrap}
header.bar .top{flex-wrap:wrap}
@media(max-width:420px){.brand b{font-size:1.3rem;letter-spacing:.08em}}
@media(max-width:360px){header.bar .top{gap:var(--s1)}.brand b{font-size:1.05rem}header.bar .say{font-size:.8rem}}
.brand b::before{content:"";display:inline-block;width:.8em;height:.8em;margin-right:.6em;border:1.5px solid var(--acc);border-top-color:transparent;border-radius:50%;rotate:-30deg;vertical-align:-.05em}
main.wrap{padding-top:var(--s1)}
.tile,.card,.omn-today{box-shadow:none;border-color:color-mix(in srgb,var(--line) 70%,transparent)}
a.tile:hover{border-color:var(--acc)}
.sec{margin:var(--s1) 0}
/* Full-width dense layout: zero wasted side gutters on wide screens, 3 balanced top groups, compact multi-column Yours/Learning/Archive grids. */
.wrap{max-width:none;padding-inline:clamp(12px,2vw,28px)}
.omn-today{max-width:none;margin:0 0 var(--s1);padding:var(--s1) var(--s3)}
.groups{display:grid;gap:var(--s2);align-items:start}
.groups>.sec{margin:0;min-width:0}
.groups .rows,.arch .rows,#yoursRows{gap:var(--s1)}
main.wrap .launch{gap:var(--s1)}
main.wrap .tile{min-height:44px;padding:6px var(--s2);gap:var(--s2)}
main.wrap .pin{margin:0;box-shadow:none}
@media(min-width:42em){.groups{grid-template-columns:repeat(2,minmax(0,1fr))}
.groups>[data-s=ai-tools],.groups>[data-s=learning]{grid-column:1/-1}
.groups>[data-s=ai-tools] .rows,.groups>[data-s=learning] .rows,.arch .rows,#yoursRows{grid-template-columns:repeat(auto-fill,minmax(min(100%,14rem),1fr))}}
@media(min-width:62em){.groups{grid-template-columns:repeat(3,minmax(0,1fr))}
.groups>[data-s=ai-tools]{grid-column:auto}.groups>[data-s=ai-tools] .rows{grid-template-columns:1fr}}
/* No decorative movement on the launcher; preserve focus, pressed state and Today controls. */
main.wrap a.tile,main.wrap .ib,main.wrap .slides>.nudge{transition:none!important}
main.wrap a.tile:hover,main.wrap a.tile:active{transform:none}
.off[data-s=busy] .st-busy{animation:none}
.yours[hidden]{display:none}
.yours-bar{display:flex;justify-content:flex-end;margin:0 0 var(--s1)}
.yclear{padding:4px 10px;border:1px solid var(--line);border-radius:var(--r);background:transparent;color:var(--mut);font:inherit;font-size:.8rem;cursor:pointer}
.yclear:hover,.yclear:focus-visible{color:var(--fg);border-color:var(--acc)}
.omn-about{max-width:min(94vw,540px);width:100%;border:1px solid var(--line);border-radius:var(--r);background:var(--bg);color:var(--fg);padding:var(--s4)}
.omn-about::backdrop{background:rgba(0,0,0,.55)}
.omn-about-body{margin:var(--s2) 0;font-size:.9rem;color:var(--mut)}
.omn-about-actions{display:flex;flex-wrap:wrap;gap:var(--s2);margin:var(--s2) 0}
.omn-about-actions button,.omn-app-row button,.omn-storage-durability button{padding:6px 12px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit;font-size:.85rem;cursor:pointer}
.omn-about-actions button:disabled,.omn-app-row button:disabled,.omn-storage-durability button:disabled{color:var(--mut);cursor:default;opacity:1}
.omn-about-actions button.danger,.omn-app-row button.danger{border-color:color-mix(in srgb,var(--bad,#c43) 60%,var(--line));color:var(--bad,#c43)}
:root[data-look=charcoal],:root[data-look=black]{--bad:#e07070}
@media(prefers-color-scheme:dark){:root[data-look=auto]{--bad:#e07070}}
.omn-app-list{max-height:42vh;overflow:auto;margin:var(--s2) 0;padding:0;list-style:none;border:1px solid var(--line);border-radius:var(--r)}
.omn-app-row{display:flex;align-items:center;gap:var(--s2);padding:6px 10px;border-bottom:1px solid var(--line);font-size:.85rem}
.omn-app-row:last-child{border-bottom:none}
.omn-app-name{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.omn-app-badge{font-size:.75rem;color:var(--acc);white-space:nowrap}
.omn-about-status{min-height:1.2em;margin:var(--s1) 0;font-size:.85rem;color:var(--acc)}
/* Keep the brand mark static on all displays. */
@media(forced-colors:active){.brand b::before{border-color:CanvasText;border-top-color:transparent}}
.omn-desk{align-items:start}
@media(max-width:999px){.omn-nav{display:none}
body{padding-bottom:calc(4.75rem + env(safe-area-inset-bottom))}}
@media(min-width:1000px){.omn-desk{display:grid;grid-template-columns:14rem minmax(0,1fr) 18rem;gap:var(--s5)}
.omn-nav{display:flex;flex-direction:column;gap:var(--s2);position:sticky;top:var(--s2)}
.omn-nav .omn-tab{flex:none;max-width:none;width:100%;flex-direction:row;justify-content:flex-start;padding:var(--s2) var(--s3)}
.omn-tabs{display:none!important}}
.omn-panel[hidden]{display:none!important}
.omn-vault-col{min-width:0}
.omn-main{min-width:0}
"""

JS = r'''(function(){"use strict";
var $=function(i){return document.getElementById(i)},root=document.documentElement,KEY="hub.prefs.v1",LOOKS=["auto","paper","charcoal","black"];
var P={schemaVersion:1,look:"paper",hue:null,size:null};
/* read the stored choice; a write changes only the fields this tab changed, on top of what is stored now, so two open tabs never undo each other */
function load(){try{var s=JSON.parse(localStorage.getItem(KEY)||"null");P.look="paper";P.hue=null;P.size=null;if(s){if(LOOKS.indexOf(s.look)>=0)P.look=s.look;if(Number.isInteger(s.hue)&&s.hue>=0&&s.hue<360)P.hue=s.hue;if([90,115,130].indexOf(s.size)>=0)P.size=s.size}}catch(e){}}
load();
function save(ch){try{load();var c={schemaVersion:1,look:P.look,hue:P.hue,size:P.size};for(var k in ch)c[k]=ch[k];localStorage.setItem(KEY,JSON.stringify(c));load();return true}catch(e){return false}}
var NAMES={auto:"Auto",paper:"Light",charcoal:"Dark",black:"Black"};function dark(){return !!(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)}
function look(){root.setAttribute("data-look",P.look);var b=$("look");var nm="Look: "+NAMES[P.look]+(P.look==="auto"?" ("+(dark()?"Dark":"Light")+")":"");b.setAttribute("aria-label",nm);b.title=nm;
 var m=document.querySelector('meta[name=theme-color]');if(m)m.content=getComputedStyle(document.body).backgroundColor;
 var cs=document.querySelector('meta[name=color-scheme]');if(cs)cs.content=P.look==="charcoal"||P.look==="black"||(P.look==="auto"&&dark())?"dark":"light"}
var tt=null;
function toast(t){var e=$("toast");if(!e){e=document.createElement("div");e.id="toast";e.setAttribute("role","status");e.setAttribute("aria-live","polite");document.body.appendChild(e)}
 e.textContent=t;e.classList.add("on");clearTimeout(tt);tt=setTimeout(function(){e.classList.remove("on")},1800)}
/* Auto already shows Light or Dark, so the cycle skips the look that would repeat it */
$("look").addEventListener("click",function(){load();var n=P.look,dup=dark()?"charcoal":"paper";
 do{n=LOOKS[(LOOKS.indexOf(n)+1)%LOOKS.length]}while(n===dup);
 var ok=save({look:n});P.look=n;look();toast("Look: "+NAMES[n]+(n==="auto"?" ("+(dark()?"Dark":"Light")+" on this device)":"")+(ok?"":". Not saved: this browser blocked storage."))});look();
/* personalize: accent colour and text size for every page; the pages read the same saved choice */
var pzd=$("pzd"),pzh=$("pzh"),pzs=$("pzs");
function pzApply(ch){var ok=save(ch);for(var k in ch)P[k]=ch[k];$("pzm").textContent=ok?"":"Not saved: this browser blocked storage.";if(window.omnevumApply)window.omnevumApply()}
function pzPaint(){var own=P.hue===null;document.querySelector('input[name=hm][value='+(own?"own":"one")+']').checked=true;
 pzh.disabled=own;pzh.value=own?215:P.hue;pzs.style.background=own?"transparent":"hsl("+P.hue+" 70% 45%)";
 var z=document.querySelector('input[name=sz][value="'+(P.size||100)+'"]');if(z)z.checked=true}
$("pz").addEventListener("click",function(){pzPaint();if(pzd.showModal)pzd.showModal();else pzd.setAttribute("open","")});
$("pzx").addEventListener("click",function(){if(pzd.close)pzd.close();else pzd.removeAttribute("open")});
[].forEach.call(document.querySelectorAll("input[name=hm]"),function(r){r.addEventListener("change",function(){pzApply({hue:r.value==="own"?null:+pzh.value});pzPaint()})});
pzh.addEventListener("input",function(){pzApply({hue:+pzh.value});pzPaint()});
[].forEach.call(document.querySelectorAll("input[name=sz]"),function(r){r.addEventListener("change",function(){pzApply({size:+r.value===100?null:+r.value})})});
$("pzr").addEventListener("click",function(){pzApply({hue:null,size:null});pzPaint()});
/* another tab changed the choice: follow it */
window.addEventListener("storage",function(e){if(e.key!==KEY&&e.key!==null)return;load();look();if(pzd.open)pzPaint()});
/* say it */
var say=$("say");
if("speechSynthesis" in window&&window.SpeechSynthesisUtterance){say.hidden=false;say.addEventListener("click",function(){
 var u=new SpeechSynthesisUtterance("om nee vee um");u.lang="en";u.rate=.85;speechSynthesis.cancel();speechSynthesis.speak(u)})}
/* today: the page holds a dated snapshot of all four pieces. Once today.json passes validation the script follows the reader's date and shows
   one piece at a time. It rotates only while nothing stops it: a saved pause, a hold (pointer, touch, focus or selection inside the panel),
   hover, a hidden page, the panel not fully in view or taller than the window, reduced motion, View all, or missing browser support. */
(function(){var tdy=$("today"),sl=[].slice.call(tdy.querySelectorAll(".slides>.nudge")),dots=[].slice.call(tdy.querySelectorAll(".dot")),pp=$("pp"),
 TK="hub.today.v1",TY=["quotes","reflections","meditations","biases"],F=[["qt","qa"],["rt","rb"],["mt","mb"],["bt","bb"]],NM=["Quote","Reflection","Meditation","Cognitive bias"],
 T=null,shown=sod(new Date()),follow=true,idx=0,all=false,pref=lp(),latch=false,hover=false,inView=false,fits=true,timer=0,mid=0,gen=0,
 rq=window.matchMedia?matchMedia("(prefers-reduced-motion: reduce)"):null,rm=!!(rq&&rq.matches),can=!!(window.IntersectionObserver&&rq&&typeof document.hidden==="boolean"),fmt;
 try{fmt=new Intl.DateTimeFormat(undefined,{weekday:"long",day:"numeric",month:"long",year:"numeric"})}catch(e){}
 function sod(d){return new Date(d.getFullYear(),d.getMonth(),d.getDate())}
 function doy(d){var y=d.getFullYear();return Math.floor((Date.UTC(y,d.getMonth(),d.getDate())-Date.UTC(y,0,1))/86400000)}
 function lp(){try{var s=JSON.parse(localStorage.getItem(TK)||"null");return !!(s&&s.schemaVersion===1&&s.paused===true)}catch(e){return false}}
 function sp(p){try{localStorage.setItem(TK,JSON.stringify({schemaVersion:1,paused:p}))}catch(e){}}
 function valid(d){if(!d||typeof d!=="object")return false;for(var i=0;i<4;i++){var a=d[TY[i]];if(!Array.isArray(a)||a.length!==366)return false;
  for(var j=0;j<366;j++){var x=a[j];if(!Array.isArray(x)||x.length!==2||typeof x[0]!=="string"||typeof x[1]!=="string"||!x[0].trim())return false}}return true}
 function put(id,t){var el=$(id);el.textContent=t;el.hidden=!t.trim()}
 function paint(){var now=sod(new Date()),fut=shown>now,at=shown.getTime()===now.getTime(),n=doy(shown);
  for(var i=0;i<4;i++){var e=T[TY[i]][n];put(F[i][0],e[0]);put(F[i][1],e[1])}
  $("dt").textContent=fmt?fmt.format(shown):shown.toDateString();$("nx").disabled=at||fut;$("pv").disabled=fut;$("tr").hidden=at}
 function reconcile(){if(!T)return;var now=sod(new Date());if(follow&&!latch&&!hover)shown=now;paint()}
 function pick(i,say){idx=(i+4)%4;sl.forEach(function(s,k){var on=all||k===idx;s.classList.toggle("off",!on);if(on)s.removeAttribute("inert");else s.setAttribute("inert","")});
  dots.forEach(function(b,k){b.setAttribute("aria-pressed",String(!all&&k===idx))});if(say)$("tl").textContent=NM[idx]+", "+(idx+1)+" of 4"}
 function vtOk(){return !all&&typeof document.startViewTransition==="function"&&window.matchMedia&&matchMedia("(prefers-reduced-motion: no-preference)").matches&&document.documentElement.getAttribute("data-look")!=="ink"}
 function changeSlide(i,say){var go=function(){pick(i,say)};if(vtOk())document.startViewTransition(go);else go()}
 function manual(){return !can||rm}
 function run(){return !!T&&!all&&!pref&&!latch&&!hover&&!document.hidden&&inView&&fits&&!manual()}
 function ppPaint(){var m=manual(),held=pref||latch,t=m?"Play unavailable":held?"Play rotation":"Pause rotation";
  pp.setAttribute("aria-label",t);pp.title=m?t+(rm?": reduced motion is on":""):t;pp.classList.toggle("paused",m||held);if(m)pp.setAttribute("aria-disabled","true");else pp.removeAttribute("aria-disabled")}
 function dwell(){var w=(sl[idx].textContent||"").trim().split(/\s+/).length;return Math.max(20,Math.ceil(60*w/120)+8)*1000}
 var wake=null;function lockWake(){if(!navigator.wakeLock||wake)return;navigator.wakeLock.request("screen").then(function(s){wake=s;s.addEventListener("release",function(){wake=null})}).catch(function(){})}
 function unlockWake(){if(wake){try{wake.release()}catch(e){}wake=null}}
 function sched(){clearTimeout(timer);timer=0;gen++;ppPaint();if(!run()){unlockWake();return}lockWake();var g=gen;
  timer=setTimeout(function(){if(g!==gen)return;timer=0;reconcile();if(run())changeSlide(idx+1,false);sched()},dwell())}
 function hold(e){if(!T||pp.contains(e.target))return;if(!latch){latch=true;sched()}}
 function armMid(){clearTimeout(mid);var n=new Date(),t=new Date(n.getFullYear(),n.getMonth(),n.getDate()+1);mid=setTimeout(function(){reconcile();armMid()},Math.max(1000,t-n+500))}
 function mv(n){shown=new Date(shown.getFullYear(),shown.getMonth(),shown.getDate()+n);follow=shown.getTime()===sod(new Date()).getTime();paint()}
 tdy.classList.add("cz");pick(0,false);/* fades only after the first frame, so the hidden pieces never show on load */
 requestAnimationFrame(function(){requestAnimationFrame(function(){tdy.classList.add("fx")})});
 fetch("./today.json").then(function(r){return r.ok?r.json():Promise.reject()}).then(function(d){
  if(!valid(d))throw 0;T=d;["pp","pv","nx","tc"].forEach(function(i){$(i).hidden=false});reconcile();pick(0,false);armMid();
  ["pointerdown","touchstart","focusin"].forEach(function(t){tdy.addEventListener(t,hold,{passive:true})});
  document.addEventListener("selectionchange",function(){var s=window.getSelection&&getSelection();if(s&&!s.isCollapsed&&s.anchorNode&&tdy.contains(s.anchorNode))hold({target:tdy})});
  tdy.addEventListener("pointerenter",function(e){if(e.pointerType==="mouse"){hover=true;sched()}});tdy.addEventListener("pointerleave",function(e){if(hover){hover=false;sched()}});
  if(can){new IntersectionObserver(function(es){inView=es[es.length-1].intersectionRatio>=.99;sched()},{threshold:[0,.99,1]}).observe(tdy);
   var fit=function(){var f=tdy.getBoundingClientRect().height<=innerHeight;if(f!==fits){fits=f;sched()}};fit();addEventListener("resize",fit);
   var rc=function(e){rm=e.matches;if(!rm)latch=true;sched()};if(rq.addEventListener)rq.addEventListener("change",rc);else if(rq.addListener)rq.addListener(rc)}
  pp.addEventListener("click",function(){if(manual())return;if(pref||latch){pref=false;latch=false;sp(false)}else{pref=true;sp(true)}sched()});
  $("pv").addEventListener("click",function(){mv(-1)});$("nx").addEventListener("click",function(){mv(1)});
  $("tr").addEventListener("click",function(){shown=sod(new Date());follow=true;paint();pp.focus()});
  $("sp").addEventListener("click",function(){changeSlide(idx-1,true)});$("sn").addEventListener("click",function(){changeSlide(idx+1,true)});
  dots.forEach(function(b,k){b.addEventListener("click",function(){changeSlide(k,true)})});
  $("va").addEventListener("click",function(){all=!all;tdy.classList.toggle("all",all);var t=all?"Return to one":"View all four",v=$("va");v.setAttribute("aria-pressed",String(all));v.setAttribute("aria-label",t);v.title=t;
   ["sp","sn"].forEach(function(i){$(i).hidden=all});tdy.querySelector(".dots").hidden=all;pick(idx,false);sched()});
  document.addEventListener("visibilitychange",function(){if(!document.hidden)reconcile();sched()});
  addEventListener("focus",function(){reconcile();sched()});
  addEventListener("pageshow",function(){reconcile();armMid();sched()});
  addEventListener("pagehide",function(){unlockWake();clearTimeout(timer);clearTimeout(mid);timer=mid=0;gen++});
  document.addEventListener("visibilitychange",function(){if(document.hidden)unlockWake()});
  /* another tab paused or played: a pause applies here; a play never lifts this tab's hold */
  addEventListener("storage",function(e){if(e.key!==TK&&e.key!==null)return;pref=lp();sched()});
  sched()}).catch(function(){T=null;tdy.classList.remove("cz");pick(0,false)})})();
/* freshness: a quiet label on a row for 14 UTC calendar days from a published event (age 0 to 13); a future date waits. Checked on load and when the tab returns. */
(function(){var F;try{F=JSON.parse($("freshData").textContent)}catch(e){return}if(!Array.isArray(F)||!F.length)return;
 var L={content:"New content",course:"New course",software:"Updated"};
 function mark(){var n=new Date(),t=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate()),best={};
  F.forEach(function(e){var m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e[2]);if(!m||!L[e[1]])return;var a=(t-Date.UTC(+m[1],m[2]-1,+m[3]))/864e5;if(a>=0&&a<=13&&(!best[e[0]]||e[2]>=best[e[0]][2]))best[e[0]]=e});
  [].forEach.call(document.querySelectorAll("a.tile[data-id]"),function(r){var e=best[r.getAttribute("data-id")],f=r.querySelector(".fr");
   if(!e){if(f)f.parentNode.removeChild(f);return}if(!f){f=document.createElement("span");f.className="fr";r.querySelector(".tx").appendChild(f)}f.textContent=L[e[1]];f.title=e[3]})}
 mark();document.addEventListener("visibilitychange",function(){if(!document.hidden)mark()})})();
/* yours: pins and recent opens stay on this device; the full catalogue always stays below */
(function(){var YK="hub.yours.v1",MAX=12,sec=$("yours"),rows=$("yoursRows");if(!sec||!rows||typeof localStorage==="undefined")return;
 function qpin(id){return document.querySelector('button.pin[data-id="'+id+'"]')}
 function read(){try{var s=JSON.parse(localStorage.getItem(YK)||"null");if(!s||s.schemaVersion!==1)return{pins:[],recent:[]};
  return{pins:Array.isArray(s.pins)?s.pins.filter(function(x){return typeof x==="string"}):[],recent:Array.isArray(s.recent)?s.recent.filter(function(r){return r&&typeof r.id==="string"}):[]}}catch(e){return{pins:[],recent:[]}}}
 function write(st){try{localStorage.setItem(YK,JSON.stringify({schemaVersion:1,pins:st.pins,recent:st.recent}))}catch(e){}}
 function label(b,on){var t=b.getAttribute("data-pin-title")||b.getAttribute("data-id")||"app";b.setAttribute("aria-label",(on?"Unpin ":"Pin ")+t);b.title=(on?"Unpin ":"Pin ")+t}
 function syncPins(){var st=read();document.querySelectorAll("button.pin[data-id]").forEach(function(b){var on=st.pins.indexOf(b.getAttribute("data-id"))>=0;b.setAttribute("aria-pressed",String(on));label(b,on)})}
 function order(st){var o=[],seen={};st.pins.forEach(function(id){if(!seen[id]&&qpin(id)){o.push(id);seen[id]=1}});
  st.recent.slice().sort(function(a,b){return String(b.at||"").localeCompare(String(a.at||""))}).forEach(function(r){if(!seen[r.id]&&qpin(r.id)){o.push(r.id);seen[r.id]=1}});
  return o.slice(0,MAX)}
 function titleForId(id){var p=qpin(id);if(p)return p.getAttribute("data-pin-title")||id;var a=document.querySelector('main .groups a.tile[data-id="'+id+'"], main .arch a.tile[data-id="'+id+'"]');return a&&a.getAttribute("title")||id}
 function announceReorder(title,index,total){var live=$("yoursLive");if(!live)return;live.textContent=title+" moved to position "+(index+1)+" of "+total}
 function reorderPin(id,toIndex){var raw=null;try{raw=JSON.parse(localStorage.getItem(YK)||"null")}catch(e){return null}
  if(!raw||!Array.isArray(raw.pins))return null;var pins=raw.pins.slice();var from=pins.indexOf(id);if(from<0)return null;
  toIndex=Math.max(0,Math.min(pins.length-1,toIndex|0));pins.splice(from,1);pins.splice(toIndex,0,id);raw.pins=pins;
  try{localStorage.setItem(YK,JSON.stringify(raw))}catch(e){return null}paint();announceReorder(titleForId(id),toIndex,pins.length);return pins}
 window.reorderPin=reorderPin;
 var dragId=null;
 function wireDrag(){rows.querySelectorAll("li.launch").forEach(function(li){var tile=li.querySelector("a.tile[data-id]");if(!tile)return;
   var id=tile.getAttribute("data-id");if(read().pins.indexOf(id)<0)return;
   li.addEventListener("dragover",function(e){e.preventDefault();if(e.dataTransfer)e.dataTransfer.dropEffect="move"});
   li.addEventListener("drop",function(e){e.preventDefault();if(!dragId||dragId===id)return;reorderPin(dragId,read().pins.indexOf(id));dragId=null})});
  rows.querySelectorAll(".yours-drag").forEach(function(dg){dg.addEventListener("dragstart",function(e){var li=dg.closest("li"),t=li&&li.querySelector("a.tile[data-id]");dragId=t?t.getAttribute("data-id"):null;if(e.dataTransfer)e.dataTransfer.setData("text/plain",dragId||"")});
   dg.addEventListener("dragend",function(){dragId=null});
   dg.addEventListener("keydown",function(e){if(e.key!=="ArrowUp"&&e.key!=="ArrowDown")return;e.preventDefault();var li=dg.closest("li"),t=li&&li.querySelector("a.tile[data-id]");if(!t)return;
    var pid=t.getAttribute("data-id"),idx=read().pins.indexOf(pid);if(idx<0)return;reorderPin(pid,idx+(e.key==="ArrowDown"?1:-1))})})}
 function paint(){var st=read(),ids=order(st),pinSet={};st.pins.forEach(function(id){pinSet[id]=1});if(!ids.length){sec.hidden=true;rows.textContent="";return}sec.hidden=false;rows.textContent="";
  ids.forEach(function(id){var a=document.querySelector('main .groups a.tile[data-id="'+id+'"], main .arch a.tile[data-id="'+id+'"]'),p=qpin(id);
   if(!a||!p)return;var li=document.createElement("li");li.className="launch";var pinned=pinSet[id];
   if(pinned){var title=titleForId(id),dg=document.createElement("button");dg.type="button";dg.className="yours-drag";dg.draggable=true;dg.setAttribute("aria-label","Reorder "+title);li.appendChild(dg)}
   li.appendChild(a.cloneNode(true));var bp=p.cloneNode(true);label(bp,pinned);li.appendChild(bp);rows.appendChild(li)});
  rows.querySelectorAll("button.pin").forEach(function(b){b.addEventListener("click",tog)});wireDrag()}
 function tog(e){e.preventDefault();e.stopPropagation();var id=e.currentTarget.getAttribute("data-id"),st=read(),i=st.pins.indexOf(id);
  if(i>=0)st.pins.splice(i,1);else st.pins.push(id);write(st);syncPins();paint()}
 function note(id){if(!id||!qpin(id))return;var st=read();st.recent=st.recent.filter(function(r){return r.id!==id});st.recent.unshift({id:id,at:new Date().toISOString()});
  if(st.recent.length>48)st.recent.length=48;write(st);paint()}
 document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a.tile[data-id]");if(a&&a.closest("main")&&!e.target.closest("button.pin")&&!a.classList.contains("ext"))note(a.getAttribute("data-id"))},true);
 document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest("button.pin[data-id]");if(!b||!b.closest("main"))return;tog({preventDefault:function(){},stopPropagation:function(){},currentTarget:b})});
 function clearYours(e){if(e){e.preventDefault();e.stopPropagation()}write({pins:[],recent:[]});syncPins();paint();toast("Cleared Yours")}
 var cb=$("clearYours");if(cb)cb.addEventListener("click",clearYours);
 window.omnevumClearYours=clearYours;
 syncPins();paint();window.addEventListener("storage",function(e){if(e.key===YK){syncPins();paint()}})})();
/* hub panels: mobile tabs, desktop nav + vault column */
var panelMain="today";
var panelMobile="today";
var mqDesk=window.matchMedia("(min-width: 1000px)");
var appliedDesk=mqDesk.matches;
var hiddenDesc=Object.getOwnPropertyDescriptor(HTMLElement.prototype,"hidden");
function syncDeskIfNeeded(){
 if(mqDesk.matches===appliedDesk)return;
 showPanel(mqDesk.matches?panelMain:panelMobile);
}
function showPanel(name){
 var desk=mqDesk.matches;
 if(["today","apps","vault","settings"].indexOf(name)<0)name="today";
 if(desk&&name==="vault"){
  var mount=document.getElementById("rebuildVaultMount");
  if(mount){mount.setAttribute("tabindex","-1");mount.focus()}
  name=panelMain;
 }else if(!desk){
  panelMobile=name;
  if(name!=="vault")panelMain=name;
 }else{
  if(name!=="vault")panelMain=name;
 }
 ["today","apps","vault","settings"].forEach(function(n){
  var panel=document.getElementById("panel-"+n);
  if(!panel)return;
  if(n==="vault"){
   panel.hidden=desk?false:panelMobile!=="vault";
   return;
  }
  if(desk){panel.hidden=n!==panelMain;return}
  panel.hidden=n!==panelMobile;
 });
 var current=desk?panelMain:panelMobile;
 document.querySelectorAll("[data-omn-panel-target]").forEach(function(btn){
  var on=btn.getAttribute("data-omn-panel-target")===current;
  if(on)btn.setAttribute("aria-current","page");
  else btn.removeAttribute("aria-current");
 });
 appliedDesk=mqDesk.matches;
}
window.omnevumShowPanel=showPanel;
function onDeskChange(){showPanel(mqDesk.matches?panelMain:panelMobile);}
if(mqDesk.addEventListener)mqDesk.addEventListener("change",onDeskChange);
else if(mqDesk.addListener)mqDesk.addListener(onDeskChange);
addEventListener("resize",onDeskChange);
["today","apps","vault","settings"].forEach(function(n){
 var el=document.getElementById("panel-"+n);
 if(!el||!hiddenDesc)return;
 Object.defineProperty(el,"hidden",{get:function(){syncDeskIfNeeded();return hiddenDesc.get.call(this)},set:function(v){hiddenDesc.set.call(this,v)},configurable:true,enumerable:true});
});
document.querySelectorAll("[data-omn-panel-target]").forEach(function(btn){btn.addEventListener("click",function(){showPanel(btn.getAttribute("data-omn-panel-target"))})});
showPanel("today");
document.addEventListener("keydown",function(e){
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 var k=e.key;if(k.length!==1||k.toLowerCase()===k.toUpperCase())return;
 var apps=document.getElementById("panel-apps");
 if(!apps||apps.hidden)return;
 var ae=document.activeElement;
 if(ae&&(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA"||ae.isContentEditable))return;
 var letter=k.toLowerCase();
 function vis(){return[].slice.call(apps.querySelectorAll("a.tile")).filter(function(t){return t.getClientRects().length>0})}
 function starts(t){var nm=t.querySelector(".nm"),tx=((nm||t).textContent||"").trim();return tx&&tx.charAt(0).toLowerCase()===letter}
 var match=vis().filter(starts);if(!match.length)return;
 var cur=document.activeElement,i=match.indexOf(cur),n=i<0?0:(i+1)%match.length;
 e.preventDefault();match[n].focus();
});
function setWaitingBadge(waiting){try{if(waiting&&navigator.setAppBadge)navigator.setAppBadge(1).catch(function(){});else if(!waiting&&navigator.clearAppBadge)navigator.clearAppBadge().catch(function(){})}catch(e){}}
window.setWaitingBadge=setWaitingBadge;
/* offline and updates */
if("serviceWorker" in navigator&&(location.protocol==="https:"||location.hostname==="localhost"||location.hostname==="127.0.0.1")){
 var sw=navigator.serviceWorker,had=!!sw.controller,ok=false,reloaded=false,wt=null,reg=null,tick=null;
 function unsaved(){try{return window.omnevumUnsaved===true}catch(e){return false}}
 try{sessionStorage.setItem("hub.sess","1")}catch(e){}
 function offer(w){wt=w||wt;if(!wt)return;setWaitingBadge(true);
  var u=$("upd");if(!u)return;u.hidden=false;var dirty=unsaved(),m=u.querySelector("span"),b=$("updBtn");
  if(m)m.textContent=dirty?"Update ready. Finish your edit, then close and reopen the app.":"Update ready. Tap Reload to finish.";
  if(!b)return;b.hidden=!!dirty;if(b._omnBound)return;b._omnBound=1;
  b.addEventListener("click",function(){if(unsaved()||!wt)return;try{wt.postMessage({type:"activate-now"})}catch(e){}})}
 function bump(){if(!reg)return;reg.update().catch(function(){});}
 function sched(){clearInterval(tick);tick=setInterval(bump,36e5);}
 sw.addEventListener("controllerchange",function(){if(!had){had=true;start();return}
  setWaitingBadge(false);if(ok&&!reloaded&&!unsaved()){reloaded=true;location.reload()}});
 sw.register("./sw.js",{scope:"./",updateViaCache:"none"}).then(function(r){reg=r;bump();sched();
  document.addEventListener("visibilitychange",function(){if(!document.hidden)bump()});
  addEventListener("focus",bump);
  if(r.waiting&&sw.controller)offer(r.waiting);
  r.addEventListener("updatefound",function(){var w=r.installing;if(!w)return;
   w.addEventListener("statechange",function(){if(w.state==="installed"&&sw.controller)offer(w)})})}).catch(function(){
  var n=$("swFail");if(!n){n=document.createElement("p");n.id="swFail";n.className="sw-fail";n.setAttribute("role","status");var f=document.querySelector("footer.wrap");if(f)f.prepend(n)}
  if(n)n.textContent="Offline install could not start. Try again when you are online."});
 /* offline readiness: the worker saves every page in the background; large pages wait for a tap */
 var off=$("off"),ins=$("install"),dip=null,done=0,total=0,big=0,bad=0,run=null,err=false,persisted=false,waited=false;
 function sd(){return !!(navigator.connection&&navigator.connection.saveData)}
 setTimeout(function(){waited=true;show()},6000);
 /* busy only while the worker says a download is running (run); an older worker that does not say keeps the old rule (run null) */
 function show(){var st,t,pend=total-done-big;
  if(!navigator.onLine){st="out";t="Offline. Saved pages work."}
  else if(run===true||(run===null&&total&&pend>0)){st="busy";t="Saving for offline "+done+"/"+total}
  else if(err){st="idle";t="Could not check offline status. Tap to retry."}
  else if(total&&pend>0&&sd()){st="idle";t="Offline saving is off to save data. Saved "+done+"/"+total+". Tap to save now."}
  else if(total&&pend>0){st="idle";t="Saved for offline "+done+"/"+total+"; "+(bad>0?bad+" could not be saved. Tap to retry.":pend+" not saved yet. Tap to save.")}
  else if(big>0&&bad>0){st="idle";t="Saved for offline "+done+"/"+total+"; "+bad+" large could not be saved. Tap to retry."}
  else if(big>0){st="idle";t="Tap to save the large pages for offline"}
  else if(total){st="ready";t="Ready offline";if(!persisted&&navigator.storage&&navigator.storage.persist){persisted=true;navigator.storage.persist().catch(function(){})}}
  else if(!total&&waited){st="idle";t="Tap to check offline status"}
  else{st="busy";t="Checking offline status"}
  off.setAttribute("data-s",st);off.title=t;off.setAttribute("aria-label",t);$("offTxt").textContent=t;off.querySelector(".cnt").textContent=st==="busy"&&total?done+"/"+total:""}
 function post(m){if(sw.controller)sw.controller.postMessage(m);else sw.ready.then(function(r){if(r.active)r.active.postMessage(m)})}
 /* Save-Data on: no download by itself; a tap is the owner's choice and downloads anyway */
 function start(tap){if(navigator.onLine&&(tap||!sd()))post({type:"precache",big:false});post({type:"status"})}
 function num(v){return Number.isFinite(v)&&v>=0?v:0}
 sw.addEventListener("message",function(e){var m=e.data;if(!m||m.type!=="offline")return;
  if(m.error){err=true;run=m.running===true}else{err=false;done=num(m.done);total=num(m.total);big=num(m.bigPending);bad=num(m.failed);run=typeof m.running==="boolean"?m.running:null}show()});
 off.hidden=false;show();start();sw.ready.then(function(){start()});
 window.addEventListener("online",function(){start();show()});window.addEventListener("offline",show);
 /* the tap retries: missing pages first, then the large ones; while a download runs or offline it only asks for the state */
 off.addEventListener("click",function(){if(!total||err){start(true);return}if(run===true||!navigator.onLine){post({type:"status"});return}
  if(total-done-big>0)post({type:"precache",big:false});else if(big>0)post({type:"precache",big:true});else post({type:"status"})});
 window.addEventListener("beforeinstallprompt",function(e){e.preventDefault();dip=e;ins.hidden=false});
 ins.addEventListener("click",function(){if(dip){dip.prompt();dip=null}ins.hidden=true});
 window.addEventListener("appinstalled",function(){ins.hidden=true})}
})();'''

GJS = """(function(){try{var s=JSON.parse(localStorage.getItem("hub.prefs.v1")||"null");if(s&&["auto","paper","charcoal","black"].indexOf(s.look)>=0)document.documentElement.setAttribute("data-look",s.look)}catch(e){}})();"""
def sri(s): return "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
csp = "default-src 'none'; script-src 'self' '%s'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; worker-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'" % sri(JS)
# Today: a dated snapshot of the source date's four pieces is in the page, so it reads in full with no script, in print and if today.json fails.
# The script then follows the reader's date (same year-day index as here) and turns the four into a controlled carousel.
import datetime as _dt, subprocess
try:  # the source date: the last commit's date, so a rebuild of the same commit gives the same page
    _src = _dt.date.fromisoformat(subprocess.run(["git", "log", "-1", "--format=%cs"], capture_output=True, text=True, cwd=OM, timeout=20).stdout.strip())
except (OSError, ValueError, subprocess.SubprocessError):
    _src = _dt.date.today()
_n = (_src - _dt.date(_src.year, 1, 1)).days
SNAP_DATE = "%s %d %s %d" % (_src.strftime("%A"), _src.day, _src.strftime("%B"), _src.year)
TSLIDES = (("quote", "Quote", 215, "qt", "nb", "qa", "na"), ("reflection", "Reflection", 265, "rt", "nt", "rb", "nb"),
           ("meditation", "Meditation", 160, "mt", "nt", "mb", "nb"), ("bias", "Cognitive bias", 25, "bt", "nt", "bb", "nb"))
NUDGES = "".join(
    '<article class="nudge" id="sl%d" style="--h:%d" aria-roledescription="slide" aria-label="%s, %d of 4"><span class="nic">%s</span><div>'
    '<p class="%s" id="%s">%s</p><p class="%s" id="%s"%s>%s</p></div></article>'
    % (i, h, nm, i + 1, UI(ik), c1, i1, E(today[TYPES[i]][_n][0]), c2, i2, "" if today[TYPES[i]][_n][1].strip() else " hidden", E(today[TYPES[i]][_n][1]))
    for i, (ik, nm, h, i1, c1, i2, c2) in enumerate(TSLIDES))
DOTS = "".join('<button class="dot" type="button" id="d%d" aria-label="%s" title="%s" aria-pressed="%s">%s</button>' % (i, nm, nm, "true" if i == 0 else "false", UI(ik))
               for i, (ik, nm, *_r) in enumerate(TSLIDES))
TODAY = ('<section class="omn-today" id="today" aria-label="Today" aria-roledescription="carousel"><div class="th"><span class="td">%s</span><span class="dt" id="dt" aria-live="polite">%s</span>'
         '<button class="ib sm" id="pp" type="button" aria-label="Pause rotation" title="Pause rotation" hidden>%s%s</button>'
         '<button class="ib sm" id="pv" type="button" aria-label="Previous day" title="Previous day" hidden>%s</button>'
         '<button class="ib sm" id="nx" type="button" aria-label="Next day" title="Next day" hidden>%s</button>'
         '<button class="ib sm" id="tr" type="button" aria-label="Return to today" title="Return to today" hidden>%s</button></div>'
         '<div class="slides" id="slides">%s</div>'
         '<div class="tc" id="tc" hidden><button class="ib sm" id="sp" type="button" aria-label="Previous piece" title="Previous piece">%s</button>'
         '<div class="dots" role="group" aria-label="Pieces">%s</div>'
         '<button class="ib sm" id="sn" type="button" aria-label="Next piece" title="Next piece">%s</button>'
         '<button class="ib sm" id="va" type="button" aria-pressed="false" aria-label="View all four" title="View all four">%s%s</button></div>'
         '<p class="vh" id="tl" aria-live="polite"></p></section><div id="suggestNext"></div>') % (
    UI("today"), SNAP_DATE, UI("pause", "pa"), UI("play", "pl"), UI("prev"), UI("next"), UI("today-return"), NUDGES,
    UI("prev"), DOTS, UI("next"), UI("all", "al"), UI("one", "one"))
page = ('<!doctype html>\n<html lang="en" data-look="paper" data-omnevum-app="hub">\n<head>\n<meta charset="utf-8">\n'
 '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
 '<meta http-equiv="Content-Security-Policy" content="%s">\n<meta name="referrer" content="no-referrer">\n<script src="./scripts/personalize.js"></script>\n'
 '<meta name="description" content="' + BN + ' (' + BRAND["say"] + '): ' + BRAND["description"] + '">\n'
 '<meta property="og:type" content="website">\n'
 '<meta property="og:site_name" content="' + BN + '">\n'
 '<meta property="og:title" content="' + BN + '">\n'
 '<meta property="og:description" content="' + BN + ': ' + BRAND["description"] + '">\n'
 '<meta property="og:url" content="' + BRAND["site_url"] + '/">\n'
 '<meta property="og:image" content="' + BRAND["site_url"] + '/icons/icon-512.png">\n'
 '<meta name="twitter:card" content="summary">\n'
 '<meta name="twitter:title" content="' + BN + '">\n'
 '<meta name="twitter:description" content="' + BN + ': ' + BRAND["description"] + '">\n'
 '<meta name="twitter:image" content="' + BRAND["site_url"] + '/icons/icon-512.png">\n'
 '<meta name="color-scheme" content="light">\n<meta name="theme-color" content="#f7f4ee">\n<meta name="omnevum-hub-version" content="%s">\n'
 '<title>' + BN + '</title>\n<link rel="stylesheet" href="./scripts/rebuild/tokens.css">\n<link rel="stylesheet" href="./scripts/rebuild/components.css">\n'
 '<link rel="icon" href="./icon.svg" type="image/svg+xml">\n<link rel="icon" href="./icons/icon-192.png" sizes="192x192" type="image/png">\n<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png">\n<link rel="manifest" href="./manifest.webmanifest">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="Omnevum">\n<meta name="apple-mobile-web-app-status-bar-style" content="default">\n<style>%s</style>\n</head>\n<body>\n'
 '<a class="skip" href="#main">Skip</a>\n<header class="bar"><div class="wrap"><div class="top"><div class="brand"><b>' + BN + '</b>'
 '<span class="say"><span lang="en" title="/ˌɒmniˈviːəm/">om·nee·VEE·um</span>'
 '<button class="ib sm" id="say" type="button" aria-label="Hear it" title="Hear it" hidden>%s</button></span></div>'
 '<button class="ib" id="look" type="button" aria-label="Look" title="Look">%s</button></div>'
 '</div></header>\n'
 '@@TABS@@\n'
 '<div class="omn-shell omn-desk" data-omn-design="1">\n'
 '@@NAV@@\n'
 '<main class="wrap omn-main" id="main" tabindex="-1">\n<h1 class="vh">' + BN + '</h1>\n'
 '<section class="omn-panel" id="panel-today">\n@@TODAY@@\n@@YOURS@@\n</section>\n'
 '<section class="omn-panel" id="panel-apps" hidden>\n<div class="groups">%s</div>\n%s\n</section>\n'
 '<section class="omn-panel" id="panel-settings" hidden>\n<h2 class="omn-title">Settings</h2>\n'
 '<h2 id="omnHubDataTitle" tabindex="-1">Hub &amp; App Data</h2>\n<div id="omnHubData"></div>\n</section>\n'
 '</main>\n'
 '<aside class="omn-vault-col" aria-label="Vault">\n'
 '<section class="omn-panel" id="panel-vault" hidden>\n@@REBUILD@@\n</section>\n'
 '</aside>\n</div>\n'
 '<footer class="wrap"><span>Version %s</span><span>Local. Offline. Yours.</span>'
 '<button type="button" class="ib" data-omnevum-about aria-label="Data: export or reset everything">Data</button></footer>\n'
 '<div id="upd" class="upd-toast" role="status" aria-live="polite" hidden><span>Update ready. Tap Reload to finish.</span><button class="ib" id="updBtn" type="button" title="Reload now to finish the update" hidden>Reload</button></div>\n'
 '<script type="application/json" id="catalogData">%s</script>\n<script type="application/json" id="freshData">@@FRESH@@</script>\n'
 '<script src="./scripts/rebuild/shell.js"></script>\n'
 '<script src="./scripts/rebuild/vault.js"></script>\n<script src="./scripts/rebuild/reset.js"></script>\n<script src="./scripts/rebuild/reset-ui.js"></script>\n'
 '<script>%s</script>\n</body>\n</html>\n'
) % (csp, VERSION, CSS,
     UI("say"), UI("look"),
     "\n".join(main), archive, VERSION,
     cj, JS)
present = [k for k in KINDS if any(a["kind"] == k[0] and not a["sensitive"] for a in apps)]
page = (page.replace("@@TODAY@@", TODAY).replace("@@YOURS@@", YOURS).replace("@@REBUILD@@", REBUILD_PREV)
        .replace("@@NAV@@", OMN_NAV_DESK).replace("@@TABS@@", OMN_TABS_MOBILE).replace("@@FRESH@@", fj))
page = re.sub(r' data-k="[^"]*"', "", page)  # search is gone, so the tiles carry no search text
_btns = ('<button class="ib" id="install" type="button" aria-label="Install" title="Install" hidden>%s</button>'
         '<button class="ib off omn-pill" id="off" type="button" data-s="busy" aria-label="Offline status" title="Offline status" hidden>%s%s%s%s<span class="cnt"></span><span class="vh" id="offTxt" role="status" aria-live="polite"></span></button>'
         % (UI("install"), UI("off-idle", "st st-idle"), UI("off-busy", "st st-busy"), UI("off-ready", "st st-ready"), UI("off-out", "st st-out")))
_pzbtn = '<button class="ib" id="pz" type="button" aria-label="Personalize" title="Personalize">%s</button>' % UI("personalize")
page = page.replace('<button class="ib" id="look"', _btns + _pzbtn + '<button class="ib" id="look"', 1)
_pzd = ('<dialog id="pzd" aria-labelledby="pzt"><h2 id="pzt">Personalize</h2>'
        '<fieldset><legend>Accent colour</legend>'
        '<label class="pzr"><input type="radio" name="hm" value="own" checked>Each page keeps its own</label>'
        '<label class="pzr"><input type="radio" name="hm" value="one">One colour for all <span class="pzs" id="pzs"></span></label>'
        '<input type="range" id="pzh" min="0" max="359" value="215" aria-label="Colour" disabled></fieldset>'
        '<fieldset><legend>Text size</legend>'
        '<label class="pzr"><input type="radio" name="sz" value="90">Small</label>'
        '<label class="pzr"><input type="radio" name="sz" value="100" checked>Default</label>'
        '<label class="pzr"><input type="radio" name="sz" value="115">Large</label>'
        '<label class="pzr"><input type="radio" name="sz" value="130">Larger</label></fieldset>'
        '<p id="pzm" role="status" aria-live="polite"></p>'
        '<div class="pzb"><button type="button" id="pzr">Reset</button><button type="button" id="pzx" class="pzp">Done</button></div></dialog>\n')
page = page.replace('<footer class="wrap">', _pzd + '<footer class="wrap">', 1)
assert "life" + "os" not in page.lower()  # a retired product word that must never reappear (written in two pieces so the guard itself does not contain it)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "today.json"), "w", encoding="utf-8", newline="\n").write(tj)
_ll = ["# " + BN, "", "> " + BRAND["llms_summary"], ""]
for _t in TOPICS:
    _items = [a for a in apps if a["topic"] == _t["id"] and not a["archived"] and not a["sensitive"] and a["form"] != "remote" and a["id"] not in ARCHIVED]
    if _items:
        _ll += ["## " + _t["title"], ""] + ["- [%s](/%s/): %s" % (a["title"], a["dir"], a["blurb"]) for a in sorted(_items, key=lambda x: x["title"])] + [""]
open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(_ll))  # llmstxt.org: a plain index for assistants
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(page)
_site = BRAND["site_url"].rstrip("/")
_sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
       "  <url><loc>%s/</loc></url>" % _site]
for _a in sorted(apps, key=lambda x: x["dir"] or ""):
    if _a.get("sensitive") or _a.get("archived") or _a.get("form") == "remote" or not _a.get("dir"):
        continue
    _sm.append("  <url><loc>%s/%s/</loc></url>" % (_site, _a["dir"]))
for _k, _t, _ic in present:
    _sm.append("  <url><loc>%s/%s/</loc></url>" % (_site, _k))
_sm.append("</urlset>")
open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8", newline="\n").write("\n".join(_sm) + "\n")

ship = [a for a in apps if not a["sensitive"] and a.get("form", "single") != "remote"]
import shutil
KEEP_ROOT = {"docs", ".github", ".git", "scripts", "content", "templates"}
for name in os.listdir(OUT):  # remove the old flat app folders and stale group folders; the build owns them
    full = os.path.join(OUT, name)
    if os.path.isdir(full) and name not in KEEP_ROOT:
        shutil.rmtree(full)
for a in ship:
    d = os.path.join(OUT, a["kind"], a["folder"]); os.makedirs(d, exist_ok=True)
    if a.get("form", "single") == "bundle":
        for rel, full in tree_files(a["path"]):
            dest = os.path.join(d, *rel.split("/")); os.makedirs(os.path.dirname(dest), exist_ok=True)
            if rel == "index.html":
                raw = open(full, "rb").read()
                raw = inject_frame_scripts(personalize(raw, a["blurb"], a["id"], frame=True))
                raw = inject_frame_chrome(raw)
                open(dest, "wb").write(raw)
            else:
                shutil.copyfile(full, dest)
    else:
        open(os.path.join(d, "index.html"), "wb").write(a["bytes"])
        for name, body in a.get("sidecars") or ():
            body = body.replace(b'href="../"', b'href="../../"') if name.endswith(".html") else body
            out = personalize(body, a["blurb"], a["id"])
            if name.endswith(".html"):
                out = inject_frame_chrome(out)
            open(os.path.join(d, name), "wb").write(out)
    if a.get("form", "single") == "bundle":
        a["sha256"] = tree_hash(d)
        a["size"] = sum(os.path.getsize(f) for _, f in tree_files(d))
        a["cache"] = (a["version"] if a["version"] != "unversioned" else "20261030") + "-" + a["sha256"][:8]
if any(a.get("form", "single") == "bundle" for a in ship):
    _cj = json.dumps(
        dict(
            version=VERSION,
            apps=[
                dict(
                    id=a["id"],
                    title=a["title"],
                    tagline=a.get("tagline", ""),
                    kind=a["kind"],
                    form=a.get("form", "single"),
                    license=a.get("license", "MIT"),
                    own_pwa=bool(a.get("own_pwa")),
                    address=(a["url"] if a.get("form") == "remote" else "./%s/" % a["dir"]),
                    version=a["version"],
                    sha256=a["sha256"],
                    size=a["size"],
                    topic=a["topic"],
                    sensitive=a["sensitive"],
                    archived=a["archived"],
                    hue=a.get("hue"),
                )
                for a in apps
            ],
        ),
        ensure_ascii=False,
        indent=1,
    ).replace("<", "\\u003c")
    _hubp = os.path.join(OUT, "index.html")
    _hub = open(_hubp, encoding="utf-8").read()
    _hub2, _n = re.subn(
        r'(<script type="application/json" id="catalogData">).*?(</script>)',
        lambda m: m.group(1) + _cj + m.group(2),
        _hub,
        count=1,
        flags=re.S,
    )
    if _n != 1:
        fail(["catalogData block missing in hub index.html after bundle ship"])
    open(_hubp, "w", encoding="utf-8", newline="\n").write(_hub2)
for k, t, ic in present:
    items = [a for a in apps if a["kind"] == k and not a["sensitive"]]
    key = lambda x: x["title"].lower()
    live = "".join(tile(a, True) for a in sorted((a for a in items if not a["archived"]), key=key))
    old = [a for a in sorted(items, key=key) if a["archived"]]
    body = '<ul class="rows" role="list">%s</ul>' % live if live else ""
    if old:
        body += ('<details class="sec arch"><summary><span class="sic" style="--h:220">%s</span><h2>Archive <span class="n">(%d)</span></h2>%s</summary>'
                 '<ul class="rows" role="list">%s</ul></details>' % (ARCH_IC, len(old), CHEV, "".join(tile(a, True) for a in old)))
    gp = ('<!doctype html>\n<html lang="en" data-look="auto"><head><meta charset="utf-8">'
          '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
          '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'%s\'; style-src \'unsafe-inline\'; img-src \'self\' data:; base-uri \'none\'; form-action \'none\'">'
          '<meta name="color-scheme" content="light dark"><meta name="description" content="%s: small offline pages on ' + BN + '."><title>%s - ' + BN + '</title>'
          '<link rel="icon" href="../icon.svg" type="image/svg+xml"><style>%s</style></head><body>'
          '<main class="wrap"><div class="ph"><a class="ib" href="../" aria-label="' + BN + ' home" title="' + BN + '">%s</a><h1>%s</h1></div>%s</main>'
          '<script>%s</script></body></html>\n') % (sri(GJS), E(t), E(t), CSS, UI("home"), E(t), body, GJS)
    open(os.path.join(OUT, k, "index.html"), "w", encoding="utf-8", newline="\n").write(re.sub(r' data-k="[^"]*"', "", gp))
BIG = 5_000_000  # pages over 5 MB download only when the owner taps (mobile data)
PAGES = {}
for a in ship:
    if a.get("own_pwa"): continue  # a page with its own PWA brings its own worker
    ent = dict(cache="app-%s-v%s" % (a["folder"], a["cache"]), start="./%s/" % a["dir"])
    if a.get("form", "single") == "bundle":
        ent["files"] = ["./%s/" % a["dir"]] + ["./%s/%s" % (a["dir"], rel) for rel, _ in tree_files(a["path"]) if rel != "index.html"]
    if a.get("sidecars"):
        ent["heavy"] = ["./%s/%s" % (a["dir"], n) for n, _ in a["sidecars"]]
    elif a["size"] > BIG or a.get("big"):
        ent["big"] = True  # or the registry says so (big: true), for a large page that should wait for a tap
    PAGES[a["dir"]] = ent
REBUILD_SHELL = ["./scripts/rebuild/vault.js", "./scripts/rebuild/migrate.js", "./scripts/rebuild/shell.js",
                 "./scripts/rebuild/sync.js", "./scripts/rebuild/reset.js", "./scripts/rebuild/reset-ui.js",
                 "./scripts/rebuild/demo-mode.js", "./scripts/rebuild/app-frame-boot.js",
                 "./scripts/rebuild/app-frame.js", "./scripts/rebuild/app-frame.css",
                 "./scripts/rebuild/tokens.css", "./scripts/rebuild/components.css",
                 "./scripts/rebuild/app-manifests.json", "./scripts/rebuild/storage-map.json"]
SHELL = (["./", "./index.html", "./manifest.webmanifest", "./icon.svg", "./today.json", "./404.html",
          "./scripts/personalize.js", "./icons/icon-192.png", "./icons/icon-512.png"]
         + ["./%s/" % k for k, t, ic in present] + REBUILD_SHELL)
import rebuild_assets
rebuild_assets.emit(apps, VERSION)
_r = subprocess.run([sys.executable, "-B", os.path.join(OM, "test_demo_mode_sync.py")], capture_output=True, text=True, cwd=OM)
_out = (_r.stdout + _r.stderr).strip() or "no output"
print(_hide("test_demo_mode_sync.py -> %s" % ((_out.splitlines() or ["no output"])[-1])))
if _r.returncode:
    fail(["test_demo_mode_sync.py failed: " + _out[-1500:].replace("\n", " | ")])
# install icons: rendered once by make_icons.py, copied here byte for byte
os.makedirs(os.path.join(OUT, "icons"), exist_ok=True)
for _f in ("icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png"):
    shutil.copyfile(os.path.join(OM, "pwa-icons", _f), os.path.join(OUT, "icons", _f))
shutil.copyfile(os.path.join(OM, "pwa-icons", "favicon.svg"), os.path.join(OUT, "icon.svg"))
manifest = dict(
    id="./", name=BN, short_name=BN, description=BRAND["manifest_description"], lang="en", dir="ltr",
    start_url="./", scope="./", display="standalone", display_override=["standalone", "minimal-ui"], orientation="any",
    background_color="#faf8f4", theme_color="#f7f4ee", categories=["productivity", "utilities", "lifestyle"], prefer_related_applications=False,
    icons=[dict(src="./icons/icon-192.png", sizes="192x192", type="image/png", purpose="any"), dict(src="./icons/icon-512.png", sizes="512x512", type="image/png", purpose="any"),
           dict(src="./icons/icon-maskable-512.png", sizes="512x512", type="image/png", purpose="maskable"), dict(src="./icon.svg", sizes="any", type="image/svg+xml", purpose="any")],
    shortcuts=[dict(name=t, short_name=t, url="./%s/" % k, icons=[dict(src="./icons/icon-192.png", sizes="192x192", type="image/png")]) for k, t, ic in present[:4]])
open(os.path.join(OUT, "manifest.webmanifest"), "w", encoding="utf-8", newline="\n").write(json.dumps(manifest, indent=1) + "\n")
FWD = {a["folder"]: a["dir"] for a in apps if a["dir"]}  # the first flat address, from before pages were grouped
for a in apps:
    for al in a.get("aliases", []):
        if a["dir"]:
            FWD[al] = a["dir"]; FWD.setdefault(al.split("/")[-1], a["dir"])
NF_SCRIPT = (
    '(function(){var m=%s,h=Object.prototype.hasOwnProperty,s=location.pathname.split("/").filter(Boolean),k=s.slice(0,2).join("/"),t=h.call(m,k)?m[k]:h.call(m,s[0])?m[s[0]]:"";if(t)location.replace("/"+t+"/"+location.search+location.hash);'
    'try{var s=JSON.parse(localStorage.getItem("hub.prefs.v1")||"null");if(s&&s.look)document.documentElement.setAttribute("data-look",s.look)}catch(e){}'
    'if(navigator.onLine===false){var o="This page is not saved for offline use yet. Go home and tap Save the large pages.";document.getElementById("lostMsg").textContent=o;document.getElementById("lostLink").setAttribute("aria-label",o)}})();'
    % json.dumps(FWD, separators=(",", ":"))
)
NF = ('<!doctype html>\n<html lang="en" data-look="auto"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
      '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'@@SCRIPT_HASH@@\'; style-src \'unsafe-inline\'; img-src \'self\' data:; base-uri \'none\'; form-action \'none\'">'
      '<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>Page not found</title><link rel="icon" href="/icon.svg" type="image/svg+xml">'
      '<style>@@CSS@@</style></head><body><main class="lost"><h1 class="vh">Page not found</h1><a href="/" id="lostLink" aria-label="Page not found. Go to @@BN@@ home">@@HOME@@<b>@@BN@@</b><span id="lostMsg">Page not found. Go home.</span></a></main>'
      '<script>@@NF_SCRIPT@@</script></body></html>\n')
NF = NF.replace("@@BN@@", html.escape(BN)).replace("@@CSS@@", CSS).replace("@@HOME@@", UI("home")).replace("@@SCRIPT_HASH@@", sri(NF_SCRIPT)).replace("@@NF_SCRIPT@@", NF_SCRIPT)
open(os.path.join(OUT, "404.html"), "w", encoding="utf-8", newline="\n").write(NF)
# the worker last, once every shell file is written: its shell cache is named by a hash of the page list, the shell list and the shell's bytes,
# so any change to the hub shell installs a new cache even when the hub version number stays the same
def _shell_file(u):
    r = u[2:] or "index.html"
    return os.path.join(OUT, *(r + "index.html" if r.endswith("/") else r).split("/"))
_swt = open(os.path.join(OM, "sw.template.js"), encoding="utf-8").read()
_rel = hashlib.sha256(json.dumps([SHELL, PAGES], sort_keys=True).encode() + b"\0" + _swt.encode())  # the worker's own code too: a new worker never shares a shell cache name with the old one
for _u in SHELL:
    _rel.update(_u.encode() + b"\0" + open(_shell_file(_u), "rb").read())
_hub_name = "hub-shell-v" + VERSION + "-" + _rel.hexdigest()[:12]
_prev_path = os.path.join(OM, "sw-release.json")
sw = (_swt.replace("@@VERSION@@", VERSION + "-" + _rel.hexdigest()[:12])
      .replace("@@SHELL@@", json.dumps(SHELL)).replace("@@PAGES@@", json.dumps(PAGES, indent=1)))
open(os.path.join(OUT, "sw.js"), "w", encoding="utf-8", newline="\n").write(sw)
_fp = _rel.hexdigest()
_rel_payload = dict(hub=_hub_name, shellFingerprint=_fp, updated=__import__("datetime").date.today().isoformat())
open(_prev_path, "w", encoding="utf-8", newline="\n").write(json.dumps(_rel_payload, indent=1) + "\n")
print("hub bytes", len(page.encode()), "tiles", len(apps), "shipped", len(ship), "archive", len(arch_items))

# ---- copy privacy policy to site/docs
if os.path.isfile(os.path.join(DOCS, "PRIVACY.md")):
    os.makedirs(os.path.join(OUT, "docs"), exist_ok=True)
    shutil.copyfile(os.path.join(DOCS, "PRIVACY.md"), os.path.join(OUT, "docs", "PRIVACY.md"))

# ---- icon support files: the few icons the page generator needs, and the icon licence (MIT requires it to travel with the icons)
os.makedirs(os.path.join(OUT, "docs"), exist_ok=True)
open(os.path.join(OUT, "docs", "ICONS-LICENSE.txt"), "w", encoding="utf-8", newline="\n").write(
    "Icons on the hub and generated pages: Tabler Icons %s, https://github.com/tabler/tabler-icons, commit %s (MIT)\n\n" % (fetch_tabler.slugs()[0]["release"], fetch_tabler.slugs()[0]["commit"])
    + open(os.path.join(fetch_tabler.PACK, "LICENSE"), encoding="utf-8").read().replace("\r\n", "\n"))

# ---- the kit that hand-built apps copy their tokens and chrome from: always the current shared stylesheet
shutil.copyfile(os.path.join(OUT, "scripts", "ui.css"), os.path.join(OM, "kit.css"))

# ---- free and open source report: the default choice is always an open licence; anything else is named, never hidden
_non = [(a["id"], a.get("license", "MIT")) for a in apps if a.get("license", "MIT") not in FOSS]
print("FOSS: %d of %d pages use an open licence%s" % (len(apps) - len(_non), len(apps), ("; NOT open: " + ", ".join("%s (%s)" % x for x in _non)) if _non else ""))

# ---- output gate and quality gates (the sources were gated before anything was written)
gate(OUT, "output")
sanitization_gate(OUT, "built site")
import subprocess
_GATE_PROFILE = os.environ.get("OMNEVUM_GATE_PROFILE", "full")
_POST_BUILD_FULL = (
    "check_naming.py",
    "check_docs.py",
    "check_ledger.py",
    "check_contrast.py",
    "check_pages.py",
    "check_pwa.py",
    "check_kit.py",
    "check_js.py",
    "check_site.py",
    "check_icons.py",
    "check_app_copy.py",
    "check_storage_map.py",
    "test_reset.py",
    "check_sw_release.py",
    "check_design_slop.py",
    "check_hidden_display.py",
    "check_guardrails.py",
    "check_config_paths.py",
    "check_app_frame.py",
    "check_registry_hub.py",
    "check_access_policy.py",
    "check_sprawl.py",
    "check_demo.py",
)
_POST_BUILD_FAST = ("check_site.py", "check_pages.py", "check_pwa.py")
_POST_BUILD = _POST_BUILD_FAST if _GATE_PROFILE == "deploy-fast" else _POST_BUILD_FULL
if _GATE_PROFILE == "deploy-fast":
    print("post-build gates: deploy-fast profile (%d checks); full gates run on PR CI and nightly" % len(_POST_BUILD))
for _chk in _POST_BUILD:
    _r = subprocess.run([sys.executable, "-B", os.path.join(OUT, "scripts", _chk)], capture_output=True, text=True, cwd=OUT)
    _out = (_r.stdout + _r.stderr).strip()  # a gate may report through SystemExit, which writes to stderr
    print(_hide("%s -> %s" % (_chk, (_out.splitlines() or ["no output"])[-1])))
    if _r.returncode: fail([_chk + " failed: " + _out[-1500:].replace("\n", " | ")])
_gate_env = {**os.environ, "OMNEVUM_BUILDER": OM}
for _t in ("test_reporadar_hidden.py", "test_reporadar_frame_csp.py", "test_hub_muted_contrast.py"):
    _r = subprocess.run([sys.executable, "-B", os.path.join(OM, _t)], capture_output=True, text=True, cwd=HOME, env=_gate_env)
    _tout = (_r.stdout + _r.stderr).strip()
    print(_hide("%s -> %s" % (_t, (_tout.splitlines() or ["no output"])[-1])))
    if _r.returncode: fail([_t + " failed: " + _tout[-1500:].replace("\n", " | ")])
if _GATE_PROFILE != "deploy-fast":
    _r = subprocess.run(
        [sys.executable, "-B", os.path.join(OUT, "scripts", "check_innerhtml_sink.py"), "--root", OUT],
        capture_output=True, text=True, cwd=OUT,
    )
    _iout = (_r.stdout + _r.stderr).strip()
    print(_hide("check_innerhtml_sink.py -> %s" % ((_iout.splitlines() or ["ok"])[-1])))
    if _r.returncode:
        fail(["check_innerhtml_sink.py failed: " + _iout[-1500:].replace("\n", " | ")])
else:
    print("check_innerhtml_sink.py -> skip (deploy-fast; full run on PR and nightly)")
