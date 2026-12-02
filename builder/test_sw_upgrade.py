"""PWA upgrade path: install must call skipWaiting after the shell cache fills."""
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
SW = os.path.join(os.path.dirname(OM), "site", "sw.js")


def main():
    if not os.path.isfile(SW):
        print("FAIL missing site/sw.js"); sys.exit(1)
    sw = open(SW, encoding="utf-8").read()
    if '"install"' not in sw and "install" not in sw:
        print("FAIL sw.js has no install handler"); sys.exit(1)
    if not re.search(r'addEventListener\(\s*"install"[\s\S]{0,400}skipWaiting', sw):
        print("FAIL install handler does not call skipWaiting"); sys.exit(1)
    if "skip-waiting" not in sw:
        print("FAIL sw.js missing skip-waiting message handler"); sys.exit(1)
    print("test_sw_upgrade: OK")


if __name__ == "__main__":
    main()