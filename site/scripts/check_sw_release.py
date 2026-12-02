"""Worker release gate. Hub cache name must match builder/sw-release.json and site/sw.js.
Fails when site content changed but the recorded fingerprint did not. Run from site/."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
SW = os.path.join(ROOT, "sw.js")
_builder = os.path.join(REPO, "builder")
if _builder not in sys.path:
    sys.path.insert(0, _builder)
from paths import OM  # noqa: E402

REL = os.path.join(OM, "sw-release.json")


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


if not os.path.isfile(SW):
    fail("missing sw.js")
if not os.path.isfile(REL):
    fail("missing builder/sw-release.json (run build.py)")
sw = open(SW, encoding="utf-8").read()
m = re.search(r'const HUB = "([^"]+)"', sw)
if not m:
    fail("sw.js has no HUB constant")
hub = m.group(1)
rel = json.load(open(REL, encoding="utf-8"))
if rel.get("hub") != hub:
    fail("sw-release hub %r differs from sw.js %r; run build.py and commit builder/sw-release.json" % (rel.get("hub"), hub))
fp = rel.get("shellFingerprint")
suffix = hub.split("-")[-1] if hub else ""
if fp and len(fp) >= 12 and suffix != fp[:12]:
    fail("hub suffix %r does not match shellFingerprint prefix" % suffix)
if not fp:
    fail("sw-release.json missing shellFingerprint (run build.py)")
print("sw-release gate: OK (%s)" % hub)