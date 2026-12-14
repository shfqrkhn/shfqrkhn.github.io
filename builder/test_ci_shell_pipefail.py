"""Prove CI shell steps use pipefail when a pipeline must surface the left command exit code."""
import os
import shutil
import subprocess
import sys

def find_bash():
    # Windows System32/bash.exe is a WSL launcher and may have no distro.
    if os.name == "nt" and shutil.which("git"):
        root = os.path.dirname(os.path.dirname(shutil.which("git")))
        candidate = os.path.join(root, "bin", "bash.exe")
        if os.path.isfile(candidate):
            return candidate
    return "bash"


def bash(cmd):
    return subprocess.run([find_bash(), "--noprofile", "--norc", "-c", cmd, "ci-probe", sys.executable], capture_output=True, text=True)


def main():
    # Without pipefail, tee can hide a failing upstream command.
    r = bash("set +o pipefail; false | tee /dev/null")
    if r.returncode != 0:
        print("unexpected: default shell without pipefail should exit 0 here")
        return 1
    r = bash("set -o pipefail; false | tee /dev/null")
    if r.returncode != 1:
        print("FAIL: pipefail must propagate exit code through tee")
        return 1
    # Simulate protected-path step shape.
    r = bash(
        "set -euo pipefail; "
        "log=$(mktemp); trap 'rm -f \"$log\"' EXIT; "
        "\"$1\" -c 'import sys; sys.exit(1)' | tee \"$log\"; "
        "grep -q OWNER_NOTICE \"$log\" || true"
    )
    if r.returncode != 1:
        print("FAIL: protected-path style step must fail when the python command fails")
        return 1
    print("OK ci shell pipefail")
    return 0


if __name__ == "__main__":
    sys.exit(main())