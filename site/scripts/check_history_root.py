"""Fail if history other than the published one is checked out or about to be pushed.

The repository was restarted from one clean commit; older history must not return.
Change ROOT only when the repository is deliberately restarted again.
CI: run with no arguments. Local hook (.git/hooks/pre-push):
    exec python site/scripts/check_history_root.py --pre-push
"""
import argparse
import subprocess
import sys

ROOT = "a9dcbd330acb60573aac8aac584075871d101c71"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.split()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--pre-push", action="store_true")
    a = ap.parse_args()
    if git("rev-parse", "--is-shallow-repository") != ["false"]:
        print("FAIL history root: shallow checkout; fetch full history")
        return 1
    revs = ["HEAD"]
    if a.pre_push:
        # stdin: <local ref> <local sha> <remote ref> <remote sha>; an all-zero local sha is a deletion.
        revs = [f[1] for f in (line.split() for line in sys.stdin) if len(f) == 4 and f[1].strip("0")]
    bad = [rev for rev in revs if git("rev-list", "--max-parents=0", rev, "--") != [a.root]]
    for rev in bad:
        print("FAIL history root: %s does not descend only from the published first commit" % rev[:12])
    if not bad:
        print("history root: OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
