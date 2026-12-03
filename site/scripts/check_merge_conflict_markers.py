"""Fail on leftover git merge conflict markers in tracked text files.
Standard library only. Run: python site/scripts/check_merge_conflict_markers.py [--root <folder>]

Skips builder/selftest.py (plants defects on purpose) and builder/fixtures/merge_conflict_markers/
(intentional marker samples for tests and docs).
"""
import os
import re
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if "--root" in sys.argv:
    i = sys.argv.index("--root") + 1
    if i >= len(sys.argv) or sys.argv[i].startswith("--"):
        print("usage: check_merge_conflict_markers.py [--root <folder>]")
        sys.exit(2)
    ROOT = os.path.abspath(sys.argv[i])
else:
    ROOT = HOME

MARK_START = re.compile(r"^\s*<<<<<<<")
MARK_MID = re.compile(r"^\s*=======\s*$")
MARK_END = re.compile(r"^\s*>>>>>>>")
SKIP_DIRS = {".git", "__pycache__", "node_modules"}
BINARY_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".woff", ".woff2", ".ico", ".wasm", ".pyc",
}
TEXT_EXT = {
    ".html", ".js", ".json", ".md", ".txt", ".py", ".css", ".xml", ".yml", ".yaml", ".toml", ".sh", ".svg",
}


def skip_rel(rel):
    rel = rel.replace("\\", "/")
    if rel == "builder/selftest.py" or rel.endswith("/builder/selftest.py"):
        return True
    if rel.startswith("builder/fixtures/merge_conflict_markers/"):
        return True
    return False


def tracked_files():
    try:
        r = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    if r.returncode != 0:
        return None
    return [p.decode("utf-8", errors="replace") for p in r.stdout.split(b"\0") if p]


def scan_file(rel):
    path = os.path.join(ROOT, rel.replace("/", os.sep))
    ext = os.path.splitext(rel)[1].lower()
    if ext in BINARY_EXT:
        return []
    if ext and ext not in TEXT_EXT:
        return []
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if MARK_START.match(line) or MARK_MID.match(line) or MARK_END.match(line):
            out.append("%s:%d: %s" % (rel, i, line.strip()[:72]))
    return out


def main():
    problems = []
    files = tracked_files()
    if files is None:
        for dp, dn, fn in os.walk(ROOT):
            dn[:] = [d for d in dn if d not in SKIP_DIRS]
            for f in fn:
                path = os.path.join(dp, f)
                rel = os.path.relpath(path, ROOT).replace("\\", "/")
                if skip_rel(rel):
                    continue
                problems.extend(scan_file(rel))
    else:
        for rel in files:
            rel = rel.replace("\\", "/")
            if skip_rel(rel):
                continue
            problems.extend(scan_file(rel))
    if problems:
        for p in problems[:40]:
            print("merge conflict marker: " + p)
        if len(problems) > 40:
            print("merge conflict markers: %d more" % (len(problems) - 40))
        print("merge conflict marker gate: FAIL (%d)" % len(problems))
        return 1
    print("merge conflict marker gate: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())