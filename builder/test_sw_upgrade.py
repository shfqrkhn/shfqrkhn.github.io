"""PWA upgrade path: install never auto skipWaiting; hub may post activate-now after Reload."""
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT

SW = os.path.join(OUT, "sw.js")
APP_FRAME = os.path.join(OUT, "scripts", "rebuild", "app-frame.js")
HUB = os.path.join(OUT, "index.html")


def main():
    if not os.path.isfile(SW):
        print("FAIL missing site/sw.js")
        sys.exit(1)
    sw = open(SW, encoding="utf-8").read()
    inst = re.search(r'addEventListener\(\s*"install"[\s\S]{0,900}', sw)
    if not inst:
        print("FAIL sw.js has no install handler")
        sys.exit(1)
    if "shellComplete" not in inst.group(0):
        print("FAIL install must verify shellComplete")
        sys.exit(1)
    if re.search(r"skipWaiting\s*\(", inst.group(0)):
        print("FAIL install must not call skipWaiting (no auto activate)")
        sys.exit(1)
    if "dropSupersededAppCaches" not in sw:
        print("FAIL worker must drop superseded app caches only after new cache is ready")
        sys.exit(1)
    if re.search(r"skip-waiting", sw):
        print("FAIL sw.js must not handle skip-waiting string (use activate-now)")
        sys.exit(1)
    if not re.search(r'activate-now"\)\s*self\.skipWaiting\s*\(', sw):
        print("FAIL worker must honor activate-now with skipWaiting")
        sys.exit(1)
    if os.path.isfile(APP_FRAME):
        frame = open(APP_FRAME, encoding="utf-8").read()
        if re.search(r"skip-waiting|activate-now", frame):
            print("FAIL app-frame.js must not post skip-waiting or activate-now")
            sys.exit(1)
    if os.path.isfile(HUB):
        hub = open(HUB, encoding="utf-8").read()
        if 'postMessage({type:"activate-now"})' not in hub:
            print("FAIL hub must post activate-now from Reload")
            sys.exit(1)
        if "b.hidden=!!dirty" not in hub and "b.hidden = !!dirty" not in hub:
            print("FAIL hub Reload must show when there is no unsaved edit")
            sys.exit(1)
    tpl = open(os.path.join(OM, "sw.template.js"), encoding="utf-8").read()
    if "shellComplete" not in tpl:
        print("FAIL sw.template must gate shell cache on shellComplete")
        sys.exit(1)
    print("test_sw_upgrade: OK")


if __name__ == "__main__":
    main()
