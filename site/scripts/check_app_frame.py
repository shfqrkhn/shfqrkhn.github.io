"""App frame and demo gate (rule 8): demo-rollout.json, frame_gate.json ids (#49), demo-mode contract (#46)."""
import glob
import os
import re
import sys

from demo_rollout_common import frame_ids, live_apps, load_rollout

DEMO_ATTR_RE = re.compile(r'<html[^>]*\bdata-omn-demo\s*=\s*["\']([^"\']+)["\']', re.I)
CONTRACT_MARKERS = (
    "beginSession",
    "attachFrame",
    "setDemoActive",
    "openTourStep",
    "factoryReset",
    "clearAllDemo",
    "exitDemo",
    "wipeDemo",
)
ENGINE_MARKERS = ("demo-mode.js", "OmnevumDemo", "beginSession")
TOUR_MARKERS = ("openTourStep", "tour", "TourStep")
HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read_source_bundle(source_glob):
    if not source_glob:
        return ""
    paths = sorted(glob.glob(os.path.join(HOME, "sources", "apps", os.path.basename(source_glob))))
    if not paths:
        paths = sorted(glob.glob(os.path.join(HOME, "sources", "**", source_glob), recursive=True))
    text = []
    for p in paths[:5]:
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                text.append(fh.read())
        except OSError:
            pass
    return "\n".join(text)


def contract_hits(text):
    return sum(1 for m in CONTRACT_MARKERS if m in text)


def tour_ok(text):
    return any(m in text for m in TOUR_MARKERS)


def main():
    cfg = load_rollout()
    strict_all = bool(cfg.get("strict"))
    pilots = set(cfg.get("pilots") or [])
    hard_ids = (
        set(cfg.get("rebuilt") or [])
        | set(cfg.get("injected_reset") or [])
        | set(cfg.get("new_apps") or [])
    )
    hub_id, reset_id = frame_ids()
    id_hub = re.compile(r'\bid\s*=\s*["\']%s["\']' % re.escape(hub_id), re.I)
    id_reset = re.compile(r'\bid\s*=\s*["\']%s["\']' % re.escape(reset_id), re.I)
    warns, fails = [], []
    apps = live_apps()
    if not apps:
        print("FAIL app frame / demo gate: no live apps found in site/ (broken build?)")
        return 1
    for app in apps:
        html = open(app["path"], encoding="utf-8", errors="replace").read()
        rel = app["rel"]
        pid = app["id"]
        src = read_source_bundle(app.get("source_glob"))
        blob = html + "\n" + src
        m = DEMO_ATTR_RE.search(blob)
        state = (m.group(1).strip().lower() if m else "")
        missing = []
        if not id_hub.search(blob):
            missing.append('id="%s"' % hub_id)
        if not id_reset.search(blob):
            missing.append('id="%s"' % reset_id)
        hard = strict_all or pid in hard_ids
        if missing:
            msg = "%s: missing %s" % (rel, ", ".join(missing))
            if hard:
                fails.append(msg)
            else:
                warns.append(msg)
        need_demo = hard or pid in pilots or state in ("pilot", "ready")
        if need_demo:
            if not any(m in blob for m in ENGINE_MARKERS):
                msg = "%s: missing demo engine markers (demo-mode.js contract)" % rel
                (fails if hard else warns).append(msg)
            elif contract_hits(blob) < 3:
                msg = "%s: demo contract incomplete (beginSession, tour, exit wipe)" % rel
                (fails if hard else warns).append(msg)
            elif hard and not tour_ok(blob):
                msg = "%s: demo tour markers missing" % rel
                fails.append(msg)
        if pid in pilots or state == "pilot":
            continue
        if state != "ready" and not strict_all and not hard:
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