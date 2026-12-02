"""Dependabot M-06 classifier: pip patch after cooldown only; never merges PRs."""
import os
import re
import sys
from datetime import datetime, timedelta, timezone

TITLE = os.environ.get("PR_TITLE", "")
CREATED = os.environ.get("PR_CREATED", "")
HEAD = os.environ.get("DEPENDABOT_NAME", "")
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
        print("PR_CREATED not set; M-06 classify skip (needs agent review)")
        return False
    try:
        opened = datetime.fromisoformat(CREATED.replace("Z", "+00:00"))
    except ValueError:
        print("unparseable PR_CREATED; M-06 classify skip")
        return False
    if datetime.now(timezone.utc) - opened < timedelta(days=COOLDOWN_DAYS):
        print("PR younger than %d days; M-06 cooldown (needs agent review)" % COOLDOWN_DAYS)
        return False
    return True


def parse_bump(title: str):
    return re.search(r"(?:Bump .+ from|Update .+ requirement from) (\S+) to (\S+)", title)


def is_pip_branch():
    return HEAD.startswith("dependabot/pip/")


def main():
    if not is_pip_branch():
        print("not a pip Dependabot branch; M-06 needs agent review (Actions bumps)")
        return 0
    if not cooldown_ok():
        return 0
    m = parse_bump(TITLE)
    if not m:
        print("not a semver pip bump title; M-06 classify skip")
        return 0
    old, new = parse_parts(m.group(1)), parse_parts(m.group(2))
    if new[0] > old[0] or (new[0] == old[0] and new[1] > old[1]):
        print("minor or major version bump; needs agent review (M-06)")
        return 0
    if new[2] == old[2]:
        print("not a patch bump; needs agent review (M-06)")
        return 0
    print("M-06: pip patch eligible after cooldown; merge routine may squash when green")
    return 0


if __name__ == "__main__":
    sys.exit(main())