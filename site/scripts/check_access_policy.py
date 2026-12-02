"""Agent rule 11: no required login, account or API key; optional BYOK is allowed."""
import glob
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
REQ_PHRASES = re.compile(
    r"(?i)(api\s+key\s+is\s+required|enter your api key|sign in to continue|login required to)"
)
FETCH_PAT = re.compile(r"\bfetch\s*\(")
USER_START = re.compile(
    r"(?i)(addEventListener\s*\(\s*['\"]click|onclick\s*=|ontouchstart|"
    r"user\s+gesture|on\s+click|button\.|\.click\s*\(|startFetch|onStart)"
)
CONNECT_NONE = re.compile(r"connect-src\s+'none'", re.I)


def line_requires_auth(line):
    if OPT_PAT.search(line):
        return False
    return bool(REQ_PAT.search(line) or REQ_PAT2.search(line) or REQ_PHRASES.search(line))


def scan_sentences(text):
    """Scan sentence-sized chunks so optional/BYOK in one sentence does not clear another."""
    fails = []
    for chunk in re.split(r"(?<=[.!?])\s+|\n", text):
        chunk = chunk.strip()
        if not chunk:
            continue
        if line_requires_auth(chunk):
            fails.append(chunk[:120])
    return fails


def scan_file(rel, text):
    fails = []
    for i, line in enumerate(text.splitlines(), 1):
        if line_requires_auth(line.strip()):
            fails.append("%s:%d: %s" % (rel, i, line.strip()[:120]))
    return fails


def scan_registry_page(p):
    fails = []
    for key in ("blurb", "tagline", "keywords", "title"):
        val = p.get(key)
        if isinstance(val, str) and val.strip():
            for snippet in scan_sentences(val):
                fails.append("registry %s field %s: %s" % (p.get("id", "?"), key, snippet))
    return fails


def unguarded_fetch(rel, text):
    if CONNECT_NONE.search(text):
        return []
    warns = []
    for m in FETCH_PAT.finditer(text):
        before = text[max(0, m.start() - 400) : m.start()]
        after = text[m.start() : m.start() + 200]
        window = before + after
        if USER_START.search(before) or USER_START.search(after):
            continue
        if re.search(r"(?i)serviceWorker|navigator\.serviceWorker", window):
            continue
        line = text.count("\n", 0, m.start()) + 1
        warns.append("%s:%d: fetch() without user-start handler nearby" % (rel, line))
    return warns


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
            fails.extend(scan_registry_page(p))
    for pat in ("specs/*.md", "docs/plans/*.md"):
        for path in glob.glob(os.path.join(root, pat)):
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            text = open(path, encoding="utf-8", errors="replace").read()
            fails.extend(scan_file(rel, text))
    if root != HOME:
        for path in glob.glob(os.path.join(root, "*.md")):
            rel = os.path.basename(path)
            fails.extend(scan_file(rel, open(path, encoding="utf-8", errors="replace").read()))
    else:
        for path in glob.glob(os.path.join(root, "sources", "apps", "*.html")):
            rel = os.path.relpath(path, HOME).replace(os.sep, "/")
            text = open(path, encoding="utf-8", errors="replace").read()
            fails.extend(scan_file(rel, text))
            warns.extend(unguarded_fetch(rel, text))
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