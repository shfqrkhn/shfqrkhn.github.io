"""Stage 0 inventory: routes, aliases, manifest, worker cache names, and storage keys.
Run after a successful build: python3 builder/stage0_inventory.py
Writes docs/stage0-inventory.json (machine-readable baseline). Standard library only."""
import hashlib, json, os, re, subprocess, sys

OM = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(OM)
OUT = os.path.join(HOME, "site")
sys.path.insert(0, OM)
from paths import HOME as _HOME  # noqa: E402

assert _HOME == HOME


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=HOME, capture_output=True, text=True, check=False)


def scan_storage_keys():
    keys = set()
    idb = set()
    pat_ls = re.compile(r"""localStorage\.(?:get|set|remove)Item\(\s*['"]([^'"]+)['"]""")
    pat_idb = re.compile(r"""indexedDB\.open\(\s*['"]([^'"]+)['"]""")
    pat_dex = re.compile(r"""new\s+Dexie\(\s*['"]([^'"]+)['"]""")
    pat_db = re.compile(r"""dbName\s*:\s*['"]([^'"]+)['"]""")
    for root, _, files in os.walk(os.path.join(HOME, "sources")):
        for fn in files:
            if not fn.endswith((".html", ".js", ".md")):
                continue
            text = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
            for p in (pat_ls,):
                keys.update(p.findall(text))
            for p in (pat_idb, pat_dex, pat_db):
                idb.update(p.findall(text))
    hub = open(os.path.join(OUT, "index.html"), encoding="utf-8", errors="replace").read()
    keys.update(pat_ls.findall(hub))
    keys = {k for k in keys if not k.startswith("${") and " " not in k}
    idb = {n for n in idb if " " not in n}
    return sorted(keys), sorted(idb)


def routes_and_aliases():
    reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))
    routes = []
    aliases = []
    for p in reg.get("pages", []):
        slug = p.get("slug")
        kind = p.get("kind")
        if not slug or not kind:
            continue
        routes.append({"id": p["id"], "address": "/%s/%s/" % (kind, slug), "form": p.get("form", "single")})
        for a in p.get("aliases", []) or []:
            aliases.append({"from": "/%s/" % a.strip("/"), "to": "/%s/%s/" % (kind, slug)})
    body = open(os.path.join(OUT, "404.html"), encoding="utf-8").read()
    fwd = json.loads(re.search(r"var m=(\{.*?\}),h=", body, re.S).group(1))
    forward = [{"from": "/" + k.strip("/") + "/", "to": "/" + v.strip("/") + "/"} for k, v in fwd.items() if "/" in k and k != v]
    return routes, aliases, forward


def worker_caches():
    sw = open(os.path.join(OUT, "sw.js"), encoding="utf-8").read()
    hub = re.search(r'const HUB = "([^"]+)"', sw)
    if not hub:
        sys.exit("sw.js: missing HUB cache name")
    start = sw.index("const PAGES = ") + len("const PAGES = ")
    pages = json.loads(sw[start : sw.index(";\nconst KEEP", start)])
    caches = [hub.group(1)] + sorted({v["cache"] for v in pages.values() if isinstance(v, dict) and v.get("cache")})
    return caches, len(pages)


def manifest_snapshot():
    mf = json.load(open(os.path.join(OUT, "manifest.webmanifest"), encoding="utf-8"))
    return {
        "id": mf.get("id"),
        "name": mf.get("name"),
        "start_url": mf.get("start_url"),
        "scope": mf.get("scope"),
        "display": mf.get("display"),
    }


def hub_record():
    page = open(os.path.join(OUT, "index.html"), "rb").read()
    cat = json.loads(
        re.search(r'id="catalogData">(.*?)</script>', page.decode("utf-8"), re.S).group(1).replace("<\\/", "</")
    )
    fw_path = os.path.join(HOME, "docs", "FRAMEWORK.md")
    inv = re.search(r"Inventory fingerprint `([0-9a-f]+)`", open(fw_path, encoding="utf-8").read()) if os.path.isfile(fw_path) else None
    return {
        "hub_version": cat.get("version"),
        "hub_sha256": hashlib.sha256(page).hexdigest(),
        "inventory_fingerprint": inv.group(1) if inv else None,
    }


def main():
    if not os.path.isdir(OUT):
        print("FAILED: run builder/build.py first"); sys.exit(1)
    head = git("rev-parse", "HEAD").stdout.strip()
    tree = git("rev-parse", "HEAD^{tree}").stdout.strip()
    ls, idb = scan_storage_keys()
    routes, aliases, forward = routes_and_aliases()
    caches, n_pages = worker_caches()
    hub_info = hub_record()
    doc = {
        "stage": "0",
        "recorded_from_commit": head,
        "recorded_from_tree": tree,
        "production_url": "https://shfqrkhn.github.io/",
        "hub": hub_info,
        "manifest": manifest_snapshot(),
        "worker": {
            "hub_shell_cache": caches[0],
            "page_cache_count": n_pages,
            "cache_names_sample": caches[:5],
            "cache_name_pattern": "hub-shell-v* and app-<slug>-v<version>-<hash8>",
        },
        "routes_live_count": len(routes),
        "routes": routes,
        "aliases_registry": aliases,
        "forward_404": forward,
        "local_storage_keys": ls,
        "indexed_db_names": idb,
        "hub_local_storage_keys": ["hub.prefs.v1", "hub.today.v1"],
    }
    out = os.path.join(HOME, "docs", "stage0-inventory.json")
    json.dump(doc, open(out, "w", encoding="utf-8"), indent=2, sort_keys=True)
    json.dump(doc, sys.stdout, indent=2, sort_keys=True)
    print("\nWrote %s" % out, file=sys.stderr)


if __name__ == "__main__":
    main()