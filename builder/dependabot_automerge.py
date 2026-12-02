"""Dependabot auto-merge helper: allow patch and minor only (exit 0); block major (exit 1)."""
import os
import re
import sys

TITLE = os.environ.get("PR_TITLE", "")


def parse_parts(v):
    v = v.strip().lstrip("v").split("-")[0].split("+")[0]
    parts = []
    for x in v.split(".")[:3]:
        parts.append(int(x)) if x.isdigit() else parts.append(0)
    while len(parts) < 3:
        parts.append(0)
    return parts


def main():
    m = re.search(r"Bump .+ from (\S+) to (\S+)", TITLE)
    if not m:
        print("unknown Dependabot title shape; skipping auto-merge")
        return 1
    old, new = parse_parts(m.group(1)), parse_parts(m.group(2))
    if new[0] > old[0]:
        print("major version bump; needs owner review")
        return 1
    print("patch or minor bump; auto-merge allowed")
    return 0


if __name__ == "__main__":
    sys.exit(main())