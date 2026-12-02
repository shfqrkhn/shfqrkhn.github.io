"""Agent rule 11: no required login or API key in registry, specs, plans; warn on likely silent fetch in apps."""
import glob
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(HOME, "builder", "registry.json")
FAIL_PAT = re.compile(
    r"(?i)(?:require[ds]?\s+(?:a\s+)?(?:login|sign[- ]?in|account)|mandatory\s+api\s+key|must\s+(?:log\s+in|sign\s+in)|api\s+key\s+required)"
)
OPT_PAT = re.compile(r"(?i)(optional|noAuth|not required|user[- ]provided|BYOK|bring your own)")
FETCH_PAT = re.compile(r"\bfetch\s*\(")
CONNECT_NONE = re.compile(r"connect-src\s+'none'", re.I)


def line_requires_auth(line):
    if OPT_PAT.search(line):
        return False
    low = line.lower()
    if "no login" in low or "no sign-in" in low or "no sign in" in low or "without login" in low:
        return False
    if "not require" in low or "does not require" in low:
        return False
    return bool(FAIL_PAT.search(line))


def scan_text(path, text):
    fails = []
    for i, line in enumerate(text.splitlines(), 1):
        if line_requires_auth(line):
            fails.append("%s:%d: %s" % (path, i, line.strip()[:120]))
    return fails


def main():
    fails, warns = [], []
    reg = json.load(open(REG, encoding="utf-8"))
    pages = reg["pages"] if isinstance(reg, dict) else reg
    for p in pages:
        blob = json.dumps(p, ensure_ascii=False)
        rel = "builder/registry.json (%s)" % p.get("id", "?")
        fails.extend(scan_text(rel, blob))
    for pat in ("specs/*.md", "docs/plans/*.md"):
        for path in glob.glob(os.path.join(HOME, pat)):
            rel = os.path.relpath(path, HOME).replace(os.sep, "/")
            fails.extend(scan_text(rel, open(path, encoding="utf-8", errors="replace").read()))
    for path in glob.glob(os.path.join(HOME, "sources", "apps", "*.html")):
        rel = os.path.relpath(path, HOME).replace(os.sep, "/")
        text = open(path, encoding="utf-8", errors="replace").read()
        fails.extend(scan_text(rel, text[:20000]))
        if CONNECT_NONE.search(text[:8000]):
            continue
        if FETCH_PAT.search(text) and not re.search(r"user|click|gesture|consent|starts?", text, re.I):
            warns.append("%s: fetch() without obvious user-start guard (warn until rebuild)" % rel)
    for f in fails:
        print("FAIL " + f)
    for w in warns:
        print("WARN " + w)
    if fails:
        print("access policy gate: %d failure(s)" % len(fails))
        return 1
    print("access policy gate: OK (%d warn)" % len(warns))
    return 0


if __name__ == "__main__":
    sys.exit(main())