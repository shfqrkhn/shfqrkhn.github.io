"""Static checks: KD engine and shared CSS honour the [hidden] attribute."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "sources" / "engine" / "ENGN-KD-App-1.6.0.js"
UI = ROOT / "site" / "scripts" / "ui.css"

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
    ui = UI.read_text(encoding="utf-8")
    ok("[hidden]{display:none!important}" in eng, "engine JCSS pins [hidden]")
    ok(
        ".flip .fd:not([hidden])" in eng and ".flip .fd{display:block" not in eng,
        "term definition display scoped away from [hidden]",
    )
    ok(
        bool(re.search(r"(?:^|\n)\[hidden\]\{display:none!important\}", ui)),
        "ui.css global [hidden] rule",
    )
    ok(".emb-fr:not([hidden])" in eng and "S1(fr,{display" not in eng, "embed iframe uses class, not inline display when hidden")
    ok("target.style.display=''" in eng, "reveal targets clear inline display when hidden")
    course_shell = list((ROOT / "sources" / "apps").glob("APPS-EDUC-*-v1.6.0.html"))
    ok(
        course_shell and all("[hidden]{display:none!important}" in p.read_text(encoding="utf-8") for p in course_shell),
        f"all {len(course_shell)} course shells pin [hidden]",
    )
    flexx = sorted((ROOT / "sources" / "apps").glob("APPS-LIFE-FlexxFiles-v*.html"))[-1]
    ok("[hidden]{display:none!important}" in flexx.read_text(encoding="utf-8"), "FlexxFiles pins [hidden]")
    # Archived engines: same leak pattern must not return if JCSS is reintroduced.
    for path in sorted((ROOT / "sources" / "engine").glob("ENGN-KD-App-1.5*.js")):
        old = path.read_text(encoding="utf-8")
        if ".flip .fd{display:block" in old:
            ok(False, f"{path.name} still forces .fd display over [hidden]")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())