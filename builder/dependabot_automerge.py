"""Dependabot auto-merge helper: pip patch only (M-06); 7-day PR cooldown."""
import os
import re
import sys
from datetime import datetime, timedelta, timezone

TITLE = os.environ.get("PR_TITLE", "")
CREATED = os.environ.get("PR_CREATED", "")
COOLDOWN_DAYS = int(os.environ.get("COOLDOWN_DAYS", "7") or "7")


def parse_parts(v):
    v = v.strip().lstrip("v").split("-")[0].split("+")[0]
    parts = []
    for x in v.split(".")[:3]:
        parts.append(int(x)) if x.isdigit() else parts.append(0)
    while len(parts) < 3:
        parts.append(0)
    return parts


def cooldown_ok():
    if not CREATED:
        print("PR_CREATED not set; blocking auto-merge")
        return False
    try:
        opened = datetime.fromisoformat(CREATED.replace("Z", "+00:00"))
    except ValueError:
        print("unparseable PR_CREATED; blocking auto-merge")
        return False
    if datetime.now(timezone.utc) - opened < timedelta(days=COOLDOWN_DAYS):
        print("PR younger than %d days; auto-merge blocked (M-06 cooldown)" % COOLDOWN_DAYS)
        return False
    return True


def parse_bump(title: str):
    """Dependabot pip titles: 'Bump X from A to B' or 'Update X requirement from A to B'."""
    return re.search(r"(?:Bump .+ from|Update .+ requirement from) (\S+) to (\S+)", title)


def main():
    if not cooldown_ok():
        print("auto-merge skipped (exit 0): cooldown")
        return 0
    m = parse_bump(TITLE)
    if not m:
        print("auto-merge skipped (exit 0): not a pip semver bump title (M-06)")
        return 0
    old, new = parse_parts(m.group(1)), parse_parts(m.group(2))
    if new[0] > old[0] or (new[0] == old[0] and new[1] > old[1]):
        print("auto-merge skipped (exit 0): minor or major bump needs agent review (M-06)")
        return 0
    print("patch bump past cooldown; auto-merge allowed (M-06)")
    return 0


if __name__ == "__main__":
    sys.exit(main())