"""RepoRadar (big app) frame wiring check. SKIP until #49 frame is on main and build injects scripts."""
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
        print("test_app_frame_reporadar: SKIP (no built page; run build.py)")
        return 0
    html = open(path, encoding="utf-8").read()
    if "app-frame.js" not in html:
        print("test_app_frame_reporadar: SKIP (frame package not merged; blocked on #49)")
        return 0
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
    return 0


if __name__ == "__main__":
    sys.exit(main())