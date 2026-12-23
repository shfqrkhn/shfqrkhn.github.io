"""V-08 / M-11: commit and PR metadata privacy (squash-aware).

pull_request:
  FAIL  Branch commits: author or committer email not GitHub noreply.
  WARN  Branch commits: message and trailer lines matching the private name list.
  FAIL  PR title and body (default squash message); PR opener login must be allowed.

push to main:
  FAIL  Any Co-authored-by trailer on a new main commit.
  FAIL  Private names in the commit message when PRIVACY_NAMES is set.
  WARN  Non-empty squash body (lines after the subject).
  FAIL  Author email must be GitHub noreply. Squash author display name from the profile is allowed (not scanned).

Matches are never echoed. Uses PRIVACY_NAMES in CI when set.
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

_ALLOWED_LOGINS = frozenset(
    {
        "shfqrkhn",
        "cursor[bot]",
        "dependabot[bot]",
        "github-actions[bot]",
    }
)
_GH_NOREPLY_DOMAIN = chr(64) + r"users\.noreply\.github\.com"
_NOREPLY_RE = re.compile(
    r"(?i)^\d+\+[\w.-]+" + _GH_NOREPLY_DOMAIN + r"$|^[\w.-]+" + _GH_NOREPLY_DOMAIN + r"$"
)
_GITHUB_WEB_COMMITTER = frozenset({"github", "cursor[bot]"})
_CO_AUTHOR_RE = re.compile(r"^\s*co-authored-by\s*:", re.I)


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


def compile_names(names):
    compiled = []
    for n in names:
        compiled.extend(cp._name_patterns(n))
    return compiled


def line_matches(line, compiled):
    for pat in compiled:
        if pat.search(line):
            return True
    return False


def scan_lines_warn(text, compiled, commit_hint, warns):
    if not text or not compiled:
        return
    for i, line in enumerate(text.splitlines(), 1):
        if not line_matches(line, compiled):
            continue
        kind = "branch-commit-message"
        if _CO_AUTHOR_RE.match(line):
            kind = "branch-commit-trailer"
        warns.append("%s %s:%d: private name match" % (commit_hint, kind, i))


def scan_lines_fail(text, compiled, prefix, fails):
    if not text or not compiled:
        return
    for i, line in enumerate(text.splitlines(), 1):
        if line_matches(line, compiled):
            fails.append("%s:%d: private name match" % (prefix, i))


def is_noreply_email(email):
    if not email:
        return False
    return bool(_NOREPLY_RE.match(email.strip()))


def write_summary(warns, fails):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = ["## Commit privacy (V-08)"]
    if warns:
        lines.append("")
        lines.append("### Warnings (branch commits; squash does not ship these)")
        for w in warns:
            lines.append("- " + w)
    if fails:
        lines.append("")
        lines.append("### Failures")
        for f in fails:
            lines.append("- " + f)
    if len(lines) > 1:
        with open(path, "a", encoding="utf-8") as out:
            out.write("\n".join(lines) + "\n")


def check_pr_opener(pr, compiled, fails):
    user = pr.get("user") or {}
    login = (user.get("login") or "").strip()
    if not login:
        fails.append("pr-author: missing pull request user login")
        return
    if login not in _ALLOWED_LOGINS:
        fails.append("pr-author: login not in allowed set for squash identity")
    if compiled and line_matches(login, compiled):
        fails.append("pr-author: private name match")


def iterate_commits(rng, compiled, warns):
    if not rng or not compiled:
        return
    fmt = ["git", "log", rng, "--format=%H%n%B%n----END----"]
    r = subprocess.run(fmt, capture_output=True, text=True, cwd=GIT_ROOT)
    if r.returncode != 0 or not r.stdout.strip():
        return
    sha, body_lines, field = "", [], 0
    for line in r.stdout.splitlines():
        if line == "----END----":
            if sha:
                scan_lines_warn("\n".join(body_lines), compiled, sha[:7], warns)
            sha, body_lines, field = "", [], 0
            continue
        if field == 0:
            sha = line.strip()
            field = 1
        else:
            body_lines.append(line)


def main_push(compiled, fails, warns):
    ev_path = os.environ.get("GITHUB_EVENT_PATH")
    if not ev_path or not os.path.isfile(ev_path):
        fails.append("main-push: missing GitHub event payload")
        return
    ev = json.load(open(ev_path, encoding="utf-8"))
    before = ev.get("before") or ""
    after = ev.get("after") or os.environ.get("GITHUB_SHA", "HEAD")
    if before and before != "0" * 40:
        rng = "%s..%s" % (before, after)
    else:
        rng = after
    fmt = ["git", "log", rng, "--format=%H%n%an%n%ae%n%cn%n%ce%n%B%n----END----"]
    r = subprocess.run(fmt, capture_output=True, text=True, cwd=GIT_ROOT)
    if r.returncode != 0 or not r.stdout.strip():
        return
    cur, field, sha = [], 0, ""
    labels = ("sha", "author", "email", "committer", "committer-email", "body")
    for line in r.stdout.splitlines():
        if line == "----END----":
            if field >= 5 and sha:
                hint = sha[:7]
                email = cur[2] if len(cur) > 2 else ""
                committer = cur[3] if len(cur) > 3 else ""
                cemail = cur[4] if len(cur) > 4 else ""
                body = "\n".join(cur[5:]) if len(cur) > 5 else ""
                body_lines = body.splitlines()
                for i, line in enumerate(body_lines, 1):
                    if _CO_AUTHOR_RE.match(line):
                        fails.append("main:%s: Co-authored-by trailer not allowed on main" % hint)
                extra = [ln for ln in body_lines[1:] if ln.strip()]
                if extra:
                    warns.append(
                        "main:%s: squash body is not empty (%d extra line(s))" % (hint, len(extra))
                    )
                if compiled:
                    scan_lines_fail(body, compiled, "main:%s:message" % hint, fails)
                if not is_noreply_email(email):
                    fails.append("main:%s: author email is not GitHub noreply" % hint)
                if (committer or "").strip().lower() not in _GITHUB_WEB_COMMITTER and not is_noreply_email(cemail):
                    fails.append("main:%s: committer email is not GitHub noreply" % hint)
            cur, field, sha = [], 0, ""
            continue
        if field == 0:
            sha = line.strip()
            cur = [line]
            field = 1
        elif field < 5:
            cur.append(line)
            field += 1
        else:
            cur.append(line)


def check_pr_emails():
    """Branch commits stay public after a squash merge, so their addresses must be noreply too."""
    base = os.environ.get("GITHUB_BASE_REF", "main")
    head = os.environ.get("GITHUB_SHA", "HEAD")
    subprocess.run(["git", "fetch", "origin", base], cwd=GIT_ROOT, capture_output=True, text=True)
    rng = git_range("origin/%s" % base, head)
    if not rng:
        print("FAIL pr-commits: cannot resolve the commit range")
        return 1
    r = subprocess.run(["git", "log", "--no-merges", rng, "--format=%H%x09%ae%x09%cn%x09%ce"],
                       capture_output=True, text=True, cwd=GIT_ROOT)
    if r.returncode != 0:
        print("FAIL pr-commits: git log failed")
        return 1
    bad = []
    for line in r.stdout.splitlines():
        sha, email, committer, cemail = line.split("\t")
        web = committer.strip().lower() in _GITHUB_WEB_COMMITTER
        if not is_noreply_email(email) or not (web or is_noreply_email(cemail)):
            bad.append("%s: author or committer email is not GitHub noreply" % sha[:7])
    for b in bad:
        print("FAIL " + b)
    return 1 if bad else 0


def run_pull_request(names, src, compiled):
    warns, fails = [], []
    base = os.environ.get("GITHUB_BASE_REF", "main")
    head = os.environ.get("GITHUB_SHA", "HEAD")
    subprocess.run(["git", "fetch", "origin", base], cwd=GIT_ROOT, capture_output=True, text=True)
    rng = git_range("origin/%s" % base, head)
    iterate_commits(rng, compiled, warns)
    ev_path = os.environ.get("GITHUB_EVENT_PATH")
    if ev_path and os.path.isfile(ev_path):
        ev = json.load(open(ev_path, encoding="utf-8"))
        pr = ev.get("pull_request") or {}
        scan_lines_fail(pr.get("title") or "", compiled, "pr-title", fails)
        scan_lines_fail(pr.get("body") or "", compiled, "pr-body", fails)
        check_pr_opener(pr, compiled, fails)
    for w in warns:
        print("WARN " + w)
    if fails:
        print("commit privacy gate failed (squash fields):")
        for p in fails:
            print("  FAIL " + p)
    else:
        print(
            "commit privacy gate: OK (%s, %d names); %d branch warning(s)"
            % (src, len(names), len(warns))
        )
    write_summary(warns, fails)
    return 1 if fails else 0


def run_main_push(names, src, compiled):
    fails, warns = [], []
    main_push(compiled, fails, warns)
    for w in warns:
        print("WARN " + w)
    if fails:
        print("main commit privacy gate failed (roll forward; no history rewrite):")
        for p in fails:
            print("  FAIL " + p)
        write_summary(warns, fails)
        return 1
    print(
        "main commit privacy gate: OK (%s, %d names); %d warning(s)"
        % (src, len(names or []), len(warns))
    )
    write_summary(warns, [])
    return 0


def main():
    event = os.environ.get("GITHUB_EVENT_NAME", "")
    ref = os.environ.get("GITHUB_REF", "")
    if event == "push" and ref == "refs/heads/main":
        names, src = cp.load_private_names()
        compiled = compile_names(names) if names else []
        if names is None or not names:
            cp.warn_private_names_unconfigured(src if names is None else "empty")
            src = src or "pattern-only"
        return run_main_push(names or [], src, compiled)
    if event != "pull_request":
        print("commit privacy gate: skip (%s)" % (event or "unknown"))
        return 0
    if check_pr_emails():
        return 1
    names, src = cp.load_private_names()
    if names is None or not names:
        cp.warn_private_names_unconfigured(src if names is None else "empty")
        print("commit privacy gate: skip name-list pass (pattern gates use check_privacy.py)")
        return 0
    compiled = compile_names(names)
    if not compiled:
        print("commit privacy gate: OK (no patterns)")
        return 0
    return run_pull_request(names, src, compiled)


if __name__ == "__main__":
    sys.exit(main())