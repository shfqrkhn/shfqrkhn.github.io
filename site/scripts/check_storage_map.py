"""Warn when app sources declare storage keys not listed in sources/rebuild/storage-map.json."""
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAP_PATH = os.path.join(HOME, "sources", "rebuild", "storage-map.json")
NAMED_KEY = re.compile(
    r"(?:const|var|let)\s+(\w*KEY\w*)\s*=\s*['\"]([a-zA-Z0-9_.:@-]+)['\"]",
    re.I,
)
LS_KEY = re.compile(r"localStorage\.(?:getItem|setItem|removeItem)\s*\(\s*['\"]([^'\"]+)['\"]")
HUB_ONLY = frozenset({"hub.prefs.v1", "hub.yours.v1", "hub.today.v1"})


def prefix_covered(key, data):
    for rule in data.get("prefixRules") or []:
        p = rule.get("prefix") or ""
        if p and key.startswith(p):
            return True
    if key in (data.get("exactKeys") or {}):
        return True
    return False


def storage_like(key):
    return "." in key or key.endswith("v1") or ":" in key or key.startswith("omn.")


def scan_file(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    found = set()
    for m in NAMED_KEY.finditer(text):
        found.add(m.group(2))
    for m in LS_KEY.finditer(text):
        found.add(m.group(1))
    return found


def main():
    if not os.path.isfile(MAP_PATH):
        print("storage map gate: skip (no storage-map.json)")
        return 0
    data = json.load(open(MAP_PATH, encoding="utf-8"))
    warns = []
    apps = os.path.join(HOME, "sources", "apps")
    for name in sorted(os.listdir(apps)):
        if not name.endswith(".html"):
            continue
        path = os.path.join(apps, name)
        for key in scan_file(path):
            if not storage_like(key) or key in HUB_ONLY:
                continue
            if prefix_covered(key, data):
                continue
            warns.append("%s: storage key %r not in storage-map.json" % (name, key))
    for w in warns:
        print("WARN " + w)
    print("storage map gate: OK (%d warn)" % len(warns))
    return 0


if __name__ == "__main__":
    sys.exit(main())