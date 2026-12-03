"""Planted checks for builder/dependabot_automerge.py (M-06)."""
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

OM = os.path.dirname(os.path.abspath(__file__))
from dependabot_automerge import parse_bump, parse_parts  # noqa: E402


def run_title(title, created=None):
    env = os.environ.copy()
    env["PR_TITLE"] = title
    env["PR_CREATED"] = created or (datetime.now(timezone.utc) - timedelta(days=8)).isoformat().replace("+00:00", "Z")
    env["DEPENDABOT_NAME"] = "dependabot/pip/test"
    return subprocess.run([sys.executable, os.path.join(OM, "dependabot_automerge.py")], env=env).returncode


def main():
    assert parse_bump("Bump foo from 1.2.3 to 1.2.4")
    assert parse_bump("Update playwright requirement from 1.48.0 to 1.48.1")
    assert not parse_bump("chore: unrelated")
    assert parse_parts("1.2.3") == [1, 2, 3]
    if run_title("Bump pkg from 1.0.0 to 1.0.1") != 0:
        print("FAIL patch Bump title should classify with exit 0"); return 1
    if run_title("Update pkg requirement from 2.1.0 to 2.1.1") != 0:
        print("FAIL patch Update requirement title should classify with exit 0"); return 1
    if run_title("Bump pkg from 1.0.0 to 1.1.0") != 0:
        print("FAIL minor bump should skip with exit 0"); return 1
    if run_title("Bump pkg from 1.0.0 to 1.0.1", created=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")) != 0:
        print("FAIL young PR should skip cooldown with exit 0"); return 1
    print("OK dependabot automerge titles and cooldown")
    return 0


if __name__ == "__main__":
    sys.exit(main())