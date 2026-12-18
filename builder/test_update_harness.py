"""Smoke tests for builder/update_harness.py."""
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
HARNESS = os.path.join(OM, "update_harness.py")


def run(*args):
    return subprocess.run(
        [sys.executable, "-B", HARNESS, *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def main():
    bad = []
    r = run("validate", "hub-today")
    if r.returncode != 0:
        bad.append("validate hub-today: " + (r.stdout + r.stderr)[-500:])
    r2 = run("status")
    if r2.returncode != 0 or "hub-today" not in r2.stdout:
        bad.append("status missing hub-today")
    r3 = run("checklist", "sourcesifter-github-catalogue")
    if r3.returncode != 0 or "catalogueData" not in r3.stdout:
        bad.append("checklist sourcesifter incomplete")
    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK update_harness smoke")
    return 0


if __name__ == "__main__":
    sys.exit(main())