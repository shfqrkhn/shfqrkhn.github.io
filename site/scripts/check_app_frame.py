"""App frame and demo gate (rule 8): demo-rollout.json, frame_gate.json ids (#49), demo-mode contract (#46).

Warn-only for legacy apps until strict rollout or ids land in demo-rollout.json rebuilt / injected_reset.
Run: python site/scripts/check_app_frame.py
"""
import glob
import os
import re
import sys

from demo_rollout_common import frame_ids, live_apps, load_rollout

DEMO_ATTR_RE = re.compile(r'<html[^>]*\bdata-omn-demo\s*=\s*["\']([^"\']+)["\']', re.I)
CONTRACT_MARKERS = (
    "attachFrame",
    "setDemoActive",
    "openTourStep",
    "factoryReset",
    "clearAllDemo",
)
ENGINE_MARKERS = ("demo-mode.js", "OmnevumDemo")
HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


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


def main():
    cfg = load_rollout()
    strict_all = bool(cfg.get("strict"))
    pilots = set(cfg.get("pilots") or [])
    hard_ids = set(cfg.get("rebuilt") or []) | set(cfg.get("injected_reset") or [])
    hub_id, reset_id = frame_ids()
    id_hub = re.compile(r'\bid\s*=\s*["\']%s["\']' % re.escape(hub_id), re.I)
    id_reset = re.compile(r'\bid\s*=\s*["\']%s["\']' % re.escape(reset_id), re.I)
    warns, fails = [], []
    apps = live_apps()
    for app in apps:
        html = open(app["path"], encoding="utf-8", errors="replace").read()
        rel = app["rel"]
        pid = app["id"]
        m = DEMO_ATTR_RE.search(html[:8000])
        state = (m.group(1).strip().lower() if m else "")
        missing = []
        if not id_hub.search(html):
            missing.append('id="%s"' % hub_id)
        if not id_reset.search(html):
            missing.append('id="%s"' % reset_id)
        hard = strict_all or pid in hard_ids
        if missing:
            msg = "%s: missing %s" % (rel, ", ".join(missing))
            if hard:
                fails.append(msg)
            else:
                warns.append(msg)
        if pid in pilots or state == "pilot":
            src = read_source_bundle(app.get("source_glob"))
            blob = html[:120000] + src[:400000]
            if not any(m in blob for m in ENGINE_MARKERS):
                warns.append("%s: pilot missing demo engine markers" % rel)
            elif contract_hits(blob) < 2:
                warns.append("%s: pilot missing demo-mode.README contract" % rel)
            continue
        if state != "ready" and not strict_all:
            warns.append(
                "%s: no data-omn-demo=ready (contract sources/engine/demo-mode.README.md; engine #46)"
                % rel
            )
    for w in warns:
        print("WARN " + w)
    if fails:
        print("app frame / demo gate failed:\n" + "\n".join("  - " + f for f in fails))
        return 1
    tag = "strict" if strict_all else ("hard-fail list %d" % len(hard_ids) if hard_ids else "warn-only legacy")
    print("app frame / demo gate: OK (%d apps, %d warning(s), %s)" % (len(apps), len(warns), tag))
    return 0


if __name__ == "__main__":
    sys.exit(main())