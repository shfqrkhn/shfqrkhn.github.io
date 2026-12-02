"""Gate: PR commit metadata and squash fields must not carry private names (V-08, M-11).

Fails on matching commit author, email, message body (including Co-authored-by trailers
some cloud agents append), and PR title/body. Matches are never echoed.
Uses PRIVACY_NAMES in CI. Pull-request events only; other contexts no-op OK.
Squash merges must use an explicit neutral title and body only so trailers never land on main.
"""
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GIT_ROOT = os.environ.get("GIT_ROOT", os.getcwd())
SCRIPTS = os.path.join(REPO, "site", "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import check_privacy as cp  # noqa: E402


def git_range(base_ref, head):
    r = subprocess.run(
        ["git", "merge-base", base_ref, head],
        capture_output=True,
        text=True,
        cwd=GIT_ROOT,
    )
    if r.returncode != 0:
        return None
    mb = r.stdout.strip()
    if not mb:
        return None
    return "%s..%s" % (mb, head)


_CO_AUTHOR_RE = re.compile(r"^\s*co-authored-by\s*:", re.I)


def scan_text(label, text, compiled, problems):
    if not text:
        return
    for i, line in enumerate(text.splitlines(), 1):
        for pat in compiled:
            if pat.search(line):
                kind = label
                if _CO_AUTHOR_RE.match(line):
                    kind = "commit-trailer:Co-authored-by"
                elif label == "author":
                    kind = "commit-author"
                elif label == "email":
                    kind = "commit-email"
                problems.append("%s:%d: private name match" % (kind, i))
                return


def main():
    event = os.environ.get("GITHUB_EVENT_NAME", "")
    if event != "pull_request":
        print("commit privacy gate: skip (not a pull request)")
        return 0
    names, src = cp.load_private_names()
    if names is None:
        print("WARN commit privacy gate: private name list skipped (PRIVACY_NAMES not set)")
        return 0
    if not names:
        print("WARN commit privacy gate: private name list skipped (empty)")
        return 0
    compiled = []
    for n in names:
        compiled.extend(cp._name_patterns(n))
    if not compiled:
        print("commit privacy gate: OK (no patterns)")
        return 0
    problems = []
    base = os.environ.get("GITHUB_BASE_REF", "main")
    head = os.environ.get("GITHUB_SHA", "HEAD")
    base_ref = "origin/%s" % base
    subprocess.run(["git", "fetch", "origin", base], cwd=GIT_ROOT, capture_output=True, text=True)
    rng = git_range(base_ref, head)
    if rng:
        fmt = ["git", "log", rng, "--format=%H%n%an%n%ae%n%B%n----END----"]
        r = subprocess.run(fmt, capture_output=True, text=True, cwd=GIT_ROOT)
        if r.returncode == 0 and r.stdout.strip():
            cur = []
            field = 0
            labels = ("commit", "author", "email", "body")
            for line in r.stdout.splitlines():
                if line == "----END----":
                    if field >= 3:
                        scan_text("commit-message", "\n".join(cur), compiled, problems)
                    cur, field = [], 0
                    continue
                if field < 3:
                    scan_text(labels[field], line, compiled, problems)
                    field += 1
                else:
                    cur.append(line)
    ev_path = os.environ.get("GITHUB_EVENT_PATH")
    if ev_path and os.path.isfile(ev_path):
        ev = json.load(open(ev_path, encoding="utf-8"))
        pr = ev.get("pull_request") or {}
        scan_text("pr-title", pr.get("title") or "", compiled, problems)
        scan_text("pr-body", pr.get("body") or "", compiled, problems)
    if problems:
        print("commit privacy gate failed:")
        for p in problems:
            print("  FAIL " + p)
        return 1
    print("commit privacy gate: OK (%s, %d names)" % (src, len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())