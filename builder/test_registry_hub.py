"""Registry hub gate must tolerate shallow CI with no base ref."""
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
CHK = os.path.join(ROOT, "site", "scripts", "check_registry_hub.py")


def run(env):
    env = {**os.environ, **env}
    return subprocess.run(
        [sys.executable, CHK],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def main():
    bad = []
    r = run({"REGISTRY_SKIP_BASE": "1"})
    out = r.stdout + r.stderr
    if r.returncode != 0:
        bad.append("no-base registry hub must exit 0: " + out[-400:])
    if "base compare skipped" not in out:
        bad.append("no-base run must say base compare skipped")
    r2 = run({"REGISTRY_BASE_REF": "origin/this-ref-does-not-exist-on-purpose-9f3a"})
    if r2.returncode != 0:
        bad.append("missing base ref should still exit 0 when site/ exists: " + (r2.stdout + r2.stderr)[-300:])
    if bad:
        print("\n".join("FAIL " + b for b in bad))
        return 1
    print("OK registry hub no-base")
    return 0


if __name__ == "__main__":
    sys.exit(main())