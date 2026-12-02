"""Agent rule 8: back-to-hub and factory-reset frame ids on built apps (warn-only except rebuilt / injected list)."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.dirname(ROOT)
OM = os.path.join(HOME, "builder")
ROLLOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo-rollout.json")
BACK_TO_HUB = re.compile(r'\bid\s*=\s*["\']back-to-hub["\']', re.I)
FACTORY_RESET = re.compile(r'\bid\s*=\s*["\']factory-reset["\']', re.I)


def load_rollout():
    if not os.path.isfile(ROLLOUT):
        return {"strict": False, "rebuilt": [], "injected_reset": [], "pilots": []}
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
        pid = p.get("id", slug)
        if not slug:
            continue
        path = os.path.join(ROOT, kind, slug, "index.html")
        if os.path.isfile(path):
            out.append({"id": pid, "path": path, "rel": "%s/%s/index.html" % (kind, slug)})
    return out


def main():
    cfg = load_rollout()
    strict = set(cfg.get("rebuilt") or []) | set(cfg.get("injected_reset") or [])
    if cfg.get("strict"):
        strict = {a["id"] for a in live_apps()}
    warns, fails = [], []
    for app in live_apps():
        html = open(app["path"], encoding="utf-8", errors="replace").read()
        rel = app["rel"]
        missing = []
        if not BACK_TO_HUB.search(html):
            missing.append('id="back-to-hub"')
        if not FACTORY_RESET.search(html):
            missing.append('id="factory-reset"')
        if not missing:
            continue
        msg = "%s: missing %s" % (rel, ", ".join(missing))
        if app["id"] in strict:
            fails.append(msg)
        else:
            warns.append(msg)
    for w in warns:
        print("WARN " + w)
    if fails:
        print("app frame gate failed:\n" + "\n".join("  - " + f for f in fails))
        return 1
    mode = "hard-fail for rebuilt/injected (%d)" % len(strict) if strict else "warn-only legacy"
    print("app frame gate: OK (%d apps, %d warning(s), %s)" % (len(live_apps()), len(warns), mode))
    return 0


if __name__ == "__main__":
    sys.exit(main())
