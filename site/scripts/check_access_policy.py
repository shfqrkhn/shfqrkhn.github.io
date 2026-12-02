"""Agent rule 11: no required login, account or API key; optional BYOK is allowed."""
import glob
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(HOME, "builder", "registry.json")
OPT_PAT = re.compile(
    r"(?i)(optional|noAuth|not required|not require|does not require|without login|no login|"
    r"no sign[- ]?in|user[- ]?provided|BYOK|bring your own(?:\s+key)?|works fully without|"
    r"account\s+is\s+not\s+required|no\s+network\s+account|"
    r"\bno\b[^.\n]{0,120}\b(?:or\s+)?(?:log\s*in|login|sign[- ]?in)\b)"
)
REQ_PAT = re.compile(
    r"(?i)\b(?:must|require[ds]?|mandatory|needs?)\b[^.\n]{0,60}\b(?:log\s*in|login|sign[- ]?in|account|api\s+key)\b"
)
REQ_PAT2 = re.compile(r"(?i)\bapi\s+key\s+required\b")
FETCH_PAT = re.compile(r"\bfetch\s*\(")
CONNECT_NONE = re.compile(r"connect-src\s+'none'", re.I)


def line_requires_auth(line):
    if OPT_PAT.search(line):
        return False
    return bool(REQ_PAT.search(line) or REQ_PAT2.search(line))


def scan_text(path, text):
    fails = []
    for i, line in enumerate(text.splitlines(), 1):
        if line_requires_auth(line):
            fails.append("%s:%d: %s" % (path, i, line.strip()[:120]))
    return fails


def main():
    root = HOME
    if len(sys.argv) > 1 and sys.argv[1] == "--root":
        root = os.path.abspath(sys.argv[2])
    fails, warns = [], []
    reg_path = os.path.join(root, "builder", "registry.json")
    if os.path.isfile(reg_path):
        reg = json.load(open(reg_path, encoding="utf-8"))
        pages = reg["pages"] if isinstance(reg, dict) else reg
        for p in pages:
            blob = json.dumps(p, ensure_ascii=False)
            rel = "builder/registry.json (%s)" % p.get("id", "?")
            fails.extend(scan_text(rel, blob))
    for pat in ("specs/*.md", "docs/plans/*.md"):
        for path in glob.glob(os.path.join(root, pat)):
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            fails.extend(scan_text(rel, open(path, encoding="utf-8", errors="replace").read()))
    apps_glob = os.path.join(root, "sources", "apps", "*.html")
    if root != HOME:
        for path in glob.glob(os.path.join(root, "*.md")):
            rel = os.path.basename(path)
            fails.extend(scan_text(rel, open(path, encoding="utf-8", errors="replace").read()))
    else:
        for path in glob.glob(apps_glob):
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