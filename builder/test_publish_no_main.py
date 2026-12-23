"""M-01: publish.py --yes must never push to main (use builder/ship.py)."""
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(OM, "publish.py")


def main():
    r = subprocess.run(
        [sys.executable, PUB, "probe", "--yes"],
        cwd=os.path.dirname(OM),
        capture_output=True,
        text=True,
    )
    out = (r.stdout + r.stderr).lower()
    if r.returncode == 0:
        print("FAIL publish.py --yes must refuse (exit non-zero)")
        return 1
    if "ship.py" not in out and "m-01" not in out:
        print("FAIL refusal should point to ship.py or M-01:", r.stdout[-400:])
        return 1
    if "git push" in out and "origin" in out and "main" in out:
        print("FAIL must not run git push to main")
        return 1
    print("OK publish.py --yes refuses main push")
    return 0


if __name__ == "__main__":
    sys.exit(main())