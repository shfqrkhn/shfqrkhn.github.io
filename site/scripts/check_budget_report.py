"""Ranked soft-budget report for built pages and large files (P-11, survey Q7).

Run after a build: python site/scripts/check_budget_report.py
Prints overages newest-largest first. A page over its guideline without a row in builder/budget-justifications.json
is a warning only (same as check_pages); this script adds the ranked summary for PR receipts.
Standard library only."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.dirname(os.path.dirname(ROOT))
JUST = os.path.join(HOME, "builder", "budget-justifications.json")
BUDGET = {"index.html": 300_000}
for kind in ("apps", "tools", "games", "guides", "recipes", "courses", "references"):
    BUDGET[f"{kind}/index.html"] = 60_000 if kind != "apps" else None
BUDGET["app_default"] = 3_000_000
FILE_WARN = 25_000_000

over = []


def justifications():
    if not os.path.isfile(JUST):
        return {}
    try:
        data = json.load(open(JUST, encoding="utf-8"))
    except json.JSONDecodeError as e:
        print("budget report: FAIL invalid %s (%s)" % (JUST, e))
        sys.exit(1)
    pages = data.get("pages") or {}
    files = data.get("files") or {}
    out = {}
    for k, v in {**pages, **files}.items():
        if isinstance(v, str) and v.strip():
            out[k.replace(os.sep, "/")] = v.strip()
        elif isinstance(v, dict) and (v.get("reason") or "").strip():
            out[k.replace(os.sep, "/")] = v["reason"].strip()
    return out


def kind_for(path):
    rel = path.replace(os.sep, "/")
    if rel == "index.html":
        return "hub", BUDGET["index.html"]
    parts = rel.split("/")
    if len(parts) >= 2 and parts[1] == "index.html" and parts[0] in ("apps", "tools", "games", "guides", "recipes", "courses", "references"):
        if parts[0] == "apps":
            return "app", BUDGET["app_default"]
        return "group", 60_000
    if len(parts) >= 3 and parts[-1] == "index.html":
        return "app", BUDGET["app_default"]
    return None, None


just = justifications()
warnings = []
for dp, _dn, fn in os.walk(ROOT):
    for name in fn:
        if name != "index.html" and not name.endswith(".html"):
            if name.endswith((".js", ".css", ".json", ".webmanifest", ".svg")):
                full = os.path.join(dp, name)
                rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
                sz = os.path.getsize(full)
                if sz >= FILE_WARN:
                    reason = just.get(rel, "")
                    over.append((sz, rel, "file", FILE_WARN, reason))
                    if not reason:
                        warnings.append(rel)
            continue
        full = os.path.join(dp, name)
        rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
        sz = os.path.getsize(full)
        label, cap = kind_for(rel)
        if not cap:
            continue
        if sz > cap:
            reason = just.get(rel, "")
            over.append((sz, rel, label or "page", cap, reason))
            if not reason:
                warnings.append(rel)

over.sort(key=lambda x: (-x[0], x[1]))
if not over:
    print("budget report: OK (no soft-budget overages)")
    sys.exit(0)

print("budget report: %d overage(s), ranked by size" % len(over))
for sz, rel, label, cap, reason in over[:40]:
    line = "  %8d KB  %s  (%s cap %d KB)" % (sz // 1000, rel, label, cap // 1000)
    if reason:
        line += "  justified: " + reason[:120]
    elif rel in warnings:
        line += "  WARN: no row in builder/budget-justifications.json"
    print(line)
if len(over) > 40:
    print("  ... %d more" % (len(over) - 40))
if warnings:
    print("budget report: %d overage(s) without justification (warn only)" % len(warnings))
sys.exit(0)