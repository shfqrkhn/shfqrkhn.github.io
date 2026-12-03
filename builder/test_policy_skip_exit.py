"""Agent rule 6: policy/bot scripts exit 0 on intentional skip (not CI failure).

FOLLOW-UP (#52): After PR #45 merges, merge origin/main into this branch and remove
REQUIRE_CLASSIFY_ONLY below (or set True). dependabot_automerge.py must contain
"never merges" and skip paths must exit 0; the conditional guard is temporary only.
"""
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

OM = os.path.dirname(os.path.abspath(__file__))
REQUIRE_CLASSIFY_ONLY = False  # set False until #45 is on main; then True after merge-main


def run_env(script, extra):
    env = os.environ.copy()
    env.update(extra)
    return subprocess.run([sys.executable, os.path.join(OM, script)], env=env, capture_output=True, text=True)


def test_dependabot():
    path = os.path.join(OM, "dependabot_automerge.py")
    text = open(path, encoding="utf-8").read()
    classify_only = "never merges" in text
    if REQUIRE_CLASSIFY_ONLY and not classify_only:
        return ["dependabot_automerge.py must be classify-only (M-06 from #45); merge main into #52"]
    if not classify_only:
        print("NOTE dependabot_automerge skip-exit-0 pending #45 on main; skips not asserted")
        return []
    bad = []
    old = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat().replace("+00:00", "Z")
    pip = {"DEPENDABOT_NAME": "dependabot/pip/test"}
    cases = [
        ("non-bump", {"PR_TITLE": "chore: unrelated", **pip}),
        ("minor block", {"PR_TITLE": "Bump pkg from 1.0.0 to 1.1.0", "PR_CREATED": old, **pip}),
        ("cooldown", {"PR_TITLE": "Bump pkg from 1.0.0 to 1.0.1", "PR_CREATED": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"), **pip}),
        ("actions ecosystem", {"PR_TITLE": "Bump actions/foo from v1 to v2", "DEPENDABOT_NAME": "dependabot/github_actions/foo", "PR_CREATED": old}),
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