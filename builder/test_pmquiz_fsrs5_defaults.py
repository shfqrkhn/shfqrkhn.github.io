"""ProjectPopQuiz in-page FSRS-5 defaults match ts-fsrs FSRS5_DEFAULT_WEIGHTS (not FSRS-6)."""
import json
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
REF = os.path.join(OM, "fsrs5_default_weights.json")


def _find_app_html():
    apps = os.path.join(ROOT, "sources", "apps")
    hits = sorted(f for f in os.listdir(apps) if f.startswith("APPS-WORK-ProjectPopQuiz-") and f.endswith(".html"))
    if not hits:
        raise SystemExit("no ProjectPopQuiz app html")
    return os.path.join(apps, hits[-1])


def _extract_w(html):
    m = re.search(r"const PMQ_FSRS = \(\(\) => \{\s*const W = Object\.freeze\(\[([^\]]+)\]\)", html)
    if not m:
        raise SystemExit("PMQ_FSRS W array not found")
    raw = m.group(1)
    return [float(x.strip()) for x in raw.split(",")]


def main():
    ref = json.load(open(REF, encoding="utf-8"))
    html = open(_find_app_html(), encoding="utf-8").read()
    w = _extract_w(html)
    if w != ref["W"]:
        print("FAIL weights differ from ts-fsrs FSRS5_DEFAULT_WEIGHTS")
        print("app", w)
        print("ref", ref["W"])
        sys.exit(1)
    if "RETENTION = 0.9" not in html and "RETENTION=0.9" not in html.replace(" ", ""):
        print("FAIL expected RETENTION 0.9")
        sys.exit(1)
    if "36500" not in html:
        print("FAIL expected 36500 day interval cap")
        sys.exit(1)
    print("OK PMQ_FSRS matches FSRS-5 defaults (ts-fsrs constants)")
    sys.exit(0)


if __name__ == "__main__":
    main()