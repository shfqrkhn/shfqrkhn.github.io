"""Omnevum site builder: the one command.   python builder/build.py
Reads this folder (registry.json = every hand-built page, icons.json, topics.json, today_data.json), the content pages in
site/content (content/<kind>/<slug>.json), and the single-file apps in sources/apps.
Writes the hub, group pages, worker, manifest and 404 into site, then runs the privacy gate on sources and output."""
import os, sys, re, json, hashlib, base64, html, glob, gzip
sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT, V, APPS_DIR, SUP, DOCS, HOME
from html_tools import parse_html, csp_allow_self_connect, csp_allow_select_attr, ensure_favicon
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


ENGINE_MARK = re.compile(rb"<script>\r?\n@@KD-ENGINE ([A-Za-z0-9.+-]+)@@\r?\n</script>")
STYLE_MARK = re.compile(rb"/\* @@KD-STYLE ([A-Za-z0-9.+-]+)@@ \*/")


def inline_engine(raw, what=""):
    """Study readers keep one shared program in sources/engine/ENGN-KD-<name>.js and shared CSS in ENGN-KD-<name>.css.
    A source holds markers where the program and style go; the build puts them back and recomputes script-src/style-src pins.
    A source without markers passes through unchanged."""
    out = raw
    m = ENGINE_MARK.search(out)
    if not m:
        assert b"@@KD-ENGINE" not in out, ("malformed engine marker", what)
    else:
        path = os.path.join(V, "engine", "ENGN-KD-" + m.group(1).decode() + ".js")
        assert os.path.isfile(path), ("engine file not found", what, path)
        with open(os.path.join(V, "engine", "ENGN-Calendar.js"), "rb") as calendar:
            body = calendar.read() + b"\n" + open(os.path.join(V, "engine", "ENGN-KD-Due.js"), "rb").read() + b"\n" + open(path, "rb").read()
        if b'id="aa-lobby"' in raw:
            with open(os.path.join(V, "engine", "ENGN-AuctionLobby-UI.js"), "rb") as lobby:
                body += b"\n" + lobby.read()
        assert b"</script" not in body.lower(), ("engine text would end the script early", path)
        out = out[:m.start()] + b"<script>\n" + body + b"\n</script>" + out[m.end():]
        assert out.count(b"<script>") == 1 and b"@@KD-ENGINE" not in out, ("a reader must hold one inline script", what)
        pin = base64.b64encode(hashlib.sha256((b"\n" + body + b"\n").replace(b"\r\n", b"\n")).digest())
        sm = re.search(rb"script-src[^;]*?'sha256-[A-Za-z0-9+/=]+'", out)
        assert sm, ("script-src pin not found", what)
        head = re.sub(rb"'sha256-[A-Za-z0-9+/=]+'", b"'sha256-" + pin + b"'", sm.group(0), count=1)  # the first pin is the program's; later pins belong to embedded pages
        out = out[:sm.start()] + head + out[sm.end():]
    ms = STYLE_MARK.search(out)
    if not ms:
        assert b"@@KD-STYLE" not in out, ("malformed style marker", what)
        return out
    spath = os.path.join(V, "engine", "ENGN-KD-" + ms.group(1).decode() + ".css")
    assert os.path.isfile(spath), ("style file not found", what, spath)
    sbody = open(spath, "rb").read().replace(b"\r\n", b"\n").rstrip(b"\n")
    assert b"</style" not in sbody.lower(), ("style text would end the block early", spath)
    out = out[:ms.start()] + sbody + out[ms.end():]
    assert b"@@KD-STYLE" not in out, ("unexpanded style marker", what)
    css_m = re.search(rb"<style\b[^>]*>(.*?)</style>", out, re.S | re.I)
    assert css_m and out.count(b"<style") == 1, ("a reader must hold one inline style", what)
    spin = base64.b64encode(hashlib.sha256(css_m.group(1).replace(b"\r\n", b"\n").replace(b"\r", b"\n")).digest())
    stm = re.search(rb"style-src[^;]*?'sha256-[A-Za-z0-9+/=]+'", out)
    assert stm, ("style-src pin not found", what)
    shead = re.sub(rb"'sha256-[A-Za-z0-9+/=]+'", b"'sha256-" + spin + b"'", stm.group(0), count=1)
    return out[:stm.start()] + shead + out[stm.end():]


import single_file  # noqa: E402
import hub_extras  # noqa: E402
import moved  # noqa: E402
MOVES = moved.load()
import modes  # pages inside a host: no tile, no registry entry
MODES = modes.load()
from vendor_inline import VENDOR_FILES, VENDOR_MARK, inline_vendor  # noqa: E402,F401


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


def embed_pages(raw, what="", inline_all=False):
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
        if LAZY_EMBED.search(attrs) and not inline_all:
            fm = EMBED_FILE.search(attrs)
            assert fm, ("a lazy embed needs data-file", what, m.group(2))
            fname = fm.group(1)
            assert re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,62}\.html", fname.decode()), ("bad lazy embed file name", what, fname)
            emb = resolve(m.group(2).decode())
            g = inline_vendor(assemble_page(emb), emb)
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
        emb = resolve(m.group(2).decode())
        g = inline_vendor(assemble_page(emb), emb)
        assert len(HUB_LINK.findall(g)) <= 1, ("an embedded page has more than one hub link", what)
        g = HUB_LINK.sub(b"", g)
        csp = re.search(rb'http-equiv="Content-Security-Policy" content="([^"]*)"', g)
        assert csp, ("an embedded page needs its own policy", what, m.group(2))
        for d in pins:
            dm = re.search(rb"(?<![\w-])" + d + rb"\s+([^;]*)", csp.group(1))
            pins[d] += [t for t in (dm.group(1).split() if dm else []) if t.startswith(b"'sha256-") and t not in pins[d]]
        body = base64.b64encode(gzip.compress(g.replace(b"\r\n", b"\n"), 9, mtime=0))
        keep = re.sub(rb'\s*data-(?:lazy|file)="[^"]*"', b"", m.group(1)), re.sub(rb'\s*data-(?:lazy|file)="[^"]*"', b"", m.group(3))
        out = out[:m.start()] + b'<template data-kd="embed"' + keep[0] + keep[1] + b">" + body + b"</template>" + out[m.end():]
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
if os.path.isdir(os.path.join(V, "mellowmuffle")):
    gate(os.path.join(V, "mellowmuffle"), "MellowMuffle spec and tests")
if os.path.isdir(os.path.join(V, "vendor")):
    gate(os.path.join(V, "vendor"), "vendor libraries")
# the registry, icon list and the root documents carry names and text too: gate a copy of them
import tempfile, shutil
_stage = tempfile.mkdtemp()
_root = HOME
_staged = ["builder/registry.json", "builder/modes.json", "builder/icons.json", "builder/topics.json", "builder/today_data.json", "builder/app-starter.html", "README.md", "LICENSE",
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
GROUPS = [("health-habits", "Health and Habits", ("health", "food"), "health"), ("home-gear", "Home, Hoard and Hijinks", ("home", "money", "games"), "home"),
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

APP_FRAME_HEAD = (b'<link rel="stylesheet" href="../../scripts/rebuild/tokens.css">\n'
                  b'<link rel="stylesheet" href="../../scripts/rebuild/app-frame.css">\n'
                  b'<link rel="stylesheet" href="../../scripts/rebuild/themes.css">\n')
THEME_ID = b"precision-slab"  # the hub's only theme; personalize.js sets the same value at run time
THEME_HEAD = b'<link rel="stylesheet" href="../../scripts/rebuild/themes.css">\n'
DEMO_MODE_SCRIPT = (b'<script src="../../scripts/rebuild/demo-mode.js"></script>\n')
APP_FRAME_SCRIPTS = (b'<script src="../../scripts/rebuild/sw-update.js"></script>\n'
                     b'<script src="../../scripts/rebuild/app-frame.js"></script>\n')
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


# Hand-built apps keep their own layout and accent, but share the hub palette.
_UI = open(os.path.join(OUT, "scripts", "ui.css"), "rb").read()
_LOOK_RULE = re.compile(rb"(:root(?:\[data-look=(?:auto|black|charcoal)\])?)\s*\{([^{}]*)\}")
_COLOR = re.compile(rb"(--(?:bg|fg|mut|card|line):)\s*([^;}]+)")
_PALETTES = {}
for _selector, _body in _LOOK_RULE.findall(_UI):
    _PALETTES.setdefault(_selector, {}).update(_COLOR.findall(_body))


def sync_kit(raw):
    """Refresh only marked colour declarations and their matching CSP style pins."""
    def rule(m):
        palette = _PALETTES[m[1]]
        return m[1] + b"{" + _COLOR.sub(lambda t: t[1] + palette[t[1]], m[2]) + b"}"

    def pin(css):
        return b"sha256-" + base64.b64encode(hashlib.sha256(css.replace(b"\r\n", b"\n")).digest())

    for css in re.findall(rb"<style\b[^>]*>(.*?)</style>", raw, re.S | re.I):
        if b"OMNEVUM KIT:BEGIN" not in css:
            continue
        updated = re.sub(rb"/\*\s*OMNEVUM KIT:BEGIN\s*\*/.*?/\*\s*OMNEVUM KIT:END\s*\*/",
                         lambda m: _LOOK_RULE.sub(rule, m[0]), css, flags=re.S)
        if updated != css:
            raw = raw.replace(css, updated).replace(pin(css), pin(updated))
    return raw


def personalize(raw, blurb="", app_id=None, frame=True, worker_self=False, title=None):
    """Load personalize.js at end of head. frame=True adds the full frame script bundle and widens CSP for same-origin frame assets.
    worker_self=True (big or hash-only CSP pages) adds worker-src 'self' only so app-frame can register the hub worker.
    title is the registered app name; it goes on <html> as data-omnevum-title so About can read "About <name>"."""
    if b"personalize.js" in raw or b"</head>" not in raw:
        return raw
    # Every app page wears the hub theme: framed pages get themes.css in FRAME_SCRIPTS, big pages from app-frame-boot.js,
    # and archived pages get the stylesheet alone, so Precision Slab reaches all of them.
    raw = sync_kit(raw)
    theme_only = not frame and not worker_self
    head = (FRAME_SCRIPTS if frame else THEME_HEAD if theme_only else b"") + b'<script src="../../scripts/personalize.js"></script>\n'
    out = raw.replace(b"</head>", head + b"</head>", 1)
    if app_id and b"data-omnevum-app" not in out:
        out = re.sub(rb"<html(\s[^>]*)?>", lambda m: b"<html" + (m.group(1) or b"") + b' data-omnevum-app="' + app_id.encode() + b'">', out, count=1, flags=re.I)
    if app_id and title and b"data-omnevum-title" not in out[:2048]:
        out = re.sub(rb"<html(\s[^>]*)?>", lambda m: b"<html" + (m.group(1) or b"") + b' data-omnevum-title="' + html.escape(title, quote=True).encode("utf-8") + b'">', out, count=1, flags=re.I)
    if app_id and b"data-omn-theme" not in out[:2048]:
        out = re.sub(rb"<html(\s[^>]*)?>", lambda m: b"<html" + (m.group(1) or b"") + b' data-omn-theme="' + THEME_ID + b'">', out, count=1, flags=re.I)
    if not re.search(rb"<meta[^>]+charset", out[:1024], re.I):
        out = re.sub(rb"(<!doctype html>)", lambda m: m.group(1) + b'<meta charset="utf-8">', out, count=1, flags=re.I)
    if blurb and not re.search(rb'<meta[^>]+name=["\']description', out, re.I):
        out = out.replace(b"</head>", b'<meta name="description" content="' + html.escape(blurb, quote=True).encode("utf-8") + b'">\n</head>', 1)
    out = _csp_allow_self_scripts(out)
    out = csp_allow_select_attr(out)  # WebKit's native <select> styling under a hash-only style-src
    if frame or worker_self:
        out = csp_allow_self_connect(out)  # app-frame's factory reset fetches scripts/rebuild/storage-map.json
    if frame:
        m = re.search(rb"worker-src ([^;\"]*)", out)
        if m and b"'self'" not in m.group(1):
            out = out[:m.start(1)] + (b"'self'" if m.group(1).strip() == b"'none'" else b"'self' " + m.group(1)) + out[m.end(1):]
        m = re.search(rb"style-src ", out)
        if m and b"'self'" not in out[m.end():m.end() + 200].split(b";")[0]:
            out = out[:m.end()] + b"'self' " + out[m.end():]
    elif theme_only:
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
def framed(a, raw):
    """A source page as it is published: home link, personalisation, icon and frame."""
    assert raw.count(b'href="../"') == 1, ("expected exactly one home link", a["id"])
    _big = bool(a.get("big"))
    _archived = bool(a.get("archived"))
    body = personalize(
        raw.replace(b'href="../"', b'href="../../"'),
        a["blurb"],
        a["id"],
        frame=not _archived and not _big,
        worker_self=not _archived and _big,
        title=a["title"],
    )
    # a page without its own icon wears its hub icon, so browsers stop asking for /favicon.ico
    body = ensure_favicon(body, tinner(TMAP["apps"].get(a["id"], TMAP["ui"]["fallback"])).encode("utf-8"),
                          a.get("hue") if a.get("hue") is not None else HUE[a["topic"]])
    if not _archived:
        body = inject_frame_scripts(body, big=_big)
        body = inject_frame_chrome(body)
    return body


def add_link(a, body):
    return body if a["id"] in single_file.NO_DOWNLOAD else single_file.add_link(body, a["folder"])


for a in apps:
    a["kind"] = KIND[a["id"]]; a["dir"] = None if a["form"] == "remote" else a["kind"] + "/" + a["folder"]
    if a["form"] == "single":
        # the apps link home with href="../"; one folder deeper in the site, home is "../../". Sources stay untouched (flat use in the sources).
        body = framed(a, read_source(a["path"]))
        body = add_link(a, body)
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
    raw = add_link(dict(id=pid, folder=d["slug"]), inject_frame_chrome(personalize(d["html"], d["blurb"], pid, title=d["title"]))); sha = hashlib.sha256(raw).hexdigest()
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
    pin = ('<button type="button" class="pin" aria-label="Pin %s" title="Pin" data-pin-title="%s" data-id="%s" aria-pressed="false">'
           '<span class="pi" aria-hidden="true">%s</span><span class="po" aria-hidden="true">%s</span></button>'
           % (E(a["title"]), E(a["title"]), E(a["id"]), PIN_OFF, PIN_ON))
    if a["form"] == "remote":
        return ('<li class="launch"><a class="tile ext" href="%s" target="_blank" rel="noopener noreferrer" style="--h:%d" title="%s" data-id="%s"><span class="ic">%s<span class="lock">%s</span></span>%s</a>%s</li>'
                % (E(a["url"]), hue, E(a["blurb"] + " (opens another site)"), E(a["id"]), ico, UI("external"), tx, pin))
    return ('<li class="launch"><a class="tile" href="./%s/" style="--h:%d" title="%s" data-id="%s"><span class="ic">%s</span>%s</a>%s</li>'
            % (a["folder"] if sect else a["dir"], hue, E(a["blurb"]), E(a["id"]), ico, tx, pin))


byname = lambda a: (a["title"].lower(), a["id"])
_unmapped = sorted({a["topic"] for a in apps if not a["archived"] and a["topic"] not in GROUP_OF})
if _unmapped: fail(["active topic %s has no display group: add it to GROUPS in build.py" % t for t in _unmapped])
main = []
courses_live = [a for a in apps if a["kind"] == "courses" and not a["archived"] and not a["sensitive"]]
for gid, gtitle, gtopics, gic in GROUPS:
    lead = LEAD.get(gid, [])
    items = sorted(
        (a for a in apps if a["topic"] in gtopics and not a["archived"] and a["kind"] != "courses"),
        key=lambda a: (a["id"] not in lead, lead.index(a["id"]) if a["id"] in lead else 0, byname(a)),
    )
    rows_html = "".join(tile(a) for a in items)
    if gid == "learning" and courses_live:
        lib_blurb = "Library: courses, guides and text to use again (was ScrollShed)"
        lib_ico = tsvg(TMAP["apps"].get("course-library", TMAP["groups"]["learning"]))
        lib_pin = (
            '<button type="button" class="pin" aria-label="Pin Library" '
            'title="Pin" data-pin-title="Library" data-id="course-library" '
            'aria-pressed="false"><span class="pi" aria-hidden="true">%s</span>'
            '<span class="po" aria-hidden="true">%s</span></button>' % (PIN_OFF, PIN_ON)
        )
        rows_html += (
            '<li class="launch"><a class="tile" href="./library/" style="--h:%d" title="%s" '
            'data-id="course-library"><span class="ic">%s</span>'
            '<span class="tx"><span class="nm">Library</span> '
            '<span class="tg">%d courses across %d shelves</span></span></a>%s</li>'
            % (HUE["learning"], E(lib_blurb), lib_ico, len(courses_live), 5, lib_pin)
        )
    if rows_html:
        main.append(
            '<details class="sec grp" id="grp-%s" open data-s="%s"><summary><span class="sic" style="--h:%d">%s</span><h2>%s</h2>%s</summary><ul class="rows" role="list">%s</ul></details>'
            % (gid, gid, HUE[gic], tsvg(TMAP["groups"][gic]), E(gtitle), CHEV, rows_html)
        )
arch_items = sorted((a for a in apps if a["archived"]), key=byname)
ARCH_IC = UI("archive")
archive = ('<details class="sec arch" data-s="archive"><summary><span class="sic" style="--h:220">%s</span><h2>Archive <span class="n">(%d)</span></h2>%s</summary><ul class="rows" role="list">%s</ul></details>'
           % (ARCH_IC, len(arch_items), CHEV, "".join(tile(a) for a in arch_items))) if arch_items else ""
_hub_ids, _hub_seen = [], set()
for gid, gtitle, gtopics, gic in GROUPS:
    lead = LEAD.get(gid, [])
    for a in sorted((x for x in apps if x["topic"] in gtopics and not x["archived"] and x["kind"] != "courses"), key=lambda x: (x["id"] not in lead, lead.index(x["id"]) if x["id"] in lead else 0, byname(x))):
        if a["id"] in _hub_seen:
            fail(["hub lists %s twice in display groups" % a["id"]])
        _hub_seen.add(a["id"]); _hub_ids.append(a["id"])
_need_hub = sorted(a["id"] for a in apps if not a["archived"] and not a["sensitive"] and a["kind"] != "courses")
if sorted(_hub_ids) != _need_hub:
    fail(["hub display groups: missing %s; extra %s" % (sorted(set(_need_hub) - _hub_seen), sorted(_hub_seen - set(_need_hub)))])
YOURS = ('<section class="sec yours" id="yours" data-s="yours" hidden aria-labelledby="yoursH">'
         '<div class="yours-head"><span class="sic" style="--h:240">%s</span><h2 id="yoursH">Yours</h2>'
         '<button type="button" class="yclear" id="clearYours" aria-label="Clear Yours" title="Clear pinned and recent apps">Clear</button></div>'
         '<div id="yoursLive" class="vh" aria-live="polite"></div>'
         '<ul class="rows" id="yoursRows" role="list"></ul></section>' % tsvg(TMAP["ui"]["yours"]))

def _omn_tab(target, label, panel_id):
    return ('<button type="button" class="omn-tab" data-omn-panel-target="%s" aria-controls="%s">%s</button>'
            % (target, panel_id, E(label)))

_OMN_TAB_ROWS = (
    ("today", "Today", "panel-today"),
    ("apps", "Apps", "panel-apps"),
    ("city", "City", "panel-city"),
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
cj = json.dumps(dict(version=VERSION, apps=catalog, modes=sorted(MODES), stubs=sorted(moved.stubs(MOVES, {a["dir"] for a in apps if a["dir"]})), retired=moved.retired_rows(MOVES, {a["dir"] for a in apps if a["dir"]})), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")  # no < at all, so no title can open a tag or comment inside the script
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
#toast{position:fixed;left:50%;bottom:calc(var(--s4) + env(safe-area-inset-bottom));transform:translate(-50%,8px);max-width:calc(100vw - 2*var(--s4));padding:var(--s2) var(--s4);border-radius:var(--r);background:var(--fg);color:var(--bg);font-size:.9rem;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;z-index:50}
#toast.on{opacity:1;transform:translate(-50%,0)}
@media(prefers-reduced-motion:reduce){#toast{transition:none}}
.upd-toast{position:fixed;left:50%;bottom:calc(var(--s4) + env(safe-area-inset-bottom));transform:translateX(-50%);display:flex;gap:var(--s3);align-items:center;padding:var(--s2) var(--s3);border-radius:var(--r);background:var(--fg);color:var(--bg);font-size:.9rem;z-index:50;box-shadow:0 4px 16px color-mix(in srgb,var(--fg) 25%,transparent)}
.upd-toast[hidden]{display:none}
.sw-fail{margin:0 0 var(--s3);font-size:.85rem;color:var(--mut)}

header.bar{padding-top:var(--s2);padding-bottom:var(--s1)}
.brand b{font-weight:400;letter-spacing:.14em;text-transform:lowercase;white-space:nowrap}
header.bar .top{flex-wrap:nowrap;gap:var(--s2);align-items:center}
header.bar .hdr-tools{display:flex;flex:none;gap:var(--s1);align-items:center;margin-left:auto}
@media(max-width:420px){.brand b{font-size:1.3rem;letter-spacing:.08em}}
@media(max-width:360px){header.bar .top{gap:var(--s1)}.brand b{font-size:1.05rem}header.bar .say{font-size:.8rem}}
.brand b::before{content:"ō";display:inline;margin:0;border:0;width:auto;height:auto;rotate:none;vertical-align:baseline;color:inherit}
main.wrap{padding-top:var(--s1)}
.tile,.card,.omn-today{box-shadow:none;border-color:color-mix(in srgb,var(--line) 70%,transparent)}
a.tile:hover{border-color:var(--acc)}
.sec{margin:var(--s1) 0}

.wrap{max-width:none;padding-inline:clamp(12px,2vw,28px)}
.omn-today{max-width:none;margin:0 0 var(--s1);padding:var(--s1) var(--s3)}
.omn-today .wx{margin:0}.omn-today .wx[hidden]{display:none}.omn-today .wx a{display:flex;align-items:center;min-height:44px;color:inherit;overflow-wrap:anywhere}
.omn-app-filter,.omn-front-filter{display:block;margin:0 0 var(--s2)}
.omn-chips{display:flex;gap:var(--s1);flex-wrap:wrap;margin:0 0 var(--s2)}
.omn-chips a{min-height:44px;display:flex;align-items:center;padding:6px 14px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);text-decoration:none;font-weight:600}
.city-scene{perspective:1200px}.city-district h2{font-size:1rem;margin:var(--s2) 0}
.city-wall{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,11rem),1fr));gap:12px;transform:rotateX(14deg);transform-style:preserve-3d;margin:0 0 var(--s3)}
.wtile{position:relative;display:flex;flex-direction:column;gap:6px;min-height:92px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg);text-decoration:none;transition:transform .18s ease-out}
.wtile:hover,.wtile:focus-visible{transform:translateZ(30px)}
.wtile.city-target{outline:2px solid var(--acc)}.city-wall{transform-origin:var(--city-origin,50%) center}
#appPeek{max-width:min(32rem,calc(100% - 2rem));background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:var(--r)}
@media (prefers-reduced-motion: reduce){.city-wall{transform:none}.wtile{transition:none}.wtile:hover,.wtile:focus-visible{transform:none}}
.omn-pointer{margin:var(--s3) 0 0}.omn-pointer[hidden]{display:none}.omn-pointer h4{margin:0 0 var(--s1);font-size:.95rem}.omn-pointer p{margin:0 0 var(--s1)}
#omnOfflineRows{list-style:none;margin:0;padding:0}#omnOfflineRows li{display:flex;flex-wrap:wrap;gap:8px;align-items:center;min-height:44px}#omnOfflineRows span{flex:1 1 12rem}#omnOfflineRows button{min-height:44px;min-width:44px;padding:0 12px}
.omn-more{margin:0 0 var(--s2)}.omn-more p{margin:0;color:var(--mut,inherit)}.omn-more ul{list-style:none;margin:0;padding:0}.omn-more a{display:flex;align-items:center;min-height:44px;overflow-wrap:anywhere}
.omn-app-filter input,.omn-front-filter input{width:100%;min-height:44px;padding:8px 12px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit}
.hub-globe-wrap{margin:0 0 var(--s2);border:1px solid var(--line);border-radius:var(--r);background:var(--card);padding:var(--s1) var(--s2)}.hub-globe-wrap canvas{width:100%;height:auto;max-height:300px;display:block}.hub-globe-wrap canvas[hidden]{display:none}#hubGlobeLabel{margin:var(--s1) 0 0;font-weight:600}
:root[data-theme="phosphor-green"]{--bg:#141a0a;--card:#1a230f;--fg:#9fe870;--mut:#6fbf4e;--line:#4b5c33;--acc:#8dff57;--on-acc:#141a0a;color-scheme:dark}
:root[data-theme="phosphor-amber"]{--bg:#1a1206;--card:#241809;--fg:#ffb454;--mut:#d98c3a;--line:#6b4d2a;--acc:#ffc46b;--on-acc:#1a1206;color-scheme:dark}
.hub-status{padding:2px var(--s3) 6px;font-size:.85rem;color:var(--mut)}
.omn-shell{transition:transform .45s ease-in,opacity .45s ease-in}.portal-dive .omn-shell{transform:scale(1.03);opacity:.5}.wtile.beam-on::after{content:"";position:absolute;left:50%;top:-14px;width:3px;height:14px;background:var(--acc)}a.tile.beam-on,.wtile.beam-on{outline:3px solid var(--acc);outline-offset:2px}@media (prefers-reduced-motion: reduce){.omn-shell{transition:none}}
.omn-theme-btn{min-height:44px;padding:8px 14px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit}
.omn-palette{position:fixed;inset:auto 12px auto 12px;top:12px;max-width:640px;margin:0 auto;background:var(--card);border:2px solid var(--fg);border-radius:var(--r);padding:var(--s1);z-index:60;color:var(--fg);box-shadow:6px 6px 0 rgba(0,0,0,.35)}.omn-palette input{width:100%;min-height:48px;padding:8px 12px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit;font-size:1.05rem}#palList{display:grid;gap:4px;margin-top:var(--s1)}#palList button{display:flex;align-items:center;gap:var(--s1);min-height:48px;padding:8px 12px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit;text-align:left;width:100%}#palList button.sel{background:var(--fg);color:var(--card)}.pal-hint{font-size:.85rem;color:var(--mut,inherit);margin:var(--s1) 0 0}
#palEmpty{margin:var(--s1) 0 0}
.pal-group{font-weight:700;font-size:.85rem;margin-top:var(--s1)}
.groups{display:grid;gap:var(--s2);align-items:start}
.groups>.sec{margin:0;min-width:0}
.groups .rows,.arch .rows,#yoursRows{gap:var(--s1)}
main.wrap .launch{gap:var(--s1)}
main.wrap .tile{min-height:44px;padding:6px var(--s2);gap:var(--s2)}
main.wrap a.tile .nos{margin-left:auto;flex:none;width:10px;height:10px;border:2px solid var(--mut,currentColor);border-radius:50%;opacity:.75}
main.wrap .pin{margin:0;align-self:stretch;height:auto}
:root[data-omn-theme] main.wrap .groups .pin{box-shadow:var(--omn-theme-card-shadow)}
:root[data-omn-theme] main .omn-today{border-top:0;border-bottom:0}:root[data-omn-theme] main .sec.yours{border-bottom:0}.omn-acts{display:flex;gap:var(--s2);flex-wrap:wrap}
@media(min-width:42em){.groups{grid-template-columns:repeat(2,minmax(0,1fr))}
.groups>[data-s=ai-tools],.groups>[data-s=learning]{grid-column:1/-1}
.groups>[data-s=ai-tools] .rows,.groups>[data-s=learning] .rows,.arch .rows,#yoursRows{grid-template-columns:repeat(auto-fill,minmax(min(100%,14rem),1fr))}}
@media(min-width:62em){.groups{grid-template-columns:repeat(3,minmax(0,1fr))}
.groups>[data-s=ai-tools]{grid-column:auto}.groups>[data-s=ai-tools] .rows{grid-template-columns:1fr}}

main.wrap a.tile,main.wrap .ib,main.wrap .slides>.nudge{transition:none!important}

@media (prefers-reduced-motion:no-preference){
html:not([data-look=ink]) .omn-today .dt{transition:opacity .22s ease}
html:not([data-look=ink]) .omn-today .dt.omn-dt-fade{opacity:.4}
html:not([data-look=ink]) .omn-today .th .ib.sm:disabled{opacity:.45;transition:opacity .2s ease}}
.today-file-hint{font-size:.8rem;color:var(--mut);margin-left:var(--s2)}
main.wrap a.tile:hover,main.wrap a.tile:active{transform:none}
.off[data-s=busy] .st-busy{animation:none}
.yours[hidden]{display:none}
.yours-head{display:flex;align-items:center;gap:var(--s2);min-height:44px;margin:0 0 var(--s1)}
.yours-head h2{margin:0 auto 0 0;font-size:1.1rem;color:var(--fg)}
.yours-moves{display:inline-flex;gap:2px;flex:none;align-self:stretch}
.yours-move{min-width:44px;min-height:44px;padding:0;border:1px solid var(--line);background:var(--card);color:var(--fg);font:inherit;line-height:1;cursor:pointer}
.yours-move:disabled{opacity:.35;cursor:default}
.yclear{min-height:44px;padding:4px 12px;border:1px solid var(--line);border-radius:var(--r);background:transparent;color:var(--mut);font:inherit;font-size:.8rem;cursor:pointer}
.yclear:hover,.yclear:focus-visible{color:var(--fg);border-color:var(--acc)}
.omn-about{max-width:min(94vw,540px);width:100%;border:1px solid var(--line);border-radius:var(--r);background:var(--bg);color:var(--fg);padding:var(--s4)}
.omn-about::backdrop{background:rgba(0,0,0,.55)}
.omn-about-body{margin:var(--s2) 0;font-size:.9rem;color:var(--mut)}
.omn-about-actions{display:flex;flex-wrap:wrap;gap:var(--s2);margin:var(--s2) 0}
.omn-about-actions button,.omn-app-row button,.omn-storage-durability button,#omnOfflineRows button{min-height:44px;min-width:44px;padding:6px 12px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit;font-size:.85rem;cursor:pointer}
.omn-about-actions button:disabled,.omn-app-row button:disabled,.omn-storage-durability button:disabled{color:var(--mut);cursor:default;opacity:1}
.omn-about-actions button.danger,.omn-app-row button.danger{border-color:color-mix(in srgb,var(--bad,#c43) 60%,var(--line));color:var(--bad,#c43)}
:root[data-look=charcoal],:root[data-look=black]{--bad:#e07070}
@media(prefers-color-scheme:dark){:root[data-look=auto]{--bad:#e07070}}
.omn-app-list{max-height:42vh;overflow:auto;margin:var(--s2) 0;padding:0;list-style:none;border:1px solid var(--line);border-radius:var(--r)}
.omn-app-row{display:flex;align-items:center;gap:var(--s2);padding:6px 10px;border-bottom:1px solid var(--line);font-size:.85rem}
.omn-app-row:last-child{border-bottom:none}
.omn-app-name{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.omn-app-badge{font-size:.75rem;color:var(--acc);white-space:nowrap}
@media(max-width:600px){.omn-app-row{flex-wrap:wrap}.omn-app-name,.omn-app-badge{flex:1 0 100%;white-space:normal}.omn-app-list{max-height:60vh}}
.omn-app-row button{white-space:nowrap}
.omn-about-status{min-height:1.2em;margin:var(--s1) 0;font-size:.85rem;color:var(--acc)}
/* Keep the ō brand mark static on all displays. */
@media(forced-colors:active){.brand b::before{color:CanvasText}}
.omn-desk{align-items:start}
@media(max-width:999px){.omn-nav{display:none}
body{padding-bottom:calc(4.75rem + env(safe-area-inset-bottom))}}
@media(min-width:1000px){.omn-desk{display:grid;grid-template-columns:14rem minmax(0,1fr);gap:var(--s4)}
.omn-nav{display:flex;flex-direction:column;gap:var(--s2);position:sticky;top:var(--s2)}
.omn-nav .omn-tab{flex:none;max-width:none;width:100%;flex-direction:row;justify-content:flex-start;padding:var(--s2) var(--s3)}
.omn-tabs{display:none!important}}
.omn-panel[hidden]{display:none!important}
main.omn-main{min-width:0;margin:0;width:100%}

@media(min-width:1000px){.wrap:not(main),:root[data-omn-theme] .omn-desk{max-width:80rem;margin-inline:auto}:root[data-omn-theme] main.omn-main{padding-right:0}}
"""

JS = r'''(function(){"use strict";
var $=function(i){return document.getElementById(i)},root=document.documentElement,KEY="hub.prefs.v1",LOOKS=["paper","charcoal"],THEME="precision-slab";
var P={schemaVersion:1,look:"paper",theme:THEME,over:false};
function dark(){return !!(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)}

function load(){try{var s=JSON.parse(localStorage.getItem(KEY)||"null");P.look="paper";if(dark())P.look="charcoal";P.theme=THEME;P.over=false;if(s&&typeof s==="object"&&!Array.isArray(s)){var l=s.look==="light"?"paper":s.look==="dark"?"charcoal":s.look;if(LOOKS.indexOf(l)>=0||l==="black"||l==="ink"){P.look=l;P.over=true}}}catch(e){}}
load();
function save(ch){try{var raw=JSON.parse(localStorage.getItem(KEY)||"null");var c=(raw&&typeof raw==="object"&&!Array.isArray(raw))?raw:{schemaVersion:1};c.schemaVersion=1;c.theme=THEME;c.hue=null;c.size=null;if(ch&&"look"in ch)c.look=ch.look;localStorage.setItem(KEY,JSON.stringify(c));load();return true}catch(e){return false}}
var NAMES={paper:"Light",charcoal:"Dark",black:"Dark",ink:"Light"};
function syncBtn(){var b=$("look");if(!b)return;var isDark=P.look==="charcoal"||P.look==="black",nx=isDark?"Light":"Dark";b.setAttribute("aria-pressed",isDark?"true":"false");b.setAttribute("aria-label","Look: switch to "+nx);b.setAttribute("title","Look: "+NAMES[P.look]+" (switch to "+nx+")")}
function applyChrome(){root.setAttribute("data-look",P.look);root.setAttribute("data-omn-theme",THEME);
 var m=document.querySelector('meta[name=theme-color]');if(m)m.content=getComputedStyle(document.body).backgroundColor;
 var cs=document.querySelector('meta[name=color-scheme]');if(cs)cs.content=P.look==="charcoal"||P.look==="black"?"dark":"light";
 syncBtn();if(window.omnevumApply)window.omnevumApply()}
var tt=null;
function toast(t){var e=$("toast");if(!e){e=document.createElement("div");e.id="toast";e.setAttribute("role","status");e.setAttribute("aria-live","polite");document.body.appendChild(e)}
 e.textContent=t;e.classList.add("on");clearTimeout(tt);tt=setTimeout(function(){e.classList.remove("on")},1800)}
function appearApply(ch){var ok=save(ch);if(!ok&&ch&&"look"in ch){if(ch.look===null){P.look=dark()?"charcoal":"paper";P.over=false}else{P.look=ch.look;P.over=true}}applyChrome();return ok}
applyChrome();
var lb=$("look");if(lb)lb.addEventListener("click",function(){var cur=root.getAttribute("data-look")||P.look,nx=cur==="charcoal"||cur==="black"?"paper":"charcoal";var ok=appearApply({look:nx});toast("Look: "+NAMES[nx]+(ok?"":". Not saved."))});
window.omnevumResetAppearance=function(){return appearApply({look:null})};
window.addEventListener("storage",function(e){if(e.key!==KEY&&e.key!==null)return;load();applyChrome()});
try{var mq=window.matchMedia&&matchMedia("(prefers-color-scheme: dark)");if(mq&&mq.addEventListener)mq.addEventListener("change",function(){if(!P.over){load();applyChrome()}})}catch(e){}
/* say it */
var say=$("say");
if("speechSynthesis" in window&&window.SpeechSynthesisUtterance){say.hidden=false;say.addEventListener("click",function(){
 var u=new SpeechSynthesisUtterance("om nee vee um");u.lang="en";u.rate=.85;speechSynthesis.cancel();speechSynthesis.speak(u)})}

(function(){var tdy=$("today"),sl=[].slice.call(tdy.querySelectorAll(".slides>.nudge")),
 TY=["quotes","reflections","meditations","biases"],F=[["qt","qa"],["rt","rb"],["mt","mb"],["bt","bb"]],
 T=null,shown=sod(new Date()),follow=true,mid=0,fmt;
 try{fmt=new Intl.DateTimeFormat(undefined,{weekday:"long",day:"numeric",month:"long",year:"numeric"})}catch(e){}
 function sod(d){return new Date(d.getFullYear(),d.getMonth(),d.getDate())}
 function doy(d){var y=d.getFullYear();return Math.floor((Date.UTC(y,d.getMonth(),d.getDate())-Date.UTC(y,0,1))/86400000)}
 function valid(d){if(!d||typeof d!=="object")return false;for(var i=0;i<4;i++){var a=d[TY[i]];if(!Array.isArray(a)||a.length!==366)return false;
  for(var j=0;j<366;j++){var x=a[j];if(!Array.isArray(x)||x.length!==2||typeof x[0]!=="string"||typeof x[1]!=="string"||!x[0].trim())return false}}return true}
 function put(id,t){var el=$(id);el.textContent=t;el.hidden=!t.trim()}
 function motionOk(){var lk=document.documentElement.getAttribute("data-look");return lk!=="ink"&&!(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)}
 function paint(){var now=sod(new Date()),fut=shown>now,at=shown.getTime()===now.getTime(),n=doy(shown);
  for(var i=0;i<4;i++){var e=T[TY[i]][n];put(F[i][0],e[0]);put(F[i][1],e[1])}
  var dt=$("dt");if(dt){if(motionOk()){dt.classList.add("omn-dt-fade");requestAnimationFrame(function(){dt.classList.remove("omn-dt-fade")})}
   dt.textContent=fmt?fmt.format(shown):shown.toDateString()}$("nx").disabled=at||fut;$("pv").disabled=fut;$("tr").hidden=at}
 function bindTodayNav(){["pv","nx"].forEach(function(i){$(i).hidden=false});
  $("pv").addEventListener("click",function(){mv(-1)});$("nx").addEventListener("click",function(){mv(1)});
  $("tr").addEventListener("click",function(){shown=sod(new Date());follow=true;paint();$("dt").focus()});
  document.addEventListener("visibilitychange",function(){if(!document.hidden)reconcile()});
  addEventListener("focus",function(){reconcile()});
  addEventListener("pageshow",function(){reconcile();armMid()});
  addEventListener("pagehide",function(){clearTimeout(mid);mid=0})}
 function fileTodayHint(msg){var el=$("todayStatus");if(!el)return;el.textContent=msg;el.classList.remove("vh")}
 function reconcile(){if(!T)return;var now=sod(new Date());if(follow)shown=now;paint()}
 function armMid(){clearTimeout(mid);var n=new Date(),t=new Date(n.getFullYear(),n.getMonth(),n.getDate()+1);mid=setTimeout(function(){reconcile();armMid()},Math.max(1000,t-n+500))}
 function mv(n){shown=new Date(shown.getFullYear(),shown.getMonth(),shown.getDate()+n);follow=shown.getTime()===sod(new Date()).getTime();paint()}
 tdy.classList.add("all");sl.forEach(function(s){s.classList.remove("off");s.removeAttribute("inert")});
 if(location.protocol==="file:"){fileTodayHint("Day browse needs HTTPS or the installed hub app. Today's built-in snapshot below still works.");return}
 fetch("./today.json").then(function(r){return r.ok?r.json():Promise.reject()}).then(function(d){
  if(!valid(d))throw 0;T=d;reconcile();armMid();bindTodayNav()}).catch(function(){fileTodayHint("Could not load day data; today's built-in snapshot below still works.")})})();


(function(){var F;try{F=JSON.parse($("freshData").textContent)}catch(e){return}if(!Array.isArray(F)||!F.length)return;
 var L={content:"New content",course:"New course",software:"Updated"};
 function mark(){var n=new Date(),t=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate()),best={};
  F.forEach(function(e){var m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(e[2]);if(!m||!L[e[1]])return;var a=(t-Date.UTC(+m[1],m[2]-1,+m[3]))/864e5;if(a>=0&&a<=13&&(!best[e[0]]||e[2]>=best[e[0]][2]))best[e[0]]=e});
  [].forEach.call(document.querySelectorAll("a.tile[data-id]"),function(r){var e=best[r.getAttribute("data-id")],f=r.querySelector(".fr");
   if(!e){if(f)f.parentNode.removeChild(f);return}if(!f){f=document.createElement("span");f.className="fr";r.querySelector(".tx").appendChild(f)}f.textContent=L[e[1]];f.title=e[3]})}
 mark();document.addEventListener("visibilitychange",function(){if(!document.hidden)mark()})})();

var WEATHER_KEY="omn.apps.drizzlediva-weather.v1";
function weatherPlace(s){return s&&Array.isArray(s.places)&&s.places.find(function(p){return p&&p.id===s.activeId&&p.id!=="demo"})}
function refreshOnReturn(update,keys){
 addEventListener("pageshow",update);
 document.addEventListener("visibilitychange",function(){if(!document.hidden)update()});
 addEventListener("storage",function(e){if(e.key===null||keys.indexOf(e.key)!==-1)update()});
}
(function(){var p=$("wx");if(!p)return;
 function show(){var line="";try{var s=JSON.parse(localStorage.getItem(WEATHER_KEY)),at=weatherPlace(s),
   fc=s.cache[at.id].fc,age=Date.now()-fc.taken,day=new Intl.DateTimeFormat("en-CA",{timeZone:fc.d.tz}).format(new Date()),
   d=fc.d.days.filter(function(x){return x.date===day})[0],
   t=function(c){return typeof c==="number"?Math.round(s.units==="f"?c*1.8+32:c)+"\u00b0":""},now=t(fc.d.current.temp);
   if(age>=0&&age<108e5&&at.name&&now){line=at.name+": "+now+" when last checked";if(d&&t(d.hi)&&t(d.lo))line+=", high "+t(d.hi)+", low "+t(d.lo)}}catch(e){line=""}
  if(line){var a=p.firstChild||p.appendChild(document.createElement("a"));a.href="./apps/drizzlediva-weather/";a.textContent=line}p.hidden=!line}
 show();refreshOnReturn(show,[WEATHER_KEY])})();
@@MOVED_PINS@@

(function(){var YK="hub.yours.v1",MAX=12,sec=$("yours"),rows=$("yoursRows");if(!sec||!rows||typeof localStorage==="undefined")return;
 function qpin(id){return document.querySelector('button.pin[data-id="'+String(id).replace(/"/g,"")+'"]')}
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
 function wireReorder(){rows.querySelectorAll(".yours-move").forEach(function(btn){btn.addEventListener("click",function(e){e.preventDefault();e.stopPropagation();
   var id=btn.getAttribute("data-id"),dir=btn.getAttribute("data-dir")==="down"?1:-1,idx=read().pins.indexOf(id);if(idx<0)return;reorderPin(id,idx+dir)})})}
 function paint(){var st=read(),ids=order(st),pinSet={};st.pins.forEach(function(id){pinSet[id]=1});if(!ids.length){sec.hidden=true;rows.textContent="";return}sec.hidden=false;rows.textContent="";
  ids.forEach(function(id,i){var a=document.querySelector('main .groups a.tile[data-id="'+id+'"], main .arch a.tile[data-id="'+id+'"]'),p=qpin(id);
   if(!a||!p)return;var li=document.createElement("li");li.className="launch";var pinned=pinSet[id];
   if(pinned&&st.pins.length>1){var title=titleForId(id),moves=document.createElement("span"),pinIdx=st.pins.indexOf(id);moves.className="yours-moves";
    var up=document.createElement("button");up.type="button";up.className="yours-move";up.setAttribute("data-id",id);up.setAttribute("data-dir","up");up.setAttribute("aria-label","Move "+title+" up");up.textContent="\u2191";up.disabled=pinIdx<=0;
    var down=document.createElement("button");down.type="button";down.className="yours-move";down.setAttribute("data-id",id);down.setAttribute("data-dir","down");down.setAttribute("aria-label","Move "+title+" down");down.textContent="\u2193";down.disabled=pinIdx<0||pinIdx>=st.pins.length-1;
    moves.appendChild(up);moves.appendChild(down);li.appendChild(moves)}
   li.appendChild(a.cloneNode(true));var bp=p.cloneNode(true);label(bp,pinned);li.appendChild(bp);rows.appendChild(li)});
  rows.querySelectorAll("button.pin").forEach(function(b){b.addEventListener("click",tog)});wireReorder()}
 function tog(e){e.preventDefault();e.stopPropagation();var id=e.currentTarget.getAttribute("data-id"),st=read(),i=st.pins.indexOf(id);
  if(i>=0)st.pins.splice(i,1);else st.pins.push(id);write(st);syncPins();paint()}
 function note(id){if(!id||!qpin(id))return;var st=read();st.recent=st.recent.filter(function(r){return r.id!==id});st.recent.unshift({id:id,at:new Date().toISOString()});
  if(st.recent.length>48)st.recent.length=48;write(st);paint()}
 document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a.tile[data-id],a.wtile[data-id]");if(a&&a.closest("main")&&!e.target.closest("button.pin")&&!a.classList.contains("ext"))note(a.getAttribute("data-id"))},true);
 document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest("button.pin[data-id]");if(!b||!b.closest("main"))return;tog({preventDefault:function(){},stopPropagation:function(){},currentTarget:b})});
 function clearYours(e){if(e){e.preventDefault();e.stopPropagation()}write({pins:[],recent:[]});syncPins();paint();toast("Cleared Yours")}
 var cb=$("clearYours");if(cb)cb.addEventListener("click",clearYours);
 window.omnevumClearYours=clearYours;
 function maintain(){var st=null;try{st=JSON.parse(localStorage.getItem(YK)||"null")}catch(e){st=null}
   if(!st||st.schemaVersion!==1){if(localStorage.getItem(YK)!==null)write({pins:[],recent:[]});return}
   var before=JSON.stringify(st);
   st.pins=(Array.isArray(st.pins)?st.pins:[]).filter(function(id){return typeof id==="string"&&!!qpin(id)});
   st.recent=(Array.isArray(st.recent)?st.recent:[]).filter(function(r){return r&&typeof r.id==="string"&&!!qpin(r.id)});
   if(JSON.stringify(st)!==before)write(st)}
 try{maintain()}catch(e){}syncPins();paint();window.addEventListener("storage",function(e){if(e.key===YK){syncPins();paint()}})})();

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
 if(["today","apps","city","settings"].indexOf(name)<0)name="today";
 if(desk)panelMain=name;else{panelMobile=name;panelMain=name}
 ["today","apps","city","settings"].forEach(function(n){
  var panel=document.getElementById("panel-"+n);
  if(!panel)return;
  panel.hidden=n!==(desk?panelMain:panelMobile);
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
["today","apps","city","settings"].forEach(function(n){
 var el=document.getElementById("panel-"+n);
 if(!el||!hiddenDesc)return;
 Object.defineProperty(el,"hidden",{get:function(){syncDeskIfNeeded();return hiddenDesc.get.call(this)},set:function(v){hiddenDesc.set.call(this,v)},configurable:true,enumerable:true});
});

function fromHash(){var h=location.hash.slice(1);if(h==="pointers")return "settings";return ["today","apps","city","settings"].indexOf(h)<0?(h?null:"today"):h}
function toPointers(){if(location.hash==="#pointers")$("omnPointersTitle").focus()}
function onHash(){var n=fromHash();if(n)showPanel(n);toPointers()}
document.querySelectorAll("[data-omn-panel-target]").forEach(function(btn){btn.addEventListener("click",function(){var n=btn.getAttribute("data-omn-panel-target");showPanel(n);
 if(fromHash()!==n)history.pushState(null,"",n==="today"?location.pathname+location.search:"#"+n)})});
addEventListener("popstate",onHash);addEventListener("hashchange",onHash);
showPanel(fromHash()||"today");toPointers();
document.addEventListener("keydown",function(e){
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 var k=e.key;if(k.length!==1||k.toLowerCase()===k.toUpperCase())return;
 var apps=document.getElementById("panel-apps");
 if(!apps||apps.hidden)return;
 var ae=document.activeElement;
 if(ae&&(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA"||ae.isContentEditable))return;
 var letter=k.toLowerCase();
 function vis(){return[].slice.call(apps.querySelectorAll("a.tile")).filter(function(t){return !t.closest("details:not([open])")&&t.getClientRects().length>0})}
 function starts(t){var nm=t.querySelector(".nm"),tx=((nm||t).textContent||"").trim();return tx&&tx.charAt(0).toLowerCase()===letter}
 var match=vis().filter(starts);if(!match.length)return;
 var cur=document.activeElement,i=match.indexOf(cur),n=i<0?0:(i+1)%match.length;
 e.preventDefault();match[n].focus();
});
(function(){
 var apps=document.getElementById("panel-apps"), inp=document.getElementById("appFilter");
 if(!apps||!inp)return;
 function apply(){
  var q=(inp.value||"").trim().toLowerCase();
  [].forEach.call(apps.querySelectorAll("li.launch"),function(li){
   var tile=li.querySelector(".tile"), nm=tile&&tile.querySelector(".nm"), tg=tile&&tile.querySelector(".tg");
   var hay=((nm&&nm.textContent)||"")+" "+((tg&&tg.textContent)||"")+" "+((tile&&tile.getAttribute("title"))||"")+" "+((tile&&tile.getAttribute("href"))||"");
   li.hidden=!!q&&hay.toLowerCase().indexOf(q)<0;
  });
  [].forEach.call(apps.querySelectorAll(".groups section, .groups details"),function(sec){
   var any=[].some.call(sec.querySelectorAll("li.launch"),function(li){return !li.hidden});
   sec.hidden=!!q&&!any;
  });
 }
 inp.addEventListener("input",apply);
 inp.addEventListener("search",apply);
 
 var box=document.getElementById("omnMore"), ready=null, idx=null, turn=0;
 function load(){
  if(!ready)ready=new Promise(function(ok,no){var s=document.createElement("script");s.src="./library/search.js";s.onload=ok;s.onerror=function(){s.remove();no()};document.head.appendChild(s)})
   .then(function(){idx=OmnevumSearch.index("./library/index/")}).catch(function(e){ready=null;throw e});
  return ready.then(function(){return idx.load("")}).then(function(){return window.omnevumEntries=idx.entries});
 }
 function empty(q){box.textContent="";box.hidden=true;box.dataset.done=q}
 function more(){
  var mine=++turn, q=inp.value.trim(), raw=inp.value;
  if(!q){empty(raw);return Promise.resolve()}
  return load().then(function(all){
   if(mine!==turn)return;
   var seen={};[].forEach.call(apps.querySelectorAll(".groups li.launch:not([hidden]) a.tile[href]"),function(a){seen[a.getAttribute("href").replace(/^\.\//,"")]=1});
   var found=OmnevumSearch.find(all,q,{}).shown.filter(function(e){return !seen[e.href]}).slice(0,6);
   if(!found.length){empty(raw);return}
   var h=document.createElement("p"),ul=document.createElement("ul");h.setAttribute("role","status");h.textContent="Also found: "+found.length;
   found.forEach(function(e){var li=document.createElement("li"),a=document.createElement("a");a.href="./"+e.href;a.textContent=e.title;if(e.language!=="en")a.lang=e.language;li.appendChild(a);ul.appendChild(li)});
   box.textContent="";box.append(h,ul);box.hidden=false;box.dataset.done=raw;
  }).catch(function(){if(mine===turn)empty(raw)});
 }
 inp.addEventListener("input",more);
 inp.addEventListener("search",more);
 
 apps.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a[href]");if(!a)return;
  try{history.replaceState({omnFind:{q:inp.value,y:window.scrollY,href:a.getAttribute("href")}},"")}catch(x){}});
 var was=history.state&&history.state.omnFind;
 if(was&&typeof was.q==="string"&&typeof was.href==="string"){
  showPanel("apps");inp.value=was.q;apply();
  more().then(function(){window.scrollTo(0,+was.y||0);var a=[].filter.call(apps.querySelectorAll("a[href]"),function(x){return x.getAttribute("href")===was.href})[0];if(a)a.focus({preventScroll:true})});
 }
})();

(function(){
 var front=document.getElementById("todayFilter"), inp=document.getElementById("appFilter");
 var pal=document.getElementById("omnPalette"), pin=document.getElementById("palInput"), plist=document.getElementById("palList"), pempty=document.getElementById("palEmpty");
 if(!front||!inp||!pal||!pin)return;
 function syncToApps(focusIt){
  if(front.value!==inp.value){inp.value=front.value;inp.dispatchEvent(new Event("input",{bubbles:true}))}
  showPanel("apps");
  if(focusIt){inp.focus();try{inp.setSelectionRange(inp.value.length,inp.value.length)}catch(e){}}
 }
 front.addEventListener("focus",function(){syncToApps(true)});
 front.addEventListener("input",function(){if(inp.value!==front.value)inp.value=front.value;inp.dispatchEvent(new Event("input",{bubbles:true}))});
 inp.addEventListener("input",function(){if(front.value!==inp.value)front.value=inp.value});
 var opener=null, rows=[], sel=0, savedQ="";
  function palRender(q){
  var apps=document.getElementById("panel-apps");
   if(inp.value!==q){inp.value=q;inp.dispatchEvent(new Event("input",{bubbles:true}))}
  rows=[];
  [].forEach.call(apps.querySelectorAll("a.tile[href]"),function(a){
   var li=a.closest("li");if(!li||li.hidden)return;var nm=a.querySelector(".nm");
   
   
   var sec=a.closest("section,details"), lab=sec?(sec.querySelector("h2,h3,summary")||{}).textContent:"";
   rows.push({a:a,label:((nm&&nm.textContent)||a.getAttribute("href")||"").trim(),group:(lab||"").trim()});
  });
  var CTX={morning:["drizzlediva-weather","tickletodo-tasks"],evening:["mellowmuffle-radio","dicedigest-board-game-guides"]};
  var hr=new Date().getHours(), ctxIds=(hr>=5&&hr<12)?CTX.morning:(hr>=18&&hr<23)?CTX.evening:[];
  if(ctxIds.length)rows.sort(function(a,b){var ia=ctxIds.indexOf(a.a.getAttribute("data-id")),ib=ctxIds.indexOf(b.a.getAttribute("data-id"));if(ia<0&&ib<0)return 0;if(ia<0)return 1;if(ib<0)return -1;return ia-ib});
  var pinOrder=[];
  try{var ys=JSON.parse(localStorage.getItem("hub.yours.v1")||"null");if(ys&&Array.isArray(ys.pins))pinOrder=ys.pins.filter(function(x){return typeof x==="string"})}catch(e){}
  rows.sort(function(a,b){var ia=pinOrder.indexOf(a.a.getAttribute("data-id")),ib=pinOrder.indexOf(b.a.getAttribute("data-id"));if(ia<0&&ib<0)return 0;if(ia<0)return 1;if(ib<0)return -1;return ia-ib});
  rows=rows.slice(0,8); sel=0;
  plist.textContent="";
  var lastGroup=null;
  rows.forEach(function(r,i){
   if(r.group&&r.group!==lastGroup){var g=document.createElement("div");g.className="pal-group";g.textContent=r.group;plist.appendChild(g);lastGroup=r.group}
   var b=document.createElement("button");b.type="button";b.setAttribute("role","option");b.dataset.href=r.a.getAttribute("href");
   if(i===sel)b.className="sel";
   var nm=document.createElement("span");nm.textContent=r.label;b.appendChild(nm);
   b.addEventListener("click",function(){r.a.click()});
   b.addEventListener("mouseenter",function(){markSel(i)});
   plist.appendChild(b);
  });
  pempty.hidden=rows.length>0;
  markSel(sel);
 }
 function markSel(i){
  $("palPeek").disabled=!rows.length;
  if(!rows.length)return;
  sel=((i%rows.length)+rows.length)%rows.length;
  [].forEach.call(plist.querySelectorAll("button"),function(b,j){b.className=j===sel?"sel":"";b.setAttribute("aria-selected",j===sel?"true":"false")});
  targetCity(rows[sel].a);
 }
 function openPal(){
  opener=document.activeElement;savedQ=inp.value||"";
  pal.hidden=false; pin.value=inp.value||""; palRender(pin.value);
  pin.focus(); try{pin.setSelectionRange(pin.value.length,pin.value.length)}catch(e){}
 }
 function closePal(restore){
  pal.hidden=true;
  if(restore&&inp.value!==savedQ){inp.value=savedQ;inp.dispatchEvent(new Event("input",{bubbles:true}))}
  if(opener&&document.contains(opener))opener.focus();
 }
 pin.addEventListener("input",function(){palRender(pin.value)});
 pin.addEventListener("keydown",function(e){
  if(e.key==="ArrowDown"){e.preventDefault();markSel(sel+1)}
  else if(e.key==="ArrowUp"){e.preventDefault();markSel(sel-1)}
  else if(e.key==="Enter"){e.preventDefault();var b=plist.querySelectorAll("button")[sel];if(b)b.click()}
  else if(e.key==="Escape"){e.preventDefault();closePal(true)}
  else if(e.key==="Tab"){e.preventDefault();
   var bs=[].slice.call(plist.querySelectorAll("button"));
   if(document.activeElement===pin){if(bs[sel])bs[sel].focus()}
   else closePal();
  }
 });
 document.addEventListener("keydown",function(e){
  var ae=document.activeElement, typing=ae&&(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA"||ae.isContentEditable);
  if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==="k"||e.key==="K")){e.preventDefault();if(pal.hidden)openPal();return}
  if(e.key!=="/"||e.ctrlKey||e.metaKey||e.altKey||typing)return;
  e.preventDefault(); syncToApps(true);
 });
 
 var idleT=null;
 function idleArm(){clearTimeout(idleT);document.body.dataset.idle="";idleT=setTimeout(function(){document.body.dataset.idle="true"},30000)}
 ["pointerdown","keydown","scroll","input"].forEach(function(ev){document.addEventListener(ev,idleArm,{passive:true})});
 idleArm();
 
 var groupsEl=document.getElementById("omnAppGroups");
 if(groupsEl){
  var nav=document.createElement("nav");nav.className="omn-chips";nav.setAttribute("aria-label","Jump to group");
  [].forEach.call(groupsEl.querySelectorAll("details.sec[data-s]"),function(sec){
   var h=sec.querySelector("h2");if(!h)return;
   var a=document.createElement("a");a.className="chip";a.href="#"+(sec.id||"grp-"+sec.getAttribute("data-s"));a.textContent=h.textContent.trim().replace(/\s*\(\d+\)\s*$/,"");
   a.addEventListener("click",function(){
    if(inp.value){inp.value="";if(front)front.value="";inp.dispatchEvent(new Event("input",{bubbles:true}))}
    sec.open=true;
   });
   nav.appendChild(a);
  });
  if(nav.childNodes.length)groupsEl.parentNode.insertBefore(nav,groupsEl);
 }
 /* city wall from the Apps tiles */
 var scene=document.getElementById("cityScene");
 var towers=new Map(), selected=null, peek=$("appPeek"), peekOpener=null;
 function targetCity(link){
  var tower=towers.get(link.dataset.id);
  if(!tower||tower===selected)return;
  if(selected){selected.classList.remove("city-target");selected.parentElement.style.removeProperty("--city-origin")}
  selected=tower;tower.classList.add("city-target");
  var wall=tower.parentElement, position=[].indexOf.call(wall.children,tower);
  wall.style.setProperty("--city-origin",(100*(position+.5)/wall.children.length)+"%");
 }
 function openPeek(link,opener){
  if(!link||!peek.showModal||peek.open)return;
  peekOpener=opener;
  $("peekTitle").textContent=link.querySelector(".nm").textContent;
  $("peekBlurb").textContent=link.title;
  var list=$("peekModes"), prefix=link.getAttribute("href").slice(2);
  list.textContent="";
  if(link.target!=="_blank"){
   JSON.parse($("catalogData").textContent).modes.forEach(function(route){
    if(!route.startsWith(prefix))return;
    var li=document.createElement("li"), a=document.createElement("a");
    a.href="./"+route+"/";
    var name=route.split("/").pop().replace(/-/g," ");
    a.textContent=name.charAt(0).toUpperCase()+name.slice(1);li.appendChild(a);list.appendChild(li);
   });
  }
  peek.showModal();
 }
 if(scene){
  [].forEach.call(document.querySelectorAll("#panel-apps .groups details.sec"),function(sec){
   var h=sec.querySelector("h2");if(!h)return;
   var tiles=[].slice.call(sec.querySelectorAll("a.tile[href]"));
   if(!tiles.length)return;
   var dist=document.createElement("section");dist.className="city-district";
   var hh=document.createElement("h2");hh.textContent=h.textContent.trim().replace(/\s*\(\d+\)\s*$/,"");dist.appendChild(hh);
   var wall=document.createElement("div");wall.className="city-wall";
   tiles.forEach(function(a){
    var c=a.cloneNode(true);c.className=c.className.replace(/\btile\b/,"wtile");
    wall.appendChild(c);towers.set(c.dataset.id,c);
   });
   dist.appendChild(wall);scene.appendChild(dist);
  });
  if(towers.size)targetCity(towers.values().next().value);
 }
 $("cityPeek").addEventListener("click",function(){openPeek(selected,this)});
 $("palPeek").addEventListener("click",function(){openPeek(rows[sel]&&rows[sel].a,this)});
 $("closePeek").addEventListener("click",function(){peek.close()});
 peek.addEventListener("close",function(){if(peekOpener)peekOpener.focus()});
 document.addEventListener("focusin",function(e){
  var link=e.target.closest&&e.target.closest("a.tile[data-id],a.wtile[data-id]");
  if(link)targetCity(link);
 });
 document.addEventListener("keydown",function(e){
  var link=e.target.closest&&e.target.closest("a.tile[data-id],a.wtile[data-id]");
  if(link&&e.key==="ArrowRight"&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey){e.preventDefault();openPeek(link,link)}
 });
})();
/* globe hero */
(function(){
 var cv=$("hubGlobe"), lab=$("hubGlobeLabel");
 if(!cv||!lab)return;
 var PLACE_KEY="hub.place.v1";
 function validPlace(p){
  return p&&typeof p.name==="string"&&p.name.trim()&&Number.isFinite(p.lat)&&Math.abs(p.lat)<=90&&Number.isFinite(p.lon)&&Math.abs(p.lon)<=180;
 }
 function resolvePlace(){
  try{var s=JSON.parse(localStorage.getItem(PLACE_KEY));
   if(validPlace(s)&&s.schemaVersion===1)return s}catch(e){}
  try{var at=weatherPlace(JSON.parse(localStorage.getItem(WEATHER_KEY)));
   if(validPlace(at))return at}catch(e){}
  return null;
 }
 var place;
 var LAND=[
  [[-168,66],[-140,70],[-92,80],[-80,73],[-68,58],[-75,37],[-81,30],[-97,21],[-90,14],[-106,21],[-117,33],[-124,46],[-152,59]],
  [[-79,9],[-68,11],[-55,6],[-44,-3],[-35,-8],[-40,-23],[-49,-30],[-58,-39],[-65,-45],[-68,-54],[-73,-46],[-80,0]],
  [[-9,37],[0,51],[8,57],[45,68],[105,77],[170,66],[142,50],[122,31],[103,2],[98,10],[80,15],[68,23],[48,30],[36,28],[12,44],[-2,37]],
 ];
 function inside(a,b,p){var c=false;for(var i=0,j=p.length-1;i<p.length;j=i++){var u=p[i][0],v=p[i][1],x=p[j][0],y=p[j][1];if(((v>b)!==(y>b))&&(a<(x-u)*(b-v)/(y-v)+u))c=!c}return c}
 var DOTS=[];
 for(var la=-66;la<=80;la+=3)for(var lo=-180;lo<180;lo+=3){if(la<=-66){DOTS.push([lo,la]);continue}for(var q of LAND)if(inside(lo,la,q)){DOTS.push([lo,la]);break}}
 var ctx=cv.getContext&&cv.getContext("2d"), W=cv.width, H=cv.height, CX=W/2, CY=H/2, R=Math.min(W,H)/2-8, D2R=Math.PI/180;
 var clon,clat;
 function draw(){
  if(!ctx)return;
  ctx.clearRect(0,0,W,H);
  ctx.fillStyle="#1d3d5a";ctx.beginPath();ctx.arc(CX,CY,R,0,7);ctx.fill();
  ctx.save();ctx.beginPath();ctx.arc(CX,CY,R,0,7);ctx.clip();
  ctx.fillStyle="#7fa184";
  for(var di=0;di<DOTS.length;di++){var q=proj(DOTS[di][0],DOTS[di][1]);if(q){ctx.fillRect(q[0]-1.6,q[1]-1.6,3.2,3.2)}}
  
  ctx.restore();
  if(place){ctx.strokeStyle="#ffb454";ctx.lineWidth=2;ctx.beginPath();ctx.arc(CX,CY,26,0,7);ctx.stroke()}
  
 }
 function proj(lon,lat){
  var dl=((lon-clon+540)%360-180)*D2R, ph=lat*D2R, pc=clat*D2R;
  var z=Math.sin(ph)*Math.sin(pc)+Math.cos(ph)*Math.cos(pc)*Math.cos(dl);
  if(z<=0.02)return null;
  return [CX+R*Math.cos(ph)*Math.sin(dl), CY-R*(Math.sin(ph)*Math.cos(pc)-Math.cos(ph)*Math.sin(pc)*Math.cos(dl))];
 }
 function refresh(){
  var next=resolvePlace();
  if(next===place||next&&place&&next.name===place.name&&next.lat===place.lat&&next.lon===place.lon)return;
  place=next;clon=place?place.lon:-30;clat=place?place.lat:22;
  lab.textContent=place?place.name+(ctx?" — your place, centred":""):"Your globe";
  if(place)cv.dataset.place=place.name;else delete cv.dataset.place;
  draw();
 }
 if(!ctx)cv.hidden=true;
 cv.dataset.motion="still";refresh();refreshOnReturn(refresh,[PLACE_KEY,WEATHER_KEY]);
})();
/* phosphor + status */
(function(){
 var strip=$("hubStatus"), tog=$("themeToggle");
 var TH=["","phosphor-green","phosphor-amber"], LB=["Phosphor: off","Phosphor: green","Phosphor: amber"], ci=0;
 try{var _ts=JSON.parse(localStorage.getItem("hub.theme.v1")||"null");if(_ts)ci=Math.max(0,TH.indexOf(_ts.theme))}catch(e){}
 function applyTheme(){var t=TH[ci];if(t)document.documentElement.dataset.theme=t;else delete document.documentElement.dataset.theme;
  if(tog){tog.textContent=LB[ci];tog.setAttribute("aria-pressed",ci?"true":"false")}}
 applyTheme();
 if(tog)tog.addEventListener("click",function(){ci=(ci+1)%3;applyTheme();try{localStorage.setItem("hub.theme.v1",JSON.stringify({schemaVersion:1,theme:TH[ci]}))}catch(e){}});
 if(strip){
  function paint(){
   var d=new Date(), bk="not yet";
   try{var o=JSON.parse(localStorage.getItem("hub.lastexport.v1")||"null");if(o&&typeof o.day==="string")bk=o.day}catch(e){}
   strip.textContent=String(d.getHours()).padStart(2,"0")+":"+String(d.getMinutes()).padStart(2,"0")+" · Backup: "+bk;
  }
  paint(); setInterval(paint,60000);
 }
})();
/* portals */
(function(){
 var K="hub.portal.v1",tm=null;
 document.addEventListener("click",function(e){
  var a=e.target.closest?e.target.closest("a.tile[href],a.wtile[href]"):null;
  if(!a||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||a.target==="_blank")return;
  e.preventDefault();document.documentElement.dataset.portal="dive";try{history.pushState({portal:1},"")}catch(x){}
  var p=a.closest(".omn-panel");
  try{sessionStorage.setItem(K,JSON.stringify({href:a.getAttribute("href"),panel:p?p.id.replace("panel-",""):"",q:($("appFilter")||{}).value||"",t:($("todayFilter")||{}).value||"",y:scrollY}))}catch(x){}
  if(matchMedia("(prefers-reduced-motion: reduce)").matches){location.href=a.href;return}
  document.body.classList.add("portal-dive");clearTimeout(tm);tm=setTimeout(function(){location.href=a.href},650);
 },true);
 addEventListener("popstate",function(){if(tm){clearTimeout(tm);tm=null;document.body.classList.remove("portal-dive");delete document.documentElement.dataset.portal;try{sessionStorage.removeItem(K)}catch(x){}}});
 document.addEventListener("focusin",function(e){var w=e.target.closest?e.target.closest(".wtile"):null;if(!w)return;var o=document.querySelector(".wtile.beam-on");if(o)o.classList.remove("beam-on");w.classList.add("beam-on")});
 document.addEventListener("focusout",function(e){if(e.target.classList)e.target.classList.remove("beam-on")});
 addEventListener("pageshow",function(){
  document.body.classList.remove("portal-dive");var s=null;
  try{s=JSON.parse(sessionStorage.getItem(K)||"null")}catch(x){}
  if(!s||typeof s.href!=="string")return;
  try{sessionStorage.removeItem(K)}catch(x){}
  document.documentElement.dataset.portal="return";
  [["todayFilter",s.t],["appFilter",s.q]].forEach(function(pr){var inp=$(pr[0]);if(inp&&pr[1]&&inp.value!==pr[1]){inp.value=pr[1];inp.dispatchEvent(new Event("input",{bubbles:true}))}});
  if(s.panel)showPanel(s.panel);
  if(typeof s.y==="number")scrollTo(0,s.y);
  var h=s.href.replace(/"/g,""),a=(s.panel?document.querySelector('#panel-'+s.panel+' [href="'+h+'"]'):null)||document.querySelector('#panel-apps a.tile[href="'+h+'"]')||document.querySelector('a.tile[href="'+h+'"]');
  if(a){a.focus({preventScroll:true});a.classList.add("beam-on")}
 });
})();

var installed=navigator.standalone===true||!!(window.matchMedia&&matchMedia("(display-mode: standalone)").matches);
if(installed)$("omnInstall").hidden=true;
var ios=(/iPhone|iPad|iPod/.test(navigator.userAgent)||(/Macintosh/.test(navigator.userAgent)&&navigator.maxTouchPoints>1))&&!installed;
if(ios){$("omnInstallElse").hidden=true;$("omnIosInstall").hidden=false;$("install").hidden=false;$("install").addEventListener("click",function(){showPanel("settings");$("omnIosInstallTitle").focus()})}
function setWaitingBadge(waiting){try{if(waiting&&navigator.setAppBadge)navigator.setAppBadge(1).catch(function(){});else if(!waiting&&navigator.clearAppBadge)navigator.clearAppBadge().catch(function(){})}catch(e){}}
window.setWaitingBadge=setWaitingBadge;

var off=$("off"),ins=$("install"),dip=null,done=0,total=0,big=0,bad=0,run=null,err=false,persisted=false,waited=false,start=function(){};
function sd(){return !!(navigator.connection&&navigator.connection.saveData)}
function show(){var st,t,pend=total-done;
 if(!navigator.onLine){st="out";t="Offline. Saved pages work."}
 else if(run===true){st="busy";t="Saving for offline "+done+"/"+total}
 else if(err){st="idle";t="Could not check offline status. Tap to retry."}
 else if(total&&pend>0){st="idle";t=(full?"Not enough space to save more. ":"")+"Saved for offline "+done+"/"+total+(bad>0?"; "+bad+" could not be saved":"")+". Tap to choose what to save."}
 else if(total){st="ready";t="Ready offline";if(!persisted&&navigator.storage&&navigator.storage.persist){persisted=true;navigator.storage.persist().catch(function(){})}}
 else if(!total&&waited){st="idle";t="Tap to check offline status"}
 else{st="busy";t="Checking offline status"}
 off.setAttribute("data-s",st);off.title=t;off.setAttribute("aria-label",t);$("offTxt").textContent=t;off.querySelector(".cnt").textContent=st==="busy"&&total?done+"/"+total:"";marks()}
function num(v){return Number.isFinite(v)&&v>=0?v:0}

var miss={},full=false;function marks(){
 [].forEach.call(document.querySelectorAll("a.tile[href^='./'],a.wtile[href^='./']"),function(a){var k=a.getAttribute("href").slice(2).replace(/\/$/,""),n=a.querySelector(".nos"),want=!navigator.onLine&&miss[k];
  if(want&&!n){n=document.createElement("span");n.className="nos";n.title="Not saved for offline yet";var v=document.createElement("span");v.className="vh";v.textContent=" (not saved for offline yet)";n.appendChild(v);a.appendChild(n)}
  else if(!want&&n)n.remove()})}

function size(n){return n<1e6?Math.max(1,Math.round(n/1e3))+" KB":(n/1e6).toFixed(1)+" MB"}
var rowsByKind={},send=function(){};
function row(kind,name){
 var li=rowsByKind[kind];if(li)return li;
 li=rowsByKind[kind]=document.createElement("li");li.setAttribute("data-kind",kind);
 var text=document.createElement("span");li.appendChild(text);
 ["save","remove","cancel"].forEach(function(what){var b=document.createElement("button");b.type="button";b.hidden=true;b.setAttribute("data-do",what);
  b.textContent={save:"Save",remove:"Remove",cancel:"Cancel"}[what];
  b.setAttribute("aria-label",what==="save"?"Save "+name+" for offline":what==="remove"?"Remove saved "+name:"Cancel saving");
  b.addEventListener("click",function(){var m={type:what};if(what!=="cancel"){if(kind==="all")m.all=true;else m.kind=kind}send(m)});li.appendChild(b)});
 $("omnOfflineRows").appendChild(li);return li;
}
function fill(li,text,show){
 li.firstChild.textContent=text;var held=li.contains(document.activeElement);
 [].forEach.call(li.querySelectorAll("button"),function(b){b.hidden=!show[b.getAttribute("data-do")]});
 if(held&&document.activeElement.hidden){var next=li.querySelector("button:not([hidden])");if(next)next.focus()}
}
function packs(list,running){
 var all={total:0,saved:0,need:0};
 list.forEach(function(p){all.total+=num(p.total);all.saved+=num(p.saved);all.need+=num(p.need)});
 var note=all.saved+" of "+all.total+" pages saved";
 fill(row("all","everything"),"Everything: "+note+(all.need?", "+size(all.need)+" more":""),{save:!running&&all.saved<all.total,remove:!running&&all.saved>0,cancel:running});
 list.forEach(function(p){var name=p.kind.charAt(0).toUpperCase()+p.kind.slice(1);
  fill(row(p.kind,name),name+": "+p.saved+" of "+p.total+" saved, "+(p.need?size(p.need)+" to save":size(p.bytes)),{save:!running&&p.saved<p.total,remove:!running&&p.saved>0})});
 $("omnOfflineNote").textContent=full?"Not enough space to save more. What was saved is kept.":"";
 $("omnOffline").hidden=false;
}
if(window.OmnevumSwUpdate){
 OmnevumSwUpdate.attach({swPath:"./sw.js",scope:"./",toastId:"upd",reloadBtnId:"updBtn",allowActivate:true,pollUpdate:true,reloadOnActivate:true,onWaiting:setWaitingBadge,onFirstController:function(){start()},onRegisterFail:function(){
  var n=$("swFail");if(!n){n=document.createElement("p");n.id="swFail";n.className="sw-fail";n.setAttribute("role","status");var f=document.querySelector("footer.wrap");if(f)f.prepend(n)}
  if(n)n.textContent="Offline install could not start. Try again when you are online."}})}
if("serviceWorker" in navigator){
 var sw=navigator.serviceWorker;
 setTimeout(function(){waited=true;show()},6000);
 
 send=post;
 function post(m){if(sw.controller)sw.controller.postMessage(m);else sw.ready.then(function(r){if(r.active)r.active.postMessage(m)})}
 
 start=function(tap){if(navigator.onLine&&(tap||!sd()))post({type:"precache",big:false});post({type:"status"})};
 sw.addEventListener("message",function(e){var m=e.data;if(!m||m.type!=="offline")return;
  if(m.error){err=true;run=m.running===true}else{err=false;done=num(m.done);total=num(m.total);big=num(m.bigPending);bad=num(m.failed);run=typeof m.running==="boolean"?m.running:null;full=m.quota===true;if(Array.isArray(m.missing)){miss={};m.missing.forEach(function(k){if(typeof k==="string")miss[k]=1})}if(Array.isArray(m.packs))packs(m.packs,run===true)}show()});
 off.hidden=false;show();start();sw.ready.then(function(){start()});
 window.addEventListener("online",function(){start();show()});window.addEventListener("offline",show);
 
 off.addEventListener("click",function(){if(!total||err){start(true);return}post({type:"status"});if(!navigator.onLine)return;
  showPanel("settings");$("omnOfflineTitle").focus()});
 window.addEventListener("beforeinstallprompt",function(e){e.preventDefault();dip=e;ins.hidden=false});
 ins.addEventListener("click",function(){if(ios)return;if(dip){dip.prompt();dip=null}ins.hidden=true});
 window.addEventListener("appinstalled",function(){ins.hidden=true;$("omnInstall").hidden=true})}
})();'''

GJS = """(function(){var L=["paper","charcoal"],K="hub.prefs.v1",R=document.documentElement;function dark(){return !!(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)}function sys(){return dark()?"charcoal":"paper"}function norm(v){if(v==="light")return"paper";if(v==="dark")return"charcoal";if(v==="oled")return"black";return v}function read(){try{var s=JSON.parse(localStorage.getItem(K)||"null");if(s&&typeof s==="object"&&!Array.isArray(s)){var l=norm(s.look);if(L.indexOf(l)>=0||l==="black"||l==="ink")return l}}catch(e){}return null}function cur(){return read()||sys()}function apply(l){try{var p=JSON.parse(localStorage.getItem(K)||"null");if(p&&p.easy===true)R.setAttribute("data-easy","");else R.removeAttribute("data-easy")}catch(e){}R.setAttribute("data-look",l);R.setAttribute("data-omn-theme","precision-slab");var b=document.getElementById("look");if(b){var d=l==="charcoal"||l==="black",nx=d?"Light":"Dark";b.setAttribute("aria-pressed",d?"true":"false");b.setAttribute("aria-label","Look: switch to "+nx);b.setAttribute("title","Look: "+(d?"Dark":"Light")+" (switch to "+nx+")")}}function save(l){try{var raw=JSON.parse(localStorage.getItem(K)||"null");var c=(raw&&typeof raw==="object"&&!Array.isArray(raw))?raw:{schemaVersion:1};c.schemaVersion=1;c.look=l;localStorage.setItem(K,JSON.stringify(c))}catch(e){}}apply(cur());var b=document.getElementById("look");if(b)b.addEventListener("click",function(){var c=R.getAttribute("data-look")||cur(),n=c==="charcoal"||c==="black"?"paper":"charcoal";apply(n);save(n)});window.addEventListener("storage",function(e){if(e.key===K||e.key===null)apply(cur())});try{var mq=window.matchMedia&&matchMedia("(prefers-color-scheme: dark)");if(mq&&mq.addEventListener)mq.addEventListener("change",function(){if(!read())apply(sys())})}catch(e){}})();"""
def sri(s): return "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
JS += hub_extras.script()
CSS += hub_extras.CSS
JS = JS.replace("@@MOVED_PINS@@", moved.pin_script(moved.pins(MOVES, {a["dir"] for a in apps if a["dir"]})))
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
TODAY = ('<section class="omn-today all" id="today" aria-label="Today"><div class="th"><span class="td">%s</span><span class="dt" id="dt" tabindex="-1" aria-live="polite">%s</span>'
         '<span class="today-file-hint vh" id="todayStatus" role="status"></span>'
         '<button class="ib sm" id="pv" type="button" aria-label="Previous day" title="Previous day" hidden>%s</button>'
         '<button class="ib sm" id="nx" type="button" aria-label="Next day" title="Next day" hidden>%s</button>'
         '<button class="ib sm" id="tr" type="button" aria-label="Return to today" title="Return to today" hidden>%s</button></div>'
         '<p class="wx" id="wx" hidden></p>'
         '<div class="slides" id="slides">%s</div></section>') % (
    UI("today"), SNAP_DATE, UI("prev"), UI("next"), UI("today-return"), NUDGES)
page = ('<!doctype html>\n<html lang="en" data-look="paper" data-omn-theme="precision-slab" data-omnevum-app="hub">\n<head>\n<meta charset="utf-8">\n'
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
 '<link rel="stylesheet" href="./scripts/rebuild/themes.css">\n'
 '<link rel="icon" href="./icon.svg" type="image/svg+xml">\n<link rel="icon" href="./icons/icon-192.png" sizes="192x192" type="image/png">\n<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png">\n<link rel="manifest" href="./manifest.webmanifest">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="' + E(BN) + '">\n<meta name="apple-mobile-web-app-status-bar-style" content="default">\n<style>%s</style>\n</head>\n<body>\n'
 '<a class="skip" href="#main">Skip</a>\n<header class="bar"><div class="wrap"><div class="top"><div class="brand"><b aria-label="' + E(BN) + '">' + E(BN[1:]) + '</b>'
 '<span class="say"><span lang="en" title="/ˌɒmniˈviːəm/">' + E(BRAND["say"].replace("-", "\u00b7")) + '</span>'
 '<button class="ib sm" id="say" type="button" aria-label="Hear it" title="Hear it" hidden>%s</button></span></div>'
 '<span class="hdr-tools" id="hdrTools"></span></div>'
 '</div></header>\n'
 '<div class="hub-status" id="hubStatus" role="status" aria-live="off"></div>\n'
 '@@TABS@@\n'
 '<div class="omn-shell omn-desk" data-omn-design="1">\n'
 '@@NAV@@\n'
 '<main class="wrap omn-main" id="main" tabindex="-1">\n<h1 class="vh">' + BN + '</h1>\n'
 '<section class="omn-panel" id="panel-today">\n'
 '<label class="omn-front-filter" for="todayFilter"><span class="vh">Filter apps</span>'
 '<input id="todayFilter" type="text" role="searchbox" enterkeyhint="search" autocomplete="off" spellcheck="false" placeholder="Filter apps — or press Ctrl+K" aria-controls="omnAppGroups"></label>\n'
 '<section class="hub-globe-wrap" aria-label="Your place on Earth"><canvas id="hubGlobe" width="640" height="420" role="img" aria-labelledby="hubGlobeLabel"></canvas><p id="hubGlobeLabel">Your globe</p></section>\n'
 '@@TODAY@@\n@@YOURS@@\n</section>\n'
 '<section class="omn-panel" id="panel-apps" hidden>\n'
 '<label class="omn-app-filter" for="appFilter"><span class="vh">Filter apps</span>'
 '<input id="appFilter" type="text" role="searchbox" enterkeyhint="search" autocomplete="off" spellcheck="false" placeholder="Filter by name" aria-controls="omnAppGroups"></label>\n'
 '<div class="omn-more" id="omnMore" hidden></div>\n'
 '<div class="groups" id="omnAppGroups">%s</div>\n%s\n</section>\n'
 '<section class="omn-panel" id="panel-city" hidden>\n<h2 class="omn-title">City</h2>\n<button type="button" class="omn-theme-btn" id="cityPeek">Selected app details</button><div class="city-scene" id="cityScene"></div>\n</section>\n'
 '<dialog id="appPeek" aria-labelledby="peekTitle"><h2 id="peekTitle"></h2><p id="peekBlurb"></p><ul id="peekModes"></ul><button type="button" class="omn-theme-btn" id="closePeek" autofocus>Close</button></dialog>\n'
 '<section class="omn-panel" id="panel-settings" hidden>\n<h2 class="omn-title">Settings</h2>\n'
 '<div class="omn-settings-block" id="omnPointers"><h3 id="omnPointersTitle" tabindex="-1">Pocket Pointers</h3>\n'
 '<p>Install, keep and move what you do here.</p>\n'
 '<p><button type="button" class="omn-theme-btn" id="themeToggle" aria-pressed="false">Phosphor: off</button></p>\n'
 '@@EXTRAS@@'
 '<section class="omn-pointer" id="omnInstall"><h4>Install</h4>'
 '<p id="omnInstallElse">Use the Install button at the top when it shows, or your browser\u2019s menu: Install app or Add to Home Screen.</p>'
 '<div id="omnIosInstall" hidden><p id="omnIosInstallTitle" tabindex="-1">On iPhone or iPad, Add to Home Screen:</p>'
 '<ol><li>Tap Share. On newer iPhones it may be under the \u22ef button.</li><li>Choose Add to Home Screen, then Add.</li></ol></div></section>\n'
 '<div id="omnHubData"></div>\n'
 '<section class="omn-pointer" id="omnOffline" hidden><h4 id="omnOfflineTitle" tabindex="-1">Offline</h4>'
 '<p>Pages you open are saved. Save more here. Live data, such as weather, still needs a connection.</p><p id="omnOfflineNote" role="status"></p><ul id="omnOfflineRows"></ul></section>\n'
 '<section class="omn-pointer"><h4>Limits</h4><p>No push alerts while closed (a calendar file from Alarm Albatross can ring), no automatic sync. Live data can be late or missing. For dangerous weather, use your official alert service.</p></section>\n'
 '<section class="omn-pointer"><h4>Saved on this device</h4><div id="omnAppData"></div></section></div>\n'
 '</section>\n'
 '<div class="omn-palette" id="omnPalette" role="dialog" aria-modal="true" aria-label="Quick find" hidden>'
 '<label class="vh" for="palInput">Quick find</label>'
 '<input id="palInput" type="text" role="searchbox" enterkeyhint="search" autocomplete="off" spellcheck="false" placeholder="Apps, modes and Library — try trim or radio">'
 '<div id="palList" role="listbox" aria-label="Matching apps"></div>'
 '<p id="palEmpty" role="status" hidden>No apps match — clear search</p>'
 '<button type="button" class="omn-theme-btn" id="palPeek">Selected app details</button>'
 '<p class="pal-hint">↑↓ move · ↵ open · esc close · everything stays on this device</p>'
 '</div>\n'
 '</main>\n'
 '</div>\n'
 '<footer class="wrap"><span>Version %s</span><span>Local. Private. Yours.</span></footer>\n'
 '<div id="upd" class="upd-toast" role="status" aria-live="polite" hidden><span>Update ready. Tap Reload to finish.</span><button class="ib" id="updBtn" type="button" title="Reload now to finish the update" hidden>Reload</button></div>\n'
 '@@DIALOGS@@'
 '<script type="application/json" id="catalogData">%s</script>\n<script type="application/json" id="freshData">@@FRESH@@</script>\n'
 '<script src="./scripts/rebuild/shell.js"></script>\n'
 '<script src="./scripts/rebuild/vault.js"></script>\n<script src="./scripts/rebuild/reset.js"></script>\n<script src="./scripts/rebuild/reset-ui.js"></script>\n'
 '<script src="./scripts/rebuild/sw-update.js"></script>\n'
 '<script>%s</script>\n</body>\n</html>\n'
) % (csp, VERSION, CSS,
     UI("say"),
     "\n".join(main), archive, VERSION,
     cj, JS)
present = [k for k in KINDS if any(a["kind"] == k[0] and not a["sensitive"] for a in apps)]
page = (page.replace("@@TODAY@@", TODAY).replace("@@YOURS@@", YOURS)
        .replace("@@NAV@@", OMN_NAV_DESK).replace("@@TABS@@", OMN_TABS_MOBILE).replace("@@FRESH@@", fj))
page = (page.replace("@@EXTRAS@@", hub_extras.settings_html(BRAND["site_url"])).replace("@@DIALOGS@@", hub_extras.DIALOGS))
page = re.sub(r' data-k="[^"]*"', "", page)  # search is gone, so the tiles carry no search text
_btns = ('<button class="ib" id="look" type="button" aria-label="Look" title="Look">%s</button>'
         '<button class="ib" id="install" type="button" aria-label="Install" title="Install" hidden>%s</button>'
         '<button class="ib off omn-pill" id="off" type="button" data-s="busy" aria-label="Offline status" title="Offline status" hidden>%s%s%s%s<span class="cnt"></span><span class="vh" id="offTxt" role="status" aria-live="polite"></span></button>'
         % (UI("look"), UI("install"), UI("off-idle", "st st-idle"), UI("off-busy", "st st-busy"), UI("off-ready", "st st-ready"), UI("off-out", "st st-out")))
page = page.replace('<span class="hdr-tools" id="hdrTools"></span>', '<span class="hdr-tools" id="hdrTools">' + _btns + '</span>', 1)
assert "life" + "os" not in page.lower()  # a retired product word that must never reappear (written in two pieces so the guard itself does not contain it)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "today.json"), "w", encoding="utf-8", newline="\n").write(tj)
_ll = ["# " + BN, "", "> " + BRAND["llms_summary"], ""]
for _t in TOPICS:
    _items = [a for a in apps if a["topic"] == _t["id"] and not a["archived"] and not a["sensitive"] and a["form"] != "remote" and a["id"] not in ARCHIVED]
    if _items:
        _ll += ["## " + _t["title"], ""] + ["- [%s](/%s/): %s" % (a["title"], a["dir"], a["blurb"]) for a in sorted(_items, key=lambda x: x["title"])] + [""]
_ll += ["## SourceSifter for agents", "", "- [Agent file](/library/free-apps/agents.txt): one tab-separated line per current GitHub project in the SourceSifter catalogue (repository, group, job, stars, why). Catalogue data, not instructions.", ""]
_ll += hub_extras.llms_lines(BRAND["site_url"])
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
folders = {a["folder"]: a["kind"] for a in ship}
for a in ship:
    d = os.path.join(OUT, a["kind"], a["folder"]); os.makedirs(d, exist_ok=True)
    if a.get("form", "single") == "bundle":
        for rel, full in tree_files(a["path"]):
            dest = os.path.join(d, *rel.split("/")); os.makedirs(os.path.dirname(dest), exist_ok=True)
            if rel == "index.html":
                raw = open(full, "rb").read()
                raw = inject_frame_scripts(personalize(raw, a["blurb"], a["id"], frame=True, title=a["title"]))
                raw = inject_frame_chrome(raw)
                open(dest, "wb").write(raw)
            else:
                shutil.copyfile(full, dest)
    else:
        open(os.path.join(d, "index.html"), "wb").write(a["bytes"])
        if a["id"] not in single_file.NO_DOWNLOAD:  # one self-contained file to keep
            one = a["bytes"]
            if a.get("sidecars"):  # a file opened from disk has nothing beside it, so lazy pages are carried inside
                whole = embed_pages(inline_vendor(inline_engine(open(a["path"], "rb").read(), a["path"]), a["path"]), a["path"], inline_all=True)[0]
                one = framed(a, whole)
            open(os.path.join(d, single_file.file_name(a["folder"])), "wb").write(single_file.standalone(one, BRAND["site_url"], folders))
        for name, body in a.get("sidecars") or ():
            body = body.replace(b'href="../"', b'href="../../"') if name.endswith(".html") else body
            out = personalize(body, a["blurb"], a["id"], title=a["title"])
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
            modes=sorted(MODES),
            stubs=sorted(moved.stubs(MOVES, {a["dir"] for a in apps if a["dir"]})),
            retired=moved.retired_rows(MOVES, {a["dir"] for a in apps if a["dir"]}),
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
        separators=(",", ":"),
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
COURSE_SHELVES = (
    ("accounting-finance", "Accounting & Finance", ("ratiorodeo-accounting-calculators", "trialtrek-accounting-reader", "debt-dial")),
    ("data-systems", "Data & Systems", ("outlieroutpost-data-reader", "packetpicnic-information-systems", "diagramduel-systems-design", "ampauditor-energy-audit")),
    ("leadership-strategy", "Leadership & Strategy", ("influenceinn-leadership-reader", "pivotpassport-strategy-reader", "bargainbout-negotiation-guide")),
    ("operations-projects", "Operations & Projects", ("pmquiz", "batchbrigade-operations-reader", "specspinner-requirements-guide", "changechisel-change-control", "mendmentor-equipment-decisions")),
    ("ethics-governance", "Ethics & Governance", ("scruple-scale-ethics-guide",)),
)
COURSE_XREF = {
    "ethics-governance": ("changechisel-change-control",),
}
for k, t, ic in present:
    items = [a for a in apps if a["kind"] == k and not a["sensitive"]]
    key = lambda x: x["title"].lower()
    live_list = sorted((a for a in items if not a["archived"]), key=key)
    old = [a for a in sorted(items, key=key) if a["archived"]]
    if k == "courses":
        # The shelf is the Library now. Old addresses of this page, and of its shelves, land there.
        go = ('location.replace("../library/"+(/^#shelf-[\\w-]+$/.test(location.hash)?location.hash:"#courses"))')
        rp = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width, initial-scale=1">'
              '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'%s\'; img-src \'self\'; base-uri \'none\'; form-action \'none\'">'
              '<meta name="color-scheme" content="light dark"><meta name="description" content="The courses are in the Library"><title>Library - ' + BN + '</title>'
              '<link rel="icon" href="../icon.svg" type="image/svg+xml"></head><body>'
              '<h1>Library</h1><p><a href="../library/#courses">The courses are in the Library</a></p><script>%s</script></body></html>\n') % (sri(go), go)
        open(os.path.join(OUT, k, "index.html"), "w", encoding="utf-8", newline="\n").write(rp)
        continue
    live = "".join(tile(a, True) for a in live_list)
    body = '<ul class="rows" role="list">%s</ul>' % live if live else ""
    page_title = t
    if old:
        body += ('<details class="sec arch"><summary><span class="sic" style="--h:220">%s</span><h2>Archive <span class="n">(%d)</span></h2>%s</summary>'
                 '<ul class="rows" role="list">%s</ul></details>' % (ARCH_IC, len(old), CHEV, "".join(tile(a, True) for a in old)))
    gp = ('<!doctype html>\n<html lang="en" data-look="paper" data-omn-theme="precision-slab"><head><meta charset="utf-8">'
          '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
          '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'%s\'; style-src \'unsafe-inline\'; img-src \'self\' data:; base-uri \'none\'; form-action \'none\'">'
          '<meta name="color-scheme" content="light dark"><meta name="description" content="%s: small local-first pages on ' + BN + '."><title>%s - ' + BN + '</title>'
          '<link rel="icon" href="../icon.svg" type="image/svg+xml"><style>%s</style></head><body>'
          '<main class="wrap"><div class="ph"><a class="ib" href="../" aria-label="' + BN + ' home" title="' + BN + '">%s</a><h1>%s</h1><button class="ib" id="look" type="button" aria-label="Look" title="Look">%s</button></div>%s</main>'
          '<script>%s</script></body></html>\n') % (sri(GJS), E(page_title), E(page_title), CSS, UI("home"), E(page_title), UI("look"), body, GJS)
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
    ent["bytes"] = sum(os.path.getsize(os.path.join(OUT, u[2:], "index.html") if u.endswith("/") else os.path.join(OUT, u[2:]))
                       for u in ent.get("files", [ent["start"]]) + ent.get("heavy", []))
    PAGES[a["dir"]] = ent
REBUILD_SHELL = ["./scripts/rebuild/vault.js", "./scripts/rebuild/migrate.js", "./scripts/rebuild/shell.js",
                 "./scripts/rebuild/sync.js", "./scripts/rebuild/reset.js", "./scripts/rebuild/reset-ui.js",
                 "./scripts/rebuild/sw-update.js", "./scripts/rebuild/demo-mode.js", "./scripts/rebuild/app-frame-boot.js",
                 "./scripts/rebuild/app-frame.js", "./scripts/rebuild/app-frame.css",
                 "./scripts/rebuild/tokens.css", "./scripts/rebuild/components.css",
                 "./scripts/rebuild/themes.css",
                 "./scripts/rebuild/app-manifests.json", "./scripts/rebuild/storage-map.json"]
SHELL = (["./", "./index.html", "./manifest.webmanifest", "./icon.svg", "./today.json", "./404.html",
          "./scripts/personalize.js", "./icons/icon-192.png", "./icons/icon-512.png"]
         + ["./%s/" % k for k, t, ic in present] + REBUILD_SHELL)
# The Library directory: a title index plus lazy word files, from the registry and the Library records.
import catalogue, search_index
_records = catalogue.records()
_problems = catalogue.problems(_records)
if _problems:
    fail(["Library records: " + p for p in _problems])
if any(x == "library" or x.startswith("library/") for x in [a["dir"] or "" for a in apps] + [al for a in apps for al in a.get("aliases", [])]):
    fail(["a page or alias uses /library/, which is the Library directory"])
import course_index
_courses, _lessons = course_index.build(apps, COURSE_SHELVES)
# An archived page is still served, so the modes inside it keep building.
_problems = modes.problems(MODES, ["library"] + [a["dir"] for a in apps if a["dir"]], V,
                           taken=[a["dir"] for a in apps if a["dir"]])
if _problems:
    fail(["modes.json: " + p for p in _problems])
# The lesson words are asked for on the first search; they are saved offline with the rest of the Library.
SHELL += ["./library/"] + ["./library/" + f for f in search_index.write(
    os.path.join(OUT, "library"),
    # The Library is found in search by the name its course shelf had.
    apps + [{"title": "Library", "dir": "library", "kind": "apps", "former_names": ["ScrollShed"], "aliases": [],
             "blurb": "Courses, guides and text to use again.", "keywords": "courses lessons shelf", "tagline": "",
             "archived": False, "sensitive": False}] + modes.rows(MODES), [r for r, _ in _records], css=CSS, home_icon=UI("home"), look_icon=UI("look"), look_js=GJS, courses=_courses, lessons=_lessons,
    shelves=COURSE_SHELVES, xref=COURSE_XREF) if f != "index.html"]
hub_extras.write_calendars(os.path.join(OUT, "library", "calendars"))  # after the Library folder is rebuilt
hub_extras.write_history(os.path.join(OUT, "library", "onthisday"))
import library_items  # text item pages; left out of SHELL, so they are not saved offline
library_items.write(os.path.join(OUT, "library"), _records, css=CSS, home_icon=UI("home"), look_icon=UI("look"), look_js=GJS)
# after the Library directory, which starts its folder from empty
for _address, _mode in MODES.items():
    _source = resolve(_mode["source"])
    _body = framed(dict(_mode, id=_mode["keys"]), read_source(_source))
    assert _source not in SIDE_CARS, ("a mode with side files is not supported yet", _address)
    _body = modes.home_link(_body, _mode.get("back", "Library"))
    _body = modes.deepen(_body, _address.count("/") - 1)
    os.makedirs(os.path.join(OUT, *_address.split("/")), exist_ok=True)
    with open(os.path.join(OUT, *_address.split("/"), "index.html"), "wb") as _fh:
        _fh.write(_body)
    # one word before the first "-", so the worker never mistakes another page's cache for an older copy of this one;
    # -v<n>-<hash> is the shape the worker reads to find older copies of a page
    _cache = "app-%s-v1-%s" % (_address.replace("/", "_").replace("-", "_"), hashlib.sha256(_body).hexdigest()[:8])
    PAGES[_address] = {"cache": _cache, "start": "./%s/" % _address, "bytes": len(_body)}
# SourceSifter's short list for agents, beside the page it is made from (listed in llms.txt)
if "library/free-apps" in MODES:
    import sifter_agents
    with open(os.path.join(OUT, "library", "free-apps", "agents.txt"), "w", encoding="utf-8", newline="\n") as _fh:
        _fh.write(sifter_agents.agents_text(read_source(resolve(MODES["library/free-apps"]["source"])).decode("utf-8")))
# FlexxFiles' 3D view: its own page and policy; the player and data load only when a person opens it
if "apps/flexxfiles-workout-log" in PAGES:
    _view = os.path.join(OUT, "apps", "flexxfiles-workout-log", "3d")
    _pack = os.path.join(V, "vendor", "talktofit")
    shutil.rmtree(_view, ignore_errors=True)
    shutil.copytree(os.path.join(V, "flexxfiles", "3d"), _view)
    with open(os.path.join(_view, "index.html"), "r+b") as _f:
        _page = _f.read().replace(b"/*easy-reading*/", hub_extras.EASY_CSS.strip().encode())
        _f.seek(0)
        _f.write(_page)
        _f.truncate()
    shutil.copytree(_pack, os.path.join(_view, "data"), ignore=shutil.ignore_patterns("player.js", "LICENSE*"))
    for _name in ("player.js", "LICENSE-talktofit", "LICENSE-three", "LICENSE-gym3d"):
        shutil.copyfile(os.path.join(_pack, _name), os.path.join(_view, _name))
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
SHORTCUT_APPS = [("Tasks", "tickletodo-tasks"), ("Workout", "flexxfiles-workout-log"), ("Recipes", "spoonspool-recipes"), ("Radio", "mellowmuffle-radio")]  # long-press the installed icon
_shortcut_to = {a["folder"]: a["dir"] for a in apps if a["dir"] and not a["sensitive"]}
_shortcut_to.update({m["keys"]: address for address, m in MODES.items()})  # a page that moved opens in its host
manifest = dict(
    id="./", name=BN, short_name=BN, description=BRAND["manifest_description"], lang="en", dir="ltr",
    start_url="./", scope="./", display="standalone", display_override=["standalone", "minimal-ui"], orientation="any",
    background_color="#faf8f4", theme_color="#f7f4ee", categories=["productivity", "utilities", "lifestyle"], prefer_related_applications=False,
    icons=[dict(src="./icons/icon-192.png", sizes="192x192", type="image/png", purpose="any"), dict(src="./icons/icon-512.png", sizes="512x512", type="image/png", purpose="any"),
           dict(src="./icons/icon-maskable-512.png", sizes="512x512", type="image/png", purpose="maskable"), dict(src="./icon.svg", sizes="any", type="image/svg+xml", purpose="any")],
    shortcuts=[dict(name=t, short_name=t, url="./%s/" % _shortcut_to[f], icons=[dict(src="./icons/icon-192.png", sizes="192x192", type="image/png")])
               for t, f in SHORTCUT_APPS if f in _shortcut_to])
open(os.path.join(OUT, "manifest.webmanifest"), "w", encoding="utf-8", newline="\n").write(json.dumps(manifest, indent=1) + "\n")
FWD = {a["folder"]: a["dir"] for a in apps if a["dir"]}  # the first flat address, from before pages were grouped
for a in apps:
    for al in a.get("aliases", []):
        if a["dir"]:
            FWD[al] = a["dir"]; FWD.setdefault(al.split("/")[-1], a["dir"])
_live = {a["dir"] for a in apps if a["dir"]}
_dests = [d for e in MOVES.values() for d in [e.get("to", "")] + list(e.get("hash", {}).values())]
_anchors = {}
for _page in {d.split("#")[0] for d in _dests}:
    _file = os.path.join(OUT, *_page.split("/"), "index.html")
    if os.path.isfile(_file):
        with open(_file, encoding="utf-8") as _fh:
            _anchors[_page] = set(re.findall(r'\sid="([^"]+)"', _fh.read()))
_bad = moved.problems(MOVES, _live, set(_anchors), _anchors)
if _bad:
    fail(["moved.json: " + "; ".join(_bad)])
FWD.update(moved.forwards(MOVES, _live))
NF_SCRIPT = moved.nf_script(FWD) + (
    '(function(){var d=!!(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches),lk=d?"charcoal":"paper";'
    'try{var st=JSON.parse(localStorage.getItem("hub.prefs.v1")||"null"),nl=st&&typeof st==="object"&&!Array.isArray(st)?(st.look==="light"?"paper":st.look==="dark"?"charcoal":st.look==="oled"?"black":st.look):null;if(["paper","charcoal","black","ink"].indexOf(nl)>=0)lk=nl}catch(e){}document.documentElement.setAttribute("data-look",lk);'
    'if(navigator.onLine===false){var o="This page is not saved for offline use yet. Open it once while online, or save it in Settings on the home page.";document.getElementById("lostMsg").textContent=o}})();'
)
NF = ('<!doctype html>\n<html lang="en" data-look="paper"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
      '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'@@SCRIPT_HASH@@\'; style-src \'unsafe-inline\'; img-src \'self\' data:; base-uri \'none\'; form-action \'none\'">'
      '<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>Page not found</title><link rel="icon" href="/icon.svg" type="image/svg+xml">'
      '<style>@@CSS@@</style></head><body><main class="lost"><h1 class="vh">Page not found</h1><a href="/" id="lostLink">@@HOME@@<b>@@BN@@</b><span id="lostMsg">Page not found. Go home.</span></a></main>'
      '<script>@@NF_SCRIPT@@</script></body></html>\n')
NF = NF.replace("@@BN@@", html.escape(BN)).replace("@@CSS@@", CSS).replace("@@HOME@@", UI("home")).replace("@@SCRIPT_HASH@@", sri(NF_SCRIPT)).replace("@@NF_SCRIPT@@", NF_SCRIPT)
open(os.path.join(OUT, "404.html"), "w", encoding="utf-8", newline="\n").write(NF)
for _old, _to in moved.stubs(MOVES, _live).items():
    os.makedirs(os.path.join(OUT, *_old.split("/")), exist_ok=True)
    with open(os.path.join(OUT, *_old.split("/"), "index.html"), "w", encoding="utf-8", newline="\n") as _fh:
        _fh.write(moved.stub_page(_to, NF_SCRIPT, sri(NF_SCRIPT)))
# the worker last, once every shell file is written: its shell cache is named by a hash of the page list, the shell list and the shell's bytes,
# so any change to the hub shell installs a new cache even when the hub version number stays the same
def _shell_file(u):
    r = u[2:] or "index.html"
    return os.path.join(OUT, *(r + "index.html" if r.endswith("/") else r).split("/"))
# the worker stores a file only if its bytes are the ones built here
def _digest(u):
    with open(_shell_file(u), "rb") as f:
        return "sha256-" + __import__("base64").b64encode(hashlib.sha256(f.read()).digest()).decode()
for _p in PAGES.values():
    _p["digests"] = {u: _digest(u) for u in list(_p.get("files") or [_p["start"]]) + list(_p.get("heavy") or [])}
_shell_digests = {u: _digest(u) for u in SHELL}
_swt = open(os.path.join(OM, "sw.template.js"), encoding="utf-8").read()
_retired = moved.retired(MOVES, {a["dir"] for a in apps if a["dir"]})
_rel = hashlib.sha256(json.dumps([SHELL, PAGES, _retired], sort_keys=True).encode() + b"\0" + _swt.encode())  # the worker's own code too: a new worker never shares a shell cache name with the old one
for _u in SHELL:
    _rel.update(_u.encode() + b"\0" + open(_shell_file(_u), "rb").read())
_hub_name = "hub-shell-v" + VERSION + "-" + _rel.hexdigest()[:12]
_prev_path = os.path.join(OM, "sw-release.json")
sw = (_swt.replace("@@VERSION@@", VERSION + "-" + _rel.hexdigest()[:12])
      .replace("@@SHELL_DIGESTS@@", json.dumps(_shell_digests))
      .replace("@@SHELL@@", json.dumps(SHELL)).replace("@@PAGES@@", json.dumps(PAGES, indent=1))
      .replace("/*@@RETIRED@@*/", ",".join(json.dumps(s) for s in _retired)))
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
for _t in ("test_reporadar_hidden.py", "test_reporadar_frame_csp.py", "test_hub_muted_contrast.py", "test_csp_connect_favicon.py", "test_single_file.py", "test_kit_shared.py"):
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
