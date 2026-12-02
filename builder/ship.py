"""Ship through a pull request (never push to main). Dry run by default.
  python builder/ship.py "message"              build, self-test, show diff
  python builder/ship.py "message" --yes        commit, push branch, open PR
  --auto                                        enable gh pr merge --auto --squash on trusted PRs only
Trusted auto-merge: author shfqrkhn (in-repo), cursor/* from shfqrkhn, or dependabot[bot]. Refused on forks."""
import argparse
import os
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import HOME

PY = [sys.executable, "-B"]
TRUSTED_LOGINS = frozenset({"shfqrkhn", "dependabot[bot]"})


def run(cmd, check=True):
    r = subprocess.run(cmd, cwd=HOME, capture_output=True, text=True)
    if check and r.returncode:
        print("FAILED: " + " ".join(cmd) + "\n" + (r.stdout + r.stderr)[-1500:])
        sys.exit(1)
    return r


def trusted_for_auto(head_ref: str, author: str, is_fork: bool) -> bool:
    if is_fork or author not in TRUSTED_LOGINS:
        return False
    if author == "dependabot[bot]":
        return True
    if author == "shfqrkhn" and (head_ref.startswith("cursor/") or head_ref != "main"):
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("message")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args()
    branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
    if branch == "main":
        print("FAILED: use a feature branch, not main"); sys.exit(1)
    print("1/4 build and gates"); run(PY + [os.path.join(OM, "build.py")])
    if not args.fast:
        print("2/4 self-test"); run(PY + [os.path.join(OM, "selftest.py")])
    else:
        print("2/4 self-test skipped (--fast)")
    if args.yes and args.fast:
        print("FAILED: --yes needs the self-test. Drop --fast."); sys.exit(1)
    status = run(["git", "status", "--short"]).stdout.strip().splitlines()
    print("3/4 changes: %d" % len(status))
    for line in status[:25]:
        print("  " + line)
    if not status:
        print("Nothing to ship."); sys.exit(0)
    if not args.yes:
        print("\nDry run. Add --yes to commit, push, and open a PR."); sys.exit(0)
    run(["git", "add", "-A"])
    run(["git", "commit", "-m", args.message])
    run(["git", "push", "-u", "origin", branch])
    pr_title = args.message.splitlines()[0].strip() or branch
    pr_body = args.message + "\n\n---\nBranch: `" + branch + "`."
    r = run(["gh", "pr", "create", "--title", pr_title, "--body", pr_body], check=False)
    if r.returncode:
        print((r.stdout + r.stderr)[-800:]); sys.exit(1)
    pr = run(["gh", "pr", "view", "--json", "number,author,headRefName,isCrossRepository"]).stdout
    import json

    data = json.loads(pr)
    author = data.get("author", {}).get("login", "")
    head = data.get("headRefName", branch)
    fork = bool(data.get("isCrossRepository"))
    if args.auto:
        if not trusted_for_auto(head, author, fork):
            print("FAILED: --auto refused (untrusted author %s, fork=%s, head=%s)" % (author, fork, head))
            sys.exit(1)
        n = str(data["number"])
        title = run(["gh", "pr", "view", n, "--json", "title", "-q", ".title"]).stdout.strip()
        subj = "%s (#%s)" % (title, n)
        run(["gh", "pr", "merge", "--auto", "--squash", n, "--subject", subj, "--body", ""])
        print("Auto-merge enabled (squash) for PR #%s with neutral squash subject" % n)
    else:
        print("PR #%s opened (no --auto)" % data["number"])


if __name__ == "__main__":
    main()