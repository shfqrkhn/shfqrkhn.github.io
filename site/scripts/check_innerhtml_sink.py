"""Warn-only: flag assignment to .innerHTML in published scripts (XSS sink lead).

Run from repo root: python site/scripts/check_innerhtml_sink.py [--root site]
Exit 0 always unless --strict (proposed)."""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if len(sys.argv) > 2 and sys.argv[1] == "--root":
    ROOT = os.path.abspath(sys.argv[2])
STRICT = "--strict" in sys.argv
PAT = re.compile(r"\.\s*innerHTML\s*=")
SKIP = {".min.", "/vendor/", "check_innerhtml_sink.py"}
hits = []


def scan(path):
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return
    for n, line in enumerate(text.splitlines(), 1):
        if PAT.search(line):
            hits.append("%s:%d" % (os.path.relpath(path, ROOT), n))


for dp, dn, fn in os.walk(os.path.join(ROOT, "scripts")):
    for f in fn:
        if not f.endswith((".js", ".mjs")):
            continue
        rel = os.path.join(dp, f)
        if any(s in rel for s in SKIP):
            continue
        scan(rel)

for h in hits[:40]:
    print("WARN innerHTML sink: " + h)
if len(hits) > 40:
    print("WARN innerHTML sink: … and %d more" % (len(hits) - 40))
if hits and STRICT:
    sys.exit(1)
print("innerhtml sink gate: %d warning(s)" % len(hits))
sys.exit(0)