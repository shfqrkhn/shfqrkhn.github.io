"""Consistency check for the site. Standard library only. Run from anywhere: python site/scripts/check_site.py

Layout: /<kind>/<page>/index.html, one folder per page, grouped by kind (apps, tools, games, guides, recipes, courses, references).
The catalog inside index.html is the single list of pages; this check makes the files, the worker and the catalog agree.
"""
import hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_FILES = {"index.html", "404.html", "sw.js", "manifest.webmanifest", "icon.svg", "today.json", "robots.txt", "sitemap.xml", "llms.txt", "LICENSE", "README.md", ".gitignore", ".gitattributes", ".nojekyll"}
ROOT_DIRS = {"docs", "scripts", "content", "templates", "icons", "library", ".github"}
errors = []


def fail(msg):
    errors.append(msg)


page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
m = re.search(r'id="catalogData">(.*?)</script>', page, re.S)
if not m:
    print("FAIL the hub has no catalog (id=catalogData)"); sys.exit(1)
catalog = json.loads(m.group(1).replace("<\\/", "</"))
_reg_path = os.path.join(ROOT, "..", "builder", "registry.json")
STANDALONE_PINNED = set()
if os.path.isfile(_reg_path):
    _reg = json.load(open(_reg_path, encoding="utf-8"))
    STANDALONE_PINNED = {p["id"] for p in _reg["pages"] if p.get("standalone_sha256")}  # sealed byte-pinned builds keep their own navigation
sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
_start = sw.index("const PAGES = ") + len("const PAGES = ")
_end = sw.index(";\nconst KEEP", _start)
_pages = json.loads(sw[_start:_end])
sw_keys = set(_pages.keys())  # the worker's page table is plain JSON
_heavy_ok = {k: {f.rstrip("/").split("/")[-1] for f in v.get("heavy") or []} for k, v in _pages.items() if isinstance(v, dict)}

def _is_3d_view(top):
    """The viewer, the player, three licences and data/: ids and packed 3D files, no other kind of file anywhere."""
    if set(os.listdir(top)) != {"index.html", "viewer.js", "player.js", "LICENSE-talktofit", "LICENSE-three", "LICENSE-gym3d", "data"}:
        return False
    data = os.path.join(top, "data")
    return set(os.listdir(data)) == {"exercises.json", "clips", "rigs", "equipment", "skins"} and all(
        f.endswith((".json", ".bin.gz", ".jpg")) for _, _, files in os.walk(data) for f in files)

expected = {}  # kind -> set of page folders
SOFT_FILE = 25_000_000       # soft target; never fail
WARN_FILE = 50_000_000       # warn at 50 MB per file
FAIL_FILE = 100_000_000      # fail at 100 MB (GitHub push limit)
WARN_SITE = 900_000_000      # warn at 900 MB
FAIL_SITE = 1_000_000_000    # fail at 1 GB
JUSTIFY_SIZE = " (state measured size and reason in the PR)"


def tree_hash(d):
    """Same algorithm as the builder: sha256 over 'path NUL file-sha256' lines, sorted by path."""
    items = []
    for dp, dn, fn in os.walk(d):
        dn[:] = [x for x in dn if x not in (".git", "__pycache__", "node_modules")]
        for f in fn:
            full = os.path.join(dp, f); items.append((os.path.relpath(full, d).replace(os.sep, "/"), full))
    h = hashlib.sha256()
    for rel, full in sorted(items):
        h.update((rel + chr(0) + hashlib.sha256(open(full, "rb").read()).hexdigest() + chr(10)).encode())
    return h.hexdigest(), sum(os.path.getsize(f) for _, f in items)


for a in catalog["apps"]:
    form = a.get("form", "single")
    if form == "remote":
        if not a["address"].startswith("https://"):
            fail("remote page must use https: " + a["id"])
        continue
    rel = a["address"].removeprefix("./").rstrip("/")
    kind, _, folder = rel.partition("/")
    if a.get("sensitive"):
        if os.path.exists(os.path.join(ROOT, rel)):
            fail("private page is published: " + rel)
        continue
    expected.setdefault(kind, set()).add(folder)
    path = os.path.join(ROOT, rel, "index.html")
    if not os.path.isfile(path):
        fail("missing " + rel + "/index.html")
        continue
    data = open(path, "rb").read()
    if form == "bundle":
        h, size = tree_hash(os.path.join(ROOT, rel))
        if h != a["sha256"] or size != a["size"]:
            fail("bundle differs from catalog: " + rel)
    else:
        if hashlib.sha256(data).hexdigest() != a["sha256"]:
            fail("hash differs from catalog: " + rel)
        if len(data) != a["size"]:
            fail("size differs from catalog: " + rel)
        extra = set(os.listdir(os.path.join(ROOT, rel))) - {"index.html", folder + ".html"} - _heavy_ok.get(rel, set())  # folder.html is the single-file download
        # a page built inside this one (builder/modes.json) is its own folder, holding nothing else
        extra -= {m.rsplit("/", 1)[1] for m in catalog.get("modes") or [] if m.rsplit("/", 1)[0] == rel
                  and os.listdir(os.path.join(ROOT, m)) == ["index.html"]}
        # FlexxFiles' 3D view (builder/make_talktofit.py, copied by build.py) is allowed only with exactly these entries
        if rel == "apps/flexxfiles-workout-log" and "3d" in extra and _is_3d_view(os.path.join(ROOT, rel, "3d")):
            extra.discard("3d")
        if extra:
            fail(rel + " has extra files: " + ", ".join(sorted(extra)))
    if not a.get("own_pwa") and rel not in sw_keys:
        fail("not in sw.js: " + rel)
    if b'href="../../"' not in data and a.get("id") not in STANDALONE_PINNED:
        fail("no home link two levels up: " + rel)

total = 0
for dp, dn, fn in os.walk(ROOT):
    for x in dn + fn:
        if x == ".git":
            fail("a .git entry inside the site would be published and is invisible to the other gates: " + os.path.relpath(os.path.join(dp, x), ROOT))
    dn[:] = [x for x in dn if x != ".git"]
    for f in fn:
        n = os.path.getsize(os.path.join(dp, f)); total += n
        rel = os.path.relpath(os.path.join(dp, f), ROOT)
        if n > FAIL_FILE:
            fail("file over %d MB: %s" % (FAIL_FILE // 1_000_000, rel))
        elif n > WARN_FILE:
            print("WARN file is %d MB, over the %d MB target: %s%s" % (n // 1_000_000, WARN_FILE // 1_000_000, rel, JUSTIFY_SIZE))
        elif n > SOFT_FILE:
            print("WARN file is %d MB, over the %d MB soft target: %s%s" % (n // 1_000_000, SOFT_FILE // 1_000_000, rel, JUSTIFY_SIZE))
if total > FAIL_SITE:
    fail("site is %d MB, over the %d MB hard limit" % (total // 1_000_000, FAIL_SITE // 1_000_000))
elif total > WARN_SITE:
    print("WARN site is %d MB, over the %d MB target%s" % (total // 1_000_000, WARN_SITE // 1_000_000, JUSTIFY_SIZE))

for stale in sw_keys - {k + "/" + f for k, v in expected.items() for f in v} - set(catalog.get("modes") or []):
    fail("sw.js lists a page that does not exist: " + stale)

stubs = catalog.get("stubs") or []  # forwarding pages left at a retired address
for name in sorted(os.listdir(ROOT)):
    full = os.path.join(ROOT, name)
    if os.path.isdir(full):
        if name in expected:
            allowed = expected[name] | {"index.html"} | {s.split("/")[1] for s in stubs if s.split("/")[0] == name}
            for sub in sorted(os.listdir(full)):
                if sub not in allowed:
                    fail("unlisted entry in " + name + "/: " + sub)
            if not os.path.isfile(os.path.join(full, "index.html")):
                fail("missing group page " + name + "/index.html")
        elif any(s.split("/")[0] == name for s in stubs):  # a kind with no live page left, kept only for its forwarding pages
            for sub in sorted(os.listdir(full)):
                if name + "/" + sub not in stubs:
                    fail("unlisted entry in " + name + "/: " + sub)
        elif name not in ROOT_DIRS:
            fail("unlisted folder at root: " + name)
    elif name not in ROOT_FILES:
        fail("unexpected file at root: " + name)

# ROOT is the published tree, so ".github" and "templates" are normally absent and their scan is a no-op kept as a guard if one ever appears there.
REBUILD_SCRIPTS = (
    "scripts/rebuild/vault.js",
    "scripts/rebuild/migrate.js",
    "scripts/rebuild/shell.js",
    "scripts/rebuild/sync.js",
    "scripts/rebuild/reset.js",
    "scripts/rebuild/reset-ui.js",
    "scripts/rebuild/sw-update.js",
    "scripts/rebuild/demo-mode.js",
    "scripts/rebuild/app-frame-boot.js",
    "scripts/rebuild/app-frame.js",
    "scripts/rebuild/app-frame.css",
    "scripts/rebuild/tokens.css",
    "scripts/rebuild/components.css",
    "scripts/rebuild/themes.css",
    "scripts/rebuild/app-manifests.json",
    "scripts/rebuild/storage-map.json",
)
WEB_OK = {"scripts/personalize.js", "scripts/check_storage_map.py", "scripts/test_reset.py"} | set(REBUILD_SCRIPTS)
for _d in ("docs", "scripts", "content", "templates", "icons", ".github"):
    for dp, dn, fn in os.walk(os.path.join(ROOT, _d)):
        for f in fn:
            rel = os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/")
            if os.path.splitext(f)[1].lower() in (".html", ".htm", ".xhtml", ".xht", ".shtml", ".xml", ".xsl", ".xslt", ".mht", ".mhtml", ".js", ".mjs", ".cjs", ".svg", ".svgz") and rel not in WEB_OK:
                fail("page or script file in a folder the page gate does not check: " + rel)
            if os.path.splitext(f)[1].lower() in (".zip", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".tar", ".docx", ".xlsx", ".pptx", ".pdf", ".db", ".sqlite", ".sqlite3", ".zst", ".lz4", ".cab", ".iso", ".dmg", ".jar", ".war", ".apk", ".epub", ".odt", ".ods", ".odp", ".rtf", ".mdb", ".parquet"):
                fail("compressed or document file the privacy gate cannot read: " + rel)
if subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "check_privacy.py")]).returncode:
    fail("privacy gate failed")

HUB_SHELL_BUDGET = 300_000
TODAY_JSON_BUDGET = 170_000
HUB_SHELL_PATHS = [
    "index.html",
    "scripts/personalize.js",
    "scripts/rebuild/tokens.css",
    "scripts/rebuild/components.css",
    "scripts/rebuild/themes.css",
    "scripts/rebuild/shell.js",
    "scripts/rebuild/vault.js",
    "scripts/rebuild/migrate.js",
    "scripts/rebuild/reset.js",
    "scripts/rebuild/reset-ui.js",
    "scripts/rebuild/sw-update.js",
    "scripts/rebuild/app-manifests.json",
    "scripts/rebuild/storage-map.json",
]
shell_total = 0
for rel in HUB_SHELL_PATHS:
    path = os.path.join(ROOT, *rel.split("/"))
    if not os.path.isfile(path):
        fail("hub shell budget missing " + rel)
        continue
    shell_total += os.path.getsize(path)
if shell_total > HUB_SHELL_BUDGET:
    fail("hub shell assets %d bytes exceed %d" % (shell_total, HUB_SHELL_BUDGET))
today_path = os.path.join(ROOT, "today.json")
if not os.path.isfile(today_path):
    fail("hub budget missing today.json")
elif os.path.getsize(today_path) > TODAY_JSON_BUDGET:
    fail("today.json %d bytes exceed %d" % (os.path.getsize(today_path), TODAY_JSON_BUDGET))

if errors:
    print("\n".join("FAIL " + e for e in errors))
    sys.exit(1)
pages = sum(len(v) for v in expected.values()); remote = sum(1 for a in catalog["apps"] if a.get("form") == "remote")
print("OK %d pages in %d groups (%d remote), %d private, catalog and worker agree" % (pages, len(expected), remote, sum(1 for a in catalog["apps"] if a.get("sensitive"))))
