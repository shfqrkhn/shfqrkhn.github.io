"""Every shipped app page must expose id=factory-reset (injected frame or themed chrome)."""
import json
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT, OM as BUILDER

REG = json.load(open(os.path.join(BUILDER, "registry.json"), encoding="utf-8"))["pages"]
KIND = {p["id"]: p["kind"] for p in REG}


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def main():
    missing = []
    checked = 0
    for page in REG:
        if page.get("form", "single") == "remote" or page.get("sensitive") or page.get("archived") or page.get("standalone_sha256"):
            continue
        checked += 1
        pid = page["id"]
        kind = KIND[pid]
        folder = page["slug"]
        path = os.path.join(OUT, kind, folder, "index.html")
        if not os.path.isfile(path):
            fail("missing built page %s" % path)
        html = open(path, encoding="utf-8").read()
        if 'id="factory-reset"' not in html and "id='factory-reset'" not in html:
            missing.append("%s (%s/%s)" % (pid, kind, folder))
    if missing:
        print("FAIL factory-reset: %d app(s) missing id=factory-reset:" % len(missing))
        for line in missing:
            print("  " + line)
        sys.exit(1)
    hub = os.path.join(OUT, "index.html")
    if not os.path.isfile(hub):
        fail("missing hub index.html")
    hub_html = open(hub, encoding="utf-8").read()
    # the hub shell (2026-12-11) mounts export and hub-wide reset in its Settings panel; older hubs used an About button
    if 'id="omnHubData"' not in hub_html and "data-omnevum-about" not in hub_html:
        fail("hub missing its data panel (omnHubData) for export and hub-wide reset")
    if "reset.js" not in hub_html or "reset-ui.js" not in hub_html:
        fail("hub missing shared reset scripts")
    reset_ui = open(os.path.join(OUT, "scripts", "rebuild", "reset-ui.js"), encoding="utf-8").read()
    if not re.search(r"resetOmnevum|Reset everything", hub_html + reset_ui):
        fail("hub-wide reset wiring not present")
    print("test_app_frame_factory_reset: OK (%d apps)" % checked)


if __name__ == "__main__":
    main()