"""Agent rule 6: policy/bot scripts exit 0 on intentional skip (not CI failure)."""
import os
import subprocess
import sys
from datetime import datetime, timezone

OM = os.path.dirname(os.path.abspath(__file__))
POLICY_SCRIPTS = ["dependabot_automerge.py"]


def run_env(script, extra):
    env = os.environ.copy()
    env.update(extra)
    return subprocess.run([sys.executable, os.path.join(OM, script)], env=env, capture_output=True, text=True)


def main():
    bad = []
    r = run_env("dependabot_automerge.py", {"PR_TITLE": "chore: unrelated"})
    if r.returncode != 0:
        bad.append("dependabot_automerge non-bump title should exit 0 (skip)")
    r = run_env(
        "dependabot_automerge.py",
        {
            "PR_TITLE": "Bump pkg from 1.0.0 to 1.1.0",
            "PR_CREATED": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
    )
    if r.returncode != 0:
        bad.append("dependabot_automerge minor block should exit 0 (skip)")
    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK policy skip exit (rule 6)")
    return 0


if __name__ == "__main__":
    sys.exit(main())