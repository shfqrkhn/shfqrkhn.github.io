"""Agent rule 6: policy/bot scripts exit 0 on intentional skip (not CI failure)."""
import os
import subprocess
import sys
from datetime import datetime, timezone

OM = os.path.dirname(os.path.abspath(__file__))


def run_env(script, extra):
    env = os.environ.copy()
    env.update(extra)
    return subprocess.run([sys.executable, os.path.join(OM, script)], env=env, capture_output=True, text=True)


def test_dependabot():
    path = os.path.join(OM, "dependabot_automerge.py")
    text = open(path, encoding="utf-8").read()
    if "never merges" not in text:
        print("NOTE dependabot_automerge skip-exit-0 lands in #45; not asserted on this branch")
        return []
    bad = []
    old = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    pip = {"DEPENDABOT_NAME": "dependabot/pip/test"}
    cases = [
        ("non-bump", {"PR_TITLE": "chore: unrelated", **pip}),
        ("minor block", {"PR_TITLE": "Bump pkg from 1.0.0 to 1.1.0", "PR_CREATED": old, **pip}),
    ]
    for label, extra in cases:
        r = run_env("dependabot_automerge.py", extra)
        if r.returncode != 0:
            bad.append("dependabot_automerge %s should exit 0 (skip/classify)" % label)
    return bad


def main():
    bad = []
    bad.extend(test_dependabot())
    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK policy skip exit (rule 6)")
    return 0


if __name__ == "__main__":
    sys.exit(main())