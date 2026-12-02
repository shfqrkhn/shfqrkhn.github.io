"""Prove CI shell steps must use pipefail when the left side of a pipe can fail (bug hunt 2 Dec)."""
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))


def bash(cmd):
    return subprocess.run(["bash", "-c", cmd], capture_output=True, text=True)


def main():
    # Without pipefail, tee swallows a failing review script (HIGH 1).
    r = bash("false | tee /dev/null; exit 0")
    if r.returncode != 0:
        print("unexpected: default shell without pipefail should exit 0 here")
        return 1
    r = bash("set -o pipefail; false | tee /dev/null")
    if r.returncode == 0:
        print("FAIL: pipefail must propagate exit code through tee")
        return 1
  # Simulate protected-path step shape.
    r = bash(
        "set -euo pipefail; "
        "python3 -c 'import sys; sys.exit(1)' | tee /tmp/t_ci_pipefail_test.log; "
        "grep -q OWNER_NOTICE /tmp/t_ci_pipefail_test.log || true"
    )
    if r.returncode == 0:
        print("FAIL: protected-path style step must fail when the python command fails")
        return 1
    print("OK ci shell pipefail")
    return 0


if __name__ == "__main__":
    sys.exit(main())