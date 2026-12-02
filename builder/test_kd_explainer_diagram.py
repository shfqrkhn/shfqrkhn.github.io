"""Course engine: optional animated explainer diagrams honour text alternatives and reduced motion."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "sources" / "engine" / "ENGN-KD-App-1.6.0.js"
PILOT = ROOT / "sources" / "apps" / "APPS-EDUC-ProcessPilot-v1.6.0.html"

FAIL = False


def ok(cond: bool, detail: str) -> None:
    global FAIL
    if cond:
        print("PASS", detail)
    else:
        FAIL = True
        print("FAIL", detail)


def main() -> int:
    eng = ENGINE.read_text(encoding="utf-8")
    ok("function explainerNorm" in eng, "engine defines explainerNorm")
    ok("function explainerFigure" in eng, "engine defines explainerFigure")
    xpl = eng.split("function explainerFigure", 1)[1][:2500]
    ok("RM()" in xpl, "explainerFigure uses reduced-motion check")
    ok(
        bool(re.search(r"if\(!al\|\|al\.length<24\)return null", eng)),
        "explainer requires a non-trivial alt text",
    )
    ok("prefers-reduced-motion:reduce" in eng and ".xd-fig" in eng, "explainer CSS respects reduced motion")
    ok("role:'img'" in xpl or "role=\"img\"" in xpl, "explainer SVG exposes role=img")
    ok("xd-play" in xpl and "Pause" in xpl, "explainer has play/pause control")
    if not PILOT.is_file():
        ok(False, "ProcessPilot example course missing")
    else:
        raw = PILOT.read_text(encoding="utf-8")
        m = re.search(r'<template data-kd="base">(.*?)</template>', raw, re.S)
        ok(bool(m), "ProcessPilot base data block present")
        if m:
            data = json.loads(m.group(1))
            hit = False
            for lv in data.get("levels", []):
                for ch in lv.get("chapters", []):
                    if ch.get("id") == "process-types" and ch.get("explainer"):
                        exp = ch["explainer"]
                        ok(
                            isinstance(exp.get("alt"), str) and len(exp["alt"]) >= 24,
                            "example chapter carries full text alternative",
                        )
                        ok(bool(exp.get("beats")) and len(exp["beats"]) >= 2, "example has animation beats")
                        hit = True
            ok(hit, "process-types chapter includes explainer data")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())