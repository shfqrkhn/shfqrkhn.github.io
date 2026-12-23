"""Publish: check what would ship (dry run only). GitHub Actions deploys after a PR merge (see .github/workflows/deploy.yml).
  python builder/publish.py "message"            dry run: build, test, then list what would be committed
  python builder/publish.py "message" --yes      refused (M-01): use python builder/ship.py "message" --yes
  --fast                                         skip the self-test (the build and its gates always run)
Ship through a PR: builder/ship.py. Generated site/ output is never committed."""
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import HOME

PY = [sys.executable, "-B"]


def run(cmd, cwd=HOME, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        print("FAILED: " + " ".join(cmd) + "\n" + (r.stdout + r.stderr)[-1500:])
        sys.exit(1)
    return r


args = [a for a in sys.argv[1:] if not a.startswith("--")]
msg = args[0] if args else "Update Omnevum"
if "--yes" in sys.argv:
    print(
        "FAILED (M-01): publish.py no longer pushes to main. "
        "Use python builder/ship.py \"%s\" --yes on a feature branch (build, commit, push branch, open PR)."
        % (msg.splitlines()[0][:120])
    )
    sys.exit(1)
print("pre-push gate: build plus self-test must pass before listing changes")
print("1/3 build and gates")
run(PY + [os.path.join(OM, "build.py")])
if "--fast" not in sys.argv:
    print("2/3 self-test")
    run(PY + [os.path.join(OM, "selftest.py")])
else:
    print("2/3 self-test skipped (--fast)")
status = run(["git", "status", "--short"]).stdout.strip().splitlines()
print("3/3 changes that would need a PR: %d" % len(status))
for line in status[:25]:
    print("  " + line)
if not status:
    print("Nothing to publish: the repository is already up to date.")
    sys.exit(0)
print("\nDry run only. Ship with: python builder/ship.py \"message\" --yes")