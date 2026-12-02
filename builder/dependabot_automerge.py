"""Dependabot auto-merge helper: allow pip patch only (exit 0); block minor/major (exit 1) per M-06."""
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
    if new[0] > old[0] or (new[0] == old[0] and new[1] > old[1]):
        print("minor or major version bump; needs agent review (M-06)")
        return 1
    print("patch bump; auto-merge allowed (M-06)")
    return 0


if __name__ == "__main__":
    sys.exit(main())