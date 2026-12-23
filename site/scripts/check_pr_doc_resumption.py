"""O-09: warn when a PR changes app/builder/workflow code without STATUS or BACKLOG."""
import argparse
import os
import subprocess
import sys

_CODE_PREFIXES = (
    "sources/apps/",
    "sources/engine/",
    "sources/kit/",
    "sources/vendor/",
    "builder/",
    ".github/workflows/",
)
_TRACKED = frozenset({"docs/STATUS.md", "docs/BACKLOG.md"})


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
    touched = [f for f in files if f in _TRACKED]
    if touched:
        print("doc resumption check: OK (updated %s)" % ", ".join(sorted(touched)))
        return 0
    msg = (
        "WARN doc resumption (O-09): %d app/builder/workflow file(s) changed "
        "without docs/STATUS.md or docs/BACKLOG.md in this PR"
    ) % len(code)
    print(msg)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("\n## Doc resumption (warn only)\n\n")
            out.write("- %s\n" % msg)
            out.write("- Update [docs/STATUS.md](docs/STATUS.md) (queue, gaps, next steps) or [docs/BACKLOG.md](docs/BACKLOG.md).\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())