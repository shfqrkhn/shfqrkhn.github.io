"""RepoRadar (big app) must receive shared frame scripts and factory-reset when built."""
import json
import os
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT, OM as BUILDER

REG = json.load(open(os.path.join(BUILDER, "registry.json"), encoding="utf-8"))["pages"]


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def main():
    page = next((p for p in REG if p["id"] == "repo-radar"), None)
    if not page:
        fail("repo-radar missing from registry")
    path = os.path.join(OUT, page["kind"], page["slug"], "index.html")
    if not os.path.isfile(path):
        fail("missing built page %s" % path)
    html = open(path, encoding="utf-8").read()
    need = (
        'data-omnevum-app="repo-radar"',
        'id="factory-reset"',
        "app-frame.js",
        "reset.js",
        "demo-mode.js",
        "personalize.js",
        "script-src 'self'",
    )
    missing = [token for token in need if token not in html]
    if missing:
        print("FAIL reporadar frame wiring missing: %s" % ", ".join(missing))
        sys.exit(1)
    print("test_app_frame_reporadar: OK")


if __name__ == "__main__":
    main()