"""O-09: warn when a PR changes app/builder/workflow code without durable doc touch (warn only)."""
import argparse
import os
import re
import subprocess
import sys

_CODE_PREFIXES = (
    "sources/apps/",
    "sources/engine/",
    "builder/",
    ".github/workflows/",
)
_TRACKED = frozenset({"docs/STATUS.md", "docs/BACKLOG.md"})
_APP_DOC = re.compile(r"^sources/[^/]+/(README\.md|docs/.+\.md)$")


def _resumption_touch(files):
    for f in files:
        if f in _TRACKED:
            return True
        if _APP_DOC.match(f):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="merge base ref, e.g. origin/main")
    ap.add_argument("--head", default="HEAD")
    args = ap.parse_args()
    r = subprocess.run(
        ["git", "diff", "--name-only", "%s...%s" % (args.base, args.head)],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        print("doc resumption check: skip (cannot diff)")
        return 0
    files = [ln.strip().replace("\\", "/") for ln in r.stdout.splitlines() if ln.strip()]
    code = [f for f in files if any(f.startswith(p) for p in _CODE_PREFIXES)]
    if not code:
        print("doc resumption check: OK (no app/builder/workflow paths in diff)")
        return 0
    if _resumption_touch(files):
        touched = [f for f in files if f in _TRACKED or _APP_DOC.match(f)]
        print("doc resumption check: OK (updated %s)" % ", ".join(sorted(touched)[:8]))
        return 0
    msg = (
        "WARN doc resumption (O-09): %d app/builder/workflow file(s) changed "
        "without docs/BACKLOG.md or a per-app README in this PR"
    ) % len(code)
    print(msg)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("\n## Doc resumption (warn only)\n\n")
            out.write("- %s\n" % msg)
            out.write("- Add a line to [docs/BACKLOG.md](docs/BACKLOG.md) or the app README under `sources/<app>/`.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())