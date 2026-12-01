"""Mechanical sanitization gate: forbidden tracked files and sensitive URL query shapes.
Standard library only. Run from anywhere: python site/scripts/check_secrets.py [--root <folder>]

This gate does not load the private name list (that runs in check_privacy.py when PRIVACY_NAMES is set). A green result here is not proof the name list ran;
see docs/PRIVACY.md. Personal-data patterns and credentials in file bodies are handled by
check_privacy.py in the build (sources, generated output, and staged root files).
"""
import os
import re
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if "--root" in sys.argv:
    i = sys.argv.index("--root") + 1
    if i >= len(sys.argv) or sys.argv[i].startswith("--"):
        print("usage: check_secrets.py [--root <folder>]"); sys.exit(2)
    ROOT = os.path.abspath(sys.argv[i])
else:
    ROOT = HOME

FORBIDDEN_TRACKED = re.compile(
    r"(?:^|/)(?:converge/private-skip\.txt|converge/receipts/(?!\.gitkeep$).+)"
    r"|handover",
    re.I,
)
SENSITIVE_QUERY = re.compile(
    r'(?:\?|&)(?:prompt|score|api[_-]?key|token|budget|secret)=[^"\'\s&<>#]+',
    re.I,
)
URL = re.compile(r'https?://[^\s"\'<>]+', re.I)
SKIP_DIRS = {".git", "__pycache__", "node_modules"}


def tracked_files():
    try:
        r = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
    except OSError:
        return []
    if r.returncode != 0:
        return []
    return [p.decode("utf-8", errors="replace") for p in r.stdout.split(b"\0") if p]


def walk_text_files():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".woff", ".woff2", ".ico", ".wasm"}:
                continue
            yield os.path.join(dp, f)


def main():
    problems = []
    for rel in tracked_files():
        rel = rel.replace("\\", "/")
        if FORBIDDEN_TRACKED.search(rel):
            problems.append("forbidden tracked file: %s (local-only or private material must not be committed)" % rel)
    for path in walk_text_files():
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        for um in URL.finditer(text):
            if SENSITIVE_QUERY.search(um.group(0)):
                problems.append("%s: URL carries a private query field %r" % (rel, um.group(0)[:80]))
    if problems:
        print("\n".join("FAIL " + x for x in problems[:40]))
        print("secrets gate: %d problem(s)" % len(problems))
        return 1
    mode = "tracked files + URL queries"
    print("secrets gate: OK (%s; pattern-only)" % mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())