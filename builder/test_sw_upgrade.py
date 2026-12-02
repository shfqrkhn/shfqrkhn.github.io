"""PWA upgrade path: install must call skipWaiting after the shell cache fills."""
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT
SW = os.path.join(OUT, "sw.js")


def main():
    if not os.path.isfile(SW):
        print("FAIL missing site/sw.js"); sys.exit(1)
    sw = open(SW, encoding="utf-8").read()
    if '"install"' not in sw and "install" not in sw:
        print("FAIL sw.js has no install handler"); sys.exit(1)
    if not re.search(r'addEventListener\(\s*"install"[\s\S]{0,600}shellComplete', sw):
        print("FAIL install must verify shellComplete before takeover"); sys.exit(1)
    if not re.search(r'addEventListener\(\s*"install"[\s\S]{0,800}skipWaiting', sw):
        print("FAIL install handler does not call skipWaiting"); sys.exit(1)
    if "dropSupersededAppCaches" not in sw:
        print("FAIL worker must drop superseded app caches only after new cache is ready"); sys.exit(1)
    tpl = open(os.path.join(OM, "sw.template.js"), encoding="utf-8").read()
    if "shellComplete" not in tpl or "dropSupersededAppCaches" not in tpl:
        print("FAIL sw.template must gate takeover on successful cache apply"); sys.exit(1)
    if "skip-waiting" not in sw:
        print("FAIL sw.js missing skip-waiting message handler"); sys.exit(1)
    print("test_sw_upgrade: OK")


if __name__ == "__main__":
    main()