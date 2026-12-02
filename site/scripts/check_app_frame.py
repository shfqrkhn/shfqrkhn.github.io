"""App frame and demo gate (P-24): single contract with ``sources/engine/demo-mode.js``.

Contract (``sources/engine/demo-mode.README.md``, bc-3dcb6de7 engine, bc-f6358e37 frame):

- Frame plugs in via ``attachFrame`` (``setDemoActive``, ``openTourStep``, exit wiring).
- Demo lifecycle uses ``beginSession`` / ``endSession``, ``factoryReset``, ``clearAllDemo``.
- Built pages declare rollout with ``data-omn-demo``; pilots may use ``data-omn-frame-placeholder="reset"`` until frame reset ships.

``site/scripts/demo-rollout.json`` is optional: when it is missing, ``strict`` is false and ``pilots`` is empty (warn-only for all apps).
Warn-only for legacy apps until rollout sets ``strict=true`` or each rebuild lands.
Checks presence of markers and API strings, not styling.

Run: python site/scripts/check_app_frame.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.dirname(ROOT)
OM = os.path.join(HOME, "builder")
ROLLOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo-rollout.json")
DEMO_ATTR_RE = re.compile(r'<html[^>]*\bdata-omn-demo\s*=\s*["\']([^"\']+)["\']', re.I)
CONTRACT_MARKERS = (
    "attachFrame",
    "setDemoActive",
    "openTourStep",
    "factoryReset",
    "clearAllDemo",
)
ENGINE_MARKERS = ("demo-mode.js", "OmnevumDemo")


def load_rollout():
    if not os.path.isfile(ROLLOUT):
        return {"strict": False, "pilots": []}
    with open(ROLLOUT, encoding="utf-8") as fh:
        return json.load(fh)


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
            out.append({"id": pid, "slug": slug, "kind": kind, "path": path, "source_glob": p.get("source")})
    return out


def read_source_bundle(source_glob):
    if not source_glob:
        return ""
    paths = sorted(glob.glob(os.path.join(HOME, "sources", "apps", os.path.basename(source_glob))))
    if not paths:
        paths = sorted(glob.glob(os.path.join(HOME, "sources", "**", source_glob), recursive=True))
    text = []
    for p in paths[:3]:
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                text.append(fh.read())
        except OSError:
            pass
    return "\n".join(text)


def contract_hits(text):
    return sum(1 for m in CONTRACT_MARKERS if m in text)


def check_pilot(pid, built_html, source_glob):
    issues = []
    src = read_source_bundle(source_glob)
    blob = built_html[:120000] + src[:400000]
    if not any(m in blob for m in ENGINE_MARKERS):
        issues.append("pilot missing demo engine (inline demo-mode.js or OmnevumDemo)")
    if contract_hits(blob) < 2:
        issues.append(
            "pilot missing demo-mode.README contract markers (need attachFrame/factoryReset/clearAllDemo family)"
        )
    if 'data-omn-frame-placeholder="reset"' not in blob and "data-omn-frame-placeholder='reset'" not in blob:
        issues.append('pilot missing temporary reset placeholder (data-omn-frame-placeholder="reset") until frame ships')
    return issues


def main():
    cfg = load_rollout()
    strict = bool(cfg.get("strict"))
    pilots = set(cfg.get("pilots") or [])
    warns, fails = [], []
    apps = live_apps()
    for app in apps:
        pid = app["id"]
        with open(app["path"], encoding="utf-8", errors="replace") as fh:
            html = fh.read()
        m = DEMO_ATTR_RE.search(html[:8000])
        state = (m.group(1).strip().lower() if m else "")
        rel = os.path.relpath(app["path"], ROOT).replace(os.sep, "/")
        if pid in pilots or state == "pilot":
            for msg in check_pilot(pid, html, app.get("source_glob")):
                line = "%s: %s" % (rel, msg)
                if strict:
                    fails.append(line)
                else:
                    warns.append(line)
            if state != "ready":
                warns.append(
                    "%s: demo pilot (set data-omn-demo=ready when contract is complete; engine demo-mode.js #46)"
                    % rel
                )
            continue
        if state == "ready":
            continue
        msg = (
            "%s: no embedded demo declaration (data-omn-demo=ready; contract in sources/engine/demo-mode.README.md)"
            % rel
        )
        if strict:
            fails.append(msg)
        else:
            warns.append(msg)
    for w in warns:
        print("WARN " + w)
    if fails:
        print("app frame / demo gate failed:\n" + "\n".join("  - " + f for f in fails))
        sys.exit(1)
    mode = "strict" if strict else "warn-only"
    print("app frame / demo gate: OK (%d apps, %d warning(s), %s)" % (len(apps), len(warns), mode))
    sys.exit(0)


if __name__ == "__main__":
    main()
