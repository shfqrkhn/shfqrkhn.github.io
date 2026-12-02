"""Demo gate: every live app must ship embedded demo mode (P-24).

Warn-only until rollout completes (demo-rollout.json strict=false). Then missing demo fails the build.
A ready app marks <html data-omn-demo="ready"> and uses the shared demo contract (isolated storage keys,
guided tour, Exit demo, offline, factory reset clears demo, original or public-domain sample data).

Run: python site/scripts/check_demo.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.dirname(ROOT)
OM = os.path.join(HOME, "builder")
ROLLOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo-rollout.json")
DEMO_RE = re.compile(r'<html[^>]*\bdata-omn-demo\s*=\s*["\']([^"\']+)["\']', re.I)


def load_rollout():
    if not os.path.isfile(ROLLOUT):
        return {"strict": False, "pilots": []}
    return json.load(open(ROLLOUT, encoding="utf-8"))


def live_apps():
    reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))
    pages = reg["pages"] if isinstance(reg, dict) else reg
    out = []
    for p in pages:
        if p.get("archived") or p.get("form", "single") == "remote":
            continue
        if p.get("kind") not in ("apps", "games", "guides", "recipes", "tools", "courses"):
            continue
        slug = p.get("slug")
        kind = p.get("kind", "apps")
        if not slug:
            continue
        path = os.path.join(ROOT, kind, slug, "index.html")
        if os.path.isfile(path):
            out.append((p.get("id", slug), path))
    return out


def main():
    cfg = load_rollout()
    strict = bool(cfg.get("strict"))
    pilots = set(cfg.get("pilots") or [])
    warns, fails = [], []
    for pid, path in live_apps():
        html = open(path, encoding="utf-8", errors="replace").read()
        m = DEMO_RE.search(html[:4000])
        state = (m.group(1).strip().lower() if m else "")
        if state == "ready":
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        if pid in pilots or state == "pilot":
            warns.append("%s: demo pilot in progress (data-omn-demo=ready required before strict rollout)" % rel)
            continue
        msg = "%s: no embedded demo entry (set data-omn-demo=ready and meet P-24; shared module bc-3dcb6de7)" % rel
        if strict:
            fails.append(msg)
        else:
            warns.append(msg)
    for w in warns:
        print("WARN " + w)
    if fails:
        print("demo gate failed:\n" + "\n".join("  - " + f for f in fails))
        sys.exit(1)
    mode = "strict" if strict else "warn-only"
    print("demo gate: OK (%d apps, %d warning(s), %s)" % (len(live_apps()), len(warns), mode))
    sys.exit(0)


if __name__ == "__main__":
    main()