"""Frame package must run under script-src 'self' (external scripts only). Warn hash-only pages until owner PRs."""
import json
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT, OM as BUILDER

REG = json.load(open(os.path.join(BUILDER, "registry.json"), encoding="utf-8"))["pages"]
KIND = {p["id"]: p["kind"] for p in REG}
PENDING_OWNER = {
    "riffready-music-practice": "#46",
    "repo-radar": "#10",
    "sourcesifter-github-catalogue": "#10",
}
REBUILD = os.path.join(OUT, "scripts", "rebuild")
FORBIDDEN = re.compile(
    r"\beval\s*\(|new\s+Function\s*\(|\.innerHTML\s*=|document\.write\s*\(",
    re.I,
)


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def csp_meta(html):
    m = re.search(
        r'http-equiv=["\']Content-Security-Policy["\'][^>]+content=["\']([^"\']+)',
        html,
        re.I,
    )
    return m.group(1) if m else ""


def script_allows_self(csp):
    if not csp:
        return True
    m = re.search(r"(?<![\w-])script-src\s+([^;]+)", csp, re.I)
    if not m:
        m = re.search(r"(?<![\w-])default-src\s+([^;]+)", csp, re.I)
    if not m:
        return False
    return "'self'" in m.group(1)


def main():
    for name in ("app-frame-boot.js", "app-frame.js", "reset.js", "reset-ui.js", "vault.js", "sw-update.js"):
        path = os.path.join(REBUILD, name)
        if not os.path.isfile(path):
            fail("missing %s" % path)
        body = open(path, encoding="utf-8").read()
        if FORBIDDEN.search(body):
            fail("%s uses patterns incompatible with strict CSP" % name)

    warns = []
    checked = 0
    for page in REG:
        if page.get("form", "single") == "remote" or page.get("sensitive") or page.get("archived") or page.get("standalone_sha256"):
            continue
        pid = page["id"]
        kind = KIND[pid]
        folder = page["slug"]
        path = os.path.join(OUT, kind, folder, "index.html")
        html = open(path, encoding="utf-8").read()
        checked += 1
        csp = csp_meta(html)
        allows = script_allows_self(csp)
        has_boot = "app-frame-boot.js" in html
        has_frame = "app-frame.js" in html or has_boot
        if not has_frame:
            fail("%s missing frame wiring in built HTML" % pid)
        if not allows:
            owner = PENDING_OWNER.get(pid, "add script-src 'self' in app rebuild PR")
            warns.append("%s (%s/%s): CSP script-src has no 'self'; frame boot tag is present but inactive until %s" % (
                pid, kind, folder, owner))
        elif page.get("big") and not has_boot:
            fail("%s is big:true but built without app-frame-boot.js" % pid)

    for line in warns:
        print("WARN app-frame CSP: " + line)
    print("test_app_frame_csp: OK (%d apps, %d pending owner CSP)" % (checked, len(warns)))


if __name__ == "__main__":
    main()