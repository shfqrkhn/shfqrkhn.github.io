"""Gate: storage keys in app sources must appear in storage-map.json. Run from site/."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
MAP_PATH = os.path.join(ROOT, "scripts", "rebuild", "storage-map.json")
APPS = os.path.join(REPO, "sources", "apps")
LS_RE = re.compile(r"""(?:localStorage|sessionStorage)\.(?:getItem|setItem|removeItem)\(\s*(?:'([^']+)'|"([^"]+)")""")
IDB_RE = re.compile(r"""indexedDB\.open\(\s*(?:'([^']+)'|"([^"]+)")""")
NAME = r"""\(\s*(?:'([^']+)'|"([^"]+)"|`([^`$]+)`)"""
OPFS_RE = re.compile(r"getDirectoryHandle" + NAME)
DEXIE_RE = re.compile(r"new\s+Dexie" + NAME)
STORAGE_CONST_RE = re.compile(
    r"""(?:STORAGE_KEY|SORT_STORAGE_KEY|VIEW_STORAGE_KEY|DRAWERS_STORAGE_KEY|BACKUP_KEY|SAFETY_KEY|FOCUS_KEY|FOCUS_MIN_KEY|FOCUS_TONE_KEY|legacyStorage|legacyLkg|legacyRollback|legacyDelete|legacyDiag|fallbackKey|legacyMirrorDb)\s*:\s*['"]([^'"]+)['"]"""
)
SKIP = re.compile(r"^(\$\{|http|https:|//|THREE\.|Nothing was|<|\s)")

def load_map():
    return json.load(open(MAP_PATH, encoding="utf-8"))


def ns_for_key(m, key):
    if not key or SKIP.search(key):
        return "skip"
    if key.startswith("idb:"):
        name = key[4:]
        for row in m.get("indexedDB", []):
            if row.get("dbName") == name:
                return row.get("namespace")
        return None
    if key in m.get("exactKeys", {}):
        return m["exactKeys"][key]
    for p in m.get("prefixRules", []):
        if key.startswith(p["prefix"]):
            return p["namespace"]
    for p in m.get("patternKeys", []):
        if re.match(p["pattern"], key):
            return p["namespace"]
    for pre in m.get("courseLocalPrefixes", []):
        if key == pre or key.startswith(pre + "."):
            return pre
    if key in (m.get("sessionKeys") or {}):
        return m["sessionKeys"][key]
    if key.startswith("hub.") or key.startswith("omnevum."):
        return "hub"
    return None


def unmapped_names(text, m):
    """Literal origin-private folder and Dexie database names that the map does not list.
    Names passed in variables are invisible here: add those rows by hand after reading each caller."""
    folders = {r["dir"] for r in m.get("opfs", [])}
    databases = {r["dbName"] for r in m.get("indexedDB", []) + m.get("rescueDatabases", [])}
    found = []
    for rx, kind, known in ((OPFS_RE, "opfs", folders), (DEXIE_RE, "dexie", databases)):
        for hit in rx.finditer(text):
            name = next(g for g in hit.groups() if g)
            if name not in known:
                found.append(kind + ":" + name)
    return found


def collect_keys():
    keys = set()
    for fn in os.listdir(APPS):
        if not fn.endswith(".html"):
            continue
        text = open(os.path.join(APPS, fn), encoding="utf-8", errors="replace").read()
        for m in LS_RE.finditer(text):
            k = m.group(1) or m.group(2)
            if k and len(k) < 96 and " " not in k and not SKIP.search(k):
                keys.add(k)
        for m in IDB_RE.finditer(text):
            k = m.group(1) or m.group(2)
            if k:
                keys.add("idb:" + k)
        for m in STORAGE_CONST_RE.finditer(text):
            k = m.group(1)
            if k:
                keys.add(k)
    return keys


def name_gaps(m):
    bad = set()
    for fn in os.listdir(APPS):
        if fn.endswith(".html"):
            bad.update(unmapped_names(open(os.path.join(APPS, fn), encoding="utf-8", errors="replace").read(), m))
    return sorted(bad)


def reader_gaps(m):
    """Every built study reader's own keys must map to that reader, or a restore drops them."""
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, "*", "*", "index.html"))):
        text = open(path, encoding="utf-8", errors="replace").read()
        base = re.search(r'<template data-kd="base">(.*?)</template>', text, re.S)
        app = re.search(r'data-omnevum-app="([^"]+)"', text)
        if not base or not app:
            continue
        key = json.loads(base.group(1))["meta"]["id"]
        bad += [key + s for s in (".progress", ".progress.damaged", ".look")
                if ns_for_key(m, key + s) != app.group(1)]
    return bad


def main():
    if not os.path.isfile(MAP_PATH):
        print("FAIL missing storage-map.json"); sys.exit(1)
    m = load_map()
    bad = [k for k in sorted(collect_keys()) if ns_for_key(m, k) is None] + reader_gaps(m) + name_gaps(m)
    if bad:
        print("FAIL storage-map: keys used in apps but not mapped:")
        for k in bad[:40]:
            print("  " + k)
        sys.exit(1)
    print("storage-map gate: OK")


if __name__ == "__main__":
    main()