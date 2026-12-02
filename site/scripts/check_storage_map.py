"""Gate: storage keys in app sources must appear in storage-map.json. Run from site/."""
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


def main():
    if not os.path.isfile(MAP_PATH):
        print("FAIL missing storage-map.json"); sys.exit(1)
    m = load_map()
    bad = [k for k in sorted(collect_keys()) if ns_for_key(m, k) is None]
    if bad:
        print("FAIL storage-map: keys used in apps but not mapped:")
        for k in bad[:40]:
            print("  " + k)
        sys.exit(1)
    print("storage-map gate: OK")


if __name__ == "__main__":
    main()